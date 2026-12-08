from math import sin, pi


def pose(action, t, strength=1):
    wave = sin(2 * pi * t / 0.96) * strength
    half = sin(pi * t) * strength
    p = dict(leg=0, knee=0, arm=0, elbow=10, head=0, lean=0, drop=0, stretch=1, alpha=1)
    if action in ("walk", "run", "backstep"):
        p.update(
            leg=wave * (22 if action != "run" else 40),
            arm=-wave * 19,
            knee=12 * abs(wave),
            lean=4 if action == "run" else 0,
        )
    elif action in ("sit", "kneel"):
        p.update(leg=68, knee=-80, drop=19)
    elif action in ("sweep", "point", "reach", "open_door", "close_door"):
        p.update(arm=-50 + half * (18 if action == "sweep" else 5), elbow=-22, lean=7)
    elif action in ("turn_head", "look_back", "head_tilt", "fear"):
        p.update(
            head=half * (9 if action == "head_tilt" else 5), lean=-4, arm=-18, elbow=-27
        )
    elif action == "fall":
        p.update(lean=min(78, t * 75), drop=min(22, t * 20))
    elif action in ("idle", "cloth"):
        p.update(arm=half * 2, lean=half)
    elif action in ("apparition", "reveal", "disappear"):
        p["alpha"] = max(0, min(1, t / 2 if action != "disappear" else 1 - t / 2))
    elif action == "absence":
        p["alpha"] = 0
    elif action in ("stretch", "transform"):
        p["stretch"] = 1 + 0.12 * half
    return p
