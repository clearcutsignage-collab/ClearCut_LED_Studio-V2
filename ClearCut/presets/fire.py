from .common import *
def _fire(h):
    return np.clip(np.stack([h * 2, h * 1.3 - .35, h - .8], 1), 0, 1)
def flicker(t, u, p):
    return _fire((noise(u * 37, t * 7) * .6 + noise(u * 11, -t * 3) * .5) * (1.15 - .45 * p[:, 1]))
def forge(t, u, p):
    return fill(.55 + .35 * np.sin(t * 2 + u * 6) + .15 * noise(u * 20, t * 3), col(255, 80, 5))
def embers(t, u, p):
    return np.clip(comet(t, np.mod(u * 4, 1), col(255, 90, 0), .7, .35) * (.4 + noise(u * 50, t * 9))[:, None], 0, 1)
