from math import sin, pi


def pose(action, t, strength=1):
    wave = sin(2 * pi * t / 0.96) * strength
    half = sin(pi * t) * strength
    slow = sin(2 * pi * t / 2.4) * strength
    p = dict(leg=0, knee=0, arm=0, elbow=10, head=0, lean=0, drop=0, stretch=1, alpha=1)
    if action in ("walk", "run", "backstep"):
        stride = 40 if action == "run" else (16 if action == "backstep" else 22)
        p.update(
            leg=wave * stride * (-1 if action == "backstep" else 1),
            arm=-wave * (28 if action == "run" else 19),
            knee=12 * abs(wave),
            lean=5 if action == "run" else (-2 if action == "backstep" else 1.5),
            drop=2.2 * abs(wave),
        )
    elif action in ("sit", "kneel"):
        p.update(leg=68, knee=-80, drop=19)
    elif action == "sit_shock":
        p.update(
            leg=76,
            knee=-62,
            drop=30,
            lean=-10 + slow * 1.2,
            arm=-42 + slow * 3,
            elbow=-28,
            head=-6,
        )
    elif action == "sweep":
        stroke = sin(2 * pi * t / 1.15) * strength
        p.update(
            arm=-46 + stroke * 22,
            elbow=-20 - stroke * 8,
            lean=8 + stroke * 2.5,
            head=3,
        )
    elif action == "pull_cloth":
        u = min(1.0, max(0.0, t / 1.4))
        pull = u * u * (3 - 2 * u) * strength
        p.update(
            arm=-58 + pull * 30,
            elbow=-14 - pull * 28,
            lean=9 - pull * 13,
            head=-2 * pull,
        )
    elif action == "peek":
        p.update(
            lean=7 + slow * 1.4,
            head=6 + slow * 2.5,
            arm=-16,
            elbow=-32,
        )
    elif action == "talk_gesture":
        cadence = sin(2 * pi * t / 1.35) * strength
        p.update(
            arm=-34 + cadence * 11,
            elbow=-36 - cadence * 9,
            head=slow * 3.5,
            lean=2 + slow * 0.8,
        )
    elif action in ("point", "reach", "open_door", "close_door"):
        p.update(arm=-50 + half * 5, elbow=-22, lean=7)
    elif action in ("turn_head", "look_back", "head_tilt", "fear"):
        p.update(
            head=half * (9 if action == "head_tilt" else 5), lean=-4, arm=-18, elbow=-27
        )
    elif action == "fall":
        p.update(lean=min(78, t * 75), drop=min(22, t * 20))
    elif action in ("idle", "cloth"):
        p.update(arm=slow * 2.2, lean=slow * 1.1, head=slow * 0.8)
    elif action in ("apparition", "reveal", "disappear"):
        p["alpha"] = max(0, min(1, t / 2 if action != "disappear" else 1 - t / 2))
    elif action == "absence":
        p["alpha"] = 0
    elif action in ("stretch", "transform"):
        p["stretch"] = 1 + 0.12 * half
    return p
