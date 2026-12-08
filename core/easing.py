"""Easing helpers shared by the kelir renderer and silhouette rigs."""

from math import cos, pi


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def smoothstep(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ease_in_out(u):
    """Cubic ease-in-out (CSS ease-in-out shaped)."""
    u = clamp(u)
    return 4 * u * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def ease_in(u, power=2.6):
    return clamp(u) ** power


def ease_out(u, power=2.0):
    return 1 - (1 - clamp(u)) ** power


def sine_in_out(u):
    return 0.5 - 0.5 * cos(pi * clamp(u))


def cubic_bezier(x1, y1, x2, y2):
    """Return f(u) for a CSS-style cubic-bezier(x1, y1, x2, y2) timing curve."""

    def sample(a, b, t):
        return 3 * a * (1 - t) ** 2 * t + 3 * b * (1 - t) * t * t + t ** 3

    def f(u):
        u = clamp(u)
        lo, hi = 0.0, 1.0
        for _ in range(28):
            mid = (lo + hi) / 2
            if sample(x1, x2, mid) < u:
                lo = mid
            else:
                hi = mid
        return sample(y1, y2, (lo + hi) / 2)

    return f


EASES = {
    "linear": lambda u: clamp(u),
    "smooth": smoothstep,
    "ease_in_out": ease_in_out,
    "ease_in": ease_in,
    "ease_out": ease_out,
    "sine": sine_in_out,
}


def get(name):
    return EASES.get(name or "ease_in_out", ease_in_out)


def keyframes(points, t, ease="ease_in_out"):
    """Interpolate [[time, value], ...] (value may be a number or list) with easing per segment."""
    if not points:
        return None
    pts = sorted(points, key=lambda p: p[0])
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    fn = get(ease)
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            k = fn((t - t0) / max(1e-9, t1 - t0))
            if isinstance(v0, (list, tuple)):
                return [a + (b - a) * k for a, b in zip(v0, v1)]
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def value_noise(seed, t):
    """Smooth 1D noise in [0, 1], used for lamp flicker."""
    import random

    i = int(t // 1)
    f = t - i

    def r(n):
        return random.Random(seed * 1000003 + n).random()

    return r(i) + (r(i + 1) - r(i)) * smoothstep(f)
