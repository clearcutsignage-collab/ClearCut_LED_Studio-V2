from .common import *
TAU = 6.2832
def saw(x): return np.mod(x, 1)
def band(x, w=.25): return np.clip(1 - np.abs(saw(x) - .5) / w, 0, 1)
def radius(p): return np.clip(np.hypot(p[:, 0] - .5, p[:, 1] - .5) / .71, 0, 1)
GOLD, WHITE = col(255, 165, 25), col(255, 190, 120)
COLORS = {"Pure Gold": GOLD, "Warm White": WHITE, "Ice Cyan": col(120, 235, 255), "Crimson": col(220, 10, 40),
          "Emerald": col(0, 200, 90), "Royal Blue": col(30, 60, 255), "Amber": col(255, 110, 0), "Magenta": col(255, 0, 180)}
LEVELS = {"Solid": lambda t, u: 1, "Breathe": lambda t, u: .55 - .45 * np.cos(t * 2),
          "Strobe": lambda t, u: float(int(t * 8) % 2 == 0), "Pulse": lambda t, u: np.exp(-4 * saw(t)),
          "Flicker": lambda t, u: .4 + .6 * noise(u * 40, t * 10)}
SOLID = {f"{c} {m}": (lambda t, u, p, v=v, f=f: fill(f(t, u) * np.ones(len(u)), v))
         for c, v in COLORS.items() for m, f in LEVELS.items()}
def moving(key): return lambda t, u, p: fill(band(key(p[:, 0], p[:, 1]) - t * .4), GOLD)
MOTION = {n: moving(k) for n, k in {
    "Up Scroll": lambda x, y: 1 - y, "Down Scroll": lambda x, y: y, "Left Sweep": lambda x, y: -x,
    "Right Sweep": lambda x, y: x, "Diagonal Sweep": lambda x, y: x - y, "Diagonal Rain": lambda x, y: (x + y) * 3,
    "Vertical Curtain": lambda x, y: np.abs(x - .5), "Horizontal Split": lambda x, y: np.abs(y - .5),
    "Venetian Columns": lambda x, y: x * 5}.items()}
MOTION["Reverse Lift"] = lambda t, u, p: fill((1 - p[:, 1] - 1 + saw(t / 3) * 1.2) * 8, WHITE)
def letters(p):  # groups separated by horizontal gaps
    o = np.argsort(p[:, 0]); g = np.zeros(len(o), int)
    g[o] = np.concatenate([[0], np.cumsum(np.diff(p[o, 0]) > .04)])
    return g
def pop(t, u, p):
    g = letters(p); return fill(((t * 2) % (g.max() + 3) - g).astype(float), GOLD)
ZOOM = {"Center Zoom Out": lambda t, u, p: fill(band(radius(p) - t * .5), GOLD),
        "Edge Zoom In": lambda t, u, p: fill(band(radius(p) + t * .5), WHITE),
        "Letter-by-Letter Pop": pop,
        "Breathing Scale": lambda t, u, p: fill((.6 - .4 * np.cos(t * 2) - radius(p)) * 8, GOLD),
        "Spotlight Expand": lambda t, u, p: fill((saw(t / 3) * 1.2 - radius(p)) * 8, WHITE),
        "Ring Pulse": lambda t, u, p: fill(band(radius(p) * 3 - t, .2), col(120, 235, 255))}
def two(mask):  # white replaces gold, then gold replaces white
    def f(t, u, p):
        k, a = int(t / 3) % 2, np.clip(mask(saw(t / 3) * 1.25, u, p), 0, 1)[:, None]
        x, y = (GOLD, WHITE) if k == 0 else (WHITE, GOLD)
        return x * (1 - a) + y * a
    return f
def rnd(u): return saw(np.sin(u * 917.3) * 43758.5)
TRANS = {n: two(m) for n, m in {
    "Crossfade": lambda q, u, p: np.full(len(u), q), "Hard Cut": lambda q, u, p: np.full(len(u), float(q > .6)),
    "Edge-to-Center Wipe": lambda q, u, p: (q - 1 + radius(p)) * 10 + .5,
    "Center-to-Edge Wipe": lambda q, u, p: (q - radius(p)) * 10, "Chase Reveal": lambda q, u, p: (q - u) * 30,
    "Dissolve Sparkle": lambda q, u, p: (q - rnd(u)) * 20,
    "Shutter Wipe": lambda q, u, p: (q - saw(p[:, 0] * 6)) * 10,
    "Blinds Wipe": lambda q, u, p: (q - saw(p[:, 1] * 5)) * 10,
    "Diagonal Wipe": lambda q, u, p: (q - (p[:, 0] + p[:, 1]) / 2) * 10,
    "Checker Flip": lambda q, u, p: q * 2 - (np.floor(p[:, 0] * 8) + np.floor(p[:, 1] * 4)) % 2}.items()}
INDOOR = {"Velvet Sheen": lambda t, u, p: fill(.4 + .6 * band(p[:, 0] * .5 - t * .15), col(200, 20, 90)),
          "Aurora Mist": lambda t, u, p: hsv(.4 + .25 * noise(p[:, 0] * 3, t * .4)) * (.3 + .7 * noise(p[:, 1] * 4, t * .6))[:, None],
          "Soft Lounge Wave": lambda t, u, p: fill(.55 + .35 * np.sin(p[:, 0] * TAU - t), col(255, 130, 90))}
GROUPS = {"Solid Colours": SOLID, "Directional Motion": MOTION, "Zoom & Focus": ZOOM,
          "Transitions & Wipes": TRANS, "Indoor Extras": INDOOR}
