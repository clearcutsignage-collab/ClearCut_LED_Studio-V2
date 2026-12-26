"""Guided UI, port cards, undo/redo, controller profiles, analyzer and safe export."""
import json, os, re
import numpy as np
from PySide6.QtCore import Qt, QTimer, QStorageInfo, QSettings
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import *
import dxf_loader
from dxf_loader import Port
from main_ui import Main, ORDERS
from presets_library import PRESETS, CATEGORIES, COMBOS, clip
from exporter_t1000s import export_led
from calibrator import Calibrator, guess_strides, hexdump

class Adapter:  # lets the original track actions work with cards instead of tabs
    def __init__(s): s.i, s.tables = 0, []
    def currentIndex(s): return min(s.i, len(s.tables) - 1)
    def setCurrentIndex(s, i): s.i = max(i, 0)
    def currentWidget(s): return s.tables[s.currentIndex()]

class Studio(Main):
    def __init__(s):
        s.store = QSettings("ClearCut", "LEDStudio")
        s.profiles, s.history, s.pos, s.scroll = json.loads(s.store.value("profiles", "{}")), [], -1, None
        super().__init__(); s.resize(1400, 900)
        bar = QToolBar(); s.addToolBar(bar)
        def act(where, text, fn, key=None, tip=""):
            a = QAction(text, s); a.triggered.connect(lambda _=False: fn()); a.setToolTip(tip or text)
            if key: a.setShortcuts([QKeySequence(k) for k in key.split("|")])
            where.addAction(a); return a
        f, e, pm = [s.menuBar().addMenu(n) for n in ("File", "Edit", "Presets")]
        act(bar, "① 📂 Import DXF / Layout", s.dxf, tip="Step 1: each letter layer or group becomes a port")
        pb = QToolButton(); pb.setText("② 🎨 Pick Effects"); pb.setMenu(pm); pb.setPopupMode(QToolButton.InstantPopup); bar.addWidget(pb)
        act(bar, "③ 💾 Export .led", s.led, tip="Step 3: checks, then writes the SD card file")
        act(bar, "✨ Quick Wizard", s.wizard)
        act(bar, "Fit to Letters", lambda: s.zoom(0))
        s.ctl = QComboBox(); s.ctl.addItems(["T-1000S", "T-8000"]); s.ctl.currentTextChanged.connect(s.set_ctl); bar.addWidget(s.ctl)
        s.limit = QSpinBox(); s.limit.setRange(1, 8192); s.limit.setValue(2048); s.limit.setPrefix("Port limit "); bar.addWidget(s.limit)
        s.badge = QLabel(); bar.addWidget(s.badge); s.set_ctl("T-1000S")
        act(f, "Import DXF", s.dxf, "Ctrl+I"); act(f, "Open Project", s.open, "Ctrl+O"); act(f, "Save", s.save, "Ctrl+S")
        act(f, "Export .led", s.led, "Ctrl+E"); act(f, "Export Project/Debug JSON + raw", s.raw)
        act(f, "Client Preview PNG / MP4", s.preview); act(f, "Analyze .led", s.analyze)
        s.undo_a = act(e, "Undo", lambda: s.step(-1), "Ctrl+Z"); s.redo_a = act(e, "Redo", lambda: s.step(1), "Ctrl+Y|Ctrl+Shift+Z")
        act(e, "Play / Pause", s.play.toggle, "Space")
        sk = e.addAction("Ignore WIRE/GUIDE/REF layers"); sk.setCheckable(True); sk.setChecked(True)
        saved = dxf_loader.SKIP; sk.toggled.connect(lambda on: (setattr(dxf_loader, "SKIP", saved if on else None), s.source and s.reimport()))
        for cat, names in CATEGORIES.items():
            m = pm.addMenu(cat)
            for n in names:
                sm = m.addMenu(n)
                for label, idx in (("Apply to P1", [0]), ("Apply to P2", [1]), ("Apply to Both", [0, 1])):
                    act(sm, label, lambda n=n, idx=idx: s.apply(n, idx))
        cm = pm.addMenu("Combo Recipes")
        for n in COMBOS: act(cm, n, lambda n=n: s.recipe(s.combo.findText(n)))
        s.wiring.setText("Wiring Lines"); s.canvas.wheelEvent = lambda ev: s.zoom(1 if ev.angleDelta().y() > 0 else -1)
        t = QTimer(s); t.timeout.connect(s.record); t.start(400); s.record()

    def zoom(s, d):
        s.canvas.zoom = 1 if not d else getattr(s.canvas, "zoom", 1) * (1.15 if d > 0 else 1 / 1.15); s.canvas.update()

    # ---- side-by-side port cards
    def refresh(s):
        if s.scroll is None:
            split = s.ptable.parentWidget(); s.ptable.hide(); s.tabs.hide()
            s.scroll = QScrollArea(); s.scroll.setWidgetResizable(True); split.addWidget(s.scroll); s.tabs = Adapter()
        box = QWidget(); row = QHBoxLayout(box); s.tabs.tables = []; start = 0
        for r, p in enumerate(s.ports):
            g = QGroupBox(f"P{r+1} · {p.name} · LEDs {start}–{start+p.count-1}"); g.setMinimumWidth(430)
            start += p.count; form = QFormLayout(g); c = s.tracks[r][0] if s.tracks[r] else None
            def spin(val, lo, hi, fn, cls=QDoubleSpinBox):
                w = cls(); w.setRange(lo, hi); w.setKeyboardTracking(False); w.setValue(val); w.valueChanged.connect(fn); return w
            def later(*_): QTimer.singleShot(0, s.refresh)
            form.addRow("LEDs", spin(p.count, 1, 8192, lambda v, p=p, later=later: (setattr(p, "count", v), later()), QSpinBox))
            o = QComboBox(); o.addItems(ORDERS); o.setCurrentText(p.order)
            o.textActivated.connect(lambda v, p=p: setattr(p, "order", v)); form.addRow("RGBSeq", o)
            rv = QCheckBox(); rv.setChecked(p.reverse)
            rv.toggled.connect(lambda v, p=p: (setattr(p, "reverse", v), s.canvas.update())); form.addRow("Reverse", rv)
            if c:
                pc = QComboBox(); pc.addItems(PRESETS); pc.setCurrentText(c["preset"])
                pc.textActivated.connect(lambda v, r=r: s.apply(v, [r])); form.addRow("Effect (clip 1)", pc)
                for k, lab, hi in (("brightness", "Brightness", 1), ("speed", "Speed", 10), ("offset", "Loop offset s", 600)):
                    form.addRow(lab, spin(c[k], 0, hi, lambda v, c=c, k=k: (c.__setitem__(k, v), s.canvas.update())))
            tab = QTableWidget(len(s.tracks[r]), 8)
            keys = ["preset", "start", "duration", "speed", "brightness", "gamma", "offset", "media"]
            tab.setHorizontalHeaderLabels(keys); tab.setMinimumHeight(110)
            for i, cl in enumerate(s.tracks[r]):
                for j, k in enumerate(keys): tab.setItem(i, j, QTableWidgetItem(str(cl[k])))
                tab.item(i, 0).setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            tab.itemChanged.connect(lambda it, r=r: (it.column() and s.edit(r, it), QTimer.singleShot(0, s.refresh)))
            form.addRow(tab); s.tabs.tables.append(tab)
            btns = QHBoxLayout()
            for text, fn in (("🎬 Video/Image", s.media), ("+ Clip", s.add), ("− Clip", s.remove),
                             ("Save preset", s.spreset), ("Load", s.lpreset), ("⬅ Move", s.move_up),
                             ("Merge ⬅", s.merge), ("✕ Port", s.drop)):
                b = QPushButton(text); b.clicked.connect(lambda _=False, r=r, fn=fn: (s.tabs.setCurrentIndex(r), fn())); btns.addWidget(b)
            form.addRow(btns); row.addWidget(g)
        s.scroll.setWidget(box); s.canvas.update()

    def apply(s, name, idx):
        for i in idx:
            if i < len(s.ports):
                if not s.tracks[i]: s.tracks[i].append(clip())
                row = max(s.tabs.tables[i].currentRow(), 0)
                s.tracks[i][min(row, len(s.tracks[i]) - 1)].update(preset=name, media="")
        s.refresh()
    def unwatch(s):
        if s.watch.files(): s.watch.removePaths(s.watch.files())  # stops a reload undoing layer edits
    def drop(s):
        i = s.tabs.currentIndex(); s.unwatch(); del s.ports[i], s.tracks[i]; s.refresh()
    def merge(s):
        i = s.tabs.currentIndex()
        if i < 1: return
        a, b = s.ports[i - 1], s.ports[i]
        exact = len(a.points) == a.count and len(b.points) == b.count
        if not exact: a.paths = (a.paths or [a.points]) + (b.paths or [b.points])
        a.points = a.points + b.points if exact else []
        a.count += b.count; s.drop()

    # ---- undo / redo: snapshot whenever the project changes
    def state(s):
        return json.dumps(dict(ports=[vars(p) for p in s.ports], tracks=s.tracks, mode=s.mode.currentText(),
                               fps=s.fps.value(), length=s.length.value()))
    def record(s):
        now = s.state()
        if s.pos < 0 or now != s.history[s.pos]:
            s.history = (s.history[:s.pos + 1] + [now])[-100:]; s.pos = len(s.history) - 1
        s.undo_a.setText(f"Undo ({s.pos})"); s.redo_a.setText(f"Redo ({len(s.history) - 1 - s.pos})")
    def step(s, d):
        s.record()
        if not 0 <= s.pos + d < len(s.history): return
        s.pos += d; x = json.loads(s.history[s.pos]); s.unwatch()
        s.mode.setCurrentText(x["mode"]); s.fps.setValue(x["fps"]); s.length.setValue(x["length"])
        s.ports, s.tracks = [Port(**p) for p in x["ports"]], x["tracks"]; s.refresh(); s.record()

    def wizard(s):
        s.dxf()
        if not s.ports: return
        n, ok = QInputDialog.getItem(s, "Quick Wizard", "Choose a look (P1 = border, P2 = inner):", list(COMBOS), 0, False)
        if ok: s.recipe(s.combo.findText(n)); s.play.setChecked(True)

    # ---- controllers, calibration, export
    def set_ctl(s, name):
        s.limit.setValue(2048 if name == "T-1000S" else 1024)
        s.profile = s.profiles.get(name)
        s.badge.setText("  ✅ Calibrated" if s.profile else "  ⚠ Needs Sample")
    def calibrate(s):
        d = Calibrator(s)
        if d.exec(): s.profiles[s.ctl.currentText()] = d.profile | {"controller": s.ctl.currentText()}; s.store.setValue("profiles", json.dumps(s.profiles)); s.set_ctl(s.ctl.currentText())
    def analyze(s):
        p, _ = QFileDialog.getOpenFileName(s, "Analyze .led", "", "*.led")
        if not p: return
        data = open(p, "rb").read(); pr = s.profile; info = [f"{p}\n{len(data)} bytes"]
        if pr:
            head = bytes.fromhex(pr["header_hex"]); n = (len(data) - len(head)) / pr["stride"]
            diff = sum(a != b for a, b in zip(head, data)); ok = n == int(n) and n > 0 and data.startswith(head)
            info.append(f"{'CALIBRATED: fits profile' if ok else 'MISMATCH'} | frames {n} | header bytes differing {diff}")
        else:
            info.append("NEEDS SAMPLE: lock a profile with the button below")
        info += [f"Stride guesses with no header: {guess_strides(data, 0)}", "HEADER", hexdump(data, 512), "FOOTER", data[-256:].hex(" ")]
        d = QDialog(s); d.resize(750, 600); v = QVBoxLayout(d); t = QPlainTextEdit("\n".join(info)); t.setReadOnly(True)
        b = QPushButton("Calibrate / lock profile"); b.clicked.connect(lambda: (d.accept(), s.calibrate())); v.addWidget(t); v.addWidget(b); d.exec()
    def led_frames(s):
        if s.ctl.currentText() == "T-1000S": return s.frames()
        n = max(p.count for p in s.ports); out = []
        for i in range(s.nframes()):
            a = np.zeros((n, 8, 3), np.uint8)
            for k, (p, fr) in enumerate(zip(s.ports, s.engine.render(s.ports, s.tracks, s.mode.currentText(), i / s.fps.value()))):
                a[:p.count, k] = fr[:, ["RGB".index(c) for c in p.order]]
            out.append(a)
        return out
    def led(s):
        bad = []
        if not s.ports: bad.append("Import a layout first.")
        if not s.profile: bad.append(f"No calibrated {s.ctl.currentText()} profile (File > Analyze .led).")
        counts = [p.count for p in s.ports]
        if counts and (sum(counts) if s.ctl.currentText() == "T-1000S" else max(counts)) > s.limit.value(): bad.append("LED count is over the port limit.")
        bad += [f"Missing media: {c['media']}" for t in s.tracks for c in t if c["media"] and not os.path.exists(c["media"])]
        if bad: return QMessageBox.warning(s, "Export preflight", "\n".join(bad))
        folder = QFileDialog.getExistingDirectory(s, "Choose the SD card folder")
        if not folder: return
        v = QStorageInfo(folder); root = v.rootPath()
        if root.upper().startswith(os.environ.get("SystemDrive", "C:").upper()):
            if QMessageBox.question(s, "Not an SD card?", "This is the Windows system drive. Save here anyway?") != QMessageBox.Yes: return
        n = 0
        while os.path.exists(os.path.join(folder, f"{n:02}_1.led")): n += 1
        path = os.path.join(folder, f"{n:02}_1.led")
        if QMessageBox.question(s, "Confirm export", f"{s.ctl.currentText()} | drive {root} {v.name()} "
                f"({v.bytesTotal() / 1e9:.1f} GB)\n{len(counts)} ports, {sum(counts)} LEDs, {s.nframes()} frames\nWrite {path}?") != QMessageBox.Yes: return
        try: export_led(path, s.led_frames(), s.profile); s.statusBar().showMessage(f"Wrote {path}. Eject the card safely.")
        except Exception as ex: QMessageBox.critical(s, "Export", str(ex))
    def preview(s):
        p, _ = QFileDialog.getSaveFileName(s, "Client preview", "preview.mp4", "Video (*.mp4);;Image (*.png)")
        if not p: return
        if p.lower().endswith(".png"): return s.canvas.grab().save(p)
        import cv2, tempfile, shutil
        tmp = tempfile.mkdtemp(); keep = s.slider.value(); out = None
        for i in range(s.nframes()):
            s.slider.setValue(i); png = os.path.join(tmp, "f.png"); s.canvas.grab().save(png); img = cv2.imread(png)
            out = out or cv2.VideoWriter(os.path.join(tmp, "v.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), s.fps.value(), img.shape[1::-1])
            out.write(img)
        out.release(); shutil.move(os.path.join(tmp, "v.mp4"), p); shutil.rmtree(tmp); s.slider.setValue(keep)
