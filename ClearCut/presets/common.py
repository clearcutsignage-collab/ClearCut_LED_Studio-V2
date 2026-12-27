import numpy as np
def col(r, g, b): return np.array([r, g, b], float) / 255
def noise(x, t):
    x = x + t; i = np.floor(x); f = x - i
    h = lambda n: np.mod(np.sin(n * 127.1) * 43758.5453, 1)
    return h(i) + (h(i + 1) - h(i)) * f * f * (3 - 2 * f)
def fill(v, c): return np.clip(v, 0, 1)[:, None] * c
def hsv(h):
    return np.clip(np.abs(np.mod(h[:, None] * 6 + np.array([0, 4, 2]), 6) - 3) - 1, 0, 1)
def comet(t, u, color, rate=.35, tail=.18):
    return fill(1 - np.mod(t * rate - u, 1) / tail, color)
