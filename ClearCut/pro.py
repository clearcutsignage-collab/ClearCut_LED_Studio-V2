"""Draft/calibrated profiles, non-blocking export, custom colours and the effect library."""
import json, os
from PySide6.QtCore import Qt, QTimer, QStorageInfo
from PySide6.QtGui import QColor
from PySide6.QtWidgets import *
from studio import Studio
from presets_library import BASIC, ADVANCE, COMBOS, clip
from exporter_t1000s import export_led

SWATCHES = {"Matte Gold": "#D4A028", "Warm White": "#FFBE78", "Ice Cyan": "#78EBFF", "Crimson": "#DC0A28",
            "Emerald": "#00C85A", "Royal Blue": "#1E3CFF", "Amber": "#FF6E00", "Magenta": "#FF00B4"}
MODES = ["Static Solid", "Scroll Chase", "Wave Sweep", "Breathe", "Slow Pulse", "Comet Band", "Strobe", "Dual-Color Split"]
MOVES = {"Up": "↑", "Down": "↓", "Left": "←", "Right": "→", "Diagonal": "↗", "Radial": "◎", "Along Wire": "〰"}

class Pro(Studio):
    def __init__(s):
        s.solid = dict(color="#D4A028", color2="#FFBE78", solid_mode="Scroll Chase", brightness=1.0,
                       move="Right", transition="None", width=.4, spacing=.5, speed=1.0, direction="Forward")
        super().__init__()
        bar = s.addToolBar("Library")
        bar.addAction("📚 Effect Library", s.library); bar.addAction("Import profile JSON", s.import_profile)

    def swatches(s, fn):
        line = QHBoxLayout()
        for name, h in SWATCHES.items():
            b = QPushButton(); b.setFixedSize(26, 22); b.setToolTip(name); b.setStyleSheet(f"background:{h}")
            b.clicked.connect(lambda _=False, h=h: fn(h)); line.addWidget(b)
        return line

    def paint_port(s, idx, color=None):
        look = dict(s.solid, **({"color": color} if color else {}))
        for i in idx:
            if i >= len(s.ports): continue
            if not s.tracks[i]: s.tracks[i].append(clip())
            k = min(s.sel.get(i, 0), len(s.tracks[i]) - 1)
            if color and s.tracks[i][k]["preset"] == "Custom Solid": s.tracks[i][k]["color"] = color; continue
            s.tracks[i][k].update(look, preset="Custom Solid", media="", gamma=1.0, opacity=1.0)
        QTimer.singleShot(0, s.refresh)

    def motion_rows(s, form, target):
        def put(**kw): target.update(kw); s.canvas.update()
        line = QGridLayout(); group = QButtonGroup(form)
        for n, (name, icon) in enumerate(MOVES.items()):
            b = QPushButton(f"{icon} {name}"); b.setCheckable(True); b.setChecked(target.get("move", "Right") == name)
            b.clicked.connect(lambda _=False, name=name: put(move=name)); group.addButton(b); line.addWidget(b, n // 3, n % 3)
        form.addRow("Move", line)
        for label, key, items, first in (("Motion style", "solid_mode", MODES, "Scroll Chase"),
                ("Transition (1st ⇄ 2nd)", "transition", ["None", "Cut", "Crossfade", "Wipe", "Slide", "Glow Reveal"], "None")):
            w = QComboBox(); w.addItems(items); w.setCurrentText(target.get(key, first))
            w.textActivated.connect(lambda v, key=key: put(**{key: v})); form.addRow(label, w)
        for label, key, first in (("Band width", "width", .4), ("Spacing", "spacing", .5)):
            w = QSlider(Qt.Horizontal); w.setRange(5, 100); w.setValue(int(round(target.get(key, first) * 100)))
            w.valueChanged.connect(lambda v, key=key: put(**{key: v / 100})); form.addRow(label, w)

    def refresh(s):
        super().refresh()
        row = s.scroll.widget().layout()
        for i in range(row.count()):
            form = row.itemAt(i).widget().layout()
            k = min(s.sel.get(i, 0), len(s.tracks[i]) - 1)
            if s.tracks[i] and s.tracks[i][k]["preset"] == "Custom Solid": s.motion_rows(form, s.tracks[i][k])
            form.insertRow(0, "Quick colour", s.swatches(lambda h, i=i: s.paint_port([i], h)))
        g = QGroupBox("Custom Solid Colors"); g.setFixedWidth(370); form = QFormLayout(g)
        for key, label in (("color", "Colour"), ("color2", "2nd (split)")):
            line = QHBoxLayout(); edit = QLineEdit(s.solid[key]); pick = QPushButton("Pick…")
            def use(v, key=key, edit=edit):
                if v.startswith("#") and len(v) == 7 and QColor(v).isValid():
                    s.solid[key] = v.upper(); edit.setText(v.upper())
            edit.editingFinished.connect(lambda use=use, edit=edit: use(edit.text().strip()))
            def dialog(_=False, use=use, edit=edit):
                c = QColorDialog.getColor(QColor(edit.text()), s)
                if c.isValid(): use(c.name())
            pick.clicked.connect(dialog); line.addWidget(edit); line.addWidget(pick); form.addRow(label, line)
        def choose(h): s.solid["color"] = h; QTimer.singleShot(0, s.refresh)
        form.addRow(s.swatches(choose))
        s.motion_rows(form, s.solid)
        sp = QDoubleSpinBox(); sp.setRange(.05, 2); sp.setSingleStep(.05); sp.setValue(s.solid["speed"])
        sl = QSlider(Qt.Horizontal); sl.setRange(1, 40); sl.setValue(round(s.solid["speed"] * 20))
        sl.valueChanged.connect(lambda v, sp=sp: sp.setValue(v / 20))
        sp.valueChanged.connect(lambda v, sl=sl: (sl.setValue(round(v * 20)), s.solid.update(speed=round(v, 2))))
        form.addRow("Speed", sl); form.addRow("", sp)
        rv = QCheckBox(); rv.setChecked(s.solid["direction"] == "Reverse")
        rv.toggled.connect(lambda on: s.solid.update(direction="Reverse" if on else "Forward")); form.addRow("Reverse", rv)
        br = QSlider(Qt.Horizontal); br.setRange(0, 100); br.setValue(int(s.solid["brightness"] * 100))
        br.valueChanged.connect(lambda v: s.solid.update(brightness=v / 100)); form.addRow("Brightness", br)
        for text, idx in (("Apply to P1", [0]), ("Apply to P2", [1]), ("Apply to Both", [0, 1])):
            b = QPushButton(text); b.clicked.connect(lambda _=False, idx=idx: s.paint_port(idx)); form.addRow(b)
        row.insertWidget(0, g)

    def library(s):
        d = QDialog(s); d.setWindowTitle("Effect Library"); d.resize(420, 600); v = QVBoxLayout(d)
        find = QLineEdit(); find.setPlaceholderText("Search…"); tabs = QTabWidget(); v.addWidget(find); v.addWidget(tabs)
        lists = []
        for title, names in (("Basic", BASIC), ("Advance", ADVANCE + ["Recipe: " + n for n in COMBOS])):
            w = QListWidget(); w.addItems(names); tabs.addTab(w, f"{title} ({len(names)})"); lists.append(w)
        find.textChanged.connect(lambda t: [w.item(i).setHidden(t.lower() not in w.item(i).text().lower())
                                            for w in lists for i in range(w.count())])
        def go(idx):
            item = tabs.currentWidget().currentItem()
            if not item or item.isHidden(): return
            n = item.text()
            if n.startswith("Recipe: "): s.recipe(s.combo.findText(n[8:]))
            else: s.apply(n, idx)
        for text, idx in (("Apply to P1", [0]), ("Apply to P2", [1]), ("Apply to Both", [0, 1])):
            b = QPushButton(text); b.clicked.connect(lambda _=False, idx=idx: go(idx)); v.addWidget(b)
        d.exec()

    def set_ctl(s, name):
        super().set_ctl(name); p = s.profile
        s.badge.setText("  ⚠ Needs Sample" if not p else "  ✅ Calibrated" if p.get("locked") else "  📝 Imported/Draft")

    def import_profile(s):
        path, _ = QFileDialog.getOpenFileName(s, "Profile", "", "*.json")
        if not path: return
        try:
            p = json.load(open(path)); bytes.fromhex(p["header_hex"])
            for k in ("stride", "slots", "count_offset", "count_size", "endian"): p[k]
        except Exception as ex: return QMessageBox.warning(s, "Profile", f"Not a usable profile: {ex}")
        p.update(locked=False, status="draft"); name = s.ctl.currentText()
        s.profiles[name] = p; s.store.setValue("profiles", json.dumps(s.profiles)); s.set_ctl(name)

    def led(s):
        if not s.ports: return QMessageBox.warning(s, "Export", "Import a layout first.")
        name = s.ctl.currentText(); counts = [p.count for p in s.ports]; t8 = name == "T-8000"
        bad = []
        if len(counts) > 8 or (max(counts) if t8 else sum(counts)) > s.limit.value(): bad.append("Over the port limit.")
        bad += [f"Missing media: {c['media']}" for t in s.tracks for c in t if c["media"] and not os.path.exists(c["media"])]
        if bad: return QMessageBox.warning(s, "Export preflight", "\n".join(bad))
        pr = s.profile; unverified = not (pr and pr.get("locked"))
        if unverified:
            box = QMessageBox(QMessageBox.Warning, "Export preflight", f"UNVERIFIED {name} format.\n"
                "A test .led may not play, or may show wrong colours. Test on spare LEDs, not a finished sign.", parent=s)
            cal = box.addButton("Calibrate Now (.led)", QMessageBox.ActionRole)
            anyway = box.addButton("Export Anyway (Unverified Test .led)", QMessageBox.DestructiveRole)
            box.addButton(QMessageBox.Cancel); box.exec()
            if box.clickedButton() == cal: return s.calibrate()
            if box.clickedButton() != anyway: return
            pr = pr or dict(header_hex="", stride=0, slots=8 if t8 else 1, count_offset=-1, count_size=4, endian="little")
        split = t8 and QMessageBox.question(s, "T-8000 output", "One file per port (00_1, 00_2…)?\n"
                "No = one combined 8-port file. Use whichever matches your working sample.") == QMessageBox.Yes
        folder = QFileDialog.getExistingDirectory(s, "Choose the SD card folder")
        if not folder: return
        v = QStorageInfo(folder); system = v.rootPath().upper().startswith(os.environ.get("SystemDrive", "C:").upper())
        files = len(counts) if split else 1; n = 0
        while any(os.path.exists(os.path.join(folder, f"{n:02}_{k+1}.led")) for k in range(files)): n += 1
        paths = [os.path.join(folder, f"{n:02}_{k+1}.led") for k in range(files)]
        warn = "WARNING: this is the Windows system drive.\n" if system else ""
        if QMessageBox.question(s, "Confirm export", f"{warn}{name}{' UNVERIFIED' if unverified else ''} | {v.rootPath()} {v.name()}\n"
                f"{sum(counts)} LEDs, {s.nframes()} frames\nWrite:\n" + "\n".join(paths)) != QMessageBox.Yes: return
        try:
            if split:
                frames = [s.engine.render(s.ports, s.tracks, s.mode.currentText(), i / s.fps.value()) for i in range(s.nframes())]
                for k, (port, path) in enumerate(zip(s.ports, paths)):
                    order = ["RGB".index(c) for c in port.order]
                    export_led(path, [f[k][:, order] for f in frames], pr | {"slots": 1}, unverified)
            else: export_led(paths[0], s.led_frames(), pr, unverified)
            s.statusBar().showMessage(("UNVERIFIED test file written: " if unverified else "Written: ") + ", ".join(paths))
        except Exception as ex: QMessageBox.critical(s, "Export", str(ex))
