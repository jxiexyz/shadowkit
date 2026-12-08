from math import sin
from .common import config
from functools import lru_cache


@lru_cache
def presets():
    return config("camera_presets")


def gate(s, u, depth, aspect, intensity):
    c = presets()
    motion = c["movement"][s["movement"]]
    ease = u * u * (3 - 2 * u)
    zoom_progress = ease if s["movement"] in ("slow_push", "reverse_focus") else u
    zoom = c["framing"][s["shot_type"]] * (
        s["scale_start"] + (s["scale_end"] - s["scale_start"]) * zoom_progress * intensity
    )
    width = min(1010, 900 / max(0.6, zoom))
    height = width / aspect
    if height > 565:
        height = 565 / max(1, zoom * 0.72)
        width = height * aspect
    x = 1080 * s["focus_x"] + motion["dx"] * (ease - 0.5) * 1080 * depth * intensity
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
        if s["action"] == "walk":
            x = 1080 * (0.32 + min(0.16, u * s["duration"] * 0.025))
        elif s["shot_type"] == "two_shot" and len(s["characters"]) > 1:
            x = 1080 * 0.56
        elif s["layout"] == "encounter" and len(s["characters"]) > 1:
            x = 1080 * (0.39 if u < 0.44 else 0.755)
        elif s["layout"] == "encounter" and len(s["characters"]) == 1:
            x = 1080 * s["focus_x"]
    if s["movement"] == "shake":
        x += 2 * sin(u * 73) * depth
    y = anchor + motion["dy"] * (ease - 0.5) * 608 * depth
    x = max(width / 2, min(1080 - width / 2, x))
    y = max(height / 2, min(608 - height / 2, y))
    return (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
