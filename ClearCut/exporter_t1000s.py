"""WARNING: the T-1000S .led layout is NOT verified here. Export needs a locked calibration profile."""
import json
import numpy as np

def pack_frame(rgb, pr):
    if rgb.ndim == 3: slots = rgb  # T-8000: one column per port
    else:
        slots = np.zeros((len(rgb), pr["slots"], 3), np.uint8); slots[:, 0] = rgb
    b = slots.tobytes()
    if pr["stride"]:
        if len(b) > pr["stride"]: raise ValueError("Frame is larger than the calibrated stride")
        b = b.ljust(pr["stride"], b"\0")
    return b

def checksum(data, kind):
    a = np.frombuffer(data, np.uint8)
    return int(a.sum(dtype=np.uint64)) & 255 if kind == "sum8" else int(np.bitwise_xor.reduce(a)) if len(a) else 0

def export_led(path, frames, pr, unverified=False):
    if not (pr.get("locked") or unverified): raise ValueError("Calibrate and lock a profile first (Calibrator).")
    head = bytearray.fromhex(pr["header_hex"])
    if pr["count_offset"] >= 0:
        o, n = pr["count_offset"], pr["count_size"]
        if o + n > len(head): raise ValueError("Frame-count field is outside the header")
        head[o:o + n] = len(frames).to_bytes(n, pr["endian"])
    with open(path, "wb") as f:
        f.write(head)
        for fr in frames: f.write(pack_frame(fr, pr))
    kind = pr.get("checksum", "none")
    if kind != "none":
        data = open(path, "rb").read()
        with open(path, "ab") as f: f.write(bytes([checksum(data, kind)]))

def export_raw(path, frames, fps, order_note):
    """Fallback: .bin + .json manifest + .png (rows = frames, columns = LEDs)."""
    import cv2
    a = np.stack(frames)
    a.tofile(path + ".bin")
    json.dump(dict(fps=fps, frames=len(a), leds=a.shape[1], orders=order_note), open(path + ".json", "w"))
    cv2.imwrite(path + ".png", a[:, :, ::-1])  # PNG colours are true only for RGB order
