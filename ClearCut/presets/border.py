from .common import *
def chase(t, u, p): return comet(t, u, col(255, 180, 40))
def wipe(t, u, p): return fill((t / 3 - u) * 40, col(255, 235, 200))
def strobe(t, u, p):
    on = int(t * 10) % 2 == 0
    c = col(255, 0, 0) if int(t * 2) % 2 == 0 else col(0, 0, 255)
    return fill(np.full(len(u), float(on)), c)
def rainbow(t, u, p): return hsv(np.mod(u * 2 - t * .3, 1))
def meteor(t, u, p): return comet(t, u, col(150, 200, 255), .5, .35) * (.3 + .7 * noise(u * 90, t * 12))[:, None]
def dual_wave(t, u, p): return fill(.5 + .5 * np.sin(np.abs(u - .5) * 30 - t * 4), col(255, 200, 80))
