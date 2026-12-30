"""The building in numbers: outlines, levels, the apartment. Shared by the building, the interior and the camera."""
import numpy as np
AX, Y0, Y1, RF, RB = 17.0, -8.5, 8.0, 6.5, 2.5        # half width, front, back, front and back corner radii of the glass line
H = 3.6; CEIL = 3.10; LEVELS = [round(4.6 + H * i, 3) for i in range(10)]; ROOF = LEVELS[-1] + H   # floor heights above the court
APT = 6; ZA = LEVELS[APT]                               # the apartment that is visited

def rrect(ax=AX, y0=Y0, y1=Y1, rf=RF, rb=RB, step=.15, inset=0.0):
    """The rounded outline, counter-clockwise from the front left: points, outward normals, running length."""
    ax, y0, y1, rf, rb = ax - inset, y0 + inset, y1 - inset, max(rf - inset, .3), max(rb - inset, .3); P, Nn = [], []
    def line(a, b, n):
        k = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for t in np.linspace(0, 1, k, endpoint=False): P.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); Nn.append(n)
    def arc(c, r, a0, a1):
        for t in np.linspace(a0, a1, max(6, int(abs(a1 - a0) * r / step)), endpoint=False): P.append((c[0] + r * np.cos(t), c[1] + r * np.sin(t))); Nn.append((np.cos(t), np.sin(t)))
    h = np.pi / 2
    line((-ax + rf, y0), (ax - rf, y0), (0, -1)); arc((ax - rf, y0 + rf), rf, -h, 0); line((ax, y0 + rf), (ax, y1 - rb), (1, 0)); arc((ax - rb, y1 - rb), rb, 0, h)
    line((ax - rb, y1), (-ax + rb, y1), (0, 1)); arc((-ax + rb, y1 - rb), rb, h, 2 * h); line((-ax, y1 - rb), (-ax, y0 + rf), (-1, 0)); arc((-ax + rf, y0 + rf), rf, 2 * h, 3 * h)
    P, Nn = np.array(P), np.array(Nn); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return P, Nn, s

PH = [0.0, 2.2, 4.1, 6.0, 1.3]                          # each floor's wave starts elsewhere
def edge(k, extra=0.0, step=.15):
    """The outer edge of floor k: the outline pushed out by a slow wave, so no two terraces are alike."""
    P, n, s = rrect(step=step); f, sd, b = np.clip(-n[:, 1], 0, 1), np.abs(n[:, 0]), np.clip(n[:, 1], 0, 1); ph = PH[k % 5]
    d = 2.75 * f ** 1.2 + 1.75 * sd ** 1.4 + .55 * b + (f + .45 * sd) * (.62 * np.sin(P[:, 0] * 2 * np.pi / 19 + ph) + .30 * np.sin(P[:, 0] * 2 * np.pi / 8.7 + 1.7 * ph + P[:, 1] * .35)) + extra
    E = P + n * d[:, None]
    for _ in range(3): E = (np.roll(E, 1, 0) + 2 * E + np.roll(E, -1, 0)) / 4
    t = np.roll(E, -1, 0) - np.roll(E, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); return E, np.stack([t[:, 1], -t[:, 0]], 1), P, n, s

def bays(inset=0.0, w=1.9):
    """Window bays along the glass line: (start, end, middle, outward normal, side)."""
    ax, y0, y1, rf, rb = AX - inset, Y0 + inset, Y1 - inset, RF - inset, RB; h = np.pi / 2; pts = []
    def line(a, b, side):
        k = max(1, round(np.hypot(b[0] - a[0], b[1] - a[1]) / w)); q = [tuple(np.add(a, np.subtract(b, a) * t)) for t in np.linspace(0, 1, k + 1)]; pts.extend((q[i], q[i + 1], side) for i in range(k))
    def arc(c, r, a0, side):
        k = max(2, round(h * r / (w * .9))); q = [(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in np.linspace(a0, a0 + h, k + 1)]; pts.extend((q[i], q[i + 1], side) for i in range(k))
    line((-ax + rf, y0), (ax - rf, y0), 'front'); arc((ax - rf, y0 + rf), rf, -h, 'fr'); line((ax, y0 + rf), (ax, y1 - rb), 'right'); arc((ax - rb, y1 - rb), rb, 0, 'br')
    line((ax - rb, y1), (-ax + rb, y1), 'back'); arc((-ax + rb, y1 - rb), rb, h, 'bl'); line((-ax, y1 - rb), (-ax, y0 + rf), 'left'); arc((-ax + rf, y0 + rf), rf, 2 * h, 'fl')
    out = []
    for a, b, side in pts:
        t = np.subtract(b, a); L = np.hypot(*t); t = t / L; out.append(dict(a=np.array(a), b=np.array(b), m=(np.array(a) + b) / 2, n=np.array((t[1], -t[0])), t=t, L=L, side=side))
    return out
