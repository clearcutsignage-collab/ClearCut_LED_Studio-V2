from .common import *
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
def solid(t, u, p, c):
    """p = layout coordinates (x right, y down, 0..1); u = wiring order."""
    a, b = rgb(c.get("color", "#FFA519")), rgb(c.get("color2", "#FFBE78"))
    style, move = c.get("solid_mode", "Scroll Chase"), c.get("move", "Right")
    x, y = p[:, 0], p[:, 1]
    k = {"Up": 1 - y, "Down": y, "Left": 1 - x, "Right": x, "Diagonal": (x + 1 - y) / 2,
         "Radial": np.clip(np.hypot(x - .5, y - .5) / .71, 0, 1), "Along Wire": u}[move]
    w, gap = c.get("width", .4), max(c.get("spacing", .5), .05)
    ph = np.mod((k - .4 * t) / gap, 1)
    one = np.ones(len(u))
    if style == "Scroll Chase": v = (ph < w) * 1.0
    elif style == "Wave Sweep": v = (.5 + .5 * np.cos(6.2832 * ph)) ** (.5 / max(w, .05))
    elif style == "Comet Band": v = np.clip(1 - np.mod((.4 * t - k) / gap, 1) / max(w, .05), 0, 1)
    elif style == "Breathe": v = one * (.55 - .45 * np.cos(t * 2))
    elif style == "Slow Pulse": v = one * (.6 - .4 * np.cos(t * .8))
    elif style == "Strobe": v = one * (int(t * 8) % 2 == 0)
    else: v = one
    base = np.where((x < .5)[:, None], a, b) if style == "Dual-Color Split" else one[:, None] * a
    kind, glow = c.get("transition", "None"), 0
    if kind != "None":  # swap between the two colours every 4 s, the change taking 1 s
        old, new = (a, b) if int(t // 4) % 2 else (b, a)
        q = min(np.mod(t, 4), 1)
        if kind == "Cut": m = one
        elif kind == "Crossfade": m = one * q
        elif kind == "Slide":
            m = (k < q) * 1.0
            if q < 1: v = v * (np.abs(k - q) > .06)
        else:
            m = np.clip((q * 1.2 - k) * 8, 0, 1)
            if kind == "Glow Reveal" and q < 1: glow = np.exp(-((k - q * 1.2) / .08) ** 2)[:, None] * .8
        base = old * (1 - m[:, None]) + new * m[:, None]
    return np.clip(base * v[:, None] + glow, 0, 1)
W, C = col(255, 180, 100), col(130, 210, 255)
def all_(u, v): return fill(v * np.ones(len(u)), W)
EXTRA = {
 "Custom Solid": lambda t, u, p: solid(t, u, p, {}),
 "Warm Breathe": lambda t, u, p: all_(u, .55 - .45 * np.cos(t * 1.8)),
 "Cool Breathe": lambda t, u, p: fill((.55 - .45 * np.cos(t * 1.8)) * np.ones(len(u)), C),
 "Simple Chase": lambda t, u, p: fill((np.mod(u * 8 - t * 2, 1) < .4) * 1.0, W),
 "Left Wipe": lambda t, u, p: fill((np.mod(t / 3, 1) * 1.2 - (1 - p[:, 0])) * 20, W),
 "Right Wipe": lambda t, u, p: fill((np.mod(t / 3, 1) * 1.2 - p[:, 0]) * 20, W),
 "Center Zoom": lambda t, u, p: fill((np.mod(t / 2.5, 1) * .8 - np.hypot(p[:, 0] - .5, p[:, 1] - .5)) * 15, W),
 "Rainbow Cycle": lambda t, u, p: hsv(np.full(len(u), np.mod(t * .15, 1))),
 "Dual-Color Blink": lambda t, u, p: np.ones((len(u), 1)) * (W if int(t * 2) % 2 else C),
 "Soft Dimmer": lambda t, u, p: all_(u, .2 + .8 * abs(np.mod(t / 6, 1) * 2 - 1)),
 "Curtain Reveal": lambda t, u, p: fill((np.mod(t / 4, 1) * .65 - np.abs(p[:, 0] - .5)) * 15, col(255, 160, 40))}
BASIC_NAMES = set(EXTRA) - {"Curtain Reveal"} | {"Up Scroll", "Down Scroll", "Crossfade", "Hard Cut"}
