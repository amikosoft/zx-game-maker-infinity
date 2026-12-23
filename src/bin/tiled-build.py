#!/usr/bin/env python3

import array
import json
import math
from collections import defaultdict
import os
import re
from pathlib import Path
from pprint import pprint
import subprocess
import sys
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from configuration.project import getProjectFolder, getProjectPlatformName
from builder.MapProperties import spritesDrawModeFrom, gameModeFrom, withRenamedProperties
from builder.JumpTypes import jumpArrayFor
from builder.HudLayout import writeConfigDefines, loadLayout, configConstants, TITLE_LAYOUT_FILE, TITLE_ELEMENTS, loadModeChars, modeCharDefines, REDEFINE_LAYOUT_FILE, REDEFINE_ELEMENTS

# create function to get os separator
def getOsSeparator():
    if os.name == "nt":
        return "\\"
    else:
        return "/"
    
SCREENS_FOLDER = str(Path(getProjectFolder(), "assets", "screens")) + getOsSeparator()
LANGS_FOLDER = Path(getProjectFolder(), "langs")

def exitWithErrorMessage(message):
    print('\n\n=====================================================================================')
    sys.exit('ERROR: ' + message + '\n=====================================================================================\n\n')

outputDir = 'output/'

f = open(outputDir + 'maps.json')

data = json.load(f)

ZX0_EXEC="bin/salvador"

# Unidad de las coordenadas del juego: en 128K 4 pixels (media celda); en Next 2 pixels, asi que
# las posiciones, limites y distancias valen el doble (posScale) y son los mismos pixels
posScale = 2 if getProjectPlatformName() == "next" else 1

# Screens count per row
screenWidth = data['editorsettings']['chunksize']['width']
widthSkip = 0
screenHeight = data['editorsettings']['chunksize']['height']
heightSkip = 0
cellsPerScreen = screenWidth * screenHeight

tileHeight = data['tileheight']
tileWidth = data['tilewidth']

screenPixelsWidth = screenWidth * tileWidth
screenPixelsHeight = screenHeight * tileHeight

spriteTileOffset = 0
spriteAltTileOffset = 0
darkTilesOffset = 0

maxEnemiesPerScreen = 3
# enemigos que puede tener cada pantalla; si es mayor que maxEnemiesPerScreen se muestran a la vez
# solo maxEnemiesPerScreen y van rotando (al morir uno entra el siguiente de la lista)
totalEnemiesPerScreen = 0
enemiesRotationRandom = False
maxAnimatedTilesPerScreen = 6

animatedTilesMode = "Standar"

damageTiles = []
animatedTilesIds = []
animatedTilesPerScreen = []
screenAnimatedTiles = defaultdict(dict)

ammoTile = 0
keyTile = 0
key2Tile = 0
door2Tile = 0
lanternTile = 0
gliderTile = 0
gliderCounter = False
gliderFuel = 150   # pasos de planeo con contador
keyEndTile = 0
itemTile = 0
doorTile = 0
doorEndTile = 0
frontTile = 0
frontEndTile = 0
lifeTile = 0
flagTile = 0
coinTile = 0
keyboardTile = 0
keyboardEnabled = False

breakableTile = 0
unlockableTile = 0
appearTile = 0     # tiles solidos que aparecen al completar la pantalla (al reves que unlockable)
teleportTile = 0
switcherTile = 0
changerTile = 0
shieldTile = 0
weaponTile = 0

dropTile = 0
trampolinTile = 0
trampolinEnabled = False
mechanicalBeltEnabled = False
mechanicalBeltSlow = True
leftTile = 0
rightTile = 0

glueTileEnabled = False
glueMode = "prevent jump and slow down player"
glueTile = 0
glueTerrainTile = 0

gameViewSideDefault = "side"

invincibleItem = 0

# tipos que admiten rango: un tile <tipo>_end cierra el rango <tipo>..<tipo>_end (igual que key/key_end)
RANGE_TYPES = ['life', 'coin', 'shield', 'weapon', 'keyboard', 'changer', 'ammo', 'unlockable', 'terrain_wall_glue', 'key2', 'door2', 'lantern', 'glider', 'appear']

# respawn: el item vuelve a aparecer al entrar en la pantalla. Un item con respawn no guarda estado por
# pantalla (ni byte en screenObjects). Propiedades del mapa respawnKey, respawnLife... (la linterna por defecto si)
RESPAWN_PROPERTIES = {'respawnKey': 'key', 'respawnKey2': 'key2', 'respawnLife': 'life', 'respawnAmmo': 'ammo',
                      'respawnCoin': 'coin', 'respawnShield': 'shield', 'respawnWeapon': 'weapon', 'respawnLantern': 'lantern',
                      'respawnGlider': 'glider'}
respawnItems = {name: False for name in RESPAWN_PROPERTIES.values()}
respawnItems['lantern'] = True
respawnItems['weapon'] = True
respawnExplicit = set()   # respawn que el mapa fija de forma explicita
rangeEnds = {}

for tileset in data['tilesets']:
    if tileset['name'] == 'tiles':
        for tile in tileset['tiles']:
            if tile['type'].endswith('_end') and tile['type'][:-4] in RANGE_TYPES:
                rangeEnds[tile['type'][:-4]] = tile['id']
            if tile['type'] == 'flag':
                flagTile = tile['id']
            if tile['type'] == 'coin':
                coinTile = str(tile['id'])
            if tile['type'] == 'keyboard':
                keyboardTile = str(tile['id'])
            if tile['type'] == 'breakable':
                breakableTile = tile['id']
            if tile['type'] == 'unlockable':
                unlockableTile = tile['id']
            if tile['type'] == 'appear':
                appearTile = tile['id']
            if tile['type'] == 'teleport':
                teleportTile = tile['id']
            if tile['type'] == 'switcher':
                switcherTile = str(tile['id'])
            if tile['type'] == 'changer':
                changerTile = str(tile['id'])
            if tile['type'] == 'shield':
                shieldTile = str(tile['id'])
            if tile['type'] == 'weapon':
                weaponTile = tile['id']
            if tile['type'] == 'ammo':
                ammoTile = str(tile['id'])
            if tile['type'] == 'key':
                keyTile = str(tile['id'])
            if tile['type'] == 'key2':
                key2Tile = str(tile['id'])
            if tile['type'] == 'lantern':
                lanternTile = str(tile['id'])
            if tile['type'] == 'glider':
                gliderTile = str(tile['id'])
            if tile['type'] == 'door2':
                door2Tile = str(tile['id'])
            if tile['type'] == 'key_end':
                keyEndTile = tile['id']
            if tile['type'] == 'item':
                itemTile = str(tile['id'])
            if tile['type'] == 'door':
                doorTile = str(tile['id'])
            if tile['type'] == 'door_end':
                doorEndTile = tile['id']
            if tile['type'] == 'front':
                frontTile = tile['id']
            if tile['type'] == 'front_end':
                frontEndTile = tile['id']
            if tile['type'] == 'life':
                lifeTile = str(tile['id'])
            if tile['type'] == 'trampolin':
                trampolinTile = tile['id']
            if tile['type'] == 'left':
                leftTile = tile['id']
            if tile['type'] == 'right':
                rightTile = tile['id']
            if tile['type'] == 'glue':
                glueTile = tile['id']
            if tile['type'] == 'invincible':
                invincibleItem = tile['id']
            if tile['type'] == 'terrain_wall_glue':
                glueTerrainTile = tile['id']
            if tile['type'] == 'animated':
                animatedTilesIds.append(tile['id'])
            if tile['type'] == 'damage':
                damageTiles.append(tile['id'])
            if tile['type'] == 'animated-damage':
                animatedTilesIds.append(tile['id'])
                damageTiles.append(tile['id'])
    elif tileset['name'] == 'sprites':
        spriteTileOffset = tileset['firstgid']
    elif tileset['name'] == 'sprites alt':
        # mismos ids que 'sprites': el indice dentro del tileset es el mismo
        spriteAltTileOffset = tileset['firstgid']
    elif tileset['name'] == 'dark tileset':
        darkTilesOffset = tileset['firstgid'] - 1

if darkTilesOffset == 0:
    print('ERROR: Dark tileset should be called "dark tileset"')
    exit

if spriteTileOffset == 0:
    print('ERROR: Sprite tileset should be called "sprites"')
    exit

def tileRangeEnd(name, start):
    # ultimo tile del rango del tipo name, o None si no tiene rango
    end = rangeEnds.get(name)
    if end is not None and int(start) and int(end) > int(start):
        return int(end)
    return None

def tileRangeLast(name, start):
    end = tileRangeEnd(name, start)
    return end if end is not None else int(start)

def isInTileRange(cell, name, start):
    # cell: tile de la capa (texto). start 0 = el tipo no esta en el tileset
    return int(start) > 0 and int(start) <= int(cell) <= tileRangeLast(name, start)

def tileRangeConfig(define, name, start):
    # #define <define>_RANGE y <define>_END solo si el tipo tiene rango
    end = tileRangeEnd(name, start)
    if end is None:
        return ""
    return "#define " + define + "_RANGE\nconst " + define + "_END as ubyte = " + str(end) + "\n"

# hay algun rango en los tipos nuevos (key y door se comprueban mas abajo)
tileRangesEnabled = any(tileRangeEnd(name, start) is not None for name, start in [
    ('life', lifeTile), ('coin', coinTile), ('shield', shieldTile), ('weapon', weaponTile),
    ('keyboard', keyboardTile), ('changer', changerTile), ('ammo', ammoTile),
    ('unlockable', unlockableTile), ('terrain_wall_glue', glueTerrainTile),
    ('key2', key2Tile), ('door2', door2Tile), ('lantern', lanternTile), ('glider', gliderTile),
    ('appear', appearTile)])

# Global properties

gameName = 'Game Name'
initialLife = 40
goalItems = 2
goalItemsMode = "manual"
damageAmount = 5
lifeAmount = 5
bulletDistance = 0
ammoDistance = False      # el item ammo da distancia de disparo (por niveles) en vez de municion
ammoDistanceLevels = 4    # niveles de distancia (posiciones de la barra del HUD)
hudAmmoBarChar = 32       # caracter de la barra de distancia (32: espacio coloreado con el papel)
hudAmmoBarColor = 6
hudAmmoBarEmptyColor = 0
enemiesRespawn = True

enemiesSlowDown = False
enemiesRespawnInScreen = False
enemiesNormalCollide = False

enemiesMaxEnergy = 0

shooting = 1
shootingPreventJump = False
shootingSideHorizontal = False
shouldKillEnemies = 0

shouldPickUpItems = False
hiScore = False

initialScreen = 2
initialMainCharacterX = 8
initialMainCharacterY = 8

spritesWithColors = 0

backgroundAttribute = 7

animatePeriodTile = 10

password = ""

gameView = 'side'

jumpOnEnemies = 0
killJumpingOnTop = 0

checkpointsEnabled = False

ammo = -1
ammoIncrement = 10
ammoMagazine = False      # la municion es un cargador que se recarga solo al vaciarse
ammoReloadTime = 20       # decimas de segundo que tarda en recargarse

musicEnabled = 0
musicToggleEnabled = False

ink = 7
paper = 0
border = 0
bright = 0

borderDamageColor = 0

doorsEnabled = False
keysEnabled = 1
itemsEnabled = 1

itemsMulticolor = False

itemsCountdown = 0

useBreakableTile = 0
breakableIndividualArcade = True  # arcade: los rompibles se rompen de uno en uno (sin guardar estado)
breakableCompletesScreen = False  # al romper los rompibles se completa la pantalla (sin muro de enemigos)

screenScrollTransition = False  # Next: cambio de pantalla con scroll
nextHudBackground = False  # Next: las celdas vacias (tile 0) dejan ver el HUD

waitPressKeyAfterLoad = 0

newBeeperPlayer = 1

redefineKeysEnabled = 0

idleTime = 0

secondCharacter = "disabled"
spritesAlternativeMode = "screens"

arcadeMode = 0
levelsMode = 0
verticalLevels = False  # vertical levels: cada nivel es una columna del mapa

jetPackFuel = 0

gravityLow = False

duobleJump = False
jumpWalls = False
jumpType = 'constant'
jumpCustomArray = None
jumpCancelAllowed = False
jumpArrayCount = 6
jumpArray = "{-2, -2, -2, -2, -2, 0}"

livesMode = 0
livesEnergy = 0
livesDeadBackgroundColor = 0

# enemies configuration
enemiesShoot = 0
enemiesShootDirection = 'all'
enemiesBulletCollision = True
enemiesPursuitCollide = True
enemiesShootSpeed = 2
enemiesShootCooldown = 0
enemiesShootingLookAtPlayer = False
enemiesShootOnlyLookingPlayer = False
enemiesSound = False
enemiesTrapShowWhileStatic = False
enemiesCollisionProtaDamage = False
enemiesRandomMovements = False

graphicsSpriteColors = False
playerColor = 0
enemiesColor = False
enemiesSprites = False
enemiesPlatform = False
enemiesCooldown = False

bulletAnimation = 0
bulletsCollisionWithBullets = False
messagesEnabled = False
enemiesAlertDistance = 10
bulletType = 'bullet'
shootingMode = 'bullet'
swordFrames = 4
crosshairSpeed = 'normal'
crosshairPickup = 'player' # quien coge los items: player, crosshair o both
crosshairCooldown = 7      # vueltas del juego entre disparos de la mirilla
weaponNeedsItem = False
weaponOnce = None   # obsoleto: sustituido por respawnWeapon (ver migracion antes de los indices)
bulletDisableCollisions = False
platformMoveable = False
adventureTexts = False
adventureTextsLength = 30
adventureTextsClearScreen = False
adventureTextsAcceptWithFire = False
adventureTextsHideTiles = False
adventureTextsShowTiles = False
adventureTextsSound = False
adventureTextsBackgroundColor = 0

transpasableItems = 16
screenAttributesEnabled = False

playerReadyConfirmation = False
demoModeEnabled = False
demoModeIdleSeconds = 15
demoModeScreenSeconds = 4

ulaPlusValidation = False
fadeTilesInScreenMax = 0
fadeTilesFramesCount = 0

gameLanguage = 'en'

fontCustom = 'default'

buttonPauseEnabled = False
buttonQuitEnabled = False

teleportEnabled = False
teleportAnimation = False
teleportDisabledTile = False
teleportSound = False

gameMap = False
gameMapRooms = False
gameMapSeparatedRooms = False
gameMapXAdjustment = 14
gameMapYAdjustment = 10
gameMapOnlyVisited = False
gameMapCurrentChar = "X"
gameMapColors = {"gameMapColorVisited": 15, "gameMapColorNotVisited": 23, "gameMapColorCompleted": 39}
gameMapCurrentShowChar = True

multicolorEnabled = False
multicolorItem = False

jumpContinuous = False
jumpGlide = False
glideHorizontal = False

# Hud configuration
hudShowProtaEnergyBar = False
hudShowEnemiesEnergyBar = False
hudEnergyBarChar = 32    # caracter de las barras de energia (32: espacio coloreado con el papel)
hudEnergyBarLength = 10  # posiciones de las barras de energia
hudEnergyBarFullColor = 4     # parte llena (protagonista sin escudo y enemigos)
hudEnergyBarShieldColor = 1   # parte llena del protagonista con escudo
hudEnergyBarEmptyColor = 2    # parte vacia
# atributos (tinta + papel*8 + brillo*64 + parpadeo*128) de los mensajes del HUD
hudMessageGoodColor = 160     # positivos: negro sobre verde
hudMessageBadColor = 144      # avisos y escudo perdido: negro sobre rojo
hudMessageShieldColor = 143   # escudo: blanco sobre azul
hudShowScreenTitle = False
hudScreenTitleAlign = 'center'   # alineacion de los titulos de pantalla en sus 20 letras: start, center o end
hudMessagesAlign = 'center'      # alineacion de los mensajes del HUD en sus 10 letras
screenTitles = {}   # pantalla -> {"title": texto, "title_<idioma>": texto}
SCREEN_TITLE_LENGTH = 20

hudShowCoinsMessage = True
hudShowLivesMessage = True
hudShowItemsMessage = True
hudShowAllItemsMessage = True
hudShowAmmoMessage = True
hudShowKeysMessage = True
hudShowDoorMessage = True
hudShowEnemiesWallMessage = True
hudShowChecksMessage = True
hudShowBossMessage = True
hudShowChangerMessage = True
hudShowShieldMessage = True
hudShowWeaponMessage = True
hudShowShieldLostMessage = True
hudShowPuzzleMessage = True
hudShowDoorCodeMessage = True
codeAction = "doors"
soundSteps = False
soundJump = False
soundWithMusic = False
soundStepsTone = "medium"
soundJumpTone = "medium"

coinsEnabled = False
coinsForAmmo = 0
coinsForLives = 0
coinsForKey = 0
coinsForShield = 0
coinsForWeapon = 0
coinsForGlider = 0
coinsInitial = 40
coinsIncrement = 10

consoleMode = "No"

finalItemTile = 0
finalItemMode = "Always shown"

permanentMovement = 'Disabled'

stepsCount = 4

itemsAllBehaviour = "Always shown"

invincibleItemPeriod = 0

bossesEnabled = False
bossInvinciblePeriod = 0

explorationModeEnabled = False
explorationModeStart = "arcade"
levelCompleteBig = False
levelCompleteFrames = 100
levelCompleteWait = "time"
levelCompleteColor = 0
levelCompleteClear = False
levelCompleteMusic = False
finalBossMode = "victory" # al matar al jefe final: victory (se gana) o darkness (todas las pantallas oscuras)
lanternHalo = False       # linterna: False = ilumina toda la pantalla oscura, True = solo un halo alrededor del prota
lanternHaloColor = 6      # atributo de las celdas del halo de lanternHalo (tinta, papel y brillo)
lanternHaloDim = 70       # Next: % de la trama que oscurece fuera del halo (10 a 100, de 10 en 10)
lanternHaloFlicker = False  # el halo parpadea: con brillo cuando enemiesFrame = 4 (lanternHaloColor sin brillo). Solo 128K
allItemsMode = "victory"  # al conseguir todos los items: victory (se gana) o darkness (todas las pantallas oscuras)
bossMusic = False         # musica 3 en la pantalla de un jefe vivo
levelCompleteMulticolor = False
levelRestartOnDeath = False

print('\nReading properties from maps.json...')

if 'properties' in data:
    # propiedades renombradas: los proyectos con el nombre antiguo siguen funcionando
    data['properties'] = [{'name': name, 'value': value} for name, value in
                          withRenamedProperties({property['name']: property['value'] for property in data['properties']}).items()]
    for property in data['properties']:
        print(property['name'] + ": " + str(property['value']))

        if property['name'] == 'gameName':
            gameName = property['value']
        elif property['name'] == 'consoleMode':
            consoleMode = property['value']
        elif property['name'] == 'goalItems':
            goalItems = property['value']
        elif property['name'] == 'goalItemsMode':
            goalItemsMode = property['value']
        elif property['name'] == 'damageAmount':
            damageAmount = property['value']
        elif property['name'] == 'dropTile':
            dropTile = property['value']
        elif property['name'] == 'lifeAmount':
            lifeAmount = property['value']
        elif property['name'] == 'initialLife':
            initialLife = property['value']
        elif property['name'] == 'bulletDistance':
            bulletDistance = property['value']
        elif property['name'] == 'ammoDistance':
            ammoDistance = property['value']
        elif property['name'] == 'ammoDistanceLevels':
            ammoDistanceLevels = property['value']
        elif property['name'] == 'hudAmmoBarChar':
            hudAmmoBarChar = property['value']
        elif property['name'] == 'hudAmmoBarColor':
            hudAmmoBarColor = property['value']
        elif property['name'] == 'hudAmmoBarEmptyColor':
            hudAmmoBarEmptyColor = property['value']
        elif property['name'] == 'enemiesRespawn':
            enemiesRespawn = property['value']
        elif property['name'] == 'enemiesRespawnInScreen':
            enemiesRespawnInScreen = property['value']
        elif property['name'] == 'enemiesSlowDown':
            enemiesSlowDown = property['value']
        elif property['name'] == 'enemiesNormalCollide':
            enemiesNormalCollide = property['value']
        elif property['name'] == 'shooting':
            shooting = 1 if property['value'] else 0
        elif property['name'] == 'shootingPreventJump':
            shootingPreventJump = property['value']
        elif property['name'] == 'shootingSideHorizontal':
            shootingSideHorizontal = property['value']
        elif property['name'] == 'shouldKillEnemies':
            shouldKillEnemies = 1 if property['value'] else 0
        elif property['name'] == 'shouldPickUpItems':
            shouldPickUpItems = property['value']
        elif property['name'] == 'hiScore':
            hiScore = property['value']
        elif property['name'] == 'maxEnemiesPerScreen':
            if property['value'] < 8:
                maxEnemiesPerScreen = property['value']
            else:
                maxEnemiesPerScreen = 8
        elif property['name'] == 'totalEnemiesPerScreen':
            totalEnemiesPerScreen = min(property['value'], 32)
        elif property['name'] == 'enemiesRotationRandom':
            enemiesRotationRandom = property['value']
        elif property['name'] == 'spritesWithColors':
            spritesWithColors = 1 if property['value'] else 0
        elif property['name'] == 'backgroundAttribute':
            backgroundAttribute = property['value']
        elif property['name'] == 'animatePeriodTile':
            animatePeriodTile = property['value']
        elif property['name'] == 'password':
            password = property['value']
        elif property['name'] == 'gameView':
            gameView = property['value']
        elif property['name'] == 'gameViewSideDefault':
            gameViewSideDefault = property['value']
        elif property['name'] == 'jumpOnEnemies':
            jumpOnEnemies = 1 if property['value'] else 0
        elif property['name'] == 'killJumpingOnTop':
            killJumpingOnTop = 1 if property['value'] else 0
        elif property['name'] == 'ammo':
            ammo = property['value']
        elif property['name'] == 'ammoIncrement':
            ammoIncrement = property['value']
        elif property['name'] == 'ammoMagazine':
            ammoMagazine = property['value']
        elif property['name'] == 'ammoReloadTime':
            ammoReloadTime = int(property['value'])
        elif property['name'] == 'musicEnabled':
            musicEnabled = 1 if property['value'] else 0
        elif property['name'] == 'musicToggleEnabled':
            musicToggleEnabled = property['value']
        elif property['name'] == 'ink':
            ink = property['value']
        elif property['name'] == 'paper':
            paper = property['value']
        elif property['name'] == 'bright':
            bright = property['value']
        elif property['name'] == 'border':
            border = property['value']
        elif property['name'] == 'borderDamageColor':
            borderDamageColor = property['value']
        elif property['name'] == 'waitPressKeyAfterLoad':
            waitPressKeyAfterLoad = 1 if property['value'] else 0
        elif property['name'] == 'keysEnabled':
            keysEnabled = 1 if property['value'] else 0
            doorsEnabled = True
        elif property['name'] == 'itemsEnabled':
            itemsEnabled = 1 if property['value'] else 0
        elif property['name'] == 'itemsCountdown':
            itemsCountdown = 1 if property['value'] else 0
        elif property['name'] == 'itemsMulticolor':
            itemsMulticolor = property['value']
        elif property['name'] == 'useBreakableTile':
            useBreakableTile = 1 if property['value'] else 0
        elif property['name'] == 'breakableIndividualArcade':
            breakableIndividualArcade = bool(property['value'])
        elif property['name'] == 'breakableCompletesScreen':
            breakableCompletesScreen = bool(property['value'])
        elif property['name'] == 'screenScrollTransition':
            screenScrollTransition = bool(property['value'])
        elif property['name'] == 'nextHudBackground':
            nextHudBackground = bool(property['value'])
        elif property['name'] == 'maxAnimatedTilesPerScreen':
            maxAnimatedTilesPerScreen = property['value']
        elif property['name'] == 'animatedTilesMode':
            animatedTilesMode = property['value']
        elif property['name'] == 'newBeeperPlayer':
            newBeeperPlayer = 1 if property['value'] else 0
        elif property['name'] == 'redefineKeysEnabled':
            redefineKeysEnabled = 1 if property['value'] else 0
        elif property['name'] == 'idleTime':
            idleTime = property['value']
        elif property['name'] == 'secondCharacter':
            secondCharacter = property['value']
        elif property['name'] == 'spritesAlternativeMode':
            spritesAlternativeMode = property['value']
        elif property['name'] == 'jetPackFuel':
            jetPackFuel = property['value'] 
        elif property['name'] == 'gravityLow':
            gravityLow = property['value'] 
        elif property['name'] == 'jumpType':
            jumpType = property['value']
        elif property['name'] == 'jumpCustomArray':
            jumpCustomArray = property['value']
        elif property['name'] == 'jumpDouble':
            duobleJump = property['value'] 
        elif property['name'] == 'jumpWalls':
            jumpWalls = property['value'] 
        elif property['name'] == 'jumpContinuous':
            jumpContinuous = property['value']
        elif property['name'] == 'jumpGlide':
            jumpGlide = property['value']
        elif property['name'] == 'glideHorizontal':
            glideHorizontal = property['value']
        elif property['name'] == 'jumpCancelAllowed':
            jumpCancelAllowed = property['value'] 
        elif property['name'] == 'livesMode':
            if property['value'] == 'instant respawn':
                livesMode = 1
            elif property['value'] == 'show graveyard':
                livesMode = 2
        elif property['name'] == 'livesEnergy':
            livesEnergy = property['value']
        elif property['name'] == 'livesDeadBackgroundColor':
            livesDeadBackgroundColor = property['value']
        elif property['name'] == 'hudMessagesEnabled':
            messagesEnabled = property['value']
        elif property['name'] == 'enemiesAlertDistance':
            if property['value'] == 'near':
                enemiesAlertDistance = 10
            elif property['value'] == 'medium':
                enemiesAlertDistance = 20
            elif property['value'] == 'far':
                enemiesAlertDistance = 30
        elif property['name'] == 'bulletAnimation':
            bulletAnimation = 1 if property['value'] else 0
        elif property['name'] == 'enemiesShoot':
            enemiesShoot = property['value']
        elif property['name'] == 'enemiesShootDirection':
            enemiesShootDirection = property['value']
        elif property['name'] == 'enemiesBulletCollision':
            enemiesBulletCollision = property['value']
        elif property['name'] == 'enemiesPursuitCollide':
            enemiesPursuitCollide = property['value']
        elif property['name'] == 'enemiesCollisionProtaDamage':
            enemiesCollisionProtaDamage = property['value']
        elif property['name'] == 'enemiesRandomMovements':
            enemiesRandomMovements = property['value']
        elif property['name'] == 'enemiesShootSpeed':
            if property['value'] == 'slow':
                enemiesShootSpeed = 1
            else:
                enemiesShootSpeed = 2
        elif property['name'] == 'enemiesShootCooldown':
            enemiesShootCooldown = max(0, min(255, int(property['value'])))
        elif property['name'] == 'enemiesShootingLookAtPlayer':
            enemiesShootingLookAtPlayer = property['value']
        elif property['name'] == 'enemiesShootOnlyLookingPlayer':
            enemiesShootOnlyLookingPlayer = property['value']
        elif property['name'] == 'enemiesSound':
            enemiesSound = property['value']
        elif property['name'] == 'enemiesTrapShowWhileStatic':
            enemiesTrapShowWhileStatic = property['value']
        elif property['name'] == 'enemiesDamageOnCollision':
            enemiesDamageOnCollision = property['value'] 
        elif property['name'] == 'bulletsCollisionWithBullets':
            bulletsCollisionWithBullets = property['value']
        elif property['name'] == 'shootingMode':
            shootingMode = property['value']
        elif property['name'] == 'swordFrames':
            swordFrames = int(property['value'])
        elif property['name'] == 'crosshairSpeed':
            crosshairSpeed = property['value']
        elif property['name'] == 'crosshairPickup':
            crosshairPickup = property['value']
        elif property['name'] == 'crosshairCooldown':
            crosshairCooldown = max(2, min(255, int(property['value'])))
        elif property['name'] == 'weaponNeedsItem':
            weaponNeedsItem = property['value']
        elif property['name'] == 'weaponOnce':
            weaponOnce = property['value']
        elif property['name'] == 'bulletDisableCollisions':
            bulletDisableCollisions = property['value']    
        elif property['name'] == 'platformMoveable':
            platformMoveable = property['value']    
        elif property['name'] == 'adventureTexts':
            adventureTexts = property['value']
        elif property['name'] == 'adventureTextsLength':
            adventureTextsLength = int(property['value'])
        elif property['name'] == 'adventureTextsBackgroundColor':
            adventureTextsBackgroundColor = int(property['value'])
        elif property['name'] == 'adventureTextsClearScreen':
            adventureTextsClearScreen = property['value']
        elif property['name'] == 'adventureTextsAcceptWithFire':
            adventureTextsAcceptWithFire = property['value']
        elif property['name'] == 'adventureTextsHideTiles':
            adventureTextsHideTiles = property['value']
        elif property['name'] == 'adventureTextsSound':
            adventureTextsSound = property['value']
        elif property['name'] == 'adventureTextsShowTiles':
            adventureTextsShowTiles = property['value']
        elif property['name'] == 'checkpointsEnabled':
            checkpointsEnabled = property['value']
        elif property['name'] == 'transpasableItems':
            transpasableItems = property['value']
        # elif property['name'] == 'screenAttributes':
        #     screenAttributesEnabled = property['value']
        elif property['name'] == 'playerReadyConfirmation':
            playerReadyConfirmation = property['value']
        elif property['name'] == 'demoModeEnabled':
            demoModeEnabled = property['value']
        elif property['name'] == 'demoModeIdleSeconds':
            demoModeIdleSeconds = property['value']
        elif property['name'] == 'demoModeScreenSeconds':
            demoModeScreenSeconds = property['value']
        elif property['name'] == 'fadeTilesInScreenMax':
            fadeTilesInScreenMax = property['value']
        elif property['name'] == 'fadeTilesFramesCount':
            fadeTilesFramesCount = property['value']
        elif property['name'] == 'gameLanguage':
            gameLanguage = property['value']
        elif property['name'] == 'fontCustom':
            fontCustom = property['value']
        elif property['name'] == 'ulaPlusValidation':
            ulaPlusValidation = property['value']
        elif property['name'] == 'trampolinEnabled':
            trampolinEnabled = property['value']
        elif property['name'] == 'mechanicalBeltEnabled':
            mechanicalBeltEnabled = property['value']
        elif property['name'] == 'mechanicalBeltSlow':
            mechanicalBeltSlow = property['value']
        elif property['name'] == 'glueTileEnabled':
            glueTileEnabled = property['value']
        elif property['name'] == 'glueMode':
            glueMode = property['value']
        elif property['name'] == 'buttonPauseEnabled':
            buttonPauseEnabled = property['value']
        elif property['name'] == 'buttonQuitEnabled':
            buttonQuitEnabled = property['value']
        elif property['name'] == 'layoutSkipWidth':
            widthSkip = property['value']
        elif property['name'] == 'layoutSkipHeight':
            heightSkip = property['value']
        elif property['name'] == 'teleportEnabled':
            teleportEnabled = property['value']
        elif property['name'] == 'teleportAnimation':
            teleportAnimation = property['value']
        elif property['name'] == 'teleportDisabledTile':
            teleportDisabledTile = property['value']
        elif property['name'] == 'teleportSound':
            teleportSound = property['value']
        elif property['name'] == 'gameMap':
            gameMap = property['value']
        elif property['name'] == 'gameMapRooms':
            gameMapRooms = property['value']
        elif property['name'] == 'gameMapSeparatedRooms':
            gameMapSeparatedRooms = property['value']
        elif property['name'] == 'gameMapOnlyVisited':
            gameMapOnlyVisited = property['value']
        elif property['name'] == 'gameMapCurrentChar':
            gameMapCurrentChar = str(property['value'])
        elif property['name'] in ('gameMapColorVisited', 'gameMapColorNotVisited', 'gameMapColorCompleted'):
            gameMapColors[property['name']] = int(property['value'])
        elif property['name'] == 'gameMapCurrentShowChar':
            gameMapCurrentShowChar = bool(property['value'])
        elif property['name'] == 'playerColor':
            playerColor = property['value']
        elif property['name'] == 'graphicsSpriteColors':
            graphicsSpriteColors = property['value']
        elif property['name'] == 'hudShowProtaEnergyBar':
            hudShowProtaEnergyBar = property['value']
        elif property['name'] == 'hudShowEnemiesEnergyBar':
            hudShowEnemiesEnergyBar = property['value']
        elif property['name'] == 'hudMessageGoodColor':
            hudMessageGoodColor = property['value']
        elif property['name'] == 'hudMessageBadColor':
            hudMessageBadColor = property['value']
        elif property['name'] == 'hudMessageShieldColor':
            hudMessageShieldColor = property['value']
        elif property['name'] == 'hudEnergyBarChar':
            hudEnergyBarChar = property['value']
        elif property['name'] == 'hudEnergyBarLength':
            hudEnergyBarLength = property['value']
        elif property['name'] == 'hudEnergyBarFullColor':
            hudEnergyBarFullColor = property['value']
        elif property['name'] == 'hudEnergyBarShieldColor':
            hudEnergyBarShieldColor = property['value']
        elif property['name'] == 'hudEnergyBarEmptyColor':
            hudEnergyBarEmptyColor = property['value']
        elif property['name'] == 'hudShowScreenTitle':
            hudShowScreenTitle = property['value']
        elif property['name'] == 'hudScreenTitleAlign':
            hudScreenTitleAlign = property['value']
        elif property['name'] == 'hudMessagesAlign':
            hudMessagesAlign = property['value']
        elif property['name'] == 'hudShowLivesMessage':
            hudShowLivesMessage = property['value']
        elif property['name'] == 'hudShowCoinsMessage':
            hudShowCoinsMessage = property['value']
        elif property['name'] == 'hudShowItemsMessage':
            hudShowItemsMessage = property['value']
        elif property['name'] == 'hudShowAllItemsMessage':
            hudShowAllItemsMessage = property['value']
        elif property['name'] == 'hudShowAmmoMessage':
            hudShowAmmoMessage = property['value']
        elif property['name'] == 'hudShowKeysMessage':
            hudShowKeysMessage = property['value']
        elif property['name'] == 'hudShowDoorMessage':
            hudShowDoorMessage = property['value']
        elif property['name'] == 'hudShowEnemiesWallMessage':
            hudShowEnemiesWallMessage = property['value']
        elif property['name'] == 'hudShowBossMessage':
            hudShowBossMessage = property['value']
        elif property['name'] == 'hudShowChangerMessage':
            hudShowChangerMessage = property['value']
        elif property['name'] == 'hudShowShieldMessage':
            hudShowShieldMessage = property['value']
        elif property['name'] == 'hudShowWeaponMessage':
            hudShowWeaponMessage = property['value']
        elif property['name'] == 'hudShowShieldLostMessage':
            hudShowShieldLostMessage = property['value']
        elif property['name'] == 'hudShowPuzzleMessage':
            hudShowPuzzleMessage = property['value']
        elif property['name'] == 'hudShowDoorCodeMessage':
            hudShowDoorCodeMessage = property['value']
        elif property['name'] == 'codeAction':
            codeAction = property['value']
        elif property['name'] == 'soundSteps':
            soundSteps = property['value']
        elif property['name'] == 'soundJump':
            soundJump = property['value']
        elif property['name'] == 'soundWithMusic':
            soundWithMusic = property['value']
        elif property['name'] == 'soundStepsTone':
            soundStepsTone = property['value']
        elif property['name'] == 'soundJumpTone':
            soundJumpTone = property['value']
        elif property['name'] == 'hudShowChecksMessage':
            hudShowChecksMessage = property['value']
        elif property['name'] == 'gliderCounter':
            gliderCounter = property['value']
        elif property['name'] == 'gliderFuel':
            gliderFuel = property['value']
        elif property['name'] in RESPAWN_PROPERTIES:
            respawnItems[RESPAWN_PROPERTIES[property['name']]] = property['value']
            respawnExplicit.add(RESPAWN_PROPERTIES[property['name']])
        elif property['name'] == 'coinsEnabled':
            coinsEnabled = property['value']
        elif property['name'] == 'coinsForAmmo':
            coinsForAmmo = property['value']
        elif property['name'] == 'coinsForLives':
            coinsForLives = property['value']
        elif property['name'] == 'coinsForKey':
            coinsForKey = property['value']
        elif property['name'] == 'coinsForShield':
            coinsForShield = property['value']
        elif property['name'] == 'coinsForWeapon':
            coinsForWeapon = property['value']
        elif property['name'] == 'coinsForGlider':
            coinsForGlider = property['value']
        elif property['name'] == 'coinsInitial':
            coinsInitial = property['value']
        elif property['name'] == 'coinsIncrement':
            coinsIncrement = property['value']
        elif property['name'] == 'finalItemTile':
            finalItemTile = property['value']
        elif property['name'] == 'finalItemMode':
            finalItemMode = property['value']
        elif property['name'] == 'permanentMovement':
            permanentMovement = property['value']
        elif property['name'] == 'stepsCount':
            stepsCount = property['value']
        elif property['name'] == 'gameMapXAdjustment':
            gameMapXAdjustment = property['value']
        elif property['name'] == 'gameMapYAdjustment':
            gameMapYAdjustment = property['value']
        elif property['name'] == 'itemsAllBehaviour':
            itemsAllBehaviour = property['value']
        elif property['name'] == 'invincibleItemPeriod':
            invincibleItemPeriod = property['value']
        elif property['name'] == 'bossInvinciblePeriod':
            bossInvinciblePeriod = property['value']
        elif property['name'] == 'explorationModeEnabled':
            explorationModeEnabled = property['value']
        elif property['name'] == 'explorationModeStart':
            explorationModeStart = property['value']
        elif property['name'] == 'levelCompleteBig':
            levelCompleteBig = property['value']
        elif property['name'] == 'levelCompleteFrames':
            levelCompleteFrames = int(property['value'])
        elif property['name'] == 'levelCompleteWait':
            levelCompleteWait = property['value']
        elif property['name'] == 'levelCompleteColor':
            levelCompleteColor = int(property['value'])
        elif property['name'] == 'levelCompleteClear':
            levelCompleteClear = property['value']
        elif property['name'] == 'levelCompleteMusic':
            levelCompleteMusic = property['value']
        elif property['name'] == 'allItemsMode':
            allItemsMode = property['value']
        elif property['name'] == 'finalBossMode':
            finalBossMode = property['value']
        elif property['name'] == 'lanternHalo':
            lanternHalo = bool(property['value'])
        elif property['name'] == 'lanternHaloColor':
            lanternHaloColor = int(property['value'])
        elif property['name'] == 'lanternHaloDim':
            lanternHaloDim = int(property['value'])
        elif property['name'] == 'lanternHaloFlicker':
            lanternHaloFlicker = bool(property['value'])
        elif property['name'] == 'bossMusic':
            bossMusic = property['value']
        elif property['name'] == 'levelCompleteMulticolor':
            levelCompleteMulticolor = property['value']
        elif property['name'] == 'levelRestartOnDeath':
            levelRestartOnDeath = property['value']

    # modo de juego (normal, arcade, levels o vertical levels): son excluyentes. vertical levels funciona
    # como levels, pero cada nivel es una columna del mapa
    gameMode = gameModeFrom({property['name']: property['value'] for property in data['properties']})
    arcadeMode = 1 if gameMode == 'arcade' else 0
    levelsMode = 1 if gameMode in ('levels', 'vertical levels') else 0
    verticalLevels = gameMode == 'vertical levels'

    # cargador: ammo es su capacidad. Los items de arma y de municion quedan desconectados
    if shooting != 1:
        ammoMagazine = False
    if ammoMagazine:
        if ammo < 1:
            print("WARNING: ammoMagazine needs ammo greater than 0 (shots of the magazine): using 10")
            ammo = 10
        if ammoDistance:
            print("WARNING: ammoDistance is not compatible with ammoMagazine: it is ignored")
            ammoDistance = False
        if weaponNeedsItem:
            print("WARNING: weaponNeedsItem is not compatible with ammoMagazine: it is ignored")
            weaponNeedsItem = False
        coinsForAmmo = 0
        coinsForWeapon = 0

    # modo de disparo: bullet, boomerang, sword, bullet_sword o boomerang_sword (la espada es la bala con
    # velocidad 0; en los combinados se usa cuando no queda municion)
    if shootingMode not in ('bullet', 'boomerang', 'sword', 'bullet_sword', 'boomerang_sword', 'crosshair'):
        print("WARNING: unknown shootingMode '" + str(shootingMode) + "': using bullet")
        shootingMode = 'bullet'
    bulletType = 'boomerang' if shootingMode.startswith('boomerang') else 'bullet'
    swordEnabled = shooting == 1 and 'sword' in shootingMode
    if swordEnabled and shootingMode != 'sword' and ammo < 0:
        print("WARNING: shootingMode " + shootingMode + " with infinite ammo (-1): the sword is only used without ammo, so it is never used")
        swordEnabled = False

    # mirilla: no hay bala, sus 2 sprites (crosshair.zxp) ocupan el sitio de los de la bala animada
    crosshairEnabled = shooting == 1 and shootingMode == 'crosshair'
    if crosshairEnabled:
        bulletAnimation = 1
        shootingPreventJump = False # con el disparo pulsado el personaje nunca se mueve ni salta
        if permanentMovement != 'Disabled':
            print("WARNING: permanentMovement is not compatible with shootingMode crosshair: it is ignored")
            permanentMovement = 'Disabled'

    # en modo arcade/levels no hay banderas (checkpoints)
    if checkpointsEnabled and (arcadeMode or levelsMode):
        print("WARNING: checkpoints (flags) are disabled in " + gameMode + " mode")
        checkpointsEnabled = False

    # en modo arcade/levels se avanza por pantallas: los teleports no se activan
    if teleportEnabled and (arcadeMode or levelsMode):
        print("WARNING: teleports are disabled in " + gameMode + " mode")
        teleportEnabled = False

    # en modo arcade el item no parpadea en multicolor
    if itemsMulticolor and arcadeMode:
        print("WARNING: multicolor items are disabled in arcade mode")
        itemsMulticolor = False

    # en modo arcade los items de cada pantalla se cuentan hacia arriba
    if arcadeMode and itemsCountdown:
        print("WARNING: itemsCountdown has no effect in " + gameMode + " mode")
        itemsCountdown = 0
    # los items no dan la victoria: en arcade cada pantalla se completa cogiendo sus items y en levels el
    # juego se gana llegando al final del ultimo nivel. No hay item final
    if (arcadeMode or levelsMode) and int(finalItemTile) > 0:
        print("WARNING: finalItemTile and finalItemMode have no effect in " + gameMode + " mode")
        finalItemTile = 0

if len(damageTiles) == 0:
    damageTiles.append('0')
 
damageTilesCount = len(damageTiles) - 1 if len(damageTiles) > 0 else 0
animatedTilesIdsCount = len(animatedTilesIds) - 1 if len(animatedTilesIds) > 0 else 0

# el color por celda (atributos) es solo del 128K: en Next (Layer 2) no hay items multicolor ni
# sprites con color propio
from configuration.project import getProjectPlatformName
if getProjectPlatformName() == "next":
    if itemsMulticolor or graphicsSpriteColors:
        print("WARNING: itemsMulticolor and graphicsSpriteColors are ZX Spectrum 128K only")
    itemsMulticolor = False
    graphicsSpriteColors = False
    # el parpadeo del halo de la linterna es solo del 128K
    if lanternHaloFlicker:
        print("WARNING: lanternHaloFlicker is ZX Spectrum 128K only")
    lanternHaloFlicker = False

configStr = "const MAX_ENEMIES_PER_SCREEN as ubyte = " + str(maxEnemiesPerScreen) + "\n"

# cambio de pantalla con scroll (solo Next)
if screenScrollTransition and getProjectPlatformName() == "next":
    configStr += "#DEFINE SCREEN_SCROLL_TRANSITION\n"

# fondo del HUD en las celdas vacias (solo Next)
if nextHudBackground and getProjectPlatformName() == "next":
    configStr += "#DEFINE NEXT_HUD_BACKGROUND\n"

# sprites de 16x16 de la hoja (filas de 16): las balas van detras
from builder.SpriteSheet import spriteCount, MAX_SPRITE_ROWS
spritesCount = spriteCount(str(Path(getProjectFolder(), "assets", "map", "sprites.zxp")))
# en Next la hoja es sprites.png (el .zxp solo se usa si no hay PNG): los sprites de hardware van en ese orden
from configuration.project import getProjectPlatformName
spritesPng = Path(getProjectFolder(), "assets", "map", "sprites.png")
if getProjectPlatformName() == "next" and spritesPng.is_file():
    from PIL import Image
    with Image.open(spritesPng) as spritesImage:
        spritesCount = (spritesImage.width // 16) * (spritesImage.height // 16)
if spritesCount > MAX_SPRITE_ROWS * 16:
    print("ERROR: sprites.zxp tiene " + str(spritesCount) + " sprites; el maximo es " + str(MAX_SPRITE_ROWS * 16))
    sys.exit(1)
configStr += "const SPRITES_2x2_COUNT as ubyte = " + str(spritesCount) + "\n"
configStr += "#define TOTAL_2x2_SPRITES " + str(spritesCount) + "\n"

# if screenHeight == 21:
#     configStr += "const screenHeight as ubyte = " + str(screenHeight + 1) + "\n"
#     configStr += "#DEFINE SKIP_HEIGHT\n"
#     heightSkip = 1
# else:
# configStr += "const screenHeight as ubyte = " + str(screenHeight) + "\n"

configStr += "const screenWidth as ubyte = " + str(screenWidth) + "\n"

# if screenWidth % 2 == 0:
if widthSkip > 0:
    if widthSkip + screenWidth > 32:
        print(f"Width overflow: widthSkip({str(widthSkip)}) + screenWidth({str(screenWidth)}) > 32")
        sys.exit(1)
    configStr += "const SKIP_WIDTH_SIZE as ubyte = " + str(widthSkip) + "\n"
    configStr += "const PLAYER_BOUNDS_LEFT as ubyte = " + str(((widthSkip*2)) * posScale) + "\n"
    configStr += "const PLAYER_BOUNDS_RIGHT as ubyte = " + str(((screenWidth*2)+(widthSkip*2)-4) * posScale) + "\n"
else:
    configStr += "const SKIP_WIDTH_SIZE as ubyte = 0\n"
    configStr += "const PLAYER_BOUNDS_LEFT as ubyte = 0\n"
    configStr += "const PLAYER_BOUNDS_RIGHT as ubyte = " + str(((screenWidth*2)-4) * posScale) + "\n"

# donde aparece el personaje al entrar por un lado (cambio de pantalla y vuelta al lado contrario en arcade)
configStr += "const MAX_SCREEN_LEFT as ubyte = " + str(((max(widthSkip, 0)*2)+1) * posScale) + "\n"
configStr += "const MAX_SCREEN_RIGHT as ubyte = " + str(((screenWidth*2)+(max(widthSkip, 0)*2)-5) * posScale) + "\n"
    
configStr += "const screenHeight as ubyte = " + str(screenHeight) + "\n"

if heightSkip > 0:
    if heightSkip + screenHeight > 22:
        print(f"Width overflow: heightSkip({str(heightSkip)}) + screenHeight({str(screenHeight)}) > 22")
        sys.exit(1)
    configStr += "const SKIP_HEIGHT_SIZE as ubyte = " + str(heightSkip) + "\n"
    configStr += "const MAX_SCREEN_TOP as ubyte = " + str((2+(screenHeight*2)) * posScale) + "\n"
    configStr += "const MAX_SCREEN_BOTTOM as ubyte = " + str(((screenHeight*2)+(heightSkip*2)-4) * posScale) + "\n"
    configStr += "const PLAYER_BOUNDS_TOP as ubyte = " + str(((heightSkip*2)+2) * posScale) + "\n"
    configStr += "const PLAYER_BOUNDS_BOTTOM as ubyte = " + str(((screenHeight*2)+(heightSkip*2)-4) * posScale) + "\n"
    configStr += "const MAX_SCREEN_BOTTOM_PRINT as ubyte = " + str(((screenHeight*2)+(heightSkip*2)-3) * posScale) + "\n"
else:
    configStr += "const SKIP_HEIGHT_SIZE as ubyte = 0\n"
    configStr += "const MAX_SCREEN_TOP as ubyte = " + str(2 * posScale) + "\n"
    configStr += "const MAX_SCREEN_BOTTOM as ubyte = " + str(((screenHeight*2)-4) * posScale) + "\n"
    configStr += "const PLAYER_BOUNDS_TOP as ubyte = " + str(2 * posScale) + "\n"
    configStr += "const PLAYER_BOUNDS_BOTTOM as ubyte = " + str(((screenHeight*2)-4) * posScale) + "\n"
    configStr += "const MAX_SCREEN_BOTTOM_PRINT as ubyte = " + str(((screenHeight*2)-3) * posScale) + "\n"

# Zona de juego en caracteres como #DEFINE, para poder usarla en asm (dibujo oculto de GuSprites)
configStr += "#DEFINE PLAY_AREA_X " + str(max(widthSkip, 0)) + "\n"
configStr += "#DEFINE PLAY_AREA_Y " + str(max(heightSkip, 0)) + "\n"
configStr += "#DEFINE PLAY_AREA_W " + str(screenWidth) + "\n"
configStr += "#DEFINE PLAY_AREA_H " + str(screenHeight) + "\n"


configStr += "const SWITCHER_TILE as ubyte = " + str(switcherTile) + "\n"
configStr += "const CHANGER_TILE as ubyte = " + str(changerTile) + "\n"
configStr += tileRangeConfig("CHANGER_TILE", 'changer', changerTile)
configStr += "const SHIELD_TILE as ubyte = " + str(shieldTile) + "\n"
configStr += tileRangeConfig("SHIELD_TILE", 'shield', shieldTile)
configStr += "const BREAKABLE_TILE as ubyte = " + str(breakableTile) + "\n"
configStr += "const TELEPORT_TILE as ubyte = " + str(teleportTile) + "\n"
configStr += "const TELEPORT_QUIT_TILE as ubyte = " + str(teleportTile-1) + "\n"
configStr += "const ENEMY_DOOR_TILE as ubyte = " + str(unlockableTile) + "\n"
# unlockable..unlockable_end son los bloques enemigos; escaleras y transpasables empiezan despues del ultimo
unlockableLast = tileRangeLast('unlockable', unlockableTile)
configStr += "const ENEMY_DOOR_TILE_END as ubyte = " + str(unlockableLast) + "\n"
if unlockableLast > int(unlockableTile):
    configStr += "#define ENEMY_DOOR_TILE_RANGE\n"

# front/front_end: tiles que se dibujan delante de los sprites (GuSprites).
# Son #define porque se usan dentro del asm de la libreria.
if frontTile:
    if frontEndTile < frontTile:
        frontEndTile = frontTile
    configStr += "#define FG_TILE_FIRST " + str(frontTile) + "\n"
    configStr += "#define FG_TILE_END " + str(frontEndTile) + "\n"
    if frontTile <= unlockableTile:
        print("AVISO: los tiles front (" + str(frontTile) + "-" + str(frontEndTile) + ") deberian ir despues del tile " + str(unlockableTile) + " para no ser solidos")

# escaleras en diagonal: siempre activas en vista lateral
if gameView != 'overhead':
    if stepsCount > transpasableItems:
        exitWithErrorMessage("Steps count cannot be higher than transpasable items count")

    configStr += "#define STEPS_TILE_ENABLED\n"
    configStr += "const STEPS_TILE_INIT as ubyte = " + str(unlockableLast + 1) + "\n"
    configStr += "const STEPS_TILE_END as ubyte = " + str(unlockableLast + stepsCount) + "\n"
# configStr += "const LADDERS_TILE_INIT as ubyte = " + str(unlockableTile + 9) + "\n"

configStr += "const TRANSPASABLE_ITEMS as ubyte = " + str(unlockableLast+transpasableItems) + "\n"

if permanentMovement != 'Disabled':
    configStr += "#define PERMANENT_MOVEMENT_ENABLED\n"
        
    if permanentMovement == 'Bounce':
        if gameView != 'overhead':
            configStr += "#define PERMANENT_MOVEMENT_BOUNCE\n"
        else:
            exitWithErrorMessage("Permanent movement with bounce is not compatible with overhead view")

    if permanentMovement == 'Free':
        configStr += "#define PERMANENT_MOVEMENT_FREE\n"

if int(finalItemTile) > 0:
    configStr += "#define FINAL_ITEM_ENABLED\n"
    configStr += "const FINAL_ITEM_TILE as ubyte = " + str(finalItemTile) + "\n"

    if finalItemMode == "Hide until finish":
        configStr += "#define FINAL_ITEM_HIDE_UNTIL_FINISH\n"
    elif finalItemMode == "Always shown":
        configStr += "#define FINAL_ITEM_ALWAYS_SHOWN\n"
    else:
        configStr += "#define FINAL_ITEM_SHOW_UNTIL_FINISH\n"

if consoleMode != "No":
    configStr += "#DEFINE CONSOLE_MODE\n"

# configStr += "#DEFINE GAME_LANGUAGE_" + gameLanguage.upper() + "\n"
# texts_default.bas es del motor; los textos de cada idioma son del proyecto
langFile = Path(LANGS_FOLDER, "texts_" + gameLanguage.lower() + ".bas")
if not langFile.exists():
    print(f"No se encontró el fichero de idiomas: {langFile}")
    sys.exit(1)

configStr += '#include "../targets/zx128/boriel/langs/texts_default.bas"\n'
# config.bas está en src/output/, así que la ruta del include es relativa a esa carpeta
configStr += '#include "../' + langFile.as_posix() + '"\n'
# proyectos anteriores a TEXT_ALL_ITEMS: texto por defecto
langText = langFile.read_text(encoding="utf-8", errors="ignore")
if "TEXT_ALL_ITEMS" not in langText:
    configStr += 'Const TEXT_ALL_ITEMS as String = "ALL ITEMS!"\n'
if "GENERIC_FIRE_CONTINUE" not in langText:
    configStr += 'Const GENERIC_FIRE_CONTINUE as String = "Press FIRE..."\n'

# si hay gravityLow el salto se pasa los -2 a -1
if gravityLow == True:
    configStr += "#DEFINE LOW_GRAVITY\n"

# array de salto: presets o el personalizado del editor de salto (ver builder/JumpTypes.py)
jumpSteps = jumpArrayFor(jumpType, gravityLow, jumpCustomArray)
# Next: el bucle da el doble de vueltas con la mitad de movimiento: cada paso del salto son dos pasos
# de la mitad de pixels (en unidades de 2 px, el mismo valor)
if posScale == 2:
    jumpSteps = [step for step in jumpSteps for _ in range(2)]
jumpArrayCount = len(jumpSteps)
jumpArray = "{" + ", ".join(str(step) for step in jumpSteps) + "}"

# los sprites se guardan siempre sin prerrotar (ocupan mucha menos memoria)
configStr += "#DEFINE STORE_UNSHIFTED_SPRITES\n"

configStr += "const MAX_GENERIC_TILE as ubyte = " + str(flagTile + 1) + "\n"

if playerReadyConfirmation:
    configStr += "#DEFINE PLAYER_READY_CONFIRMATION\n"

# Modo demostracion en el menu (tiempos en segundos -> fotogramas a 50 Hz)
if demoModeEnabled:
    configStr += "#DEFINE DEMO_MODE_ENABLED\n"
    configStr += "const DEMO_IDLE_FRAMES as uinteger = " + str(max(1, min(1300, int(demoModeIdleSeconds))) * 50) + "\n"
    configStr += "const DEMO_SCREEN_FRAMES as uinteger = " + str(max(1, min(1300, int(demoModeScreenSeconds))) * 50) + "\n"

print(fadeTilesInScreenMax)
print(fadeTilesFramesCount)

underPlayerValidation = False
if fadeTilesInScreenMax > 0 and fadeTilesFramesCount > 0:
    
    if fadeTilesFramesCount < 6:
        fadeTilesFramesCount = 6
    
    underPlayerValidation = True
    configStr += "#define UNDER_PLAYER_VALIDATION\n"
    configStr += "#DEFINE FADE_TILES_ENABLED\n"
    configStr += "const FADE_TILE_FRAMES as ubyte = " + str(fadeTilesFramesCount) + "\n"
    configStr += "const FADE_TILE_TOTAL as ubyte = " + str(fadeTilesInScreenMax) + "\n"

# if livesMode == 1:
#     configStr += "#DEFINE LIVES_MODE_ENABLED\n"
#     configStr += "#DEFINE LIVES_MODE_RESPAWN\n"

#     if int(livesEnergy) > 0:
#         configStr += "#DEFINE ENERGY_ENABLED\n"
#         configStr += "const INITIAL_ENERGY as ubyte = " + str(livesEnergy) + "\n"

#     if checkpointsEnabled == True:
#         configStr += "#DEFINE CHECKPOINTS_ENABLED\n"
#         configStr += "const FLAG_TILE as ubyte = " + str(flagTile) + "\n"
# elif livesMode == 2:
#     configStr += "#DEFINE LIVES_MODE_ENABLED\n"
#     configStr += "#DEFINE LIVES_MODE_GRAVEYARD\n"
#     if checkpointsEnabled == True:
#         configStr += "#DEFINE CHECKPOINTS_ENABLED\n"
#         configStr += "const FLAG_TILE as ubyte = " + str(flagTile) + "\n"
    
#     if int(livesEnergy) > 0:
#         configStr += "#DEFINE ENERGY_ENABLED\n"
#         configStr += "const INITIAL_ENERGY as ubyte = " + str(livesEnergy) + "\n"
    
#     if livesDeadBackgroundColor > 0:
#         configStr += "#DEFINE MAP_COLOR_DEAD_ENABLED\n"
#         configStr += "const MAP_COLOR_DEAD_COLOR as ubyte = " + str(livesDeadBackgroundColor) + "\n"
# else:
#     configStr += "const DAMAGE_AMOUNT as ubyte = " + str(damageAmount) + "\n"

# configStr += "const LIFE_AMOUNT as ubyte = " + str(lifeAmount) + "\n"
# configStr += "const INITIAL_LIFE as ubyte = " + str(initialLife) + "\n"

# ammoDistance: el item ammo sube un nivel de distancia de disparo (de ammoDistanceLevels) en vez de dar municion
if ammoDistance and shooting != 1:
    ammoDistance = False
if ammoDistance and swordEnabled:
    print("WARNING: ammoDistance is not compatible with the sword (shootingMode): it is ignored")
    ammoDistance = False
if ammoDistance and crosshairEnabled:
    print("WARNING: ammoDistance is not compatible with the crosshair (shootingMode): it is ignored")
    ammoDistance = False
if ammoDistance and int(bulletDistance) <= 0:
    exitWithErrorMessage("ammoDistance needs bulletDistance greater than 0 (it is the full distance)")

if ammoDistance:
    levels = int(ammoDistanceLevels)
    if not 2 <= levels <= 10:
        levels = max(2, min(10, levels))
        print("WARNING: ammoDistanceLevels must be between 2 and 10: using " + str(levels))
    # cada nivel suma una parte de la distancia: se empieza con 1 parte y el ultimo nivel llega a la total
    # (vuelve a 1 al morir)
    configStr += "const AMMO_DISTANCE_LEVELS as ubyte = " + str(levels) + "\n"
    configStr += "const BULLET_DISTANCE_PART as ubyte = " + str(max(1, round(int(bulletDistance) / levels)) * posScale) + "\n"
    configStr += "dim ammoLevel as ubyte = 1\n"
    configStr += "dim currentBulletDistance as ubyte = BULLET_DISTANCE_PART\n"
    configStr += "#define BULLET_DISTANCE currentBulletDistance\n"
else:
    configStr += "const BULLET_DISTANCE as ubyte = " + str(bulletDistance * posScale) + "\n"

if bulletDistance == 0:
    configStr += "#DEFINE BULLET_DISTANCE_FULL\n"

if int(dropTile) > 0:
    configStr += "#DEFINE DROP_ENABLED\n"
    configStr += "const DROP_TILE as ubyte = " + str(dropTile) + "\n"
    if dropTile < (flagTile + 1):
        configStr += "#DEFINE DROP_DRAW_SIMPLE\n"

configStr += "const KEY_TILE as ubyte = " + keyTile + "\n"
# key_end: todos los tiles de key a key_end cuentan como llave (en arcade se muestran todos al completar la pantalla)
if keyEndTile and keyEndTile > int(keyTile):
    configStr += "#define KEY_TILE_RANGE\n"
    configStr += "const KEY_TILE_END as ubyte = " + str(keyEndTile) + "\n"
else:
    keyEndTile = int(keyTile)
configStr += "const ITEM_TILE as ubyte = " + itemTile + "\n"
configStr += "const DOOR_TILE as ubyte = " + doorTile + "\n"
# door_end: todos los tiles de door a door_end son la misma puerta (no aplica en modo arcade)
if doorEndTile and doorEndTile > int(doorTile) and arcadeMode != 1:
    configStr += "#define DOOR_TILE_RANGE\n"
    configStr += "const DOOR_TILE_END as ubyte = " + str(doorEndTile) + "\n"
else:
    doorEndTile = int(doorTile)
# rutina comun para quitar rangos de tiles (llaves y puertas)
if keyEndTile > int(keyTile) or doorEndTile > int(doorTile) or tileRangesEnabled:
    configStr += "#define TILE_RANGES\n"
configStr += "const LIFE_TILE as ubyte = " + lifeTile + "\n"
configStr += tileRangeConfig("LIFE_TILE", 'life', lifeTile)
configStr += "const COIN_TILE as ubyte = " + coinTile + "\n"
configStr += tileRangeConfig("COIN_TILE", 'coin', coinTile)

configStr += "const KEYBOARD_TILE as ubyte = " + keyboardTile + "\n"
configStr += tileRangeConfig("KEYBOARD_TILE", 'keyboard', keyboardTile)

configStr += "const ANIMATE_PERIOD_TILE as ubyte = " + str(animatePeriodTile) + "\n\n"

# modos normal y levels: solo se guarda si se ha cogido el item de cada pantalla, no la posicion de cada uno,
# asi que no puede haber mas de un item por pantalla (en arcade se cuentan todos los de la pantalla)
if arcadeMode != 1:
    screensWithManyItems = []
    for layer in data['layers']:
        if layer['type'] == 'tilelayer':
            for idx, chunk in enumerate(layer['chunks']):
                count = sum(1 for tile in chunk['data'] if tile - 1 == int(itemTile))
                if count > 1:
                    screensWithManyItems.append(str(idx) + " (" + str(count) + ")")
    if screensWithManyItems:
        exitWithErrorMessage('Only one item per screen (except in arcade mode). Screens with more: ' + ', '.join(screensWithManyItems))

# items del mapa: pantallas con item (fuera de arcade solo se admite un item por pantalla)
itemsInMap = 0
for layer in data['layers']:
    if layer['type'] == 'tilelayer':
        for chunk in layer['chunks']:
            if any(tile - 1 == int(itemTile) for tile in chunk['data']):
                itemsInMap += 1

# goalItems (normal): manual (el numero del proyecto), automatic (todos los items del mapa) o disabled
# (los items no terminan el juego: GOAL_ITEMS nunca se alcanza). Levels: siempre los del mapa (secundaria).
goalDisabled = False
if levelsMode == 1:
    goalItems = itemsInMap
    print("Levels mode: " + str(goalItems) + " items in the map (secondary mission)")
elif arcadeMode != 1:
    if goalItemsMode == 'automatic':
        goalItems = itemsInMap
        if goalItems == 0:
            exitWithErrorMessage("goalItemsMode is automatic but the map has no items")
    elif goalItemsMode == 'disabled':
        goalDisabled = True
        if itemsCountdown == 1:
            exitWithErrorMessage("itemsCountdown needs an items goal: set goalItemsMode to automatic or manual")
    elif goalItems > itemsInMap:
        print("WARNING: goalItems (" + str(goalItems) + ") is more than the items in the map (" + str(itemsInMap) + "): the game can't be finished with items")

if itemsCountdown > 0:
    configStr += "#define ITEMS_COUNTDOWN_ENABLED\n"
# configStr += "const ITEMS_COUNTDOWN as ubyte = " + str(itemsCountdown) + "\n"
configStr += "dim itemsToFind as ubyte = " + str(goalItems) + "\n"
if itemsCountdown == 1 and not arcadeMode:
    if goalItems == 0 and not levelsMode:
        exitWithErrorMessage("Items goal must be greater than 0 when items countdown is enabled")
    # configStr += "const ITEMS_INCREMENT as ubyte = -1\n"
    configStr += "const GOAL_ITEMS as ubyte = 0 \n"
    configStr += "dim currentItems as ubyte = " + str(goalItems) + "\n"
else:
    if goalItems == 0 and not arcadeMode and not levelsMode and not goalDisabled:
        exitWithErrorMessage("Items goal must be greater than 0 when items countdown and arcadeMode are disabled")

    # configStr += "const ITEMS_INCREMENT as ubyte = 1\n"
    # sin objetivo (disabled): 255 no se alcanza con los items de un juego
    configStr += "const GOAL_ITEMS as ubyte = " + str(255 if goalDisabled else goalItems) + "\n"
    configStr += "dim currentItems as ubyte = 0\n\n"

# save damage tiles in file .bin instead variable
with open("output/damageTiles.bin", "wb") as f:
    f.write(bytearray(damageTiles))


configStr += "#define ONSCREEN_2x2_SPRITES " + str(maxEnemiesPerScreen) + "\n"

configStr += "const DAMAGE_TILES_COUNT as ubyte = " + str(damageTilesCount) + "\n"

if shooting == 1:
    configStr += "#DEFINE SHOOTING_ENABLED\n"

    if gameView != 'overhead' and shootingPreventJump:
        configStr += "#DEFINE PREVENT_JUMP_ON_FIRE\n"

    # vista side: solo disparo horizontal (hacia donde mira el personaje)
    if gameView != 'overhead' and shootingSideHorizontal:
        configStr += "#DEFINE SHOOTING_HORIZONTAL_ONLY\n"

if newBeeperPlayer == 1:
    configStr += "#DEFINE NEW_BEEPER_PLAYER\n"

if doorsEnabled == True:
    configStr += "#DEFINE NORMAL_DOORS_ENABLED\n"

    if keysEnabled == 1:
        configStr += "#DEFINE KEYS_ENABLED\n"

# key2/door2: segundo par llave-puerta con contador propio (necesita puertas y llaves)
keys2Enabled = False
if int(key2Tile) > 0 or int(door2Tile) > 0:
    if not (int(key2Tile) > 0 and int(door2Tile) > 0):
        exitWithErrorMessage("The tiles key2 and door2 must be defined together")
    if doorsEnabled == True and keysEnabled == 1:
        keys2Enabled = True
        configStr += "#DEFINE KEYS2_ENABLED\n"
        configStr += "const KEY2_TILE as ubyte = " + key2Tile + "\n"
        configStr += tileRangeConfig("KEY2_TILE", 'key2', key2Tile)
        configStr += "const DOOR2_TILE as ubyte = " + door2Tile + "\n"
        configStr += tileRangeConfig("DOOR2_TILE", 'door2', door2Tile)
    else:
        print("WARNING: the key2/door2 tiles are ignored: they need doors and keys enabled")

    

# MULTICOLOR

if itemsEnabled == 1:
    configStr += "#DEFINE ITEMS_ENABLED\n"

    if itemsMulticolor:
        multicolorEnabled = True

        configStr += "#DEFINE ITEMS_MULTICOLOR_ENABLED\n"

if multicolorEnabled:
    configStr += "#DEFINE MULTICOLOR_ENABLED\n"

configStr += "const BACKGROUND_ATTRIBUTE as ubyte = " + str(backgroundAttribute) + "\n"

# Posiciones del HUD (editor del HUD del launcher, seccion "hud" de gameAttributes.json)
configStr += configConstants(loadLayout())
# Posiciones de la pantalla de inicio (editor de la pantalla de inicio, seccion "title" de gameAttributes.json)
configStr += configConstants(loadLayout(TITLE_LAYOUT_FILE, TITLE_ELEMENTS), TITLE_ELEMENTS)
configStr += modeCharDefines(loadModeChars())
# Posiciones de la pantalla de redefinir teclas (editor del launcher, seccion "redefine" de gameAttributes.json)
configStr += configConstants(loadLayout(REDEFINE_LAYOUT_FILE, REDEFINE_ELEMENTS), REDEFINE_ELEMENTS)

if arcadeMode == 1:
    configStr += "#DEFINE ARCADE_MODE\n"

if levelsMode == 1:
    configStr += "#DEFINE LEVELS_MODE\n"
    configStr += "#DEFINE LEVELS_COLUMNS\n" if verticalLevels else "#DEFINE LEVELS_ROWS\n"

# arcade y vertical levels: al salir por la izquierda o la derecha se vuelve por el lado contrario
if arcadeMode == 1 or verticalLevels:
    configStr += "#DEFINE SCREEN_WRAP_X\n"

# mensaje de nivel completado (levels: al pasar de nivel; arcade: al coger la llave, durante levelCompleteFrames)
if levelCompleteBig and (arcadeMode == 1 or levelsMode == 1):
    configStr += "#DEFINE LEVEL_COMPLETE_BIG\n"
if levelRestartOnDeath and (arcadeMode == 1 or levelsMode == 1):
    configStr += "#DEFINE LEVEL_RESTART_ON_DEATH\n"
if levelCompleteMulticolor and (arcadeMode == 1 or levelsMode == 1):
    configStr += "#DEFINE LEVEL_COMPLETE_MULTICOLOR\n"
if levelCompleteMusic and (arcadeMode == 1 or levelsMode == 1):
    if not musicEnabled:
        print("WARNING: levelCompleteMusic needs musicEnabled")
    elif not Path(getProjectFolder(), "assets", "music", "music3.tap").exists():
        print("WARNING: levelCompleteMusic needs assets/music/music3.tap")
    else:
        configStr += "#DEFINE LEVEL_COMPLETE_MUSIC\n"
if levelCompleteClear and (arcadeMode == 1 or levelsMode == 1):
    configStr += "#DEFINE LEVEL_COMPLETE_CLEAR\n"
if levelCompleteColor > 0 and (arcadeMode == 1 or levelsMode == 1):
    configStr += "const LEVEL_COMPLETE_COLOR as ubyte = " + str(levelCompleteColor) + "\n"
    configStr += "#DEFINE LEVEL_COMPLETE_COLOR_ENABLED\n"
# espera al terminar (igual en los dos modos): tiempo (levelCompleteFrames; 0 = sin mensaje), ENTER o disparo
if (arcadeMode == 1 or levelsMode == 1) and (levelCompleteWait != "time" or levelCompleteFrames > 0):
    configStr += "#DEFINE LEVEL_COMPLETE_MESSAGE\n"
    if levelCompleteWait == "enter":
        configStr += "#DEFINE LEVEL_COMPLETE_WAIT_ENTER\n"
    elif levelCompleteWait == "fire":
        configStr += "#DEFINE LEVEL_COMPLETE_WAIT_FIRE\n"
    else:
        configStr += "const LEVEL_COMPLETE_FRAMES as uinteger = " + str(levelCompleteFrames) + "\n"

if messagesEnabled:
    if hudShowCoinsMessage:
        configStr += "#DEFINE HUD_SHOW_COINS_MESSAGE\n"
    
    if hudShowLivesMessage:
        configStr += "#DEFINE HUD_SHOW_LIVES_MESSAGE\n"
        
    if hudShowItemsMessage:
        configStr += "#DEFINE HUD_SHOW_ITEMS_MESSAGE\n"

    if hudShowAllItemsMessage:
        configStr += "#DEFINE HUD_SHOW_ALL_ITEMS_MESSAGE\n"

    if hudShowAmmoMessage:
        configStr += "#DEFINE HUD_SHOW_AMMO_MESSAGE\n"

    if hudShowKeysMessage:
        configStr += "#DEFINE HUD_SHOW_KEYS_MESSAGE\n"

    if hudShowDoorMessage:
        configStr += "#DEFINE HUD_SHOW_DOOR_MESSAGE\n"

    if hudShowEnemiesWallMessage:
        configStr += "#DEFINE HUD_SHOW_WALL_MESSAGE\n"

    if hudShowChecksMessage:
        configStr += "#DEFINE HUD_SHOW_CHECKS_MESSAGE\n"

    if hudShowBossMessage:
        configStr += "#DEFINE HUD_SHOW_BOSS_MESSAGE\n"

    # cambio de personaje (changer) y escudo: el texto esta en el fichero de idioma del proyecto;
    # si un proyecto antiguo no lo tiene, se pone uno por defecto para que compile
    langTexts = langFile.read_text(encoding="utf-8", errors="replace")
    for enabled, define, consts in ((hudShowChangerMessage, "HUD_SHOW_CHANGER_MESSAGE", [("TEXT_CHANGER", "CHANGE!")]),
                                    (hudShowShieldMessage, "HUD_SHOW_SHIELD_MESSAGE", [("TEXT_SHIELD", "SHIELD!")]),
                                    (hudShowWeaponMessage, "HUD_SHOW_WEAPON_MESSAGE", [("TEXT_WEAPON", "WEAPON!")]),
                                    (hudShowShieldLostMessage, "HUD_SHOW_SHIELD_LOST_MESSAGE", [("TEXT_SHIELD_LOST", "NO SHIELD")]),
                                    (hudShowPuzzleMessage, "HUD_SHOW_PUZZLE_MESSAGE", [("TEXT_PUZZLE", "LOST")])):
        if enabled:
            configStr += "#DEFINE " + define + "\n"
            for const, default in consts:
                if not re.search(r"^\s*Const\s+" + const + r"\b", langTexts, re.IGNORECASE | re.MULTILINE):
                    print("WARNING: " + const + " is not in " + str(langFile) + ": using \"" + default + "\"")
                    configStr += "Const " + const + " as String = \"" + default + "\"\n"


if hudShowProtaEnergyBar:
    configStr += "#DEFINE HUD_PROTA_ENERGY_BAR\n"

if hudShowEnemiesEnergyBar:
    configStr += "#DEFINE HUD_ENEMIES_ENERGY_BAR\n"
    messagesEnabled = True

if hudShowProtaEnergyBar or hudShowEnemiesEnergyBar:
    if int(hudEnergyBarChar) == 32:
        # espacio: la barra se colorea con el papel. En Next el papel de la ULA es transparente: bloque lleno con la tinta
        if getProjectPlatformName() == "next":
            hudEnergyBarChar = 143
        else:
            configStr += "#DEFINE HUD_ENERGY_BAR_PAPER\n"
    configStr += "const HUD_ENERGY_BAR_CHAR as ubyte = " + str(hudEnergyBarChar) + "\n"
    barLength = int(hudEnergyBarLength)
    if not 2 <= barLength <= 32:
        barLength = max(2, min(32, barLength))
        print("WARNING: hudEnergyBarLength must be between 2 and 32: using " + str(barLength))
    configStr += "const HUD_ENERGY_BAR_LENGTH as ubyte = " + str(barLength) + "\n"
    configStr += "const HUD_ENERGY_BAR_FULL_COLOR as ubyte = " + str(int(hudEnergyBarFullColor) & 7) + "\n"
    configStr += "const HUD_ENERGY_BAR_SHIELD_COLOR as ubyte = " + str(int(hudEnergyBarShieldColor) & 7) + "\n"
    configStr += "const HUD_ENERGY_BAR_EMPTY_COLOR as ubyte = " + str(int(hudEnergyBarEmptyColor) & 7) + "\n"

if messagesEnabled:
    configStr += "#DEFINE MESSAGES_ENABLED\n"
    configStr += "Dim messageLoopCounter As Ubyte = 0\n"
    configStr += "Const MESSAGE_LOOPS_VISIBLE as ubyte = 30\n"
    configStr += "Const HUD_MESSAGE_GOOD_ATTR as ubyte = " + str(int(hudMessageGoodColor) & 255) + "\n"
    configStr += "Const HUD_MESSAGE_BAD_ATTR as ubyte = " + str(int(hudMessageBadColor) & 255) + "\n"
    configStr += "Const HUD_MESSAGE_SHIELD_ATTR as ubyte = " + str(int(hudMessageShieldColor) & 255) + "\n"


if hiScore:
    configStr += "#DEFINE HISCORE_ENABLED\n\n"
    configStr += "dim score as uinteger = 0\n"
    configStr += "dim hiScore as uinteger = 0\n"

# modo de dibujo de los sprites (normal / mask / xor); las mascaras las activa ConfigWriter
if spritesDrawModeFrom(data['properties']) == "xor":
    configStr += "#DEFINE MERGE_WITH_XOR\n"
elif spritesDrawModeFrom(data['properties']) == "clean_tiles":
    # GuSprites sin MERGE_TILES: las celdas con tile que pisa un sprite se borran enteras
    configStr += "#DEFINE CLEAN_TILES\n"
    if frontTile:
        print("WARNING: spritesDrawMode is 'clean_tiles': the front tiles (" + str(frontTile) + "-" + str(frontEndTile) + ") are not drawn in front of the sprites in this mode")

if spritesWithColors == 1:
    configStr += "#DEFINE SPRITES_WITH_COLORS\n"

if len(password) > 0:
    configStr += "#DEFINE PASSWORD_ENABLED\n"
    # configStr += "const password as string = \"" + str(password) + "\"\n"

    configStr += "const passwordLen as ubyte = " + str(len(password)) + "\n"
    configStr += "dim password(" + str(len(password)-1) + ") as ubyte => {"

    for c in range(len(password)):
        if c > 0:
            configStr += ", "
        configStr += str(ord(password[c]))

    configStr += "}\n"

if gameView == 'overhead':
    configStr += "#DEFINE OVERHEAD_VIEW\n"
    configStr += "#DEFINE SHOOT_ALL\n"
else:
    configStr += "#DEFINE SIDE_VIEW\n"

if jumpOnEnemies == 1:
    configStr += "#DEFINE JUMP_ON_ENEMIES\n"

if killJumpingOnTop == 1:
    if jumpOnEnemies == 0:
        configStr += "#DEFINE JUMP_ON_ENEMIES\n"
    configStr += "#DEFINE KILL_JUMPING_ON_TOP\n"

if ammoDistance:
    configStr += "const AMMO_TILE as ubyte = " + str(ammoTile) + "\n"
    configStr += tileRangeConfig("AMMO_TILE", 'ammo', ammoTile)
    configStr += "#DEFINE AMMO_DISTANCE\n"
    if int(hudAmmoBarChar) == 32:
        # espacio: se colorea el papel. En Next el papel de la ULA es transparente: bloque lleno con la tinta
        if getProjectPlatformName() == "next":
            hudAmmoBarChar = 143
        else:
            configStr += "#DEFINE HUD_AMMO_BAR_PAPER\n"
    configStr += "const HUD_AMMO_BAR_CHAR as ubyte = " + str(hudAmmoBarChar) + "\n"
    configStr += "const HUD_AMMO_BAR_COLOR as ubyte = " + str(int(hudAmmoBarColor) & 7) + "\n"
    configStr += "const HUD_AMMO_BAR_EMPTY_COLOR as ubyte = " + str(int(hudAmmoBarEmptyColor) & 7) + "\n"
elif ammo > -1:
    configStr += "const AMMO_TILE as ubyte = " + str(ammoTile) + "\n"
    configStr += tileRangeConfig("AMMO_TILE", 'ammo', ammoTile)
    configStr += "#DEFINE AMMO_ENABLED\n"
    configStr += "const INITIAL_AMMO as ubyte = " + str(ammo) + "\n"
    configStr += "dim currentAmmo as ubyte = " + str(ammo) + "\n"
    configStr += "const AMMO_INCREMENT as ubyte = " + str(ammoIncrement) + "\n"
    if ammoMagazine:
        configStr += "#DEFINE AMMO_MAGAZINE\n"
        if arcadeMode or levelsMode:
            configStr += "#DEFINE AMMO_RELOAD_ON_SCREEN\n"
        configStr += "const AMMO_RELOAD_FRAMES as uinteger = " + str(max(1, min(13000, ammoReloadTime)) * 5) + "\n"
        configStr += "dim ammoReloadStart as uinteger = 0\n"

if musicEnabled == 1:
    configStr += "#DEFINE MUSIC_ENABLED\n"

    if musicToggleEnabled:
        configStr += "#DEFINE MUSIC_TOGGLE_ENABLED\n"

configStr += "const INK_VALUE as ubyte = " + str(ink) + "\n"
configStr += "const PAPER_VALUE as ubyte = " + str(paper) + "\n"
configStr += "const BORDER_VALUE as ubyte = " + str(border) + "\n"
configStr += "const BRIGHT_VALUE as ubyte = " + str(bright) + "\n"

if str(border) != borderDamageColor:
    configStr += "#DEFINE BORDER_DAMAGE_COLOR\n"
    configStr += "const BORDER_DAMAGE_VALUE as ubyte = " + str(borderDamageColor) + "\n"

if waitPressKeyAfterLoad == 1:
    configStr += "#DEFINE WAIT_PRESS_KEY_AFTER_LOAD\n"
    # configStr += "dim firstLoad as ubyte = 1\n"

if redefineKeysEnabled == 1 and consoleMode == 'No':
    configStr += "#DEFINE REDEFINE_KEYS_ENABLED\n"

# jetPackFuel: combustible de cada vuelo (1-255); -1 = jetpack infinito (sin combustible ni contador en el HUD)
if jetPackFuel == -1:
    configStr += "#DEFINE JETPACK_FUEL 1\n"
    configStr += "#DEFINE JETPACK_INFINITE\n"
elif jetPackFuel > 255:
    exitWithErrorMessage("jetPackFuel must be between 1 and 255, or -1 for an infinite jetpack")
elif jetPackFuel > 0:
    configStr += "#DEFINE JETPACK_FUEL "  + str(jetPackFuel) + "\n"

if idleTime > 0:
    configStr += "#DEFINE IDLE_ENABLED\n"
    configStr += "const IDLE_TIME as ubyte = " + str(idleTime) + "\n"

if buttonPauseEnabled or consoleMode != 'No':
    configStr += "#DEFINE BUTTON_PAUSE_ENABLED\n"

    if buttonQuitEnabled and consoleMode == 'No':
        configStr += "#DEFINE BUTTON_QUIT_ENABLED\n"

hasCoinTiles = False
hasSwitcherTiles = False
hasAppearTiles = False
hasChangerTiles = False
hasShieldTiles = False
firedItemsEnabled = False
screenDarkEnabled = False

for layer in data['layers']:
    if layer['type'] == 'tilelayer':
        screensCount = len(layer['chunks'])
        # mapRows = layer['height']//screenHeight
        # columnas por la posicion de los chunks (el ancho de la capa puede ser mayor que el mapa real)
        xs = [chunk['x'] for chunk in layer['chunks']]
        mapCols = (max(xs) - min(xs)) // screenWidth + 1 if xs else layer['width']//screenWidth

        screens = []
        screenObjects = defaultdict(dict)

        for idx, screen in enumerate(layer['chunks']):
            dataCorrected = [x - 1 for x in screen['data']]    

            for i in range(len(dataCorrected)):
                if int(dataCorrected[i]) > 255:
                    dataCorrected[i] -= darkTilesOffset
                    
            screens.append(array.array('B', dataCorrected))

            screenObjects[idx]['ammo'] = 0
            screenObjects[idx]['key'] = 0
            screenObjects[idx]['key2'] = 0
            screenObjects[idx]['lantern'] = 0
            screenObjects[idx]['glider'] = 0
            screenObjects[idx]['door2'] = 0
            screenObjects[idx]['item'] = 0
            screenObjects[idx]['door'] = 0
            screenObjects[idx]['life'] = 0
            screenObjects[idx]['coin'] = 0
            screenObjects[idx]['shield'] = 0
            screenObjects[idx]['breakable'] = 0
            screenObjects[idx]['weapon'] = 0

            screenAnimatedTiles[idx] = []

            for jdx, cell in enumerate(dataCorrected):
                mapX = (jdx % screen['width'])+widthSkip
                mapY = (jdx // screen['width'])+heightSkip

                tile = str(cell)

                # screens[idx][mapY][mapX % screenWidth] = tile

                if int(tile) in animatedTilesIds and len(screenAnimatedTiles[idx]) < maxAnimatedTilesPerScreen:
                    screenAnimatedTiles[idx].append([tile, mapX, mapY])
                    animatedTilesPerScreen.append([idx, tile, mapX, mapY])

                if int(keyTile) <= int(tile) <= keyEndTile:
                    screenObjects[idx]['key'] = 1
                elif tile == itemTile:
                    screenObjects[idx]['item'] = 1
                elif int(doorTile) <= int(tile) <= doorEndTile:
                    screenObjects[idx]['door'] = 1
                elif isInTileRange(tile, 'key2', key2Tile):
                    screenObjects[idx]['key2'] = 1
                elif isInTileRange(tile, 'door2', door2Tile):
                    screenObjects[idx]['door2'] = 1
                elif isInTileRange(tile, 'lantern', lanternTile):
                    screenObjects[idx]['lantern'] = 1
                elif isInTileRange(tile, 'glider', gliderTile):
                    screenObjects[idx]['glider'] = 1
                elif isInTileRange(tile, 'life', lifeTile):
                    screenObjects[idx]['life'] = 1
                elif isInTileRange(tile, 'ammo', ammoTile):
                    screenObjects[idx]['ammo'] = 1
                elif isInTileRange(tile, 'coin', coinTile):
                    hasCoinTiles = True
                    screenObjects[idx]['coin'] = 1
                elif tile == switcherTile:
                    hasSwitcherTiles = True
                elif isInTileRange(tile, 'changer', changerTile):
                    hasChangerTiles = True
                elif isInTileRange(tile, 'shield', shieldTile):
                    hasShieldTiles = True
                    screenObjects[idx]['shield'] = 1
                elif breakableTile and tile == str(breakableTile):
                    screenObjects[idx]['breakable'] = 1
                elif isInTileRange(tile, 'weapon', weaponTile):
                    screenObjects[idx]['weapon'] = 1
                elif isInTileRange(tile, 'appear', appearTile):
                    hasAppearTiles = True

# la interrupcion de la musica (128/im2.bas) solo cuenta FRAMES si algo mide el tiempo con el
if demoModeEnabled or ammoMagazine:
    configStr += "#DEFINE FRAMES_COUNTER_ENABLED\n"

if ammoMagazine and any(objects.get('ammo') or objects.get('weapon') for objects in screenObjects.values()):
    print("WARNING: there are ammo or weapon tiles in the map but ammoMagazine is enabled: they are ignored")

# tiles appear: solo se ven con la pantalla completada; se comportan segun su zona del tileset (solidos,
# plataformas o decorado). Al completarla se redibuja la pantalla (quita los bloques enemigos y pinta
# estos). Solo si estan en el mapa
if hasAppearTiles:
    appearLast = tileRangeLast('appear', appearTile)
    if appearLast >= int(flagTile):
        exitWithErrorMessage("The 'appear' tiles must be before the 'flag' tile in the tileset (items cannot appear)")
    if any(int(appearTile) <= int(animated) <= appearLast for animated in animatedTilesIds):
        exitWithErrorMessage("The 'appear' tiles cannot be animated (the animation would always show them)")
    configStr += "#DEFINE APPEAR_TILE_ENABLED\n"
    configStr += "const APPEAR_TILE as ubyte = " + str(appearTile) + "\n"
    configStr += tileRangeConfig("APPEAR_TILE", 'appear', appearTile)

# modo levels: cada nivel (una fila de pantallas del mapa; en vertical, una columna) tiene como mucho
# una llave, la de su puerta
if levelsMode == 1:
    levelsWithKeys = defaultdict(list)
    for idx in screenObjects:
        if screenObjects[idx]['key']:
            levelsWithKeys[idx % mapCols if verticalLevels else idx // mapCols].append(str(idx))
    tooMany = [str(level) + " (screens " + ", ".join(screens) + ")" for level, screens in sorted(levelsWithKeys.items()) if len(screens) > 1]
    if tooMany:
        exitWithErrorMessage('Levels mode: only one key per level. Levels with more than one: ' + '; '.join(tooMany))

# modo arcade: cada pantalla se pasa cogiendo su llave, asi que todas deben tener al menos una
if arcadeMode == 1:
    screensWithoutKey = [str(idx) for idx in screenObjects if not screenObjects[idx]['key']]
    if screensWithoutKey:
        exitWithErrorMessage('Arcade mode: every screen needs a key tile. Screens without key: ' + ', '.join(screensWithoutKey))

configStr += "const MAP_SCREENS_WIDTH_COUNT as ubyte = " + str(mapCols) + "\n"
# weaponOnce (obsoleto): weaponOnce = sí equivale a respawnWeapon = no. Si el mapa aun lo tiene y no fija
# respawnWeapon, se respeta
if weaponOnce is not None and 'weapon' not in respawnExplicit:
    respawnItems['weapon'] = not weaponOnce

# indices de objetos por pantalla: solo los que se guardan. Los de respawn no tienen indice ni byte
# (el objeto siempre esta en el mapa y la pantalla se vuelve a leer al entrar)
# arcade: no se vuelve a una pantalla, asi que los items no guardan estado (se borran del mapa descomprimido
# al cogerlos, para que no reaparezcan al repintar)
if arcadeMode == 1:
    storedObjectKeys = []
    objectIndexNext = 0
else:
    configStr += "const SCREEN_OBJECT_ITEM_INDEX as ubyte = 0 \n"
    storedObjectKeys = ['item']
    objectIndexNext = 1

def allocScreenObject(constName, screenKey, enabled=True):
    global configStr, objectIndexNext
    if not enabled or respawnItems.get(screenKey, False):
        return
    configStr += "const " + constName + " as ubyte = " + str(objectIndexNext) + "\n"
    storedObjectKeys.append(screenKey)
    objectIndexNext += 1

# arcade: no se vuelve a una pantalla (al reiniciarla se recarga del mapa), asi que ningun objeto guarda
# estado: todos se tratan como respawn y al cogerlos se borran del mapa descomprimido
if arcadeMode == 1:
    for respawnName in respawnItems:
        respawnItems[respawnName] = True

for respawnName, respawnOn in respawnItems.items():
    if respawnOn:
        configStr += "#DEFINE " + respawnName.upper() + "_RESPAWN\n"

allocScreenObject("SCREEN_OBJECT_KEY_INDEX", 'key')
allocScreenObject("SCREEN_OBJECT_DOOR_INDEX", 'door', arcadeMode != 1)
allocScreenObject("SCREEN_OBJECT_LIFE_INDEX", 'life')
allocScreenObject("SCREEN_OBJECT_AMMO_INDEX", 'ammo')
allocScreenObject("SCREEN_OBJECT_KEY2_INDEX", 'key2', keys2Enabled)
allocScreenObject("SCREEN_OBJECT_DOOR2_INDEX", 'door2', keys2Enabled and arcadeMode != 1)

# coinsForWeapon: solo tiene efecto con un arma que se coge (weaponNeedsItem)
if coinsForWeapon and not (shooting == 1 and weaponNeedsItem):
    print("WARNING: coinsForWeapon has no effect without shootingMode and weaponNeedsItem")
    coinsForWeapon = 0

# coinsForGlider: solo tiene efecto con el tile glider y sin jumpGlide (igual que el item glider)
if coinsForGlider and not (int(gliderTile) > 0 and not jumpGlide and gameView != 'overhead'):
    print("WARNING: coinsForGlider has no effect without the glider tile and jumpGlide off (side view)")
    coinsForGlider = 0

if coinsEnabled and hasCoinTiles and int(coinsIncrement) > 0 and (int(coinsForLives) > 0 or int(coinsForAmmo) > 0 or int(coinsForKey) > 0 or int(coinsForShield) > 0 or int(coinsForWeapon) > 0 or int(coinsForGlider) > 0):
    print("===================COIN=============================")
    print("coinsEnabled: ", coinsEnabled)
    print("hasCoinTiles: ", hasCoinTiles)
    print("coinsIncrement: ", coinsIncrement)
    print("coinsForLives: ", coinsForLives)
    print("coinsForAmmo: ", coinsForAmmo)
    print("coinsForKey: ", coinsForKey)
    print("coinsForShield: ", coinsForShield)
    print("coinsForWeapon: ", coinsForWeapon)
    configStr += "#DEFINE COINS_ENABLED\n"
    allocScreenObject("SCREEN_OBJECT_COIN_INDEX", 'coin')

    configStr += "const PROTA_INITIAL_COINS as uinteger = " + str(coinsInitial) + "\n"
    configStr += "const PROTA_COINS_INCREMENT as uinteger = " + str(coinsIncrement) + "\n"

    if coinsForLives > 0:
        configStr += "#DEFINE COINS_FOR_LIVES_ENABLED\n"
        configStr += "const COINS_FOR_LIVES_AMOUNT as ubyte = " + str(coinsForLives) + "\n"
    if coinsForAmmo > 0:
        configStr += "#DEFINE COINS_FOR_AMMO_ENABLED\n"
        configStr += "const COINS_FOR_AMMO_AMOUNT as ubyte = " + str(coinsForAmmo) + "\n"
    if coinsForKey > 0:
        configStr += "#DEFINE COINS_FOR_KEY_ENABLED\n"
        configStr += "const COINS_FOR_KEY_AMOUNT as ubyte = " + str(coinsForKey) + "\n"
    if coinsForShield > 0:
        configStr += "#DEFINE COINS_FOR_SHIELD_ENABLED\n"
        configStr += "const COINS_FOR_SHIELD_AMOUNT as ubyte = " + str(coinsForShield) + "\n"
    if coinsForWeapon > 0:
        configStr += "#DEFINE COINS_FOR_WEAPON_ENABLED\n"
        configStr += "const COINS_FOR_WEAPON_AMOUNT as ubyte = " + str(coinsForWeapon) + "\n"
    if coinsForGlider > 0:
        configStr += "#DEFINE COINS_FOR_GLIDER_ENABLED\n"
        configStr += "const COINS_FOR_GLIDER_AMOUNT as ubyte = " + str(coinsForGlider) + "\n"


configStr += "const SCREENS_COUNT as ubyte = " + str(screensCount - 1) + "\n\n"

# Lectura de los datos del player
arcadeStartPositions = {}
for layer in data['layers']:
    if layer['type'] == 'objectgroup':
        for object in layer['objects']:
            if object['type'] == 'player':
                xScreenPosition = math.ceil(object['x'] / screenPixelsWidth) - 1
                yScreenPosition = math.ceil(object['y'] / screenPixelsHeight) - 1
                initialScreen = xScreenPosition + (yScreenPosition * mapCols)
                initialMainCharacterX = str(int((object['x'] % (tileWidth * screenWidth))) // 4)
                initialMainCharacterY = str(int((object['y'] % (tileHeight * screenHeight))) // 4)

                if int(initialMainCharacterY) % 2 != 0:
                    initialMainCharacterY = str(int(initialMainCharacterY) + 1)

                print("Initial main character position: X: " + initialMainCharacterX + ", Y: " + initialMainCharacterY + ", Screen: " + str(initialScreen))
                # if int(initialMainCharacterX) < 2 or int(initialMainCharacterX) > ((screenWidth*2)-8) or int(initialMainCharacterY) < 0 or int(initialMainCharacterY) > ((screenHeight*2)-8):
                #     exitWithErrorMessage('Main character initial position is out of bounds. X: ' + initialMainCharacterX + ', Y: ' + initialMainCharacterY)
                
                if arcadeMode == 1: # posicion de inicio de cada pantalla (indice = pantalla)
                    arcadeStartPositions[initialScreen] = [(int(initialMainCharacterX)+(widthSkip*2)) * posScale, (int(initialMainCharacterY)+(heightSkip*2)) * posScale]

                if 'properties' in object and len(object['properties']) > 0:
                    for property in object['properties']:
                        if property['name'] == 'lives':
                            initialLife = property['value']
                        elif property['name'] == 'energy':
                            livesEnergy = property['value']
                        elif property['name'] == 'color':
                            playerColor = property['value']

# rompibles de uno en uno (arcade con breakableIndividualArcade): no guardan estado, asi que la pantalla no
# se puede recargar al morir sin reiniciarla (volverian a salir los rotos)
breakableIndividual = arcadeMode == 1 and useBreakableTile == 1 and not bulletDisableCollisions and breakableIndividualArcade

if livesMode == 1:
    configStr += "#DEFINE LIVES_MODE_ENABLED\n"
    configStr += "#DEFINE LIVES_MODE_RESPAWN\n"

    if int(livesEnergy) > 0:
        configStr += "#DEFINE ENERGY_ENABLED\n"
        configStr += "const INITIAL_ENERGY as ubyte = " + str(livesEnergy) + "\n"

    if checkpointsEnabled == True:
        configStr += "#DEFINE CHECKPOINTS_ENABLED\n"
        configStr += "const FLAG_TILE as ubyte = " + str(flagTile) + "\n"
elif livesMode == 2:
    configStr += "#DEFINE LIVES_MODE_ENABLED\n"
    configStr += "#DEFINE LIVES_MODE_GRAVEYARD\n"
    if checkpointsEnabled == True:
        configStr += "#DEFINE CHECKPOINTS_ENABLED\n"
        configStr += "const FLAG_TILE as ubyte = " + str(flagTile) + "\n"
    
    if int(livesEnergy) > 0:
        configStr += "#DEFINE ENERGY_ENABLED\n"
        configStr += "const INITIAL_ENERGY as ubyte = " + str(livesEnergy) + "\n"
    
    # rompibles de uno en uno sin levelRestartOnDeath: al morir no se recarga la pantalla (volverian a salir
    # los rompibles rotos), asi que tampoco se puede deshacer el color de muerte
    if livesDeadBackgroundColor > 0 and breakableIndividual and not levelRestartOnDeath:
        print("WARNING: livesDeadBackgroundColor has no effect with individual breakable tiles (arcade) without levelRestartOnDeath")
    elif livesDeadBackgroundColor > 0:
        configStr += "#DEFINE MAP_COLOR_DEAD_ENABLED\n"
        configStr += "const MAP_COLOR_DEAD_COLOR as ubyte = " + str(livesDeadBackgroundColor) + "\n"
else:
    configStr += "const DAMAGE_AMOUNT as ubyte = " + str(damageAmount) + "\n"

configStr += "const LIFE_AMOUNT as ubyte = " + str(lifeAmount) + "\n"
configStr += "const INITIAL_LIFE as ubyte = " + str(initialLife) + "\n"

if gameMapRooms:
    configStr += "#define GAMEMAP_SHOW_ENABLED\n"

    if gameMapSeparatedRooms:
        configStr += "#define GAMEMAP_SEPARATED_ROOMS\n"

    if gameMapOnlyVisited:
        configStr += "#define GAMEMAP_ONLY_VISITED\n"

    # el mapa se dibuja solo con las pantallas existentes; si se sale de la pantalla (32x24) se corre
    mapStep = 2 if gameMapSeparatedRooms else 1
    mapWidthChars = (mapCols - 1) * mapStep + 1
    mapHeightChars = (math.ceil(screensCount / mapCols) - 1) * mapStep + 1
    if int(gameMapXAdjustment) + mapWidthChars > 32:
        print("WARNING: the game map goes off the screen by width: " + str(int(gameMapXAdjustment) + mapWidthChars) + " columns (max 32). Move it or reduce the map")
    if int(gameMapYAdjustment) + mapHeightChars > 24:
        print("WARNING: the game map goes off the screen by height: " + str(int(gameMapYAdjustment) + mapHeightChars) + " rows (max 24). Move it or reduce the map")


# caracter de la habitacion actual: uno imprimible que se pueda poner entre comillas en Basic
if len(gameMapCurrentChar) != 1 or not 32 <= ord(gameMapCurrentChar) <= 126 or gameMapCurrentChar in '"\\':
    print("WARNING: gameMapCurrentChar must be one printable character: using X")
    gameMapCurrentChar = "X"
# sin caracter: la habitacion actual se pinta como un espacio (con su color y, si hay, parpadeo)
configStr += '#define GAMEMAP_CURRENT_CHAR "' + (gameMapCurrentChar if gameMapCurrentShowChar else " ") + '"\n'
# colores de las pantallas visitadas, no visitadas y completadas (atributo: papel y brillo; sin tinta)
gameMapDefaults = {"gameMapColorVisited": 15, "gameMapColorNotVisited": 23, "gameMapColorCompleted": 39}
for colorName, stateName in (("gameMapColorVisited", "VISITED"), ("gameMapColorNotVisited", "NOTVISITED"),
                             ("gameMapColorCompleted", "COMPLETED")):
    colorValue = gameMapColors[colorName]
    if not 0 <= colorValue <= 127:
        print("WARNING: " + colorName + " must be an attribute 0-127: using the default")
        colorValue = gameMapDefaults[colorName]
    configStr += "#define GAMEMAP_INK_" + stateName + " " + str(colorValue & 7) + "\n"
    configStr += "#define GAMEMAP_PAPER_" + stateName + " " + str((colorValue >> 3) & 7) + "\n"
    configStr += "#define GAMEMAP_BRIGHT_" + stateName + " " + str((colorValue >> 6) & 1) + "\n"
    configStr += "#define GAMEMAP_FLASH_" + stateName + " " + str((colorValue >> 7) & 1) + "\n"
configStr += "const MAP_X_ADJUSTMENT as ubyte = " + str(gameMapXAdjustment) + "\n"
configStr += "const MAP_Y_ADJUSTMENT as ubyte = " + str(gameMapYAdjustment) + "\n"    

# Zona de salto
if gameView != 'overhead':
    configStr += "#ifdef SIDE_VIEW\n"
    configStr += "  Const jumpStopValue As Ubyte = 255\n"
    configStr += "  Dim landed As Ubyte = 1\n"
    configStr += "  Dim jumpCurrentKey As Ubyte = jumpStopValue\n"
    configStr += "  #ifndef JETPACK_FUEL\n"

    if jumpWalls:
        configStr += "#define WALL_JUMP\n"

    if jumpContinuous:
        configStr += "#define JUMP_CONTINUOUS\n"

    if jumpGlide:
        configStr += "#define JUMP_GLIDE\n"
        configStr += "#define GLIDE_ENABLED\n"
        if glideHorizontal:
            configStr += "#define GLIDE_HORIZONTAL\n"

    if duobleJump == True:
        configStr += "#define DOUBLE_JUMP\n"
        configStr += "Dim otherJump As Ubyte = 0\n"

    if jumpCancelAllowed == True:
        configStr += "#define JUMP_CANCEL\n"
        
    configStr += "    Const jumpStepsCount As Ubyte = " + str(jumpArrayCount) + "\n"
    configStr += "    Dim jumpArray(jumpStepsCount - 1) As Byte = " + jumpArray + "\n"
    configStr += "  #else\n"
    configStr += "    Const jumpStepsCount As Ubyte = JETPACK_FUEL\n"
    configStr += "    #ifndef JETPACK_INFINITE\n"
    configStr += "      Dim jumpEnergy As Ubyte = jumpStepsCount\n"
    configStr += "    #endif\n"
    configStr += "  #endif\n"
    configStr += "#endif\n"


# espada: golpe en los 16x16 junto al personaje
if swordEnabled:
    configStr += "#DEFINE SWORD_ENABLED\n"
    configStr += "const SWORD_FRAMES as ubyte = " + str(max(1, swordFrames)) + "\n"
    if shootingMode == 'sword':
        configStr += "#DEFINE SWORD_ONLY\n"
    else:
        # proyectil + espada (la espada solo se usa sin municion: con municion infinita no hay espada)
        configStr += "#DEFINE SWORD_COMBINED\n"

if crosshairEnabled:
    configStr += "#DEFINE CROSSHAIR_ENABLED\n"
    configStr += "const CROSSHAIR_COOLDOWN as ubyte = " + str(crosshairCooldown) + "\n"
    # el sprite de disparo se ve mientras quede mas espera que esta (la primera mitad, 4 vueltas como mucho)
    configStr += "const CROSSHAIR_FLASH_END as ubyte = " + str(max(crosshairCooldown - 4, (crosshairCooldown - 1) // 2)) + "\n"
    if crosshairSpeed == 'double':
        configStr += "#DEFINE CROSSHAIR_DOUBLE_SPEED\n"
    if crosshairPickup in ('crosshair', 'both'):
        configStr += "#DEFINE CROSSHAIR_PICKUP\n"
        if crosshairPickup == 'crosshair':
            configStr += "#DEFINE CROSSHAIR_PICKUP_ONLY\n"

# item weapon: sin cogerlo no se puede disparar ni atacar (cualquier arma), y se pierde al morir
if shooting == 1 and weaponNeedsItem:
    if not weaponTile:
        exitWithErrorMessage("weaponNeedsItem is enabled but the tileset has no tile of type 'weapon'")
    if int(weaponTile) <= int(flagTile):
        exitWithErrorMessage("The weapon tile (" + str(weaponTile) + ") must be in the items zone of the tileset, after the flag tile (" + str(flagTile) + ")")
    configStr += "#DEFINE WEAPON_ENABLED\n"
    configStr += "const WEAPON_TILE as ubyte = " + str(weaponTile) + "\n"
    configStr += tileRangeConfig("WEAPON_TILE", 'weapon', weaponTile)

if bulletType == 'boomerang':
    configStr += "#define BULLET_BOOMERANG\n"
    configStr += "#define BULLET_ANIMATION\n"
    bulletAnimation == 1
elif bulletAnimation == 1:
    configStr += "#define BULLET_ANIMATION\n"

if bulletDisableCollisions == True:
    useBreakableTile = 0
else:
    configStr += "#define BULLET_COLLISIONS\n"

if platformMoveable == True:
    configStr += "#define PLATFORM_MOVEABLE\n"

if mechanicalBeltEnabled:
    if underPlayerValidation == False:
        configStr += "#define UNDER_PLAYER_VALIDATION\n"
        underPlayerValidation = True

    configStr += "#define MECHANICAL_BELT_ENABLED\n"

    if mechanicalBeltSlow:
        configStr += "#define MECHANICAL_BELT_SLOW\n"
    configStr += "const LEFT_TILE as ubyte = " + str(leftTile) + "\n"
    configStr += "const RIGHT_TILE as ubyte = " + str(rightTile) + "\n"

if glueTileEnabled:
    if underPlayerValidation == False:
        configStr += "#define UNDER_PLAYER_VALIDATION\n"
        underPlayerValidation = True

    configStr += "#define GLUE_TILE_ENABLED\n"

    if glueMode != "prevent jump":
        configStr += "#define GLUE_SLOW_DOWN\n"

    if glueMode != "slow down":
        configStr += "#define GLUE_PREVENT_JUMP\n"

    configStr += "const GLUE_TILE as ubyte = " + str(glueTile) + "\n"
    configStr += "const GLUE_TERRAIN_TILE as ubyte = " + str(glueTerrainTile) + "\n"
    configStr += tileRangeConfig("GLUE_TERRAIN_TILE", 'terrain_wall_glue', glueTerrainTile)

if invincibleItemPeriod > 0 and invincibleItem > 0:
    if invincibleItemPeriod > 255:
        exitWithErrorMessage("Invincible item period cannot be higher than 255")
    configStr += "#define INVINCIBLE_ITEM_ENABLED\n"
    configStr += "const INVINCIBLE_ITEM_TILE as ubyte = " + str(invincibleItem) + "\n"
    configStr += "const INVINCIBLE_ITEM_PERIOD as ubyte = " + str(invincibleItemPeriod) + "\n"

if trampolinEnabled:
    if underPlayerValidation == False:
        configStr += "#define UNDER_PLAYER_VALIDATION\n"
        underPlayerValidation = True
    
    configStr += "#define TRAMPOLIN_ENABLED\n"
    configStr += "const TRAMPOLIN_TILE as ubyte = " + str(trampolinTile) + "\n"

if enemiesSound:
    configStr += "#define ENEMIES_SOUND\n"

if enemiesShoot > 0:
    configStr += "#define BULLET_ENEMIES\n"

    with open("output/enemyBullets.bin", "wb") as f:
        for i in range(maxEnemiesPerScreen):
            f.write(bytearray([0]*(7 if enemiesShootDirection == "aimed" else 4)))

    # configStr += "const BULLET_ENEMIES_RANGE as ubyte = " + str((enemiesShoot*2)) + "\n"
    configStr += "const BULLET_ENEMIES_SPEED as ubyte = " + str(enemiesShootSpeed) + "\n"

    if enemiesShootCooldown > 0:
        configStr += "#define BULLET_ENEMIES_COOLDOWN " + str(enemiesShootCooldown) + "\n"
    
    if enemiesShootingLookAtPlayer == True:
        configStr += "#define BULLET_ENEMIES_LOOK_AT\n"

    if enemiesShootOnlyLookingPlayer == True:
        configStr += "#define BULLET_ENEMIES_MUST_LOOK\n"

    if bulletsCollisionWithBullets == True:
        configStr += "#define BULLET_COLLIDE_BULLET\n"

    if enemiesBulletCollision == True:
        configStr += "#define BULLET_ENEMIES_COLLIDE\n"

    if enemiesShootDirection == "all":
        configStr += "#define BULLET_ENEMIES_DIRECTION_HORIZONTAL\n"
        configStr += "#define BULLET_ENEMIES_DIRECTION_VERTICAL\n"
        configStr += "#define BULLET_ENEMIES_DIRECTION_DIAGONAL\n"
    elif enemiesShootDirection == "horizontal":
        configStr += "#define BULLET_ENEMIES_DIRECTION_HORIZONTAL\n"
    elif enemiesShootDirection == "vertical":
        configStr += "#define BULLET_ENEMIES_DIRECTION_VERTICAL\n"
    elif enemiesShootDirection == "diagonal":
        configStr += "#define BULLET_ENEMIES_DIRECTION_DIAGONAL\n"
    elif enemiesShootDirection == "aimed":
        configStr += "#define BULLET_ENEMIES_DIRECTION_AIMED\n"

# escudo (secondCharacter = shield): item que se coge una vez, pone el skin del segundo personaje y la
# energia al maximo; mientras protaCharacter = 1 la energia es la del escudo (doble barra de energia)
shieldEnabled = False
if hasShieldTiles:
    if secondCharacter != "shield":
        print("WARNING: there are shield tiles in the map but secondCharacter is not 'shield': they are ignored")
    elif not ((livesMode == 1 or livesMode == 2) and int(livesEnergy) > 0):
        exitWithErrorMessage("The shield needs energy: set livesMode and livesEnergy (> 0) or remove the shield tiles")
    elif int(shieldTile) <= int(flagTile):
        exitWithErrorMessage("The shield tile (" + str(shieldTile) + ") must be in the items zone of the tileset, after the flag tile (" + str(flagTile) + ")")
    else:
        shieldEnabled = True
        configStr += "#DEFINE SHIELD_ENABLED\n"
        configStr += "#DEFINE SECOND_CHARACTER_ENABLED\n"
        allocScreenObject("SCREEN_OBJECT_SHIELD_INDEX", 'shield')

# bloques rompibles: una vez rotos no vuelven a aparecer en esa pantalla (1 = siguen enteros)
# rompibles de uno en uno (arcade): la pantalla no guarda su estado (no ocupan byte por pantalla)
breakableObjectEnabled = useBreakableTile == 1 and not breakableIndividual
if breakableObjectEnabled:
    allocScreenObject("SCREEN_OBJECT_BREAKABLE_INDEX", 'breakable')

# item weapon sin respawn: una vez cogido no vuelve a aparecer en su pantalla
weaponObjectEnabled = shooting == 1 and weaponNeedsItem and not respawnItems['weapon']
if weaponObjectEnabled:
    configStr += "#DEFINE WEAPON_ONCE\n"
    allocScreenObject("SCREEN_OBJECT_WEAPON_INDEX", 'weapon')

# for screen in screenAnimatedTiles:
#     for i in range(maxAnimatedTilesPerScreen - len(screenAnimatedTiles[screen])):
#         screenAnimatedTiles[screen].append([0, 0, 0])

# with open("output/animatedTilesInScreen.bin", "wb") as f:
#     for screen in screenAnimatedTiles:
#         for tile in screenAnimatedTiles[screen]:
#             f.write(bytearray([int(tile[0]), int(tile[1]), int(tile[2])]))

if maxAnimatedTilesPerScreen > 0:
    configStr += "#define ANIMATED_TILES_ENABLED\n"
    configStr += "#define ANIMATED_TILES_TOTAL " + str(len(animatedTilesPerScreen)) + "\n"
    configStr += "#define MAX_ANIMATED_TILES_PER_SCREEN " + str(maxAnimatedTilesPerScreen) + "\n"

    if animatedTilesMode == "All tiles disappears":
        configStr += "#define ANIMATED_ALL_HIDDEN\n"
    elif animatedTilesMode == "Solid tiles disappears":
        configStr += "#define ANIMATED_SOLID_HIDDEN\n"

    with open("output/animatedTilesInScreen.bin", "wb") as f:
        for i in range(len(animatedTilesPerScreen)):
            tile = animatedTilesPerScreen[i]
            f.write(bytearray([int(tile[0]), int(tile[1]), int(tile[2]), int(tile[3])]))
else:
    # configStr += "const MAX_ANIMATED_TILES_PER_SCREEN as ubyte = " + str(maxAnimatedTilesPerScreen - 1) + "\n"
    configStr += "#define MAX_ANIMATED_TILES_PER_SCREEN  " + str(maxAnimatedTilesPerScreen) + "\n"
    with open("output/animatedTilesInScreen.bin", "wb") as f:
        f.write(bytearray([]))

configStr += "const SCREEN_LENGTH as uinteger = " + str(len(screens[0]) - 1) + "\n"

# configStr += "dim decompressedMap(SCREEN_LENGTH) as ubyte\n"
# configStr += "dim dmAddress as integer = arrayBasePtr(decompressedMap)\n"

currentOffset = 0
screenOffsets = []
screenOffsets.append(currentOffset)

if shouldKillEnemies == 1 or shouldPickUpItems == True:
    configStr += "#DEFINE SHOULD_KILL_ENEMIES_ENABLED\n"

    if shouldKillEnemies == 1:
        configStr += "#DEFINE SHOULD_KILL_ENEMIES\n"

    if shouldPickUpItems == True:
        configStr += "#DEFINE SHOULD_PICKUP_ITEMS\n"

if enemiesRespawn == False:
    configStr += "#DEFINE ENEMIES_NOT_RESPAWN_ENABLED\n"

# rotacion de enemigos: cada pantalla guarda hasta totalEnemiesPerScreen y solo maxEnemiesPerScreen estan en
# pantalla; al morir uno entra el siguiente de la lista parpadeando (usa la cuenta atras del respawn en
# pantalla). Con enemiesRespawnInScreen la lista da la vuelta (LOOP); sin el, tras el ultimo no salen mas (ONCE)
enemiesRotation = totalEnemiesPerScreen > maxEnemiesPerScreen
if enemiesRotation and enemiesSlowDown:
    print("WARNING: totalEnemiesPerScreen is ignored with enemiesSlowDown (enemies never die)")
    enemiesRotation = False
# filas de enemigos de cada pantalla en los datos (la lista completa)
enemiesPoolSize = totalEnemiesPerScreen if enemiesRotation else maxEnemiesPerScreen

if enemiesSlowDown:
    configStr += "#DEFINE ENEMIES_SLOW_DOWN\n"
else:
    if enemiesRotation:
        configStr += "#DEFINE ENEMIES_ROTATION_ENABLED\n"
        configStr += "#DEFINE ENEMIES_ROTATION_LOOP\n" if enemiesRespawnInScreen else "#DEFINE ENEMIES_ROTATION_ONCE\n"
        if enemiesRotationRandom:
            configStr += "#DEFINE ENEMIES_ROTATION_RANDOM\n"
    if enemiesRespawnInScreen or enemiesRotation:
        configStr += "#DEFINE ENEMIES_RESPAWN_IN_SCREEN_ENABLED\n"

        with open("output/enemiesInitialLife.bin", "wb") as f:
            for i in range(maxEnemiesPerScreen):
                f.write(bytearray([0]))

if enemiesNormalCollide:
    configStr += "#DEFINE ENEMIES_NORMAL_COLLIDE\n"

if fontCustom != 'default':
    configStr += "#DEFINE CUSTOM_FONT_ENABLED\n"

    if os.path.isfile("bin/fnts/" + fontCustom + ".fnt"):
        shutil.copy("bin/fnts/" + fontCustom + ".fnt", "output/customFont.fnt")
    # if fontCustom == 'medieval':
    #     configStr += "#DEFINE CUSTOM_FONT_MEDIEVAL\n"
    # elif fontCustom == 'bold mayus':
    #     configStr += "#DEFINE CUSTOM_FONT_BOLD_MAYUS\n"
    # elif fontCustom == 'bold all':
    #     configStr += "#DEFINE CUSTOM_FONT_BOLD_ALL\n"

with open("output/screensStatus.bin", "wb") as f:
    f.write(bytearray([0] * screensCount))

if useBreakableTile == 1:
    configStr += "#DEFINE USE_BREAKABLE_TILE\n"
    if breakableIndividual:
        configStr += "#DEFINE BREAKABLE_INDIVIDUAL\n"
    if breakableCompletesScreen:
        configStr += "#DEFINE BREAKABLE_COMPLETES_SCREEN\n"
elif breakableCompletesScreen:
    print("WARNING: breakableCompletesScreen has no effect without useBreakableTile")

for idx, screen in enumerate(screens):
    label = 'screen' + str(idx).zfill(3)
    with open(outputDir + label + '.bin', 'wb') as f:
        screen.tofile(f)
    subprocess.run([ZX0_EXEC, outputDir + label + '.bin', outputDir + label + '.bin.zx0'])
    currentOffset += os.path.getsize(outputDir + label + '.bin.zx0')
    screenOffsets.append(currentOffset)

with open(outputDir + "screenOffsets.bin", "wb") as f:
    for offset in screenOffsets:
        f.write(offset.to_bytes(2, byteorder='little'))

# Construct enemies
enemiesPursuit = 0
enemiesAlert = 0
enemiesOneDirection = 0
enemiesTrap = 0
enemiesTrapVertical = 0
enemiesTrapHorizontal = 0
enemiesTrapDiagonal = 0
enemiesClockwise = 0
enemiesAnticlockwise = 0

objects = {}
items = {}

texts = []
isAdventure = False
maxAdventureState = 0

# musics
musicsSelected = [False,False,False,False,False,False,False]

# screen attributes
attributes = {}
attributesSort = []

for layer in data['layers']:
    if layer['type'] == 'objectgroup':
        for object in layer['objects']:
            if 'gid' in object and object['type'] != 'player':
                xScreenPosition = math.ceil(object['x'] / screenPixelsWidth) - 1
                yScreenPosition = math.ceil(object['y'] / screenPixelsHeight) - 1
                screenId = xScreenPosition + (yScreenPosition * mapCols)

                objects[str(object['id'])] = {
                    'name': object['name'],
                    'screenId': screenId,
                    'linIni': str(int((object['y'] % (tileHeight * screenHeight))) // 4),
                    'linEnd': str(int((object['y'] % (tileHeight * screenHeight))) // 4),
                    'colIni': str(int((object['x'] % (tileWidth * screenWidth))) // 4),
                    'colEnd': str(int((object['x'] % (tileWidth * screenWidth))) // 4),
                    'tile': str(object['gid'] - (spriteAltTileOffset if spriteAltTileOffset and object['gid'] >= spriteAltTileOffset else spriteTileOffset)),
                    'life': '1',
                    'speed': '3',
                    'mode': '0',
                    'trapContinousMode': 'no',
                    'color': str(backgroundAttribute),
                    'shoot': '0',
                    'sprites': '1',
                    'platform': False,
                    'inmortal': False,
                    'order': None,
                    'cooldown': 0
                }

                print(objects[str(object['id'])])
                # a las plataformas se le pone vida -100

                if object['type'] == 'platform':
                    objects[str(object['id'])]['platform'] = True
                    enemiesPlatform = True
                    objects[str(object['id'])]['life'] = "-100"

                if 'properties' in object and len(object['properties']) > 0:
                    for property in object['properties']:
                        if property['name'] == 'life':
                            if property['value'] == 99:
                                objects[str(object['id'])]['life'] = "-100"
                            else:
                                objects[str(object['id'])]['life'] = str(property['value'])
                        if property['name'] == 'inmortal':
                            objects[str(object['id'])]['inmortal'] = property['value']
                        elif property['name'] == 'order':
                            objects[str(object['id'])]['order'] = int(property['value'])
                        elif property['name'] == 'cooldown':
                            # las plataformas no esperan: ocultas seguirian sosteniendo al protagonista
                            if object['type'] == 'platform':
                                print("WARNING: cooldown is ignored in platforms (object " + str(object['id']) + ")")
                            elif int(property['value']) > 0:
                                objects[str(object['id'])]['cooldown'] = min(255, int(property['value']))
                                enemiesCooldown = True
                        elif property['name'] == 'speed':
                            if property['value'] in [0, 1, 2]:
                                objects[str(object['id'])]['speed'] = str(property['value'] + 1)
                        elif property['name'] == 'trapContinousMode':
                            objects[str(object['id'])]['trapContinousMode'] = str(property['value'])
                        elif property['name'] == 'color':
                            objects[str(object['id'])]['color'] = str(property['value'])
                            enemiesColor = True
                        elif property['name'] == 'sprites':
                            objects[str(object['id'])]['sprites'] = str(property['value'])
                            enemiesSprites = True
                        elif property['name'] == 'shoot':
                            if property['value']:
                                objects[str(object['id'])]['shoot'] = '1'
                        elif property['name'] == 'mode':
                            if property['value'] == 'alert':
                                objects[str(object['id'])]['mode'] = '1'
                                enemiesPursuit = 1
                                enemiesAlert = 1
                            elif property['value'] == 'pursuit':
                                objects[str(object['id'])]['mode'] = '2'
                                enemiesPursuit = 1
                            elif property['value'] == 'one direction':
                                objects[str(object['id'])]['mode'] = '4'
                                enemiesOneDirection = 1
                            elif property['value'] == 'anticlockwise':
                                objects[str(object['id'])]['mode'] = '5'
                                enemiesAnticlockwise = 1
                            elif property['value'] == 'clockwise':
                                objects[str(object['id'])]['mode'] = '6'
                                enemiesClockwise = 1
                            elif property['value'] == 'trap all directions':
                                objects[str(object['id'])]['mode'] = '10'
                                enemiesTrap = 1
                                enemiesTrapVertical = 1
                                enemiesTrapHorizontal = 1
                                enemiesTrapDiagonal = 1
                            elif property['value'] == 'trap vertical':
                                objects[str(object['id'])]['mode'] = '11'
                                enemiesTrap = 1
                                enemiesTrapVertical = 1
                            elif property['value'] == 'trap horizontal':
                                objects[str(object['id'])]['mode'] = '12'
                                enemiesTrap = 1
                                enemiesTrapHorizontal = 1
                            elif property['value'] == 'trap diagonal':
                                objects[str(object['id'])]['mode'] = '13'
                                enemiesTrap = 1
                                enemiesTrapDiagonal = 1

                enemiesMaxEnergy = max(enemiesMaxEnergy, int(objects[str(object['id'])]['life']))          

configStr += "#DEFINE ENEMIES_MAX_ENERGY " + str(enemiesMaxEnergy) + "\n"

if graphicsSpriteColors:
    configStr += "#DEFINE SPRITES_COLOR_ENABLED\n"

    if enemiesColor:
        configStr += "#DEFINE ENEMIES_COLOR_ENABLED\n"

    if playerColor != 0:
        configStr += "#DEFINE PLAYER_COLOR_ENABLED\n"
        configStr += "const PLAYER_COLOR as ubyte = " + str(playerColor) + "\n"
    else:
        configStr += "const PLAYER_COLOR as ubyte = " + str(backgroundAttribute) + "\n" 
else:
    configStr += "const PLAYER_COLOR as ubyte = " + str(backgroundAttribute) + "\n"

if enemiesPursuit == 1:
    configStr += "#DEFINE ENEMIES_PURSUIT_ENABLED\n"
    if enemiesPursuitCollide == True:
        configStr += "#DEFINE ENEMIES_PURSUIT_COLLIDE\n"

if enemiesCollisionProtaDamage:
    configStr += "#DEFINE ENEMY_COLLISION_PROTA_DAMAGE\n"

if enemiesRandomMovements:
    configStr += "#DEFINE ENEMIES_RANDOM_MOVEMENTS\n"

if enemiesAlert == 1:
    configStr += "#DEFINE ENEMIES_ALERT_ENABLED\n"
    configStr += "#DEFINE ENEMIES_ALERT_DISTANCE " + str(enemiesAlertDistance * posScale) + "\n"


if enemiesTrap == 1:
    configStr += "#DEFINE ENEMIES_TRAP_ENABLED\n"

    if enemiesTrapVertical == 1:
        configStr += "#DEFINE ENEMIES_TRAP_VERTICAL_ENABLED\n"

    if enemiesTrapHorizontal == 1:
        configStr += "#DEFINE ENEMIES_TRAP_HORIZONTAL_ENABLED\n"

    if enemiesTrapDiagonal == 1:
        configStr += "#DEFINE ENEMIES_TRAP_DIAGONAL_ENABLED\n"


    if enemiesTrapShowWhileStatic:
        configStr += "#define ENEMIES_TRAP_SHOW_STATIC\n"

if enemiesOneDirection == 1:
    configStr += "#DEFINE ENEMIES_ONE_DIRECTION_ENABLED\n"

if enemiesAnticlockwise == 1:
    configStr += "#DEFINE ENEMIES_ANTICLOCKWISE_ENABLED\n"

if enemiesClockwise == 1:
    configStr += "#DEFINE ENEMIES_CLOCKWISE_ENABLED\n"

lastScreen = -1

for layer in data['layers']:
    if layer['type'] == 'objectgroup':
        for object in layer['objects']:
            if 'point' in object and object['point'] == True:
                xScreenPosition = math.ceil(object['x'] / screenPixelsWidth) - 1
                yScreenPosition = math.ceil(object['y'] / screenPixelsHeight) - 1
                screenId = xScreenPosition + (yScreenPosition * mapCols)

                if not screenId in attributes:
                    attributes[screenId] = {
                        "background": int(backgroundAttribute),
                        "border": int(border),
                        "tile": 0,
                        "teleportTo": 0,
                        "music": 0,
                        "dark": 0,
                        "cenital": 1 if gameViewSideDefault == 'overhead' else 0,
                        "hud2": 0,
                        "bossEnergy": 0,
                        "finalScreen": 0,
                        "pass1": 0,
                        "pass2": 0,
                        "pass3": 0,
                        "pass4": 0,
                        "sprites_alternative": 0,
                        "tilesAlternative": 0,
                        "puzzle": 0,
                        "puzzleExit": 0,
                    }
            
                if object['type'] == '' and 'properties' in object:
                    objects[str(object['properties'][0]['value'])]['linEnd'] = str(int((object['y'] % (tileHeight * screenHeight))) // 4)
                    objects[str(object['properties'][0]['value'])]['colEnd'] = str(int((object['x'] % (tileWidth * screenWidth))) // 4)

                    # la posicion final no puede estar por encima de la inicial
                    if objects[str(object['properties'][0]['value'])]['mode'] == '5' or objects[str(object['properties'][0]['value'])]['mode'] == '6':
                        if int(objects[str(object['properties'][0]['value'])]['colEnd']) < int(objects[str(object['properties'][0]['value'])]['colIni']):
                            colIni = objects[str(object['properties'][0]['value'])]['colEnd']
                            colEnd = objects[str(object['properties'][0]['value'])]['colIni'] 
                            objects[str(object['properties'][0]['value'])]['colEnd'] = colEnd
                            objects[str(object['properties'][0]['value'])]['colIni'] = colIni

                        if int(objects[str(object['properties'][0]['value'])]['linEnd']) < int(objects[str(object['properties'][0]['value'])]['linIni']):
                            linIni = objects[str(object['properties'][0]['value'])]['linEnd']
                            linEnd = objects[str(object['properties'][0]['value'])]['linIni'] 
                            objects[str(object['properties'][0]['value'])]['linEnd'] = linEnd
                            objects[str(object['properties'][0]['value'])]['linIni'] = linIni
                elif object['type'] == 'text':
                    if adventureTexts == True:
                        xScreenPosition = int((object['x'] % (tileWidth * screenWidth))) // 4
                        yScreenPosition = int((object['y'] % (tileHeight * screenHeight))) // 4

                        # print(object['properties'])

                        adventureState = 0
                        adventureItem = 0
                        adventureText = ''
                        for prop in range(len(object['properties'])):
                            if object['properties'][prop]['name'] == gameLanguage.lower():
                                adventureText = object['properties'][prop]['value']
                            elif object['properties'][prop]['name'] == 'itemAction':
                                adventureItem = object['properties'][prop]['value']
                            elif object['properties'][prop]['name'] == 'adventureState':
                                adventureState = object['properties'][prop]['value']

                                if adventureState > 0:
                                    isAdventure = True
                                    if adventureState > maxAdventureState:
                                        maxAdventureState = adventureState

                        if len(adventureText) >0:
                            texts.append([str(screenId), str((xScreenPosition+(widthSkip*2)) * posScale), str((yScreenPosition+(heightSkip*2)) * posScale), adventureText, adventureItem, adventureState])

                            if len(texts) > 250:
                                exitWithErrorMessage('Total text messages cannot be higher than 250')
                elif object['type'] == 'screen_attributes':
                    screenAttributesEnabled = True
                    # if not screenId in attributes:
                    #     attributes[screenId] = {
                    #         "background": int(backgroundAttribute),
                    #         "border": int(border),
                    #         "tile": 0,
                    #         "teleportTo": 0,
                    #         "music": 0,
                    #         "dark": 0,
                    #         "cenital": 1 if gameViewSideDefault == 'overhead' else 0,
                    #         "hud2": 0,
                    #         "bossEnergy": 0,
                    #         "finalScreen": 0
                    #     }
                    
                    if 'properties' in object and len(object['properties']) > 0:
                        for prop in range(len(object['properties'])):
                            if object['properties'][prop]['name'] == 'music':
                                if object['properties'][prop]['value'] == 'music1' or object['properties'][prop]['value'] == 'music':
                                    attributes[screenId]["music"] = 1
                                    musicsSelected[0] = True
                                elif object['properties'][prop]['value'] == 'music2':
                                    attributes[screenId]["music"] = 2
                                    musicsSelected[1] = True
                                elif object['properties'][prop]['value'] == 'music3':
                                    attributes[screenId]["music"] = 3
                                    musicsSelected[2] = True
                                elif object['properties'][prop]['value'] == 'title':
                                    attributes[screenId]["music"] = 4
                                    musicsSelected[3] = True
                                elif object['properties'][prop]['value'] == 'ending':
                                    attributes[screenId]["music"] = 5
                                    musicsSelected[4] = True
                                elif object['properties'][prop]['value'] == 'gameover':
                                    attributes[screenId]["music"] = 6
                                    musicsSelected[5] = True
                                elif object['properties'][prop]['value'] == 'no_music':
                                    attributes[screenId]["music"] = 10
                                    musicsSelected[6] = True
                                
                                if not 'music' in attributesSort:
                                    attributesSort.append('music')
                            elif object['properties'][prop]['name'] == 'background':
                                attributes[screenId]["background"] = int(object['properties'][prop]['value'])

                                if not 'background' in attributesSort:
                                    attributesSort.append('background')
                            elif object['properties'][prop]['name'] == 'tile':
                                attributes[screenId]["tile"] = int(object['properties'][prop]['value'])

                                if not 'tile' in attributesSort:
                                    attributesSort.append('tile')
                            elif object['properties'][prop]['name'] == 'border':
                                attributes[screenId]["border"] = int(object['properties'][prop]['value'])

                                if not 'border' in attributesSort:
                                    attributesSort.append('border')
                            elif object['properties'][prop]['name'] == 'hud2':
                                if object['properties'][prop]['value'] == True:
                                    if not os.path.isfile(SCREENS_FOLDER + "hud2.scr"):
                                        exitWithErrorMessage('hud2.scr file is missing in the screens folder. Please add it to use this feature.')

                                    attributes[screenId]["hud2"] = 1

                                    if not 'hud2' in attributesSort:
                                        attributesSort.append('hud2')
                                else:
                                    attributes[screenId]["hud2"] = 0
                            elif object['properties'][prop]['name'] == 'cenital':
                                attributes[screenId]["cenital"] = int(object['properties'][prop]['value'])

                                if gameView != 'overhead':
                                    if not 'cenital' in attributesSort:
                                        attributesSort.append('cenital')
                            elif object['properties'][prop]['name'] == 'bossEnergy':
                                attributes[screenId]["bossEnergy"] = int(object['properties'][prop]['value'])

                                if not 'bossEnergy' in attributesSort:
                                    bossesEnabled = True
                                    attributesSort.append('bossEnergy')
                            elif object['properties'][prop]['name'] == 'finalScreen' and object['properties'][prop]['value'] == True:
                                if lastScreen != -1:
                                    errorMessage = 'Only one final screen is allowed. Found: ' + str(screenId) + ' and ' + str(lastScreen)
                                    exitWithErrorMessage(errorMessage)
                                
                                attributes[screenId]["finalScreen"] = 1
                                
                                lastScreen = screenId

                                print("FINAL SCREEN = " + str(screenId))

                                if not 'finalScreen' in attributesSort:
                                    attributesSort.append('finalScreen')
                            elif object['properties'][prop]['name'] in ('title', 'title_' + gameLanguage.lower()):
                                # titulo de la pantalla (title_<idioma> tiene prioridad sobre title)
                                screenTitles.setdefault(screenId, {})[object['properties'][prop]['name']] = str(object['properties'][prop]['value'])
                            elif object['properties'][prop]['name'] == 'dark':
                                # el estado dark va en screenObjects (ver mas abajo), no en screenAttributes
                                if object['properties'][prop]['value'] == True:
                                    attributes[screenId]["dark"] = 1
                                    screenDarkEnabled = True
                                else:
                                    attributes[screenId]["dark"] = 0
                            elif object['properties'][prop]['name'] == 'teleportTo':
                                if teleportEnabled:
                                    attributes[screenId]["teleportTo"] = int(object['properties'][prop]['value'])
                                    
                                    if not 'teleportTo' in attributesSort:
                                        attributesSort.append('teleportTo')
                            elif object['properties'][prop]['name'] in ('puzzle', 'puzzleExit'):
                                # puzle de salidas (solo modo normal): suma de direcciones (2 abajo, 4 izquierda,
                                # 6 derecha, 8 arriba) y lado por el que se sale al acertarla
                                if arcadeMode or levelsMode:
                                    print("WARNING: the " + object['properties'][prop]['name'] + " screen attribute has no effect in arcade or levels mode")
                                else:
                                    attributes[screenId][object['properties'][prop]['name']] = int(object['properties'][prop]['value'])

                                    if not 'puzzle' in attributesSort:
                                        attributesSort.append('puzzle')
                                        attributesSort.append('puzzleExit')
                            elif object['properties'][prop]['name'] == 'sprites_alternative':
                                # segundo juego de sprites (sprites_alt.zxp) en esta pantalla
                                if object['properties'][prop]['value'] == True:
                                    attributes[screenId]["sprites_alternative"] = 1

                                    if not 'sprites_alternative' in attributesSort:
                                        attributesSort.append('sprites_alternative')
                                else:
                                    attributes[screenId]["sprites_alternative"] = 0
                            elif object['properties'][prop]['name'] == 'tilesAlternative':
                                # segundo juego de tiles (tiles_dark.zxp) en esta pantalla, aunque no este oscura
                                if object['properties'][prop]['value'] == True:
                                    attributes[screenId]["tilesAlternative"] = 1

                                    if not 'tilesAlternative' in attributesSort:
                                        attributesSort.append('tilesAlternative')
                                else:
                                    attributes[screenId]["tilesAlternative"] = 0
                            elif object['properties'][prop]['name'] == 'password':
                                print("-----------------------------------------------")
                                print(object['properties'][prop]['value'])
                                if int(keyboardTile) > 0 and len(object['properties'][prop]['value']) == 4:
                                    keyboardEnabled = True
                                    attributes[screenId]["pass1"] = ord(object['properties'][prop]['value'][0])
                                    attributes[screenId]["pass2"] = ord(object['properties'][prop]['value'][1])
                                    attributes[screenId]["pass3"] = ord(object['properties'][prop]['value'][2])
                                    attributes[screenId]["pass4"] = ord(object['properties'][prop]['value'][3])

                                    if not 'pass1' in attributesSort:
                                        attributesSort.append('pass1')
                                        attributesSort.append('pass2')
                                        attributesSort.append('pass3')
                                        attributesSort.append('pass4')

                else:
                    print(object)
                    errorMessage = 'Unknown object type. Only "enemy", "text", "screen_attributes" or "player" are allowed. Found: ' + object['type']
                    exitWithErrorMessage(errorMessage)   

# puzle de salidas: la suma es de direcciones (pares) y la salida tiene que ser una de ellas
for screenId in attributes:
    puzzleValue = attributes[screenId].get("puzzle", 0)
    puzzleExitValue = attributes[screenId].get("puzzleExit", 0)
    if puzzleValue or puzzleExitValue:
        if puzzleValue < 2 or puzzleValue > 240 or puzzleValue % 2:
            exitWithErrorMessage("Screen " + str(screenId) + ": puzzle must be an even number between 2 and 240 (it is a sum of directions 2, 4, 6, 8). Found: " + str(puzzleValue))
        if puzzleExitValue not in (2, 4, 6, 8):
            exitWithErrorMessage("Screen " + str(screenId) + ": puzzleExit must be 2 (down), 4 (left), 6 (right) or 8 (up). Found: " + str(puzzleExitValue))
        if puzzleValue < puzzleExitValue:
            exitWithErrorMessage("Screen " + str(screenId) + ": puzzle (" + str(puzzleValue) + ") must be >= puzzleExit (" + str(puzzleExitValue) + "): the last exit always adds its value, so the sum could never match")

# musica 3 mientras el jefe de la pantalla esta vivo (al morir no se cambia)
if bossMusic:
    if not bossesEnabled:
        print("WARNING: bossMusic needs a boss (bossEnergy in the screen attributes)")
    elif not musicEnabled:
        print("WARNING: bossMusic needs musicEnabled")
    elif not Path(getProjectFolder(), "assets", "music", "music3.tap").exists():
        print("WARNING: bossMusic needs assets/music/music3.tap")
    else:
        configStr += "#DEFINE BOSS_MUSIC\n"

# CONTROL DE MUSICAS
# if someMusicSelected == True:
# configStr += "#DEFINE MUSIC_SELECTED\n"
if musicEnabled == 1:
    if musicsSelected[0] == True:
        configStr += "#DEFINE MUSIC_1_SELECTED\n"
    if musicsSelected[1] == True:
        configStr += "#DEFINE MUSIC_2_SELECTED\n"
    if musicsSelected[2] == True:
        configStr += "#DEFINE MUSIC_3_SELECTED\n"
    if musicsSelected[3] == True:
        configStr += "#DEFINE MUSIC_4_SELECTED\n"
    if musicsSelected[4] == True:
        configStr += "#DEFINE MUSIC_5_SELECTED\n"
    if musicsSelected[5] == True:
        configStr += "#DEFINE MUSIC_6_SELECTED\n"
    if musicsSelected[6] == True:
        configStr += "#DEFINE NO_MUSIC_SELECTED\n"

    # with open("output/screenMusic.bin", "wb") as f:
    #     for screenId in range(screensCount):
    #         if screenId in musics:
    #             f.write(bytearray(musics[screenId]))
    #         else:
    #             f.write(bytearray([0]))

# screenObjects (el estado dark se lee del parseo de atributos, por eso va despues)
# dark: un byte por pantalla en screenObjects (1 = oscura); solo si hay pantallas dark o switchers
# finalBossMode darkness: matar al jefe final (finalScreen) oscurece todas las pantallas en vez de ganar
finalBossDark = finalBossMode == "darkness" and lastScreen != -1 and levelsMode != 1 and screenAttributesEnabled
if finalBossMode != "victory" and lastScreen == -1:
    print("WARNING: finalBossMode needs a final screen (finalScreen in the screen attributes)")
# allItemsMode darkness: conseguir todos los items oscurece todas las pantallas en vez de ganar
itemsDark = allItemsMode == "darkness" and arcadeMode != 1 and levelsMode != 1 and not goalDisabled
if allItemsMode != "victory" and not itemsDark:
    print("WARNING: allItemsMode is ignored in arcade and levels modes and with goalItemsMode disabled")
if itemsDark:
    configStr += "#DEFINE ITEMS_DARKNESS\n"
    if int(finalItemTile) <= 0 and (lastScreen == -1 or finalBossDark):
        print("WARNING: allItemsMode is darkness and there is no final item or final boss with victory: the game can't be won with items")
if finalBossDark or itemsDark:
    configStr += "#DEFINE GAME_DARKNESS\n"
darkObjectEnabled = screenDarkEnabled or (hasSwitcherTiles and screenAttributesEnabled) or finalBossDark or itemsDark
if darkObjectEnabled:
    configStr += "#DEFINE SCREEN_DARK_ENABLED\n"
    allocScreenObject("SCREEN_OBJECT_DARK_INDEX", 'dark')

# planeador: con el item se puede planear (infinito mientras se lleve, o con contador que se gasta)
# no se planea en vista overhead
gliderEnabled = int(gliderTile) > 0 and not jumpGlide and gameView != 'overhead'
if int(gliderTile) > 0 and gameView == 'overhead':
    print("WARNING: the glider tile is ignored in overhead view")
elif int(gliderTile) > 0 and jumpGlide:
    print("WARNING: the glider tile is ignored: jumpGlide is already on for every jump")
if gliderEnabled:
    configStr += "#DEFINE GLIDER_ENABLED\n"
    configStr += "#DEFINE GLIDE_ENABLED\n"
    if glideHorizontal:
        configStr += "#DEFINE GLIDE_HORIZONTAL\n"
    configStr += "const GLIDER_TILE as ubyte = " + gliderTile + "\n"
    configStr += tileRangeConfig("GLIDER_TILE", 'glider', gliderTile)
    if gliderCounter:
        configStr += "#DEFINE GLIDER_COUNTER\n"
        configStr += "const GLIDER_FUEL as ubyte = " + str(max(1, min(255, int(gliderFuel)))) + "\n"
    allocScreenObject("SCREEN_OBJECT_GLIDER_INDEX", 'glider')

# linterna: con ella las pantallas oscuras se ven con luz (solo tiene efecto con pantallas dark)
lanternEnabled = int(lanternTile) > 0 and darkObjectEnabled
if int(lanternTile) > 0 and not darkObjectEnabled:
    print("WARNING: the lantern tile is ignored: the project has no dark screens")
if lanternEnabled:
    configStr += "#DEFINE LANTERN_ENABLED\n"
    configStr += "const LANTERN_TILE as ubyte = " + lanternTile + "\n"
    configStr += tileRangeConfig("LANTERN_TILE", 'lantern', lanternTile)
    allocScreenObject("SCREEN_OBJECT_LANTERN_INDEX", 'lantern')
    # lanternHalo: las pantallas oscuras quedan negras (sin tiles_dark) y la linterna solo da un halo
    if lanternHalo:
        configStr += "#DEFINE LANTERN_HALO\n"
        # #DEFINE para poder usarlo en el asm del halo (drawSpriteWithHalo)
        haloAttr = lanternHaloColor & 127
        if lanternHaloFlicker:
            # parpadeo (solo 128K): el color va sin brillo y se le pone el brillo de enemiesFrame 1 a 4
            haloAttr &= 63
            configStr += "#DEFINE LANTERN_HALO_FLICKER\n"
        configStr += "#DEFINE LANTERN_HALO_ATTR " + str(haloAttr) + "\n"
        if getProjectPlatformName() == "next":
            if haloAttr == 0:
                # lanternHaloColor 0 (negro): en Next los tiles del halo no se tinen, conservan sus colores
                configStr += "#DEFINE LANTERN_HALO_NO_TINT\n"
            # trama de la ULA que oscurece fuera del halo (lanternHaloDim, de 10 a 100 de 10 en 10): Bayer 8x8,
            # un byte por linea de la celda (bit 7 = pixel de la izquierda)
            bayer = ((0, 32, 8, 40, 2, 34, 10, 42), (48, 16, 56, 24, 50, 18, 58, 26),
                     (12, 44, 4, 36, 14, 46, 6, 38), (60, 28, 52, 20, 62, 30, 54, 22),
                     (3, 35, 11, 43, 1, 33, 9, 41), (51, 19, 59, 27, 49, 17, 57, 25),
                     (15, 47, 7, 39, 13, 45, 5, 37), (63, 31, 55, 23, 61, 29, 53, 21))
            dim = max(10, min(100, int(round(lanternHaloDim / 10.0)) * 10))
            dots = round(dim * 64 / 100)
            pattern = [sum(128 >> x for x in range(8) if row[x] < dots) for row in bayer]
            configStr += "#DEFINE NEXT_HALO_PATTERN " + ",".join(str(p) for p in pattern) + "\n"

if objectIndexNext == 0:
    # sin ningun objeto guardado (arcade): un byte por pantalla para que la fila no quede vacia
    allocScreenObject("SCREEN_OBJECT_ITEM_INDEX", 'item')
totalScreenObjects = objectIndexNext - 1
configStr += "const MAX_ITEMS_COUNT_INDEX as ubyte = " + str(totalScreenObjects) + "\n"
MAX_ITEMS_COUNT_OBJECTS = totalScreenObjects + 1   # objetos por pantalla (sin atributos)

coinsObjectEnabled = hasCoinTiles and coinsEnabled and int(coinsIncrement) > 0 and (int(coinsForLives) > 0 or int(coinsForAmmo) > 0 or int(coinsForKey) > 0 or int(coinsForShield) > 0 or int(coinsForWeapon) > 0 or int(coinsForGlider) > 0)
objectRowsByScreen = {}
for screen in screenObjects:
    objectTypes = [attributes.get(screen, {}).get('dark', 0) if key == 'dark' else screenObjects[screen][key] for key in storedObjectKeys]
    objectRowsByScreen[screen] = bytearray(objectTypes)

# estado inicial (para reiniciar partida o nivel): solo objetos. screenObjects.bin (estado en juego) se
# escribe al final, con la fila de atributos de cada pantalla detras de la de objetos
objectsInScreenData = bytearray()
for screen in sorted(objectRowsByScreen):
    objectsInScreenData += objectRowsByScreen[screen]
with open("output/objectsInScreen.bin", "wb") as f:
    f.write(objectsInScreenData)

# Atributos por pantalla seleccionados (se guardan en la fila de screenObjects, ver mas abajo)
attributeRowsByScreen = {}
# con spritesAlternativeMode = darkness el atributo sprites_alternative de las pantallas no se usa
if spritesAlternativeMode == "darkness" and 'sprites_alternative' in attributesSort:
    print("WARNING: spritesAlternativeMode is 'darkness': the sprites_alternative screen attribute is ignored")
    attributesSort.remove('sprites_alternative')

if not 'hud2' in attributesSort and os.path.isfile(SCREENS_FOLDER + "hud2.scr"):
    exitWithErrorMessage('hud2.scr file exists but is not in the screens attributes. Please add it to use this feature or remove the file from the screens folder.')

if screenAttributesEnabled and len(attributesSort) > 0:
    configStr += "#DEFINE SCREEN_ATTRIBUTES\n"

    configStr += "Const SCREEN_ATTRIBUTES_TOTAL as ubyte = " + str(len(attributesSort) - 1) + "\n"

    # en levels el juego solo se gana llegando al final del ultimo nivel: no hay pantalla final (boss final)
    if lastScreen != -1 and levelsMode == 1:
        print("WARNING: the finalScreen attribute (final boss) has no effect in levels mode")
    elif lastScreen != -1:
        # con finalBossMode darkness el jefe final no da la victoria: se gana como si no hubiera pantalla final
        configStr += "#DEFINE FINAL_BOSS_DARKNESS\n" if finalBossDark else "#DEFINE FINAL_SCREEN_ENABLED\n"
        configStr += "Const FINAL_SCREEN as ubyte = " + str(lastScreen) + "\n"

    if hasSwitcherTiles or teleportEnabled:
        configStr += "#DEFINE FIRED_ITEMS_ENABLED\n"
        firedItemsEnabled = True

    if hasSwitcherTiles:
        configStr += "#DEFINE SWITCHES_ENABLED\n"

        if itemsAllBehaviour == "Hidden in dark":
            configStr += "#DEFINE SCREEN_DARK_HIDE_ITEMS\n"
        elif itemsAllBehaviour == "Hidden in light":
            configStr += "#DEFINE SCREEN_LIGHT_HIDE_ITEMS\n"

    if teleportEnabled:
        configStr += "#DEFINE TELEPORT_ENABLED\n"
        if teleportAnimation:
            configStr += "#DEFINE TELEPORT_ANIMATION\n"
        
        if teleportDisabledTile:
            configStr += "#DEFINE TELEPORT_DISABLED_TILE\n"

        if teleportSound:
            configStr += "#DEFINE TELEPORT_SOUND\n"

    if keyboardEnabled:
        configStr += "#DEFINE SCREEN_PASSWORD_ENABLED\n"
        # que quita el codigo correcto: las puertas (doors), los bloques enemigos (enemy blocks) o ambos
        if codeAction in ("doors", "doors and enemy blocks"):
            configStr += "#DEFINE CODE_REMOVES_DOORS\n"
        if codeAction in ("enemy blocks", "doors and enemy blocks"):
            configStr += "#DEFINE CODE_REMOVES_ENEMY_BLOCKS\n"
            if not "#DEFINE SHOULD_KILL_ENEMIES_ENABLED" in configStr:
                print("WARNING: codeAction is '" + codeAction + "' but enemy blocks are not enabled (they are only drawn when enemies have to be killed)")

    for attridx, attributeTmp in enumerate(attributesSort):
        configStr += "#DEFINE SCREEN_" + attributeTmp.upper() + "_ENABLED\n"
        configStr += "Const SCREEN_" + attributeTmp.upper() + " as ubyte = " + str(attridx) + "\n"

    # jefes con rotacion sin bucle: cada golpe baja la barra del jefe y la vida del enemigo, y la lista se agota.
    # Si las vidas de la lista no llegan a bossEnergy el jefe no se puede matar: se rebaja a esa suma
    if enemiesRotation and not enemiesRespawnInScreen:
        for screenId, screenAttrs in attributes.items():
            if not screenAttrs.get("bossEnergy"):
                continue
            screenList = sorted([enemy for enemy in objects.values() if enemy['screenId'] == screenId],
                                key=lambda enemy: (enemy['order'] is None, enemy['order'] or 0))[:enemiesPoolSize]
            livesTotal = sum(int(enemy['life']) for enemy in screenList
                             if not enemy['platform'] and not enemy['inmortal'] and int(enemy['life']) > 0)
            if livesTotal == 0:
                exitWithErrorMessage("Screen " + str(screenId) + " has bossEnergy but none of its enemies can be killed (all invincible, platforms or no enemies), so the boss could not be killed")
            if livesTotal < screenAttrs["bossEnergy"]:
                print("WARNING: screen " + str(screenId) + ": bossEnergy " + str(screenAttrs["bossEnergy"]) +
                      " is more than the life of all its enemies (" + str(livesTotal) + "), so the boss could not be killed: bossEnergy is set to " + str(livesTotal))
                screenAttrs["bossEnergy"] = livesTotal

    print("SCREEN_ATTRIBUTES\n")
    for screenId in range(screensCount):
        print(screenId)

        arrayAttrs = []

        if not screenId in attributes:
            attributes[screenId] = {
                "background": int(backgroundAttribute),
                "border": int(border),
                "tile": 0,
                "teleportTo": 0,
                "music": 0,
                "dark": 0,
                "cenital": 1 if gameViewSideDefault == 'overhead' else 0,
                "hud2": 0,
                "bossEnergy": 0,
                "finalScreen": 0,
                "pass1": 0,
                "pass2": 0,
                "pass3": 0,
                "pass4": 0,
                "sprites_alternative": 0,
                "tilesAlternative": 0,
                "puzzle": 0,
                "puzzleExit": 0,
            }

        print(attributes[screenId])
        for attridx, attributeTmp in enumerate(attributesSort):
            arrayAttrs.append(attributes[screenId][attributeTmp])

        attributeRowsByScreen[screenId] = bytearray(arrayAttrs)

# screenObjects: una fila por pantalla = objetos + atributos (si los hay), con el atributo en SCREEN_ATTRS_OFFSET
attributesRowSize = len(attributesSort) if (screenAttributesEnabled and len(attributesSort) > 0) else 0
configStr += "const SCREEN_ATTRS_OFFSET as uinteger = " + str(MAX_ITEMS_COUNT_OBJECTS) + "\n"
configStr += "const SCREEN_ROW_SIZE as uinteger = " + str(MAX_ITEMS_COUNT_OBJECTS + attributesRowSize) + "\n"
screenObjectsData = bytearray()
for screen in sorted(objectRowsByScreen):
    screenObjectsData += objectRowsByScreen[screen]
    if attributesRowSize > 0:
        screenObjectsData += attributeRowsByScreen[screen]
with open("output/screenObjects.bin", "wb") as f:
    f.write(screenObjectsData)


if adventureTextsAcceptWithFire == True:
    configStr += "#DEFINE ADVENTURE_TEXTS_CONFIRM_FIRE\n"

if explorationModeEnabled == True:
    configStr += "#DEFINE EXPLORATION_MODE_ENABLED\n"
    if explorationModeStart == "exploration":
        configStr += "#DEFINE EXPLORATION_MODE_START_EXPLORATION\n"

if ulaPlusValidation == True:
    configStr += "#DEFINE ULA_PLUS_VALIDATION\n"

if bossesEnabled == True and bossInvinciblePeriod > 0:
    configStr += "#DEFINE BOSS_INVINCIBLE_LOOPS_ENABLED\n"
    configStr += "const BOSS_INVINCIBLE_LOOPS as ubyte = " + str(bossInvinciblePeriod) + "\n"

if adventureTexts and len(texts) > 0:
    configStr += "#DEFINE IN_GAME_TEXT_ENABLED\n"

    configStr += "const TEXTS_SIZE as ubyte = " + str(adventureTextsLength) + "\n"
    
    if adventureTextsClearScreen == True:
        configStr += "#DEFINE FULLSCREEN_TEXTS\n"
    elif adventureTextsBackgroundColor > 0:
        configStr += "#DEFINE MAP_COLOR_TEXT_ENABLED\n"
        configStr += "const MAP_COLOR_TEXT_COLOR as ubyte = " + str(adventureTextsBackgroundColor) + "\n"  
    
    if adventureTextsHideTiles == True or adventureTextsShowTiles == True:
        configStr += "#DEFINE ADVENTURE_TEXTS_MANAGE_TILES\n"
    
    if adventureTextsSound:
        configStr += "#DEFINE ADVENTURE_TEXTS_SOUND\n"

    if adventureTextsHideTiles == True:
        configStr += "#DEFINE ADVENTURE_TEXTS_HIDE_TILES\n"
    
    if adventureTextsShowTiles == True:
        configStr += "#DEFINE ADVENTURE_TEXTS_SHOW_TILES\n"
    
    if isAdventure:
        if maxAdventureState < 2:
            exitWithErrorMessage('Max adventure state must be higher than 1. Current: ' + str(maxAdventureState))
        
        configStr += "#DEFINE IS_TEXT_ADVENTURE\n"
        configStr += "const MAX_ADVENTURE_STATE as ubyte = " + str(maxAdventureState) + "\n"

    allTexts = []

    with open("output/textsCoord.bin", "wb") as f:
        sortedTexts = sorted(texts, key=lambda texto: texto[5])
        sortedTexts = sorted(sortedTexts, key=lambda texto: texto[0])
        for i in range(len(sortedTexts)):
            print("=========================")
            itemText = sortedTexts[i]
            print(itemText)
            print("texto: " + itemText[3])
            if len(itemText[3]) > 0:
                textoFinal = itemText[3]
                # Truncar texto mayor de 60 caracteres
                if len(textoFinal) > adventureTextsLength:
                    print("texto truncado")
                    textoFinal = itemText[3][0:adventureTextsLength]

                posicion = -1

                # Verificar que no exista ya el texto
                for p, string in enumerate(allTexts):
                    if string == textoFinal:
                        print("texto existente "+ string + " en posicion " + str(p))
                        posicion = p
                        break
                
                if posicion == -1:
                    allTexts.append(textoFinal)
                    posicion = int(len(allTexts)) - 1
                    print("texto nuevo "+ textoFinal + " en posicion " + str(posicion))
                
                print(textoFinal)
                print(str([int(itemText[0]), int(itemText[1]), int(itemText[2]), posicion, int(itemText[4]), int(itemText[5])]))
                f.write(bytearray([int(itemText[0]), int(itemText[1]), int(itemText[2]), posicion, int(itemText[4]), int(itemText[5])]))

    print("ALL TEXTS")
    with open("output/texts.bin", "wb") as f:
        for idx in range(len(allTexts)):
            print(str(idx), allTexts[idx])
            # if len(i > 20)
            f.write(allTexts[idx].ljust(adventureTextsLength, ' ').encode('ascii'))
            f.write(b'\x00')

    configStr += "const AVAILABLE_ADVENTURES as ubyte = " + str(len(texts) - 1) + "\n"
    configStr += "const AVAILABLE_TEXTS as ubyte = " + str(len(allTexts) - 1) + "\n"

    print("ALL ADVENTURES LENGTH "+ str(len(texts)))
    print("ALL TEXTS LENGTH "+ str(len(allTexts)))
# sin textos no se escribe textsCoord.bin y adventuretexts.scr se queda fuera de la compilacion (gameScreenList)



# Modo arcade: posicion de inicio del personaje en cada pantalla (x, y), al banco 0 (mainCharactersArray)
if arcadeMode == 1:
    for screen in arcadeStartPositions:
        if screen >= screensCount:
            exitWithErrorMessage('Player start position is outside the map (screen ' + str(screen) + ')')
    missing = [str(screen) for screen in range(screensCount) if screen not in arcadeStartPositions]
    if missing:
        print("WARNING: arcade mode: screens without player start position (0, 0 is used): " + ", ".join(missing))
    with open(outputDir + "arcadeStartPositions.bin", "wb") as f:
        for screen in range(screensCount):
            f.write(bytearray(arcadeStartPositions.get(screen, [0, 0])))
elif os.path.isfile(outputDir + "arcadeStartPositions.bin"):
    os.remove(outputDir + "arcadeStartPositions.bin")

screenEnemies = defaultdict(dict)

for enemyId in objects:
    enemy = objects[enemyId]
    if len(screenEnemies[enemy['screenId']]) == 0:
        screenEnemies[enemy['screenId']] = []
    screenEnemies[enemy['screenId']].append(enemy)

# orden de los enemigos de cada pantalla (en que hueco empiezan y en que orden entran con totalEnemiesPerScreen):
# propiedad order del sprite, de menor a mayor; los que no la tienen van detras, en el orden de Tiled
for screenId in screenEnemies:
    screenEnemies[screenId].sort(key=lambda enemy: (enemy['order'] is None, enemy['order'] or 0))

enemiesPerScreen = []

configStr += "const INITIAL_SCREEN as ubyte = " + str(initialScreen) + "\n"
# vertical levels: el personaje empieza en la primera columna, arriba o abajo; cada nivel empieza en la
# misma fila de su columna
if verticalLevels:
    if screensCount % mapCols:
        exitWithErrorMessage('Vertical levels mode: the map must be a full rectangle of screens (every column with the same screens)')
    lastRowScreen = screensCount - mapCols
    if initialScreen not in (0, lastRowScreen):
        exitWithErrorMessage('Vertical levels mode: the player must start in the top or bottom screen of the first column (screen 0 or ' + str(lastRowScreen) + '), not in screen ' + str(initialScreen))
    configStr += "const LAST_ROW_SCREEN as ubyte = " + str(lastRowScreen) + "\n"
    print("Vertical levels mode: " + str(mapCols) + " levels of " + str(screensCount // mapCols) + " screens, starting at the " + ("top" if initialScreen == 0 else "bottom"))
configStr += "const INITIAL_MAIN_CHARACTER_X as ubyte = " + str((int(initialMainCharacterX) + (widthSkip*2)) * posScale) + "\n"
configStr += "const INITIAL_MAIN_CHARACTER_Y as ubyte = " + str((int(initialMainCharacterY) + (heightSkip*2)) * posScale) + "\n"

# configStr += "\n\ntextsData:\n"
# for i in allTexts:
#     configStr += "DATA \"" + i + "\"\n"

configStr += "\n\n"

enemiesAttributesTotal = 11
if enemiesColor:
    enemiesAttributesTotal += 1
    configStr += "const ENEMY_COLOR as ubyte = " + str(enemiesAttributesTotal) + "\n"

if enemiesShoot > 0:
    enemiesAttributesTotal += 1
    configStr += "const ENEMY_SHOOT as ubyte = " + str(enemiesAttributesTotal) + "\n"

if enemiesSprites:
    enemiesAttributesTotal += 1
    configStr += "const ENEMY_SPRITE as ubyte = " + str(enemiesAttributesTotal) + "\n"
    configStr += "#DEFINE ENEMIES_SPRITES_ENABLED\n"

# plataformas: solo los objetos de tipo "platform" (si no hay ninguno, no existe el atributo)
if enemiesPlatform:
    enemiesAttributesTotal += 1
    configStr += "const ENEMY_PLATFORM as ubyte = " + str(enemiesAttributesTotal) + "\n"
    configStr += "#DEFINE ENEMIES_PLATFORM_ENABLED\n"

# espera de cada enemigo (propiedad cooldown): ENEMY_WAIT es la cuenta atras, que ya viene cargada con el valor
# inicial en los datos; ENEMY_COOLDOWN guarda el valor para volver a esperar en cada pasada (one direction)
if enemiesCooldown:
    enemiesAttributesTotal += 1
    configStr += "const ENEMY_WAIT as ubyte = " + str(enemiesAttributesTotal) + "\n"
    if enemiesOneDirection == 1:
        enemiesAttributesTotal += 1
        configStr += "const ENEMY_COOLDOWN as ubyte = " + str(enemiesAttributesTotal) + "\n"
    configStr += "#DEFINE ENEMIES_COOLDOWN_ENABLED\n"


configStr += "const ENEMIES_ATTRIBUTES_TOTAL as ubyte = " + str(enemiesAttributesTotal) + "\n"
enemiesArray = []

for layer in data['layers']:
    if layer['type'] == 'tilelayer':
        for idx, screen in enumerate(layer['chunks']):
            arrayBuffer = []
            if idx in screenEnemies:
                screen = screenEnemies[idx]
                enemiesPerScreen.append(0)
                for i in range(enemiesPoolSize):
                    if i <= len(screen) - 1:
                        enemy = screen[i]
                        if enemy['mode'] == '0' or enemy['mode'] == '1' or enemy['mode'] == '2':
                            if (int(enemy['colIni']) < int(enemy['colEnd'])):
                                horizontalDirection = '-1'
                            elif (int(enemy['colIni']) > int(enemy['colEnd'])):
                                horizontalDirection = '1'
                            else:
                                horizontalDirection = '0'

                            if int(enemy['linIni']) < int(enemy['linEnd']):
                                verticalDirection = '-1'
                            elif int(enemy['linIni']) > int(enemy['linEnd']):
                                verticalDirection = '1'
                            else:
                                verticalDirection = '0'
                        elif enemy['mode'] == '5' or enemy['mode'] == '6' or enemy['mode'] == '10' or enemy['mode'] == '11' or enemy['mode'] == '12' or enemy['mode'] == '13':
                            horizontalDirection = '0'
                            verticalDirection = '0'

                            if enemy['mode'] == '10' or enemy['mode'] == '11' or enemy['mode'] == '12' or enemy['mode'] == '13':
                                enemy['colEnd'] = "0"
                                enemy['linEnd'] = "0"
                                
                                if enemy['trapContinousMode'] == 'horizontal':
                                    enemy['colEnd'] = "1"
                                elif enemy['trapContinousMode'] == 'vertical':
                                    enemy['linEnd'] = "1"
                                elif enemy['trapContinousMode'] == 'diagonal' or enemy['trapContinousMode'] == 'all including diagonals':
                                    enemy['linEnd'] = "1"
                                    enemy['colEnd'] = "1"
                        else:
                            if (int(enemy['colIni']) < int(enemy['colEnd'])):
                                horizontalDirection = '1'
                            elif (int(enemy['colIni']) > int(enemy['colEnd'])):
                                horizontalDirection = '-1'
                            else:
                                horizontalDirection = '0'

                            if int(enemy['linIni']) < int(enemy['linEnd']):
                                verticalDirection = '1'
                            elif int(enemy['linIni']) > int(enemy['linEnd']):
                                verticalDirection = '-1'
                            else:
                                verticalDirection = '0'

                        enemiesPerScreen[idx] = enemiesPerScreen[idx] + 1
                        arrayBuffer.append(int(enemy['tile']))
                        arrayBuffer.append((int(enemy['linIni']) + (heightSkip*2)) * posScale)
                        arrayBuffer.append((int(enemy['colIni']) + (widthSkip*2)) * posScale)

                        if enemy['mode'] == '10' or enemy['mode'] == '11' or enemy['mode'] == '12':
                            # trampas: no son posiciones, son las direcciones que puede tomar
                            arrayBuffer.append(int(enemy['linEnd']))
                            arrayBuffer.append(int(enemy['colEnd']))
                        else:
                            arrayBuffer.append((int(enemy['linEnd']) + (heightSkip*2)) * posScale)
                            arrayBuffer.append((int(enemy['colEnd']) + (widthSkip*2)) * posScale)
                        arrayBuffer.append(int(horizontalDirection))
                        arrayBuffer.append((int(enemy['linIni']) + (heightSkip*2)) * posScale)
                        arrayBuffer.append((int(enemy['colIni']) + (widthSkip*2)) * posScale)
                        
                        if enemy['inmortal']:
                            arrayBuffer.append(int(-100))
                        else:
                            arrayBuffer.append(int(enemy['life']))

                        arrayBuffer.append(int(enemy['mode']))
                        arrayBuffer.append(int(verticalDirection))                  
                        arrayBuffer.append(int(enemy['speed']))

                        if enemiesColor:
                            arrayBuffer.append(int(enemy['color']))

                        if enemiesShoot > 0:
                            arrayBuffer.append(int(enemy['shoot']))

                        if enemiesSprites:
                            # if int(enemy['tile']) < 16:
                            #     arrayBuffer.append(0)
                            # else:
                            arrayBuffer.append(int(enemy['sprites']))

                        if enemiesPlatform:
                            arrayBuffer.append(1 if enemy['platform'] else 0)

                        if enemiesCooldown:
                            arrayBuffer.extend([enemy['cooldown'] - (256 if enemy['cooldown'] > 127 else 0)] * (2 if enemiesOneDirection == 1 else 1))
                    else:
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0)
                        arrayBuffer.append(0) 
                        arrayBuffer.append(0)
                        
                        if enemiesColor:
                            arrayBuffer.append(0)

                        if enemiesShoot > 0:
                            arrayBuffer.append(0)

                        if enemiesSprites:
                            arrayBuffer.append(0)

                        if enemiesPlatform:
                            arrayBuffer.append(0)

                        if enemiesCooldown:
                            arrayBuffer.extend([0] * (2 if enemiesOneDirection == 1 else 1))
            else:
                for i in range(enemiesPoolSize):
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)
                    arrayBuffer.append(1)
                    arrayBuffer.append(0)
                    arrayBuffer.append(0)

                    if enemiesColor:
                        arrayBuffer.append(0)

                    if enemiesShoot > 0:
                        arrayBuffer.append(0)

                    if enemiesSprites:
                        arrayBuffer.append(0)
                    
                    if enemiesPlatform:
                        arrayBuffer.append(0)

                    if enemiesCooldown:
                        arrayBuffer.extend([0] * (2 if enemiesOneDirection == 1 else 1))

                enemiesPerScreen.append(0)
            enemiesArray.append(array.array('b', arrayBuffer))

enemiesInScreenOffsets = []
enemiesInScreenOffsets.append(0)
currentOffset = 0
for idx, enemiesScreen in enumerate(enemiesArray):
    label = 'enemiesInScreen' + str(idx).zfill(3)
    with open(outputDir + label + '.bin', 'wb') as f:
        enemiesScreen.tofile(f)
    subprocess.run([ZX0_EXEC, outputDir + label + '.bin', outputDir + label + '.bin.zx0'])
    currentOffset += os.path.getsize(outputDir + label + '.bin.zx0')
    enemiesInScreenOffsets.append(currentOffset)

with open(outputDir + "enemiesInScreenOffsets.bin", "wb") as f:
    for offset in enemiesInScreenOffsets:
        f.write(offset.to_bytes(2, byteorder='little'))

with open("output/enemiesPerScreen.bin", "wb") as f:
    f.write(bytearray(enemiesPerScreen))

# con rotacion en bucle: huecos en pantalla (maxEnemiesPerScreen filas) + copia intacta de la lista detras;
# sin bucle los huecos son las primeras filas de la lista
with open("output/decompressedEnemiesScreen.bin", "wb") as f:
    for i in range(enemiesPoolSize + (maxEnemiesPerScreen if enemiesRotation and enemiesRespawnInScreen else 0)):
        f.write(bytearray([0] * (enemiesAttributesTotal + 1)))

# changer: alterna entre los dos protagonistas con la tecla de accion. Solo si el tile esta colocado
# en alguna pantalla; sin changer no se compila nada del segundo personaje (protaCharacter, filas 2-3
# de la hoja). secondCharacter elige el comportamiento (de momento solo alternative skin).
if hasChangerTiles and secondCharacter in ("shield", "menu", "weapon"):
    print("WARNING: there are changer tiles in the map but secondCharacter is '" + secondCharacter + "': they are ignored")
elif hasChangerTiles:
    configStr += "#DEFINE CHANGER_ENABLED\n"
    configStr += "#DEFINE SECOND_CHARACTER_ENABLED\n"
    if secondCharacter == "alternative skin":
        configStr += "#DEFINE SECOND_CHARACTER_SKIN\n"
    if not firedItemsEnabled:
        configStr += "#DEFINE FIRED_ITEMS_ENABLED\n"

# segundo juego de sprites (sprites_alt.zxp): por pantalla (atributo sprites_alternative), por oscuridad
# (pantallas dark o switcher) o por las dos. Sin nada que lo active no se mete en el banco ni su codigo.
spritesAltByScreens = 'sprites_alternative' in attributesSort
spritesAltByDark = spritesAlternativeMode in ("darkness", "screens&darkness") and "#DEFINE SCREEN_DARK_ENABLED" in configStr
if spritesAlternativeMode in ("darkness", "screens&darkness") and not spritesAltByDark:
    print("WARNING: spritesAlternativeMode uses darkness but there are no dark screens or switchers")
if spritesAltByDark:
    configStr += "#DEFINE SPRITES_ALT_DARK\n"
if spritesAltByScreens or spritesAltByDark:
    configStr += "#DEFINE SPRITES_ALT_ENABLED\n"

# secondCharacter = weapon: aspecto del segundo personaje mientras se lleva el arma (item weapon)
# o, sin item weapon, mientras quede municion. Se calcula al dibujar (PROTA_DRAW_TILE), sin estado propio.
if secondCharacter == "weapon":
    if "#DEFINE WEAPON_ENABLED" in configStr:
        configStr += "#DEFINE SECOND_CHARACTER_WEAPON\n"
    elif "#DEFINE AMMO_ENABLED" in configStr:
        configStr += "#DEFINE SECOND_CHARACTER_AMMO\n"
    else:
        print("WARNING: secondCharacter is 'weapon' but there is no weapon item (weaponNeedsItem) nor ammo: it is ignored")

# secondCharacter = menu: en el menu, antes de cada partida, la tecla C elige personaje (1 o 2)
if secondCharacter == "menu":
    configStr += "#DEFINE SECOND_CHARACTER_MENU\n"
    if not "#DEFINE SECOND_CHARACTER_ENABLED" in configStr:
        configStr += "#DEFINE SECOND_CHARACTER_ENABLED\n"

def alignText(text, length, align):
    """text rellenado con espacios hasta length: al inicio (start), centrado (center) o al final (end)."""
    if align == 'start':
        return text.ljust(length)
    if align == 'end':
        return text.rjust(length)
    return text.center(length)

# titulos de pantalla (hudShowScreenTitle): no van en los datos de cada pantalla sino en el banco de
# textos, SCREEN_TITLE_LENGTH bytes por pantalla (alineados con espacios, hudScreenTitleAlign) para
# leerlos por indice
screenTitlesFile = outputDir + "screenTitles.bin"
if os.path.isfile(screenTitlesFile):
    os.remove(screenTitlesFile)
if hudShowScreenTitle:
    titles = {}
    for screenId, values in screenTitles.items():
        title = values.get('title_' + gameLanguage.lower(), values.get('title', ''))
        if len(title) > SCREEN_TITLE_LENGTH:
            exitWithErrorMessage('The title of screen ' + str(screenId) + ' "' + title + '" is longer than ' + str(SCREEN_TITLE_LENGTH) + ' characters')
        if any(not 32 <= ord(ch) <= 126 for ch in title):
            exitWithErrorMessage('The title of screen ' + str(screenId) + ' "' + title + '" has characters that are not plain ASCII (no accents or ñ)')
        if title:
            titles[int(screenId)] = title
    if titles:
        with open(screenTitlesFile, "wb") as f:
            for screenId in range(screensCount):
                f.write(alignText(titles.get(screenId, ''), SCREEN_TITLE_LENGTH, hudScreenTitleAlign).encode('ascii'))
        configStr += "#DEFINE SCREEN_TITLES_ENABLED\n"
        configStr += "const SCREEN_TITLE_LENGTH as ubyte = " + str(SCREEN_TITLE_LENGTH) + "\n"
    else:
        print("WARNING: hudShowScreenTitle is enabled but no screen has a title property")

from builder.HudMessages import MESSAGE_LENGTH, HUD_MESSAGES
messagesFile = outputDir + "messages.bin"
if os.path.isfile(messagesFile):
    os.remove(messagesFile)
if messagesEnabled:
    langConsts = {}
    for textsFile in (Path("targets", "zx128", "boriel", "langs", "texts_default.bas"), langFile):
        for name, value in re.findall(r'^\s*Const\s+(\w+)\s+as\s+String\s*=\s*"([^"]*)"',
                                      textsFile.read_text(encoding="utf-8", errors="replace"), re.IGNORECASE | re.MULTILINE):
            langConsts[name.upper()] = value
    messages = [(index, langConsts.get(const, default)) for index, const, default in HUD_MESSAGES]
    # precios de las compras con monedas: el numero de monedas que hacen falta
    for index, amount in (("COINS_FOR_LIVES", coinsForLives), ("COINS_FOR_AMMO", coinsForAmmo),
                          ("COINS_FOR_KEY", coinsForKey), ("COINS_FOR_SHIELD", coinsForShield), ("COINS_FOR_WEAPON", coinsForWeapon), ("COINS_FOR_GLIDER", coinsForGlider)):
        messages.append((index, str(amount)))
    with open(messagesFile, "wb") as f:
        for msgId, (index, text) in enumerate(messages):
            if len(text) > MESSAGE_LENGTH:
                print("WARNING: HUD message " + index + " \"" + text + "\" is longer than " + str(MESSAGE_LENGTH) + " characters: it is cut")
            if any(not 32 <= ord(ch) <= 126 for ch in text):
                print("WARNING: HUD message " + index + " \"" + text + "\" has characters that are not plain ASCII")
            # alineado en su hueco de MESSAGE_LENGTH letras (hudMessagesAlign)
            f.write(alignText(text[:MESSAGE_LENGTH], MESSAGE_LENGTH, hudMessagesAlign).encode('ascii', errors='replace'))
            configStr += "const MSG_" + index + " as ubyte = " + str(msgId) + "\n"
    configStr += "const MESSAGES_COUNT as ubyte = " + str(len(messages)) + "\n"
    configStr += "const MESSAGE_LENGTH as ubyte = " + str(MESSAGE_LENGTH) + "\n"

# texto de la puerta con codigo (tile keyboard): si un proyecto antiguo no lo tiene, uno por defecto
if "#DEFINE SCREEN_PASSWORD_ENABLED" in configStr and hudShowDoorCodeMessage:
    configStr += "#DEFINE HUD_SHOW_DOOR_CODE_MESSAGE\n"
    if not re.search(r"^\s*Const\s+TEXT_CODE\b", langFile.read_text(encoding="utf-8", errors="replace"),
                     re.IGNORECASE | re.MULTILINE):
        print("WARNING: TEXT_CODE is not in " + str(langFile) + ": using \"CODE:\"")
        configStr += "Const TEXT_CODE as String = \"CODE:\"\n"

# sonidos del beeper de pasos (playStepSound) y salto segun la altura: solo sin musica
# (o con la musica quitada en el menu), salvo con soundWithMusic, que suenan siempre
musicAlwaysOn = musicEnabled == 1 and not musicToggleEnabled and not "#DEFINE NO_MUSIC_SELECTED" in configStr
soundFx = False
for enabled, name, define in ((soundSteps, "soundSteps", "SOUND_STEPS_ENABLED"),
                              (soundJump and gameView != 'overhead', "soundJump", "SOUND_JUMP_ENABLED")):
    if not enabled:
        continue
    if musicAlwaysOn and not soundWithMusic:
        print("WARNING: " + name + " is ignored: the music is always on (enable soundWithMusic or musicToggleEnabled, or give some screens no music)")
        continue
    configStr += "#DEFINE " + define + "\n"
    soundFx = True
# tono de cada sonido: media octava (6 semitonos) entre cada uno; medium es el original
SOUND_TONE_SHIFT = {"very low": -12, "low": -6, "medium": 0, "high": 6, "very high": 12}
if "#DEFINE SOUND_STEPS_ENABLED" in configStr:
    configStr += "Const SOUND_STEPS_TONE as Byte = " + str(19 + SOUND_TONE_SHIFT.get(soundStepsTone, 0)) + "\n"
if "#DEFINE SOUND_JUMP_ENABLED" in configStr:
    configStr += "Const SOUND_JUMP_TONE as Byte = " + str(30 + SOUND_TONE_SHIFT.get(soundJumpTone, 0)) + "\n"

# Next: los efectos van al segundo AY (nextSfx): periodo de tono del AY (1.75 MHz / (16 * frecuencia))
# de la nota de BEEP (0 = do central)
def nextAyTone(pitch):
    semitones = (261.625565290, 277.182631135, 293.664768100, 311.126983881, 329.627557039, 349.228231549,
                 369.994422674, 391.995436072, 415.304697513, 440.0, 466.163761616, 493.883301378)
    note = int(pitch) + 60
    return min(4095, round(109375 / (semitones[note % 12] * 2 ** (note // 12 - 5))))

if getProjectPlatformName() == "next":
    if "#DEFINE SOUND_STEPS_ENABLED" in configStr:
        stepsTone = 19 + SOUND_TONE_SHIFT.get(soundStepsTone, 0)
        configStr += "Const SOUND_STEPS_AY as UInteger = " + str(nextAyTone(stepsTone)) + "\n"
        configStr += "Const SOUND_STEPS_AY_ALT as UInteger = " + str(nextAyTone(stepsTone + 5)) + "\n"
    if "#DEFINE SOUND_JUMP_ENABLED" in configStr:
        # nota SOUND_JUMP_TONE - (protaY >> 2), con protaY hasta el borde de abajo
        jumpTone = 30 + SOUND_TONE_SHIFT.get(soundJumpTone, 0)
        jumpTones = [nextAyTone(jumpTone - i) for i in range(((screenHeight * 2 + heightSkip * 2) * posScale >> 2) + 1)]
        configStr += "Dim soundJumpAy(" + str(len(jumpTones) - 1) + ") as UInteger => {" + ", ".join(str(t) for t in jumpTones) + "}\n"

if soundFx and musicEnabled == 1 and not soundWithMusic:
    configStr += "#DEFINE SOUND_FX_MUSIC_CHECK\n"

# barras de energia: printEnergyBar calcula partial * HUD_ENERGY_BAR_LENGTH en 8 bits, asi que la energia
# total de cada barra por su longitud no puede pasar de 255 (con la barra llena, partial = total)
if hudShowProtaEnergyBar or hudShowEnemiesEnergyBar:
    barLength = max(2, min(32, int(hudEnergyBarLength)))
    barTotals = []
    if hudShowProtaEnergyBar and "#DEFINE ENERGY_ENABLED" in configStr:
        barTotals.append(("player energy (livesEnergy or the energy property of the player in the map)", int(livesEnergy)))
    if hudShowEnemiesEnergyBar:
        barTotals.append(("enemy life (life property of the enemies in the map)", int(enemiesMaxEnergy)))
        bossEnergy = max([int(a.get("bossEnergy", 0)) for a in attributes.values()] + [0])
        if bossEnergy:
            barTotals.append(("boss energy (bossEnergy of the screen attributes)", bossEnergy))
    for name, total in barTotals:
        if total * barLength > 255:
            exitWithErrorMessage("Energy bar overflow: " + name + " (" + str(total) + ") x hudEnergyBarLength ("
                                 + str(barLength) + ") = " + str(total * barLength) + " is greater than 255. "
                                 + "Lower hudEnergyBarLength to " + str(255 // total) + " or less, or lower the " + name.split(" (")[0] + ".")

# defines de esta compilacion: los editores de pantallas muestran solo los elementos que se usan
writeConfigDefines(configStr)

with open(outputDir + "config.bas", "w") as text_file:
    print(configStr, file=text_file)

with open(outputDir + 'map.bin.zx0', 'wb') as outfile:
    for idx in range(screensCount):
        label = 'screen' + str(idx).zfill(3)
        with open(outputDir + label + '.bin.zx0', 'rb') as infile:
            outfile.write(infile.read())

with open(outputDir + 'enemies.bin.zx0', 'wb') as outfile:
    for idx in range(screensCount):
        label = 'enemiesInScreen' + str(idx).zfill(3)
        with open(outputDir + label + '.bin.zx0', 'rb') as infile:
            outfile.write(infile.read())