import numpy as np
from presets_library import PRESETS
from presets.library2 import solid

class Engine:
    def __init__(s): s.media = {}
    def _frame(s, path, t, trim=0, loop=True):
        import cv2
        if path not in s.media:
            img = cv2.imread(path) if path.lower().endswith((".png", ".jpg", ".jpeg")) else None  # GIFs stay animated
            s.media[path] = [img, None if img is not None else cv2.VideoCapture(path), -1]
        m = s.media[path]; img, cap, last = m
        if cap is None: return img
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
        k = int(max(t, 0) * (cap.get(cv2.CAP_PROP_FPS) or 30))
        first = min(int(trim), n - 1)
        want = first + k % (n - first) if loop else min(first + k, n - 1)
        if want != last:
            if want != last + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            ok, new = cap.read()
            if ok: m[0], m[2] = new, want
        return m[0]

    def render(s, ports, tracks, mode, t):
        """Returns one uint8 (count,3) logical-RGB array per port."""
        total, done, out = sum(p.count for p in ports), 0, []
        every = np.concatenate([p.coords() for p in ports]) if ports else None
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
                uu, qq = (u[::-1], 1 - q) if c.get("direction") == "Reverse" else (u, q)
                if c["media"]:
                    img = s._frame(c["media"], lt, c.get("trim", 0), c.get("loop", True))
                    if img is None: continue
                    h, w = img.shape[:2]
                    how = c.get("map", "Port-Local UV")
                    m, inside = qq, np.ones(port.count, bool)
                    if how in ("Fit to Layout XY", "Stretch to Fill"):
                        lo2, span = every.min(0), np.maximum(np.ptp(every, axis=0), 1e-9)
                        m = (xy - lo2) / span
                        if how == "Fit to Layout XY":  # keep the video's aspect; black outside it
                            scale = min(span[0] / w, span[1] / h)
                            m = (xy - lo2 - (span - np.array([w, h]) * scale) / 2) / (np.array([w, h]) * scale)
                        m[:, 1] = 1 - m[:, 1]
                        if c.get("direction") == "Reverse": m = 1 - m
                        inside = ((m >= -1e-6) & (m <= 1 + 1e-6)).all(1)
                    elif how == "Along-Wire Strip":
                        m = np.stack([uu, np.full(port.count, .5)], 1)
                    px = (np.clip(m, 0, 1) * [w - 1, h - 1]).astype(int)
                    v = img[px[:, 1], px[:, 0], 2::-1] / 255 * inside[:, None]
                else:
                    g = (xy - every.min(0)) / np.maximum(np.ptp(every, axis=0), 1e-9)  # whole sign, so ports stay aligned
                    g[:, 1] = 1 - g[:, 1]
                    if c.get("direction") == "Reverse": g = 1 - g
                    v = solid(lt, uu, g, c) if c["preset"] == "Custom Solid" else PRESETS[c["preset"]](lt, uu, qq)
                a = c.get("opacity", 1.0)
                rgb = rgb * (1 - a) + np.clip(v, 0, 1) ** c["gamma"] * c["brightness"] * a
            out.append((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8))
        return out

def chain(ports, frames):
    """Single data line: ports in series, each reordered to its own colour order."""
    return np.concatenate([f[:, ["RGB".index(c) for c in p.order]] for p, f in zip(ports, frames)])
