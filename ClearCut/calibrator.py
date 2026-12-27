import json
import numpy as np
from exporter_t1000s import checksum
from PySide6.QtWidgets import *

def guess_strides(data, head, top=5):
    a = np.frombuffer(data[head:head + 200000], np.uint8)
    scores = [(float(np.mean(a[s:] == a[:-s])), s) for s in range(3, min(8193, len(a) // 2))]
    return [(s, round(v, 3)) for v, s in sorted(scores, key=lambda x: (-x[0], x[1]))[:top]]

def hexdump(d, n=2048):
    return "\n".join(f"{i:06X}  {d[i:i+16].hex(' ')}" for i in range(0, min(n, len(d)), 16))

class Calibrator(QDialog):
    def __init__(s, parent=None):
        super().__init__(parent); s.setWindowTitle("Reference .led Calibrator"); s.resize(700, 650)
        s.data, s.profile = b"", None
        v = QVBoxLayout(s); v.addWidget(QLabel("UNVERIFIED FORMAT: use a working LedEdit 2014 sample "
            "with a solid RED first frame and the same LED count."))
        form = QFormLayout(); s.f = {}
        for k, d in [("header", 0), ("stride", 0), ("slots", 1), ("count_offset", -1), ("count_size", 4)]:
            s.f[k] = QSpinBox(); s.f[k].setRange(-1 if k == "count_offset" else 0, 1000000); s.f[k].setValue(d); form.addRow(k, s.f[k])
        s.endian = QComboBox(); s.endian.addItems(["little", "big"]); form.addRow("endian", s.endian)
        s.sum = QComboBox(); s.sum.addItems(["none", "sum8", "xor8"]); form.addRow("trailing checksum", s.sum)
        v.addLayout(form); s.out = QPlainTextEdit(); s.out.setReadOnly(True)
        s.out.setStyleSheet("font-family:Consolas"); v.addWidget(s.out)
        for text, fn in [("Open sample", s.open), ("Guess stride", s.guess), ("Decode frame 0 and lock", s.lock), ("Save Manual/Draft Profile for Controller", s.draft)]:
            b = QPushButton(text); b.clicked.connect(fn); v.addWidget(b)

    def open(s):
        p, _ = QFileDialog.getOpenFileName(s, "Sample", "", "*.led")
        if p: s.data = open(p, "rb").read(); s.out.setPlainText(f"{len(s.data)} bytes\n" + hexdump(s.data))

    def guess(s):
        s.out.setPlainText(f"(stride, similarity): {guess_strides(s.data, s.f['header'].value())}\n\n" + hexdump(s.data))

    def draft(s):
        v = {k: w.value() for k, w in s.f.items()}; h = v.pop("header")
        v["slots"] = max(v["slots"], 1)
        s.profile = v | dict(header_hex=s.data[:h].ljust(h, b"\0").hex(), endian=s.endian.currentText(),
                             checksum=s.sum.currentText(), locked=False, status="draft")
        s.accept()

    def lock(s):
        v = {k: w.value() for k, w in s.f.items()}; h = v.pop("header")
        size = v["stride"] or 0
        if not s.data or size < 3 or v["slots"] < 1 or h >= len(s.data):
            return QMessageBox.warning(s, "Calibrator", "Load a sample and set header, stride and slots.")
        body = len(s.data) - h - (s.sum.currentText() != "none")
        if s.sum.currentText() != "none" and checksum(s.data[:-1], s.sum.currentText()) != s.data[-1]:
            return QMessageBox.warning(s, "Checksum", "The last byte does not match this checksum.")
        first = s.data[h:h + size]; step = v["slots"] * 3
        px = [first[i:i + 3].hex(" ") for i in range(0, min(len(first), step * 6), step)]
        msg = (f"Frames: {body/size}\nFirst pixels: {px}\n\nFor solid red: ff 00 00 = RGB, "
               "00 ff 00 = GRB or BRG. Set that order on each port.\nLock only if the frame count is a whole number and the pixels are right.")
        if QMessageBox.question(s, "Confirm", msg) == QMessageBox.Yes:
            s.profile = v | dict(header_hex=s.data[:h].hex(), endian=s.endian.currentText(), locked=True, status="calibrated", checksum=s.sum.currentText())
            p, _ = QFileDialog.getSaveFileName(s, "Save profile", "t1000s_profile.json", "*.json")
            if p: json.dump(s.profile, open(p, "w"))
            s.accept()
