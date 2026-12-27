from .common import *
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
def solid(t, u, p, c):
    a, b = rgb(c.get("color", "#FFA519")), rgb(c.get("color2", "#FFBE78"))
    mode = c.get("solid_mode", "Static Solid")
    if mode == "Dual-Color Split": return np.where((p[:, 0] < .5)[:, None], a, b)
    k = {"Breathe": .55 - .45 * np.cos(t * 2), "Slow Pulse": .6 - .4 * np.cos(t * .8),
         "Strobe": float(int(t * 8) % 2 == 0)}.get(mode, 1)
    return np.ones((len(u), 1)) * a * k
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
