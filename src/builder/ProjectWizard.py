# -*- coding: utf-8 -*-
"""Asistente de proyecto nuevo / clonado: nombre y plataforma, tipo de juego y grupos de funcionalidades.

Todo parte de los atributos del original (la plantilla default_<plataforma> o el proyecto que se clona):
si no se toca nada, el proyecto queda igual. Solo se cambian atributos (gameAttributes.json), nunca assets
ni textos, y solo los de los grupos que se cambien.
"""
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QStackedWidget, QVBoxLayout, QWidget)

from builder.MapProperties import gameModeFrom

TEXTS = {
    "Spanish": {
        "steps": ["Proyecto", "Tipo de juego", "Funcionalidades", "Resumen"],
        "name": "Nombre:", "platform": "Motor:",
        "view": "Vista:", "mode": "Modo:",
        "typeHelp": "Viene marcado como en el original.",
        "featuresHelp": "Marcadas, las que tiene el original. Al cambiar un grupo solo se tocan sus atributos; "
                        "el resto queda como en el original.",
        "same": "Igual que el original: no se cambia ningún atributo.",
        "changes": "Cambios respecto al original:",
        "on": "sí", "off": "no",
        "back": "< Atrás", "next": "Siguiente >", "create": "Crear", "cancel": "Cancelar",
        "views": {"side": "Lateral (plataformas)", "overhead": "Cenital"},
        "modes": {"normal": "Normal (mapa libre)", "arcade": "Arcade (limpiar cada pantalla)",
                  "levels": "Niveles (por filas)", "vertical levels": "Niveles verticales (por columnas)"},
    },
    "English": {
        "steps": ["Project", "Game type", "Features", "Summary"],
        "name": "Name:", "platform": "Engine:",
        "view": "View:", "mode": "Mode:",
        "typeHelp": "Preselected as in the original.",
        "featuresHelp": "Checked: the ones the original has. Changing a group only touches its attributes; "
                        "everything else stays as in the original.",
        "same": "Same as the original: no attribute is changed.",
        "changes": "Changes from the original:",
        "on": "yes", "off": "no",
        "back": "< Back", "next": "Next >", "create": "Create", "cancel": "Cancel",
        "views": {"side": "Side (platformer)", "overhead": "Top-down"},
        "modes": {"normal": "Normal (free map)", "arcade": "Arcade (clear each screen)",
                  "levels": "Levels (by rows)", "vertical levels": "Vertical levels (by columns)"},
    },
}

GAME_VIEWS = ("side", "overhead")
GAME_MODES = ("normal", "arcade", "levels", "vertical levels")

SPECIAL_TILES = ("trampolinEnabled", "mechanicalBeltEnabled", "glueTileEnabled", "teleportEnabled", "useBreakableTile")

# Grupos de funcionalidades: (clave, es, en, activo(atributos), atributos al desactivar, atributos al activar).
# Al activar solo se ponen los atributos si el original lo tenia desactivado (si no, se queda como estaba).
FEATURE_GROUPS = [
    ("shooting", "Disparo del protagonista", "Player shooting",
     lambda v: bool(v.get("shooting")), {"shooting": False}, {"shooting": True}),
    ("enemyShots", "Enemigos que disparan", "Shooting enemies",
     lambda v: int(v.get("enemiesShoot") or 0) > 0, {"enemiesShoot": 0}, {"enemiesShoot": 1}),
    ("keys", "Llaves y puertas", "Keys and doors",
     lambda v: bool(v.get("keysEnabled")), {"keysEnabled": False}, {"keysEnabled": True}),
    ("coins", "Monedas", "Coins",
     lambda v: bool(v.get("coinsEnabled")), {"coinsEnabled": False}, {"coinsEnabled": True}),
    ("shield", "Escudo (segundo personaje)", "Shield (second character)",
     lambda v: v.get("secondCharacter") == "shield", {"secondCharacter": "disabled"}, {"secondCharacter": "shield"}),
    ("glide", "Planeo", "Gliding",
     lambda v: bool(v.get("jumpGlide")), {"jumpGlide": False}, {"jumpGlide": True}),
    ("jetpack", "Jetpack (en vez de salto)", "Jetpack (instead of jumping)",
     lambda v: int(v.get("jetPackFuel") or 0) != 0, {"jetPackFuel": 0}, {"jetPackFuel": 100}),
    ("specialTiles", "Tiles especiales (trampolín, cinta, pegamento, portales, rompibles)",
     "Special tiles (trampoline, belt, glue, portals, breakable)",
     lambda v: any(v.get(name) for name in SPECIAL_TILES),
     {name: False for name in SPECIAL_TILES}, {name: True for name in SPECIAL_TILES}),
    ("adventure", "Textos de aventura", "Adventure texts",
     lambda v: bool(v.get("adventureTexts")), {"adventureTexts": False}, {"adventureTexts": True}),
    ("gameMap", "Mapa del juego", "Game map",
     lambda v: bool(v.get("gameMapRooms")), {"gameMapRooms": False}, {"gameMapRooms": True}),
    ("music", "Música", "Music",
     lambda v: bool(v.get("musicEnabled")), {"musicEnabled": False, "musicToggleEnabled": False, "bossMusic": False},
     {"musicEnabled": True, "musicToggleEnabled": True}),
    ("hudMessages", "Mensajes en el HUD", "HUD messages",
     lambda v: bool(v.get("hudMessagesEnabled")), {"hudMessagesEnabled": False}, {"hudMessagesEnabled": True}),
    ("score", "Puntuación y récord", "Score and high score",
     lambda v: bool(v.get("hiScore")), {"hiScore": False}, {"hiScore": True}),
]


def attributeChanges(reference, view, mode, features):
    """Atributos que hay que cambiar respecto al original. features: clave -> activo (los grupos elegidos)."""
    changes = {}
    if view != reference.get("gameView", "side"):
        changes["gameView"] = view
    if mode != gameModeFrom(reference):
        changes["gameMode"] = mode
    for key, _, _, isOn, off, on in FEATURE_GROUPS:
        if key in features and features[key] != isOn(reference):
            changes.update(on if features[key] else off)
    return changes


class ProjectWizard(QDialog):
    """reference(plataforma) da los atributos del original; validate(nombre) el texto de error o "".
    Tras exec() aceptado: self.name, self.platform y self.changes (atributos a cambiar)."""

    def __init__(self, parent, lang, title, prompt, platforms, platformLabels, platform, note, reference, validate):
        super().__init__(parent)
        self.texts = TEXTS.get(lang, TEXTS["English"])
        self.es = lang == "Spanish"
        self.platforms = list(platforms)
        self.note = note
        self.reference = reference
        self.validate = validate
        self.loadedFor = None      # plataforma con la que se marcaron tipo y funcionalidades
        self.setWindowTitle(title)
        self.setMinimumWidth(520)
        t = self.texts
        layout = QVBoxLayout(self)
        self.stepLabel = QLabel()
        self.stepLabel.setProperty("role", "heading")
        layout.addWidget(self.stepLabel)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        # 1: nombre y plataforma
        page, box = self.page(prompt)
        form = QFormLayout()
        self.nameEdit = QLineEdit()
        self.platformCombo = QComboBox()
        self.platformCombo.addItems(platformLabels)
        self.platformCombo.setCurrentIndex(self.platforms.index(platform) if platform in self.platforms else 0)
        form.addRow(t["name"], self.nameEdit)
        form.addRow(t["platform"], self.platformCombo)
        box.addLayout(form)
        self.noteLabel = self.label(box, "", "muted")
        self.errorLabel = self.label(box, "", "error")

        # 2: tipo de juego
        page, box = self.page(t["typeHelp"])
        form = QFormLayout()
        self.viewCombo = QComboBox()
        self.viewCombo.addItems([t["views"][v] for v in GAME_VIEWS])
        self.modeCombo = QComboBox()
        self.modeCombo.addItems([t["modes"][m] for m in GAME_MODES])
        form.addRow(t["view"], self.viewCombo)
        form.addRow(t["mode"], self.modeCombo)
        box.addLayout(form)

        # 3: grupos de funcionalidades
        page, box = self.page(t["featuresHelp"])
        self.checks = {}
        for key, es, en, *_ in FEATURE_GROUPS:
            self.checks[key] = QCheckBox(es if self.es else en)
            box.addWidget(self.checks[key])

        # 4: resumen
        page, box = self.page("")
        self.summaryLabel = self.helpLabel
        # contenido arriba en todos los pasos
        for i in range(self.stack.count()):
            self.stack.widget(i).layout().addStretch(1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.backButton = QPushButton(t["back"])
        self.nextButton = QPushButton(t["next"])
        self.nextButton.setProperty("kind", "primary")
        self.nextButton.setDefault(True)
        cancel = QPushButton(t["cancel"])
        for button in (self.backButton, self.nextButton, cancel):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.backButton.clicked.connect(lambda: self.go(-1))
        self.nextButton.clicked.connect(lambda: self.go(1))
        cancel.clicked.connect(self.reject)
        self.nameEdit.textChanged.connect(self.refresh)
        self.platformCombo.currentIndexChanged.connect(self.refresh)
        self.refresh()
        self.nameEdit.setFocus()

    def page(self, help):
        page = QWidget()
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 4, 0, 0)
        self.helpLabel = self.label(box, help, "muted" if help else None)
        self.stack.addWidget(page)
        return page, box

    def label(self, box, text, role):
        label = QLabel(text)
        label.setWordWrap(True)
        if role:
            label.setProperty("role", role)
        label.setVisible(bool(text) or role != "error")
        box.addWidget(label)
        return label

    @property
    def platform(self):
        return self.platforms[self.platformCombo.currentIndex()]

    @property
    def name(self):
        return self.nameEdit.text().strip()

    def refresh(self):
        index = self.stack.currentIndex()
        last = index == self.stack.count() - 1
        steps = self.texts["steps"]
        self.stepLabel.setText(f"{index + 1}/{len(steps)} · {steps[index]}")
        self.backButton.setEnabled(index > 0)
        self.nextButton.setText(self.texts["create"] if last else self.texts["next"])
        self.nextButton.setEnabled(bool(self.name))
        noteText = self.note(self.platform) if self.note else ""
        self.noteLabel.setText(noteText)
        self.noteLabel.setVisible(bool(noteText))
        self.errorLabel.hide()

    def loadReference(self):
        """Marca tipo y funcionalidades como en el original (solo si cambia la plataforma: si no, se conserva
        lo elegido)."""
        if self.loadedFor == self.platform:
            return
        self.loadedFor = self.platform
        self.values = self.reference(self.platform) or {}
        view = self.values.get("gameView", "side")
        mode = gameModeFrom(self.values)
        self.viewCombo.setCurrentIndex(GAME_VIEWS.index(view) if view in GAME_VIEWS else 0)
        self.modeCombo.setCurrentIndex(GAME_MODES.index(mode) if mode in GAME_MODES else 0)
        for key, _, _, isOn, *_ in FEATURE_GROUPS:
            self.checks[key].setChecked(isOn(self.values))

    def go(self, step):
        index = self.stack.currentIndex()
        if step > 0 and index == 0:
            error = self.validate(self.name)
            if error:
                self.errorLabel.setText(error)
                self.errorLabel.show()
                return
            self.loadReference()
        if step > 0 and index == self.stack.count() - 1:
            self.accept()
            return
        self.stack.setCurrentIndex(index + step)
        if self.stack.currentIndex() == self.stack.count() - 1:
            self.summaryLabel.setText(self.summary())
        self.refresh()

    def choices(self):
        view = GAME_VIEWS[self.viewCombo.currentIndex()]
        mode = GAME_MODES[self.modeCombo.currentIndex()]
        return view, mode, {key: check.isChecked() for key, check in self.checks.items()}

    @property
    def changes(self):
        return attributeChanges(self.values, *self.choices())

    def summary(self):
        t = self.texts
        view, mode, features = self.choices()
        lines = []
        oldView, oldMode = self.values.get("gameView", "side"), gameModeFrom(self.values)
        if view != oldView:
            lines.append(f"{t['view']} {t['views'].get(oldView, oldView)} → {t['views'][view]}")
        if mode != oldMode:
            lines.append(f"{t['mode']} {t['modes'].get(oldMode, oldMode)} → {t['modes'][mode]}")
        for key, es, en, isOn, *_ in FEATURE_GROUPS:
            if features[key] != isOn(self.values):
                lines.append(f"{es if self.es else en}: {t['on'] if features[key] else t['off']}")
        if not lines:
            return t["same"]
        return t["changes"] + "\n\n" + "\n".join("• " + line for line in lines)
