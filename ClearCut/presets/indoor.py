from .common import *
def breathe(t, u, p): return fill(.55 - .4 * np.cos(t * 1.6) + 0 * u, col(255, 170, 90))
def aurora(t, u, p): return hsv(.45 + .2 * np.sin(u * 5 + t * .7)) * (.4 + .6 * noise(u * 8, t))[:, None]
def velvet(t, u, p): return fill(.25 + .75 * np.exp(-((np.mod(p[:, 0] - t * .25, 1.4) - .2) / .15) ** 2), col(255, 165, 30))
def neon(t, u, p):
    w = (.5 + .5 * np.sin(u * 12 - t * 2))[:, None]
    return w * col(255, 0, 140) + (1 - w) * col(0, 180, 255)
def candle(t, u, p): return fill(.45 + .55 * noise(u * 9, t * 5), col(255, 130, 35))
