import numpy as np
from presets_library import PRESETS

class Engine:
    def __init__(s): s.media = {}
    def _frame(s, path, t):
        import cv2
        if path not in s.media:
            img = cv2.imread(path)
            s.media[path] = [img, None if img is not None else cv2.VideoCapture(path), -1]
        m = s.media[path]; img, cap, last = m
        if cap is None: return img
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        want = int(t * (cap.get(cv2.CAP_PROP_FPS) or 30)) % n
        if want != last:
            if want != last + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            ok, new = cap.read()
            if ok: m[0], m[2] = new, want
        return m[0]

    def render(s, ports, tracks, mode, t):
        """Returns one uint8 (count,3) logical-RGB array per port."""
        total, done, out = sum(p.count for p in ports), 0, []
        for n, port in enumerate(ports):
            xy = port.coords(); lo = xy.min(0)
            q = (xy - lo) / np.maximum(np.ptp(xy, axis=0), 1e-9); q[:, 1] = 1 - q[:, 1]
            u = np.arange(port.count) / port.count
            if mode == "Synced Wave": u = (done + np.arange(port.count)) / total
            done += port.count
            rgb = np.zeros((port.count, 3))
            for c in tracks[n if mode == "Independent" else 0]:
                local = t - c["start"]
                if local < 0 or (c["duration"] and local >= c["duration"]): continue
                lt = local * c["speed"] + c["offset"]
                if c["media"]:
                    img = s._frame(c["media"], lt)
                    if img is None: continue
                    h, w = img.shape[:2]
                    px = (q * [w - 1, h - 1]).astype(int)
                    v = img[px[:, 1], px[:, 0], 2::-1] / 255
                else:
                    v = PRESETS[c["preset"]](lt, u, q)
                rgb = np.clip(v, 0, 1) ** c["gamma"] * c["brightness"]
            out.append((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8))
        return out

def chain(ports, frames):
    """Single data line: ports in series, each reordered to its own colour order."""
    return np.concatenate([f[:, ["RGB".index(c) for c in p.order]] for p, f in zip(ports, frames)])
