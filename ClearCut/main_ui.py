import sys, json
from PySide6.QtCore import Qt, QTimer, QPointF, QFileSystemWatcher
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import *
from dxf_loader import Port, load_dxf
from presets_library import PRESETS, COMBOS, clip, save_preset, load_preset
from effect_engine import Engine, chain
from exporter_t1000s import export_led, export_raw
from calibrator import Calibrator

KEYS = ["preset", "start", "duration", "speed", "brightness", "gamma", "offset", "media"]
ORDERS = ["RGB", "RBG", "GRB", "GBR", "BRG", "BGR"]

class Canvas(QWidget):
    def __init__(s, app): super().__init__(); s.app = app; s.setMinimumSize(600, 400)
    def paintEvent(s, _):
        a = s.app; g = QPainter(s); g.setRenderHint(QPainter.Antialiasing)
        g.fillRect(s.rect(), QColor("#111317"))
        pts = [p.coords() for p in a.ports]
        if not pts: return
        xs = [x for c in pts for x in c[:, 0]]; ys = [y for c in pts for y in c[:, 1]]
        x0, y0, y1 = min(xs), min(ys), max(ys)
        k = min((s.width() - 40) / max(max(xs) - x0, 1), (s.height() - 40) / max(y1 - y0, 1)) * getattr(s, "zoom", 1)
        for port, c, rgb in zip(a.ports, pts, a.engine.render(a.ports, a.tracks, a.mode.currentText(), a.t())):
            q = [QPointF(20 + (x - x0) * k, 20 + (y1 - y) * k) for x, y in c]
            if a.wiring.isChecked():
                g.setPen(QPen(QColor("#3a404a"), 1))
                for m, n in zip(q, q[1:]): g.drawLine(m, n)
                g.setPen(QColor("white")); g.drawText(q[0], f"  {port.name} IN ▶")
            g.setPen(QPen(QColor("#30343c"), 1))
            for pt, col in zip(q, rgb):
                g.setBrush(QColor(*map(int, col))); g.drawEllipse(pt, 4, 4)

class Main(QMainWindow):
    def __init__(s):
        super().__init__(); s.setWindowTitle("ClearCut LED Studio")
        s.engine, s.profile, s.frame = Engine(), None, 0
        root = QWidget(); s.setCentralWidget(root); v = QVBoxLayout(root); bar = QHBoxLayout(); v.addLayout(bar)
        for text, fn in [("Import DXF", s.dxf), ("Open", s.open), ("Save", s.save), ("Add clip", s.add),
                         ("Remove clip", s.remove), ("Video/Image", s.media), ("Save preset", s.spreset),
                         ("Load preset", s.lpreset), ("Calibrator", s.calibrate), ("Export .led", s.led), ("Export raw", s.raw)]:
            b = QPushButton(text); b.clicked.connect(fn); bar.addWidget(b)
        opt = QHBoxLayout(); v.addLayout(opt)
        s.mode = QComboBox(); s.mode.addItems(["Independent", "Synced Mirror", "Synced Wave"])
        s.combo = QComboBox(); s.combo.addItems(["Combo recipe…", *COMBOS]); s.combo.activated.connect(s.recipe)
        s.order = QComboBox(); s.order.addItems(ORDERS); s.order.textActivated.connect(s.all_order)
        s.fps = QSpinBox(); s.fps.setRange(1, 60); s.fps.setValue(30)
        s.length = QSpinBox(); s.length.setRange(1, 600); s.length.setValue(12)
        s.wiring = QCheckBox("Wiring"); s.wiring.setChecked(True)
        for label, w in [("Mode", s.mode), ("", s.combo), ("All RGBSeq", s.order), ("FPS", s.fps), ("Seconds", s.length), ("", s.wiring)]:
            opt.addWidget(QLabel(label)); opt.addWidget(w)
        s.canvas = Canvas(s); v.addWidget(s.canvas, 3)
        s.ptable = QTableWidget(0, 6); s.ptable.setHorizontalHeaderLabels(["Port", "LEDs", "Start", "End", "Reverse", "RGBSeq"])
        s.tabs = QTabWidget(); low = QSplitter(); low.addWidget(s.ptable); low.addWidget(s.tabs); v.addWidget(low, 2)
        t = QHBoxLayout(); v.addLayout(t); s.play = QPushButton("Play"); s.play.setCheckable(True)
        s.slider = QSlider(Qt.Horizontal); s.counter = QLabel()
        for w in (s.play, s.slider, s.counter): t.addWidget(w)
        s.slider.valueChanged.connect(s.seek)
        s.timer = QTimer(s); s.timer.timeout.connect(s.tick)
        s.play.toggled.connect(lambda on: s.timer.start(1000 // s.fps.value()) if on else s.timer.stop())
        for w in (s.fps, s.length): w.valueChanged.connect(s.limits)
        s.mode.currentIndexChanged.connect(s.canvas.update); s.wiring.toggled.connect(s.canvas.update)
        s.fps.valueChanged.connect(lambda f: s.timer.setInterval(1000 // f))
        s.watch = QFileSystemWatcher(s); s.watch.fileChanged.connect(lambda _: QTimer.singleShot(1000, s.reimport))
        s.source, s.pitch, s.auto = "", 0, {}
        up = QPushButton("Move port up"); up.clicked.connect(s.move_up); opt.addWidget(up)
        s.load([], []); s.limits(); s.statusBar().showMessage("Import a DXF to begin")

    def t(s): return s.frame / s.fps.value()
    def nframes(s): return s.fps.value() * s.length.value()
    def limits(s, *_): s.slider.setRange(0, s.nframes() - 1); s.seek(s.slider.value())
    def seek(s, f): s.frame = f; s.counter.setText(f"Frame {f + 1}/{s.nframes()}  {s.t():.2f}s"); s.canvas.update()
    def tick(s): s.slider.setValue((s.frame + 1) % s.nframes())

    def load(s, ports, tracks):
        s.ports = ports
        s.tracks = [[dict(c) for c in tracks[i]] if i < len(tracks) else [clip()] for i in range(len(ports))]
        s.refresh()

    def refresh(s):
        cur = s.tabs.currentIndex(); s.tabs.clear(); s.ptable.setRowCount(len(s.ports)); start = 0
        for r, p in enumerate(s.ports):
            s.ptable.setItem(r, 0, QTableWidgetItem(f"P{r+1} {p.name}"))
            n = QSpinBox(); n.setRange(1, 2048); n.setValue(p.count); n.setKeyboardTracking(False)
            n.valueChanged.connect(lambda val, p=p: (setattr(p, "count", val), QTimer.singleShot(0, s.refresh)))
            s.ptable.setCellWidget(r, 1, n)
            for c, val in ((2, start), (3, start + p.count - 1)): s.ptable.setItem(r, c, QTableWidgetItem(str(val)))
            start += p.count
            rv = QCheckBox(); rv.setChecked(p.reverse)
            rv.toggled.connect(lambda on, p=p: (setattr(p, "reverse", on), s.canvas.update())); s.ptable.setCellWidget(r, 4, rv)
            o = QComboBox(); o.addItems(ORDERS); o.setCurrentText(p.order)
            o.textActivated.connect(lambda val, p=p: setattr(p, "order", val)); s.ptable.setCellWidget(r, 5, o)
            tab = QTableWidget(len(s.tracks[r]), len(KEYS)); tab.setHorizontalHeaderLabels(KEYS)
            for i, c in enumerate(s.tracks[r]):
                pc = QComboBox(); pc.addItems(PRESETS); pc.setCurrentText(c["preset"])
                pc.textActivated.connect(lambda val, c=c: (c.update(preset=val, media=""), s.refresh()))
                tab.setCellWidget(i, 0, pc)
                for j, k in enumerate(KEYS[1:], 1): tab.setItem(i, j, QTableWidgetItem(str(c[k])))
            tab.itemChanged.connect(lambda it, r=r: s.edit(r, it))
            s.tabs.addTab(tab, f"Track P{r+1}")
        s.tabs.setCurrentIndex(max(cur, 0)); s.canvas.update()

    def edit(s, r, it):
        k = KEYS[it.column()]
        try: s.tracks[r][it.row()][k] = it.text() if k == "media" else max(float(it.text()), 0)
        except ValueError: pass
        s.canvas.update()

    def current(s):
        r = max(s.tabs.currentIndex(), 0); row = max(s.tabs.currentWidget().currentRow(), 0) if s.ports else 0
        return (s.tracks[r] if s.ports else []), row
    def add(s): s.current()[0].append(clip(start=s.t())); s.refresh()
    def remove(s):
        tr, i = s.current()
        if tr: tr.pop(min(i, len(tr) - 1)); s.refresh()
    def media(s):
        tr, i = s.current(); p, _ = QFileDialog.getOpenFileName(s, "Media", "", "Media (*.mp4 *.avi *.mov *.gif *.png *.jpg)")
        if p and tr: tr[min(i, len(tr) - 1)]["media"] = p; s.refresh()
    def spreset(s):
        tr, i = s.current(); p, _ = QFileDialog.getSaveFileName(s, "Preset", "", "*.cledpreset")
        if p and tr: save_preset(p, tr[min(i, len(tr) - 1)])
    def lpreset(s):
        tr, _ = s.current(); p, _ = QFileDialog.getOpenFileName(s, "Preset", "", "*.cledpreset")
        if p: tr.append(load_preset(p)); s.refresh()
    def recipe(s, i):
        if i: s.mode.setCurrentText("Independent"); s.load(s.ports, COMBOS[s.combo.itemText(i)])
    def all_order(s, o):
        for p in s.ports: p.order = o
        s.refresh()

    def dxf(s):
        p, _ = QFileDialog.getOpenFileName(s, "DXF", "", "*.dxf")
        if not p: return
        pitch, ok = QInputDialog.getDouble(s, "LED pitch", "LED spacing in drawing units:", s.pitch or 20, 0.001, 100000, 3)
        if not ok: return
        try: ports = load_dxf(p, pitch)
        except Exception as e: return QMessageBox.critical(s, "DXF", str(e))
        if s.watch.files(): s.watch.removePaths(s.watch.files())
        s.source, s.pitch, s.auto = p, pitch, {x.name: x.count for x in ports}
        s.watch.addPath(p); s.load(ports, s.tracks); s.report()
    def reimport(s):
        try: ports = load_dxf(s.source, s.pitch)
        except Exception as e: return s.statusBar().showMessage(f"Reload failed, keeping last layout: {e}")
        s.watch.addPath(s.source)  # CAD tools often replace the file on save
        old = {x.name: (i, x, s.tracks[i]) for i, x in enumerate(s.ports)}
        ports.sort(key=lambda x: old[x.name][0] if x.name in old else 8)
        auto, tracks = {x.name: x.count for x in ports}, []
        for x in ports:
            if x.name in old:
                _, prev, track = old[x.name]
                x.reverse, x.order = prev.reverse, prev.order
                if prev.count != s.auto.get(x.name): x.count = prev.count  # keep manual count
            tracks.append(old[x.name][2] if x.name in old else [clip()])
        s.ports, s.tracks, s.auto = ports, tracks, auto
        s.refresh(); s.report()
    def report(s):
        parts = [f"P{i+1} {p.name}: {p.count} LEDs ({'exact markers' if len(p.points) == p.count else 'from pitch or manual'})"
                 for i, p in enumerate(s.ports)]
        total = sum(p.count for p in s.ports)
        s.statusBar().showMessage(f"Total {total}{' (OVER 2048)' if total > 2048 else ''} | " + " | ".join(parts))
    def move_up(s):
        i = s.tabs.currentIndex()
        if i > 0:
            for x in (s.ports, s.tracks): x[i - 1], x[i] = x[i], x[i - 1]
            s.refresh(); s.tabs.setCurrentIndex(i - 1); s.report()
    def save(s):
        p, _ = QFileDialog.getSaveFileName(s, "Save", "", "*.cledproj")
        if p: json.dump(dict(ports=[vars(x) for x in s.ports], tracks=s.tracks, mode=s.mode.currentText(),
                             fps=s.fps.value(), length=s.length.value()), open(p, "w"))
    def open(s):
        p, _ = QFileDialog.getOpenFileName(s, "Open", "", "*.cledproj")
        if not p: return
        d = json.load(open(p)); s.mode.setCurrentText(d["mode"]); s.fps.setValue(d["fps"]); s.length.setValue(d["length"])
        if s.watch.files(): s.watch.removePaths(s.watch.files())
        s.load([Port(**x) for x in d["ports"]], d["tracks"])

    def frames(s):
        return [chain(s.ports, s.engine.render(s.ports, s.tracks, s.mode.currentText(), i / s.fps.value())) for i in range(s.nframes())]
    def calibrate(s):
        d = Calibrator(s)
        if d.exec(): s.profile = d.profile
    def led(s):
        if not s.ports: return
        if not s.profile:
            p, _ = QFileDialog.getOpenFileName(s, "Locked profile", "", "*.json")
            if p: s.profile = json.load(open(p))
        if not s.profile: return QMessageBox.warning(s, "Export", "Run the Calibrator first.")
        if sum(p.count for p in s.ports) > 2048: return QMessageBox.warning(s, "Export", "Over 2048 pixels.")
        p, _ = QFileDialog.getSaveFileName(s, "Export", "00_1.led", "*.led")
        if p:
            try: export_led(p, s.frames(), s.profile)
            except Exception as e: QMessageBox.critical(s, "Export", str(e))
    def raw(s):
        if not s.ports: return
        p, _ = QFileDialog.getSaveFileName(s, "Raw export base name", "clearcut")
        if p: export_raw(p, s.frames(), s.fps.value(), [x.order for x in s.ports])

if __name__ == "__main__":
    from studio import Studio
    app = QApplication(sys.argv); w = Studio(); w.resize(1200, 850); w.show(); sys.exit(app.exec())
