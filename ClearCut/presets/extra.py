from .common import *
def drift(t, u, p): return fill((noise(u * 40, -t * 2) - .55) * 3, col(255, 80, 0))
def lava(t, u, p):
    h = noise(p[:, 0] * 6, t) * .7
    return fill((t / 3 - p[:, 0]) * 8, col(255, 40, 0)) * (1 - h)[:, None] + fill((t / 3 - p[:, 0]) * 8, col(255, 170, 0)) * h[:, None]
def sheen(t, u, p): return fill(.55 + .45 * np.exp(-((np.mod(p[:, 0] + p[:, 1] * .3 - t * .3, 1.8) - .2) / .12) ** 2), col(255, 175, 45))
def pastel(t, u, p): return .5 + .5 * hsv(np.mod(u + t * .05, 1))
def wipefill(t, u, p): return fill((t / 3 - np.abs(u - .5) * 2) * 30, col(255, 190, 70))
def dual(t, u, p): return np.maximum(comet(t, u, col(255, 50, 50)), comet(t, 1 - u, col(50, 120, 255)))
