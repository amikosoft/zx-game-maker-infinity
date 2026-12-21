# -*- coding: utf-8 -*-
"""Reproductor de musicas PT3 para probarlas desde el panel de sonidos, sin dependencias nuevas.

1. Registros del AY: se ejecuta el mismo reproductor Z80 que el juego (bin/vtplayer.tap, en $C000) con el
   simulador de skoolkit: INIT ($C003, HL = modulo) y un PLAY ($C005) por frame, capturando los OUT al AY.
   Suena igual que en el juego. Se para al pasar por el punto de loop (bit 7 de SETUP, $C00A).
2. Audio: el chip AY se emula con numpy frame a frame (tonos, ruido y envolvente) a reloj/8 y se reduce a
   44100 Hz.
3. Se guarda un .wav temporal y lo toca el sistema: winsound en Windows, afplay en macOS y pw-play, paplay o
   aplay en Linux.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from builder.helper import BIN_FOLDER

AY_CLOCK = 1773400              # AY del 128K
TICK_RATE = AY_CLOCK / 8        # contadores de tono, ruido y envolvente
FRAME_RATE = 3546900 / 70908    # interrupciones del 128K (~50.02 Hz)
SAMPLE_RATE = 44100
MAX_SECONDS = 600               # limite si la cancion no llega al loop

PLAYER_ADDRESS = 0xC000
PLAYER_INIT, PLAYER_PLAY, PLAYER_SETUP = 0xC003, 0xC005, 0xC00A

# niveles de volumen del AY (logaritmicos)
AY_LEVELS = np.array([0.0, 0.0106, 0.0150, 0.0222, 0.0320, 0.0466, 0.0665, 0.1039,
                      0.1237, 0.1986, 0.2803, 0.3548, 0.4702, 0.6030, 0.7530, 1.0])


def _tapBlocks(data):
    blocks, i = [], 0
    while i + 2 <= len(data):
        size = data[i] | data[i + 1] << 8
        blocks.append(data[i + 2:i + 2 + size])
        i += 2 + size
    return blocks


def songData(path):
    """PT3 binario de un .pt3 o de un .tap (su ultimo bloque de datos), o None si no lo es."""
    path = Path(path)
    data = path.read_bytes()
    if path.suffix.lower() == ".tap":
        blocks = [b for b in _tapBlocks(data) if b and b[0] == 255]
        data = blocks[-1][1:-1] if blocks else b""
    if data.startswith((b"ProTracker 3", b"Vortex Tracker II")) and len(data) < 0x4000:
        return data
    return None


class _AyTracer:
    def __init__(self):
        self.register = 0
        self.registers = [0] * 16
        self.envelopeWritten = False

    def write_port(self, _registers, port, value):
        if port & 0xC002 == 0xC000:
            self.register = value & 15
        elif port & 0xC002 == 0x8000:
            self.registers[self.register] = value
            if self.register == 13:
                self.envelopeWritten = True


def ayFrames(song):
    """Registros del AY de cada frame hasta el punto de loop: lista de (registros, envolvente reiniciada)."""
    from skoolkit import CSimulator
    from skoolkit.simulator import Simulator
    player = _tapBlocks(Path(BIN_FOLDER, "vtplayer.tap").read_bytes())[1][1:-1]
    memory = bytearray(65536)
    memory[PLAYER_ADDRESS:PLAYER_ADDRESS + len(player)] = player
    module = 0x8000
    memory[module:module + len(song)] = song
    memory[0x0100:0x0103] = bytes([0xCD, PLAYER_INIT & 255, PLAYER_INIT >> 8])   # call INIT
    memory[0x0110:0x0113] = bytes([0xCD, PLAYER_PLAY & 255, PLAYER_PLAY >> 8])   # call PLAY
    simulator = (CSimulator or Simulator)(memory, {"SP": 0xFFF0, "HL": module})
    tracer = _AyTracer()
    simulator.set_tracer(tracer)
    simulator.run(0x0100, 0x0103)
    memory = simulator.memory           # el simulador en C trabaja sobre su propia copia
    frames = []
    for _ in range(int(MAX_SECONDS * FRAME_RATE)):
        tracer.envelopeWritten = False
        simulator.run(0x0110, 0x0113)
        frames.append((tuple(tracer.registers), tracer.envelopeWritten))
        if memory[PLAYER_SETUP] & 0x80:
            break
    return frames


def _noiseBits():
    """Secuencia del generador de ruido del AY (LFSR de 17 bits), un bit por paso."""
    bits = np.empty(131071, dtype=np.uint8)
    rng = 1
    for i in range(len(bits)):
        rng = (rng >> 1) | (((rng ^ (rng >> 3)) & 1) << 16)
        bits[i] = rng & 1
    return bits


def _envelope(shape, steps):
    """Nivel (0-15) de la envolvente en cada paso desde que se escribio su forma."""
    if shape < 8:
        shape = 15 if shape & 4 else 9      # 0-7 son \___ y /___
    attack, alternate, hold = bool(shape & 4), bool(shape & 2), bool(shape & 1)
    ramp = steps % 16
    if hold:
        held = 15 if attack != alternate else 0
        first = ramp if attack else 15 - ramp
        return np.where(steps < 16, first, held)
    up = attack ^ (alternate & ((steps // 16) & 1).astype(bool))
    return np.where(up, ramp, 15 - ramp)


def render(frames):
    """Audio mono (float, -1..1) a SAMPLE_RATE de los registros de cada frame."""
    ticksPerFrame = TICK_RATE / FRAME_RATE
    ratio = TICK_RATE / SAMPLE_RATE
    totalTicks = int(round(len(frames) * ticksPerFrame))
    out = np.zeros(int(totalTicks / ratio) + 2)
    counts = np.zeros_like(out)
    noise = _noiseBits()
    tick = np.arange(1, int(ticksPerFrame) + 3)
    toneCount, toneLevel = [0, 0, 0], [0, 0, 0]
    noiseCount = noisePos = 0
    envCount = envStep = 0
    start = 0
    for index, (regs, envelopeWritten) in enumerate(frames):
        end = int(round((index + 1) * ticksPerFrame))
        n = tick[:end - start]
        # ruido
        noisePeriod = 2 * max(1, regs[6] & 31)
        noiseSteps = (min(noiseCount, noisePeriod - 1) + n) // noisePeriod
        noiseOut = noise[(noisePos + noiseSteps) % len(noise)]
        noiseCount = (min(noiseCount, noisePeriod - 1) + len(n)) % noisePeriod
        noisePos = int((noisePos + noiseSteps[-1]) % len(noise))
        # envolvente
        if envelopeWritten:
            envCount = envStep = 0
        envPeriod = 2 * max(1, regs[11] | regs[12] << 8)
        envSteps = envStep + (min(envCount, envPeriod - 1) + n) // envPeriod
        envOut = _envelope(regs[13] & 15, envSteps)
        envCount = (min(envCount, envPeriod - 1) + len(n)) % envPeriod
        envStep = int(envSteps[-1])
        if envStep >= 16:
            envStep = 16 + (envStep - 16) % 32
        mixed = np.zeros(len(n))
        for ch in range(3):
            period = max(1, regs[2 * ch] | (regs[2 * ch + 1] & 15) << 8)
            count = min(toneCount[ch], period - 1)
            toggles = (count + n) // period
            toneOut = toneLevel[ch] ^ (toggles & 1)
            toneCount[ch] = (count + len(n)) % period
            toneLevel[ch] ^= int(toggles[-1] & 1)
            gate = (toneOut | (regs[7] >> ch & 1)) & (noiseOut | (regs[7] >> (ch + 3) & 1))
            amplitude = regs[8 + ch]
            level = envOut if amplitude & 16 else amplitude & 15
            mixed += AY_LEVELS[level] * gate
        sample = ((start + n - 1) / ratio).astype(np.int64)
        first = sample[0]
        out[first:first + sample[-1] - first + 1] += np.bincount(sample - first, weights=mixed)
        counts[first:first + sample[-1] - first + 1] += np.bincount(sample - first)
        start = end
    audio = np.divide(out, counts, out=np.zeros_like(out), where=counts > 0) / 3
    # sin continua: se resta la media movil (~50 ms)
    window = SAMPLE_RATE // 20
    padded = np.concatenate([np.full(window, audio[0]), audio])
    cumulative = np.cumsum(padded)
    audio = audio - (cumulative[window:] - cumulative[:-window]) / window
    peak = np.max(np.abs(audio)) if len(audio) else 0
    return audio / peak * 0.9 if peak > 0 else audio


def writeWav(audio, path):
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def renderSong(path):
    """Genera el .wav de una musica (.pt3 o .tap). Devuelve (ruta del .wav, segundos) o None si no es un PT3."""
    song = songData(path)
    if song is None:
        return None
    audio = render(ayFrames(song))
    wavPath = Path(tempfile.gettempdir(), "zxinfinity-" + Path(path).stem + ".wav")
    writeWav(audio, wavPath)
    return wavPath, len(audio) / SAMPLE_RATE


class SystemPlayer:
    """Toca un .wav con el reproductor del sistema."""

    def __init__(self):
        self.process = None
        self.winsound = False

    @staticmethod
    def available():
        if sys.platform == "win32":
            return True
        if sys.platform == "darwin":
            return shutil.which("afplay") is not None
        return any(shutil.which(cmd) for cmd in ("pw-play", "paplay", "aplay"))

    def play(self, wavPath):
        self.stop()
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(wavPath), winsound.SND_FILENAME | winsound.SND_ASYNC)
            self.winsound = True
            return
        if sys.platform == "darwin":
            command = ["afplay"]
        else:
            command = next(([cmd] + (["-q"] if cmd == "aplay" else []) for cmd in ("pw-play", "paplay", "aplay")
                            if shutil.which(cmd)), None)
            if command is None:
                raise OSError("pw-play / paplay / aplay")
        self.process = subprocess.Popen(command + [str(wavPath)], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)

    def stop(self):
        if self.winsound:
            import winsound
            winsound.PlaySound(None, 0)
            self.winsound = False
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.process = None
