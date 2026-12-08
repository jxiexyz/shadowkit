from math import sin
from .common import config
from functools import lru_cache


@lru_cache
def presets():
    return config("camera_presets")


def gate(s, u, depth, aspect, intensity, accent=0):
    c = presets()
    motion = c["movement"][s["movement"]]
    ease = u * u * (3 - 2 * u)
    zoom_progress = ease if s["movement"] in ("slow_push", "reverse_focus") else u
    zoom = c["framing"][s["shot_type"]] * (
        s["scale_start"] + (s["scale_end"] - s["scale_start"]) * zoom_progress * intensity
    )
    # Fit the gate first, then zoom it. Clamping after zoom used to erase
    # nearly the entire dolly on portrait wide shots.
    zoom *= 1 + accent * intensity * 0.09
    height = min(608, 1080 / aspect, min(520, 900 / aspect) / max(0.6, zoom))
    width = height * aspect
    x = 1080 * s["focus_x"]
    anchor = {
        "lantern": 419,
        "reaction": 348,
        "omen": 387,
        "empty": 383,
        "aftermath": 399,
        "host_outro": 356,
        "teaser": 350,
    }.get(s["layout"], 340)
    if s["shot_type"] == "low_insert":
        anchor = 468
    elif s["shot_type"] == "doorway_frame":
        anchor = 358
    elif s["shot_type"] == "two_shot":
        anchor = 368
    if aspect < 1.1:
        if s["action"] == "walk" and s['movement'] == 'track':
            x = 1080 * (0.32 + min(0.16, u * s["duration"] * 0.025))
        elif s["shot_type"] == "two_shot" and len(s["characters"]) > 1:
            x = 1080 * 0.56
        elif s["layout"] == "encounter" and len(s["characters"]) > 1 and s['movement'] != 'static':
            reveal = max(0, min(1, (u - 0.30) / 0.42))
            a, b = s.get('actor_x', 0.39), s.get('entity_x', 0.755)
            x = 1080 * (a + (b - a) * reveal ** 2 * (3 - 2 * reveal))
        elif s["layout"] == "encounter" and len(s["characters"]) == 1:
            x = 1080 * s["focus_x"]
    if s["movement"] == "shake":
        x += 2 * sin(u * 73) * depth * intensity
    x += motion['dx'] * (ease - 0.5) * 1080 * depth * intensity
    y = anchor + motion["dy"] * (ease - 0.5) * 608 * depth * intensity
    x = max(width / 2, min(1080 - width / 2, x))
    y = max(height / 2, min(608 - height / 2, y))
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
