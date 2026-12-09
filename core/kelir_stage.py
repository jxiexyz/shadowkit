"""Kelir-malam renderer: flat 2D silhouette shadow theatre in a letterboxed frame.

Back -> front: radial sepia sky, hazy far plane (palms, wires), hazy mid plane
(house row), back fog (scrolling right -> left), foreground set (porch house,
stump, ground strip), rigged silhouette actors, thin front fog, practical lamp
bloom with flicker, vignette, film grain, letterbox bars, subtitles, watermark.

World units: x in picture widths, y in picture heights (0 = top of the picture
area, 1 = bottom) at zoom 1. A shot may carry a ``kelir`` block (see
docs/kelir_style.md) that scripts actors, camera keyframes and set dressing;
without one, a sensible scene is derived from the planner's shot fields.
"""

import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

from . import easing, cinematic, opening_title, shadow_screen
from .common import ROOT, config, load
from .silhouette_rig import figure_image
from .subtitle_engine import styled_pages

GROUND_Y = 0.915     # top of the foreground ground strip (actors stand here)
HOUSE_BASE = 0.835   # base line of the hazy mid house row
SET_FAMILIES = {
    "village_road": "village", "dusk_village": "village", "porch": "village",
    "wooden_house": "village", "crossroads": "village", "footpath": "village",
    "tree_stump": "village", "empty_house": "village", "wooden_door": "village",
    "bamboo_grove": "grove", "garden": "grove", "great_tree": "grove",
    "graveyard": "graveyard",
    "bedroom": "interior", "living_room": "interior", "kitchen": "interior",
    "hallway": "interior", "window": "interior",
}


def preset(cfg):
    return config("style_presets")[cfg.get("style_preset", "classic")]


def rgb(c):
    return ImageColor.getrgb(c)


@lru_cache(maxsize=16)
def _font(path, size):
    p = ROOT / path
    try:
        return ImageFont.truetype(str(p), max(8, int(size)))
    except OSError:
        return ImageFont.truetype("DejaVuSans.ttf", max(8, int(size)))


def content_rect(size, st, full_bleed=False):
    w, h = size
    if full_bleed:
        return 0, 0, w, h
    if w >= h:
        ch = min(h, round(w / st["letterbox_ratio"] / 2) * 2)
        return 0, (h - ch) // 2, w, ch
    ch = min(h, round(w / st.get("portrait_content_ratio", 0.8) / 2) * 2)
    return 0, (h - ch) // 2, w, ch


# --------------------------------------------------------------------------- set dressing
def palm(d, M, S, x, base, height, rng, fill, lean=0.0):
    """Coconut palm: slightly curved trunk + drooping comb-like fronds."""
    top = (x + lean * height, base - height)
    pts = []
    for i in range(13):
        u = i / 12
        px = x + lean * height * u * u
        py = base - height * u
        pts.append((px, py))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        d.line([M(ax, ay), M(bx, by)], fill=fill, width=max(1, round(S * 0.011)))
    crown = height * 0.34
    angles = [-172, -150, -128, -108, -90, -72, -52, -30, -8, 14, 166]
    for base_ang in angles:
        ang = math.radians(base_ang + rng.uniform(-7, 7))
        length = crown * rng.uniform(0.8, 1.05) * (0.75 if -110 < base_ang < -70 else 1.0)
        droop = 0.95 * abs(math.cos(ang)) + 0.25
        prev = top
        for j in range(1, 17):
            u = j / 16
            fx = top[0] + math.cos(ang) * length * u * 0.5
            fy = top[1] + math.sin(ang) * length * u * 0.6 + droop * length * 0.55 * u * u
            d.line([M(*prev), M(fx, fy)], fill=fill, width=max(1, round(S * 0.0055 * (1.2 - u * 0.6))))
            leaf = length * 0.17 * math.sin(math.pi * min(1, u * 1.1)) ** 0.5
            for side in (-1, 1):
                d.line([M(fx, fy), M(fx + side * leaf * 0.22 + math.cos(ang) * leaf * 0.1, fy + leaf * 0.9)], fill=fill, width=max(1, round(S * 0.003)))
            prev = (fx, fy)


def house(d, M, x, base, width, height, fill, hole, door=True, fence=None):
    """Plain gable house: body, roof with overhang, lighter door/window slots."""
    eave = base - height * 0.58
    d.polygon([M(x, base), M(x, eave), M(x + width, eave), M(x + width, base)], fill=fill)
    d.polygon([M(x - width * 0.06, eave + height * 0.02), M(x + width * 0.5, base - height), M(x + width * 1.06, eave + height * 0.02)], fill=fill)
    if door:
        dx = x + width * 0.55
        d.rectangle([M(dx, base - height * 0.34), M(dx + width * 0.11, base)], fill=hole)
    if fence:
        fx = x - width * 0.2
        for i in range(6):
            d.line([M(fx + i * width * 0.025, base), M(fx + i * width * 0.025, base - height * 0.1)], fill=fill, width=1)
        d.line([M(fx, base - height * 0.08), M(fx + width * 0.13, base - height * 0.08)], fill=fill, width=1)


def porch_house(d, M, S, x, fill, plank, lamp_out):
    """Foreground house with an overhanging porch roof and posts (true silhouette)."""
    roof_l, roof_r = x - 0.02, x + 0.42
    d.polygon([M(roof_l, 0.37), M(roof_l + 0.09, 0.1), M(roof_r, 0.1), M(roof_r, 0.37)], fill=fill)
    d.rectangle([M(roof_l, 0.37), M(roof_r, 0.385)], fill=fill)
    for px in (x + 0.0, x + 0.1):
        d.rectangle([M(px, 0.38), M(px + 0.008, GROUND_Y)], fill=fill)
    wall_l = x + 0.12
    d.rectangle([M(wall_l, 0.385), M(roof_r, GROUND_Y)], fill=fill)
    for i in range(1, 22):  # faint plank seams (barely lighter than the silhouette)
        px = wall_l + i * 0.0125
        d.line([M(px, 0.39), M(px, GROUND_Y)], fill=plank, width=1)
    for i in range(1, 9):
        py = 0.11 + i * 0.03
        d.line([M(roof_l + 0.09 * (1 - (py - 0.1) / 0.27), py), M(roof_r, py)], fill=plank, width=1)
    door_l = wall_l + 0.07
    d.rectangle([M(door_l, 0.47), M(door_l + 0.1, GROUND_Y)], outline=plank, width=max(1, round(S * 0.003)))
    d.line([M(door_l + 0.05, 0.47), M(door_l + 0.05, GROUND_Y)], fill=plank, width=1)
    lamp = (wall_l + 0.04, 0.445)
    d.line([M(lamp[0], 0.39), M(lamp[0], lamp[1] - 0.01)], fill=fill, width=max(1, round(S * 0.003)))
    lamp_out.append(lamp)


def portal_porch(d, M, S, left, right, top, ground, sil, lamps):
    """A wooden wall and overhang on the same world plane as its working doorway."""
    wall, edge = left - .045, left - .078
    roof, bottom = top - .24, top - .065
    end = left + .33
    wood = lambda n: tuple(min(255, v+n) for v in sil)
    warm = tuple(min(255, v+n) for v,n in zip(sil,(37,26,17)))
    d.rectangle([M(wall, bottom), M(end, ground)], fill=warm)
    for i in range(26):
        x = wall + .013 * i
        d.line([M(x, bottom), M(x, ground)], fill=wood(17),
               width=max(1, round(S * .0017)))
    d.polygon([M(edge, bottom), M(edge+.05, roof), M(end, roof), M(end, bottom)],
              fill=wood(1))
    d.line([M(edge, bottom), M(end, bottom)], fill=wood(18), width=max(1, round(S*.006)))
    d.rectangle([M(edge+.006, bottom), M(edge+.012, ground)], fill=wood(4))
    if lamps is not None:
        lamp = (right + .022, top - .018)
        d.line([M(lamp[0], bottom), M(lamp[0], lamp[1])], fill=wood(4), width=max(1, round(S*.004)))
        d.rectangle([M(lamp[0]-.005, lamp[1]-.009), M(lamp[0]+.005, lamp[1]+.012)], fill=wood(5))
        lamps.append(lamp)


def rice_rows(d,M,S,x0,x1,earth,water,seedling):
    """Read a flooded paddy in silhouette: water, dividing berms, rows of young rice."""
    d.rectangle([M(x0,.64),M(x1,1.02)],fill=earth)
    for j,(top,step) in enumerate(((.658,.019),(.697,.029),(.749,.048),(.820,.078))):
        def yy(x):
            return top+.045*(x-.5)
        d.polygon([M(x0,yy(x0)),M(x1,yy(x1)),M(x1,yy(x1)+step),M(x0,yy(x0)+step)],fill=water)
        d.line([M(x0,yy(x0)+step),M(x1,yy(x1)+step)],fill=seedling,width=max(1,round(S*(.001+j*.0007))))
        spacing=.012+j*.009
        for i in range(math.floor(x0/spacing),math.ceil(x1/spacing)):
            x=i*spacing
            y=yy(x)+step*.63
            h=.006+j*.004+(i%3)*.0018
            for side in (-1,1):
                d.line([M(x,y),M(x+side*h*.30,y-h*.58),M(x+side*h*.50,y-h)],
                       fill=seedling,width=max(1,round(S*.001)))
    # Diagonal bunds mark the actual plots, readable even at phone preview size.
    for near,far in ((.315,.594),(.574,.701)):
        path=[M(far,.645),M(far+.012,.645),M(near+.032,.916),M(near,.916)]
        d.polygon(path,fill=seedling)
        d.line([M(far+.012,.645),M(near+.032,.916)],fill=earth,width=max(1,round(S*.0025)))


def bamboo_border(d,M,S,x0,x1,color,rng):
    for i in range(math.floor(x0/.095),math.ceil(x1/.095)):
        x=i*.095+rng.uniform(-.025,.025)
        shift=rng.uniform(-.018,.018)
        y=rng.uniform(.12,.38)
        d.line([M(x,HOUSE_BASE),M(x+shift,y)],fill=color,width=max(1,round(S*.006)))
        for j in range(5):
            t=(j+1)/6
            px=x+shift*t
            py=HOUSE_BASE+(y-HOUSE_BASE)*t
            side=(-1)**j
            d.polygon([M(px,py),M(px+side*.054,py-.045),M(px+side*.027,py+.005)],fill=color)


def stump(d, M, x, fill, scale=1.0):
    w, h = 0.035 * scale, 0.11 * scale
    d.polygon([M(x - w * 1.35, GROUND_Y), M(x - w, GROUND_Y - h), M(x + w, GROUND_Y - h * 1.08), M(x + w * 1.3, GROUND_Y)], fill=fill)


def tree(d, M, S, x, base, height, fill, rng):
    d.polygon([M(x - 0.012, base), M(x - 0.006, base - height * 0.6), M(x + 0.006, base - height * 0.6), M(x + 0.014, base)], fill=fill)
    for k in range(9):
        cx = x + rng.uniform(-0.09, 0.09)
        cy = base - height * rng.uniform(0.55, 0.95)
        r = height * rng.uniform(0.12, 0.2)
        d.ellipse([M(cx - r * 0.6, cy - r), M(cx + r * 0.6, cy + r)], fill=fill)


def mosque(d, M, x, base, u, K, fill, light, lit=True, minaret=1):
    """Kampung mosque: hall with arched lit windows, onion dome with crescent, and a
    minaret with balcony and loudspeaker horns. `u` is the dome-top height in picture
    heights; K converts picture heights to world x units (keeps shapes round)."""
    X = lambda dx: x + dx * u * K  # horizontal offsets in units of u
    Y = lambda dy: base - dy * u
    hall_w, hall_h = 0.62, 0.36
    d.polygon([M(X(-hall_w), Y(0)), M(X(-hall_w), Y(hall_h)), M(X(hall_w), Y(hall_h)), M(X(hall_w), Y(0))], fill=fill)
    d.polygon([M(X(-hall_w - 0.06), Y(hall_h - 0.02)), M(X(-hall_w), Y(hall_h + 0.05)), M(X(hall_w), Y(hall_h + 0.05)), M(X(hall_w + 0.06), Y(hall_h - 0.02))], fill=fill)
    d.rectangle([M(X(-0.3), Y(hall_h + 0.13)), M(X(0.3), Y(hall_h))], fill=fill)
    pts = []
    for i in range(41):  # onion dome
        a = math.pi * i / 40
        r = 0.34 * math.sin(a) ** 0.85 * (1 + 0.18 * math.sin(a * 2) ** 2)
        pts.append(M(X(-math.cos(a) * 0.36 * (1.05 - 0.05 * math.sin(a))), Y(hall_h + 0.13 + r * 1.2 * (1 - 0.15 * math.cos(a) ** 2))))
    d.polygon([M(X(-0.36), Y(hall_h + 0.13))] + pts + [M(X(0.36), Y(hall_h + 0.13))], fill=fill)
    top = hall_h + 0.13 + 0.34 * 1.2 * 1.04
    d.line([M(X(0), Y(top - 0.02)), M(X(0), Y(top + 0.1))], fill=fill, width=2)
    cx_, cy_ = X(0), Y(top + 0.13)
    r = 0.045
    d.ellipse([M(cx_ - r * u * K, cy_ - r * u), M(cx_ + r * u * K, cy_ + r * u)], fill=fill)
    d.ellipse([M(cx_ - r * u * K + 0.02 * u * K, cy_ - r * u - 0.006 * u), M(cx_ + r * u * K + 0.02 * u * K, cy_ + r * u - 0.006 * u)], fill=(0, 0, 0, 0))
    if lit:
        for wx in (-0.42, -0.21, 0.21, 0.42):
            d.rectangle([M(X(wx - 0.05), Y(0.24)), M(X(wx + 0.05), Y(0.09))], fill=light)
            d.ellipse([M(X(wx - 0.05), Y(0.29)), M(X(wx + 0.05), Y(0.19))], fill=light)
        d.rectangle([M(X(-0.07), Y(0.2)), M(X(0.07), Y(0))], fill=light)
        d.ellipse([M(X(-0.07), Y(0.27)), M(X(0.07), Y(0.13))], fill=light)
    if minaret:
        mx = 0.86 * minaret
        d.polygon([M(X(mx - 0.07), Y(0)), M(X(mx - 0.055), Y(0.98)), M(X(mx + 0.055), Y(0.98)), M(X(mx + 0.07), Y(0))], fill=fill)
        d.rectangle([M(X(mx - 0.11), Y(1.02)), M(X(mx + 0.11), Y(0.96))], fill=fill)
        d.rectangle([M(X(mx - 0.06), Y(1.18)), M(X(mx + 0.06), Y(1.02))], fill=fill)
        d.polygon([M(X(mx - 0.09), Y(1.18)), M(X(mx), Y(1.36)), M(X(mx + 0.09), Y(1.18))], fill=fill)
        d.line([M(X(mx), Y(1.36)), M(X(mx), Y(1.43))], fill=fill, width=2)
        for side in (-1, 1):  # loudspeaker horns ("toa")
            hx = mx + side * 0.06
            d.polygon([M(X(hx), Y(1.1)), M(X(hx + side * 0.1), Y(1.16)), M(X(hx + side * 0.1), Y(1.04))], fill=fill)
        if lit:
            d.rectangle([M(X(mx - 0.025), Y(1.14)), M(X(mx + 0.025), Y(1.06))], fill=light)
    return (X(0.0), Y(0.16))


def paddy(d, M, S, x0, x1, fill, rng, K, rows=7):
    """Rice field: rows of young rice tufts receding to a dike line."""
    for r in range(rows):
        k = r / max(1, rows - 1)
        y = GROUND_Y + 0.004 + k * 0.075
        h = 0.02 + k * 0.085
        step = (0.012 + k * 0.03) * K * 2.35
        x = x0 - rng.uniform(0, step)
        while x < x1 + step:
            for j in (-1, 0, 1):
                lean = j * h * 0.35 + rng.uniform(-0.15, 0.15) * h
                d.line([M(x, y), M(x + lean * K, y - h * rng.uniform(0.8, 1.1))], fill=fill, width=max(1, round(S * (0.0015 + k * 0.003))))
            x += step * rng.uniform(0.8, 1.2)


def gravestone(d, M, x, fill):
    d.polygon([M(x, GROUND_Y), M(x, GROUND_Y - 0.06), M(x + 0.008, GROUND_Y - 0.075), M(x + 0.016, GROUND_Y - 0.06), M(x + 0.016, GROUND_Y)], fill=fill)


@lru_cache(maxsize=8)
def _tree_sprite(H, fill, seed):
    """Upright tall randu-style tree (square canvas, base at the centre), drawn at 2x then reduced."""
    ss = 2
    S = int(H * 2.3) * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    cx, cy, h = S / 2, S / 2, H * ss
    wb, wt = h * 0.034, h * 0.011
    d.polygon([(cx - wb, cy + h * 0.01), (cx + wb, cy + h * 0.01), (cx + wt, cy - h), (cx - wt, cy - h)], fill=fill)
    d.polygon([(cx - wb * 1.9, cy + h * 0.01), (cx - wb * 0.6, cy - h * 0.05), (cx + wb * 0.6, cy - h * 0.05), (cx + wb * 1.9, cy + h * 0.01)], fill=fill)

    def clump(x, y, r):
        d.ellipse((x - r * 1.5, y - r * 0.55, x + r * 1.5, y + r * 0.55), fill=fill)
        for k in range(7):
            a = math.radians(-160 + k * 22 + rng.uniform(-6, 6))
            d.line([(x, y), (x + math.cos(a) * r * 1.9, y + math.sin(a) * r * 1.0)], fill=fill, width=max(1, int(h * 0.006)))

    level, side = 0.34, 1
    while level < 0.97:
        y = cy - h * level
        blen = h * 0.15 * (1.05 - level * 0.45)
        x_end = cx + side * blen
        y_end = y - h * 0.035
        d.line([(cx, y), (x_end, y_end)], fill=fill, width=max(2, int(h * 0.009)))
        clump(x_end, y_end - h * 0.008, h * 0.035)
        level += rng.uniform(0.07, 0.1)
        side = -side
    clump(cx, cy - h * 1.005, h * 0.045)
    return img.resize((S // ss, S // ss), Image.Resampling.LANCZOS)


# --------------------------------------------------------------------------- scene spec
def derive_scene(shot, cfg, people):
    """Default scene for a planner shot (used when the shot has no `kelir` block)."""
    fam = SET_FAMILIES.get(shot["location"], "village")
    st = preset(cfg)
    actors = []
    by_id = {p["id"]: p for p in people}
    positions = shot.get("positions", {})
    acts = shot.get("character_actions", {})
    humans = [c for c in shot["characters"] if c in by_id and by_id[c]["kind"] == "human"]
    ents = [c for c in shot["characters"] if c in by_id and by_id[c]["kind"] != "human"]
    for i, cid in enumerate(humans):
        act = acts.get(cid, shot["action"] if i == 0 else "idle")
        x0 = positions.get(cid, shot.get("actor_x", 0.3) + i * 0.12)
        a = {"id": cid, "action": act, "x": x0, "facing": 1, "height": 0.34}
        if shot.get("distant_cast"):
            a.update(height=.155, ground=HOUSE_BASE+.023)
        if act in ("walk", "run") and cid not in positions:
            a["x"] = [[0, x0 - 0.06], [shot["duration"], x0 + 0.1]]
        actors.append(a)
    for i, cid in enumerate(ents):
        act = acts.get(cid, shot.get("entity_action", "motionless"))
        actors.append({"id": cid, "action": act, "x": positions.get(cid, shot.get("entity_x", 0.62) - i * 0.12), "facing": -1, "height": 0.38})
    cam = {}
    move = shot["movement"]
    zoom = st["camera"]["zoom"].get(shot["shot_type"], 1.0)
    fx = shot.get("focus_x", 0.5)
    if move in st["camera"]["pan_moves"]:
        dist = st["camera"]["pan_distance"]
        cam["x"] = [[0, fx + dist / 2], [shot["duration"], fx - dist / 2]]
    else:
        cam["x"] = fx
    if move in st["camera"]["push_moves"]:
        cam["zoom"] = [[0, zoom], [shot["duration"], zoom * (1 + st["camera"]["push_amount"])]]
    else:
        cam["zoom"] = zoom
    flags = shot.get("background_action", "").split()
    return {
        "set": fam,
        "time": shot.get("lighting", "dusk"),
        "porch": {"x": 0.72, "lamp": fam != "interior" and ("lamp" in flags or fam == "village")},
        "stump": {"x": 0.42} if shot["location"] == "tree_stump" else None,
        "fog": 1.0 if "fog" in flags else 0.6,
        "actors": actors,
        "camera": cam,
        "seed": cfg["seed"],
    }


def scene_for(shot, cfg, people):
    scene = derive_scene(shot, cfg, people)
    custom = shot.get("kelir")
    if custom:
        direction=dict(custom.get("direction_v2",{}))
        visual=direction.get("visual",{})
        values,_,_=cinematic.resolve_setup(direction,shot)
        scene.update(values)
        scene.update(cinematic.catalog("settings",cinematic.visual_setting(visual)).get("scene",{}))
        scene.update(custom)
        if values.get("props"):
            scene["props"]=[*values["props"],*custom.get("props",[])]
        if visual:
            subject=visual["subject"]
            if subject=="environment":
                direction["environment"]={**cinematic.catalog("visual_environment_actions",visual["action"]),
                                          **direction.get("environment",{})}
            else:
                explicit=next((a for a in custom.get("actors",[]) if a.get("id")==subject),{})
                scene["actors"]=[dict(a) for a in scene["actors"]]
                for actor in scene["actors"]:
                    if actor["id"]==subject and "action" not in explicit:
                        actor["action"]=visual["action"]
                        x=actor.get("x",.4)
                        if visual["action"] in cinematic.CONTACT and "x" not in explicit and isinstance(x,(float,int)):
                            d=.06 if visual["action"]!="backstep" else -.035
                            actor["x"]=[[0,x-d],[shot["duration"],x+d]]
            scene["direction_v2"]=direction
    return scene


def _val(v, t, ease="ease_in_out"):
    if isinstance(v, list) and v and isinstance(v[0], (list, tuple)):
        return easing.keyframes(v, t, ease)
    return v


def _path_distance(v, t, ease):
    """Distance travelled along an x keyframe path (drives walk-cycle phase)."""
    if not (isinstance(v, list) and v and isinstance(v[0], (list, tuple))):
        return 0.0
    return abs(_val(v, t, ease) - _val(v, 0, ease)) + 0.0


# --------------------------------------------------------------------------- stage
def _fit(d, path, text, size, max_w):
    ft = _font(path, size)
    while d.textlength(text, font=ft) > max_w and ft.size > 10:
        ft = _font(path, ft.size - 2)
    return ft


def _tracked_width(d, text, ft, track):
    return sum(d.textlength(c, font=ft) for c in text) + track * ft.size * max(0, len(text) - 1)


def _draw_tracked(d, centre, text, ft, track, fill):
    """Draw `text` centred on `centre` (baseline) with `track` em extra letter spacing."""
    x = centre[0] - _tracked_width(d, text, ft, track) / 2
    for c in text:
        d.text((x, centre[1]), c, font=ft, fill=fill, anchor="ls")
        x += d.textlength(c, font=ft) + track * ft.size



class KelirStage:
    def __init__(self, ep, shot, cfg, size, cues=(), caption_rows=None):
        self.opening_title=opening_title.for_shot(ep,shot,cfg)
        self.ep, self.s, self.c, self.size = ep, shot, cfg, size
        self.st = preset(cfg)
        self.people = load(ep / "characters.json")
        self.by_id = {p["id"]: p for p in self.people}
        self.styled_subs = styled_pages(cues, cfg)
        self.caption_rows=caption_rows
        self.screen=(shadow_screen.Screen(shot,cfg,size,self.people) if shadow_screen.exists(shot) else None)
        self.full_bleed = cfg.get("portrait_full_bleed", False)
        self.rect = content_rect(size, self.st, self.full_bleed)
        _, _, cw0, ch0 = content_rect(size, self.st)
        # Keep the approved puppet and set projection; extend the picture above
        # and below the legacy gate instead of stretching characters to fit.
        self.unit_height = ch0
        self.world_y = (-.68, 1.68) if self.full_bleed else (-.25, 1.25)
        # World x is in landscape picture widths. A portrait picture shows a narrower
        # slice of the same stage so sets, domes and actors keep their proportions.
        self.xs = 1.0 if cw0 >= ch0 else self.st.get("portrait_view_width") or (cw0 / ch0) / self.st["letterbox_ratio"]
        cinematic.check(shot, set(self.by_id))
        self.perspective=None
        if shot.get("kelir",{}).get("perspective") is not None:
            from . import authored_world, perspective_stage
            if not self.full_bleed:
                raise ValueError("perspective blocking requires full-bleed Kelir")
            worlds=authored_world.read(ep) if perspective_stage.authored(shot) else {}
            perspective_stage.check(shot,set(self.by_id),worlds)
            self.perspective=perspective_stage.Perspective(shot,self.people,size,worlds)
        self.scene = scene_for(shot, cfg, self.people)
        self.direction = self.scene.get("direction_v2", {})
        portal_id = (self.scene.get("porch") or {}).get("portal")
        self.portal = next((p for p in self.scene.get("props", [])
                            if portal_id and p.get("id") == portal_id), None)
        self.scene["actors"]=[dict(a) for a in self.scene.get("actors",[])]
        self._actor_specs = {a.get("id"): a for a in self.scene["actors"]}
        authored_camera = self.direction.get("camera", {})
        _,setup_camera,depth=cinematic.resolve_setup(self.direction,shot)
        self.depth_planes={"far":.75,"mid":.9,**depth}
        self.depth_overrides=set(depth)
        self.camera_tracks = {**cinematic.catalog("camera", authored_camera.get("preset")),
                              **setup_camera, **authored_camera}
        self._entrance_paths()
        self._incoming = None
        if self.xs < 1 and not shot.get("kelir"):
            self._portrait_compress()
        if self.full_bleed:
            views=[self.view(t) for t in np.linspace(0,shot["duration"],33)]
            self.world_y=(min(self.world_y[0],min(v[1] for v in views)-.035),
                          max(self.world_y[1],max(v[3] for v in views)+.035))
        self.timeline = None
        self._world = {}
        self._bg_cache = {}
        self._grain = None
        cx, cy, cw, ch = self.rect
        if self.screen is None:
            self.sky = self._sky(cw, ch)
            self.vignette = self._vignette(cw, ch)
            self.fog_tiles = self._fog(cw, ch)
            self.paper = self._paper(cw, ch)

    def _entrance_paths(self):
        """Prepend a position outside the actual gate, without switching actor visibility."""
        for name, actor in self._actor_specs.items():
            entry=self.direction.get("actors",{}).get(name,{}).get("entrance")
            if not entry:
                continue
            first,mark=actor["x"][0]
            inner_l,_,inner_r,_=self.view(first)
            safety=.05*(inner_r-inner_l)
            if not inner_l+safety <= mark <= inner_r-safety:
                raise ValueError(f'{self.s["id"]} {name}: entrance first key must land inside the camera gate')
            l,_,r,_=self.view(0)
            gap=(r-l)*entry.get("clearance",.18)
            actor["x"]=[[0,l-gap if entry["side"]=="left" else r+gap],*actor["x"]]

    def _portrait_compress(self):
        """Auto-staged shots (no `kelir` block): pull actors and pans toward the focus."""
        cam = self.scene.get("camera", {})
        fx = self.s.get("focus_x", 0.5)
        k = self.xs

        def squeeze(v):
            if isinstance(v, list) and v and isinstance(v[0], (list, tuple)):
                return [[tt, fx + (val - fx) * k] for tt, val in v]
            return fx + (v - fx) * k

        for a in self.scene.get("actors", []):
            a["x"] = squeeze(a.get("x", 0.4))
        if "x" in cam:
            cam["x"] = squeeze(cam["x"])

    # ---- static fields
    def _sky(self, cw, ch):
        sk = self.st["sky"].get(self.scene.get("time"), self.st["sky"]["dusk"])
        c0, c1 = np.array(rgb(sk["center"]), float), np.array(rgb(sk["edge"]), float)
        yy, xx = np.mgrid[0:ch, 0:cw]
        r = np.sqrt(((xx / cw - 0.5) / 0.62) ** 2 + ((yy / ch - sk["center_y"]) / 0.95) ** 2)
        k = np.clip(r, 0, 1.25) / 1.25
        k = k * k * (3 - 2 * k)
        img = c0 * (1 - k[..., None]) + c1 * k[..., None]
        return np.clip(img * sk.get("gain", 1.0), 0, 255).astype(np.float32)

    def _vignette(self, cw, ch):
        yy, xx = np.mgrid[0:ch, 0:cw]
        r = np.sqrt(((xx / cw - 0.5) / 0.55) ** 2 + ((yy / ch - 0.55) / 1.05) ** 2)
        v = 1 - self.st["vignette"] * np.clip((r - 0.3) / 0.75, 0, 1) ** 1.35
        return v[..., None].astype(np.float32)

    def _fog(self, cw, ch):
        """Two horizontally seamless wispy noise tiles (alpha 0..1)."""
        rng = np.random.default_rng(self.c["seed"] + 11)
        fg = self.st["fog"]
        y = np.arange(ch)[:, None] / ch
        band = np.exp(-(((y - fg["band_center"]) / fg["band_width"]) ** 2))
        upper = np.exp(-(((y - 0.55) / 0.22) ** 2)) * 0.35
        tiles = []
        for scale, seed_off in ((1.0, 0), (0.6, 7)):
            tw = cw * 2
            base = rng.random((max(4, int(10 / scale)), max(8, int(18 / scale))))
            base = np.concatenate([base, base[:, :1]], axis=1)  # wrap for seamless tiling
            im = Image.fromarray(np.uint8(base * 255)).resize((tw + tw // (base.shape[1] - 1), ch), Image.Resampling.BICUBIC)
            a = np.asarray(im, np.float32)[:, :tw] / 255
            a = np.asarray(Image.fromarray(np.uint8(a * 255)).filter(ImageFilter.GaussianBlur(ch * 0.02)), np.float32) / 255
            a = np.clip((a - 0.25) * 1.6, 0, 1)
            tiles.append((a * (band + upper)).astype(np.float32))
        return tiles

    def fog_color(self):
        col = self.st["fog"]["color"]
        if col != "auto":
            return np.array(rgb(col), np.float32)
        sk = self.st["sky"].get(self.scene.get("time"), self.st["sky"]["dusk"])
        return np.minimum(255, np.array(rgb(sk["center"]), np.float32) * 1.1 + 6)

    def _paper(self, cw, ch):
        rng = np.random.default_rng(self.c["seed"] + 3)
        n = Image.fromarray(np.uint8(rng.random((ch // 6 + 1, cw // 6 + 1)) * 255)).resize((cw, ch), Image.Resampling.BICUBIC)
        return ((np.asarray(n, np.float32) / 255 - 0.5) * 5 * self.c.get("film_grain", 0.7))[..., None]

    def _grain_frame(self, n):
        if self.full_bleed:
            return 0   # still paper texture, no compression-expensive changing grain
        cx, cy, cw, ch = self.rect
        if self._grain is None:
            rng = np.random.default_rng(self.c["seed"] + 5)
            amp = self.st["grain"] * 255 * self.c.get("film_grain", 0.7) / 0.7
            self._grain = [rng.normal(0, amp, (ch, cw, 1)).astype(np.float32) for _ in range(6)]
        return self._grain[n % len(self._grain)]

    # ---- camera
    def camera(self, t):
        cam = self.scene.get("camera", {})
        ease = cam.get("ease", "ease_in_out")
        z = float(_val(cam.get("zoom", 1.0), t, ease))
        x = float(_val(cam.get("x", 0.5), t, ease))
        ay = float(_val(cam.get("anchor_y", 0.66), t, ease))
        key = self.camera_tracks
        if key:
            ce = key.get("ease", "smooth")
            if "follow" in key:
                a = self._actor_specs[key["follow"]]
                x = float(_val(a.get("x", .4), t, a.get("ease", "ease_in_out")))
                x += float(cinematic.sample(key.get("offset", 0), t, ce))
            elif "x" in key:
                x = float(cinematic.sample(key["x"], t, ce))
            ay = float(cinematic.sample(key.get("anchor_y", ay), t, ce))
            z = float(cinematic.sample(key.get("zoom", z), t, ce))
        half = 0.5 * self.xs / z
        x = min(max(x, half + self.scene.get("world_min", -0.6)), self.scene.get("world_max", 1.8) - half)
        return x, z, ay

    def view(self, t, parallax=1.0):
        x, z, ay = self.camera(t)
        x0 = 0.5 + (x - 0.5) * parallax
        extension=(self.rect[3]-self.unit_height)/(2*self.unit_height*z)
        return (x0 - 0.5 * self.xs / z, ay - ay / z - extension,
                x0 + 0.5 * self.xs / z, ay + (1 - ay) / z + extension)

    def to_screen(self, t, x, y):
        l, tp, r, b = self.view(t)
        cx, cy, cw, ch = self.rect
        return ((x - l) / (r - l) * cw, (y - tp) / (b - tp) * ch)

    def rolled(self,t,x,y):
        """Map picture coordinates through opt-in camera roll and overscan."""
        angle=math.radians(self.camera_roll(t))
        co,si=math.cos(angle),math.sin(angle)
        _,_,w,h=self.rect
        k=max(co+abs(si)*h/w,co+abs(si)*w/h)
        dx,dy=x-w/2,y-h/2
        return w/2+k*(co*dx-si*dy),h/2+k*(si*dx+co*dy)

    def camera_roll(self,t):
        if self.full_bleed:
            return 0.0
        return float(cinematic.sample(self.camera_tracks.get("roll",0),t,
                                      self.camera_tracks.get("ease","smooth")))

    def rotate_picture(self,arr,t):
        angle=math.radians(self.camera_roll(t))
        if abs(angle)<1e-8:
            return arr
        co,si=math.cos(angle),math.sin(angle)
        _,_,w,h=self.rect
        k=max(co+abs(si)*h/w,co+abs(si)*w/h)
        # inverse transform: output coordinates back into the overscanned source
        aa,bb,dd,ee=co/k,si/k,-si/k,co/k
        affine=(aa,bb,w/2-aa*w/2-bb*h/2,dd,ee,h/2-dd*w/2-ee*h/2)
        return np.asarray(Image.fromarray(arr).transform(
            (w,h),Image.Transform.AFFINE,affine,Image.Resampling.BICUBIC))

    # ---- world layers (rasterised once per shot)
    def _extent(self):
        ts = np.linspace(0, self.s["duration"], 9)
        views = [self.view(t) for t in ts]
        zmax = max(self.camera(t)[1] for t in ts)
        return min(v[0] for v in views) - 0.05, max(v[2] for v in views) + 0.05, zmax

    def world(self, name):
        if name in self._world:
            return self._world[name]
        cx, cy, cw, ch = self.rect
        x0, x1, zmax = self._extent()
        if name in self.depth_overrides:
            # A depth shift moves the center, not the lens width.
            views=[self.view(t,self.depth_planes[name]) for t in np.linspace(0,self.s["duration"],33)]
            x0,x1=min(v[0] for v in views)-.05,max(v[2] for v in views)+.05
        elif name in self.depth_planes:
            depth=self.depth_planes[name]
            x0, x1 = .5+(x0-.5)*depth-.05, .5+(x1-.5)*depth+.05
        ss = 2 if cw / self.xs * zmax * (x1 - x0) * 2 < 7000 else 1
        ppw, pph = cw * zmax * ss / self.xs, self.unit_height * zmax * ss
        Y0, Y1 = self.world_y
        W, H = max(2, int((x1 - x0) * ppw)), max(2, int(pph * (Y1 - Y0)))
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        def M(x, y):
            return ((x - x0) * ppw, (y - Y0) * pph)

        lamps = []
        self._draw_layer(name, d, M, pph, x0, x1, lamps)
        if ss > 1:
            img = img.resize((W // ss, H // ss), Image.Resampling.LANCZOS)
        if name == "far":  # a touch of atmospheric softness on the most distant plane
            img = img.filter(ImageFilter.GaussianBlur(0.6))
        self._world[name] = (img, x0, x1, zmax)
        if name == "fg":
            self.lamps = lamps
        return self._world[name]

    def _draw_layer(self, name, d, M, S, x0, x1, lamps):
        sc = self.scene
        fam = sc.get("set", "village")
        rng = random.Random(sc.get("seed", 7) * 31 + {"far": 1, "mid": 2, "fg": 3}[name])
        sil = rgb(self.st["silhouette"])
        haze = self.st["haze"]
        sky = rgb(self.st["sky"].get(sc.get("time"), self.st["sky"]["dusk"])["center"])

        def hazed(k, alpha=255):
            c = np.array(sky, float) * k
            c = c.mean() + (c - c.mean()) * haze.get("saturation", 1.0)
            return tuple(int(v) for v in np.clip(c, 0, 255)) + (alpha,)

        if name == "far":
            col = hazed(haze["far"])
            d.line([M(x0, 0.16), M(x1, 0.13)], fill=col, width=1)
            if fam == "interior":
                d.rectangle([M(x0, self.world_y[0]), M(x1, self.world_y[1])], fill=sil + (90,))
            if fam in ("village", "grove", "graveyard") and sc.get("palms", True):
                x = x0 - rng.uniform(0, 0.2)
                while x < x1 + 0.2:
                    palm(d, M, S, x, HOUSE_BASE, rng.uniform(0.62, 0.8), rng, col, lean=rng.uniform(-0.05, 0.07))
                    x += rng.uniform(0.26, 0.4)
            for m in [m for m in sc.get("mosques", []) if m.get("plane") == "far"]:
                mosque(d, M, m.get("x", 0.6), HOUSE_BASE - 0.02, m.get("scale", 0.3), 1 / self.st["letterbox_ratio"], col, hazed(min(1.2, haze["far"] + 0.35)), m.get("lit", True), m.get("minaret", 1))
            if fam == "grove" and sc.get("grove_trees",True):
                x = x0
                while x < x1:
                    tree(d, M, S, x, HOUSE_BASE, rng.uniform(0.35, 0.55), col, rng)
                    x += rng.uniform(0.12, 0.2)
        elif name == "mid":
            col = hazed(haze["mid"])
            hole = hazed(min(0.95, haze["mid"] + 0.28))
            if fam in ("village", "graveyard", "grove") and sc.get("houses",True):
                x = x0 - rng.uniform(0.05, 0.2)
                while x < x1 + 0.1:
                    hs = sc.get("house_scale", 1.0)
                    wdt = rng.uniform(0.2, 0.25) * hs
                    hgt = rng.uniform(0.5, 0.58) * hs
                    if fam != "grove" or rng.random() < 0.4:
                        house(d, M, x, HOUSE_BASE, wdt, hgt, col, hole, fence=rng.random() < 0.6)
                    x += wdt + rng.uniform(0.04, 0.1) * hs
            d.rectangle([M(x0, HOUSE_BASE), M(x1, self.world_y[1])], fill=hazed(haze["mid"] + (1 - haze["mid"]) * 0.25))
            if sc.get("rice_dike"):
                rice_rows(d,M,S,x0,x1,hazed(.43),hazed(.60),hazed(.30))
            if sc.get("bamboo"):
                bamboo_border(d,M,S,x0,x1,col,rng)
            K = 1 / self.st["letterbox_ratio"]
            for m in [m for m in sc.get("mosques", []) if m.get("plane", "mid") == "mid"]:
                mosque(d, M, m.get("x", 0.6), HOUSE_BASE + 0.002, m.get("scale", 0.4), K, hazed(m.get("haze", haze["mid"] * 0.8)),
                       hazed(min(1.2, haze["mid"] + 0.55)), m.get("lit", True), m.get("minaret", 1))
            if fam == "interior":
                d.rectangle([M(x0, self.world_y[0]), M(x1, self.world_y[1])], fill=sil + (200,))
                win = sc.get("window_x", 0.5)
                d.rectangle([M(win - 0.14, 0.2), M(win + 0.14, 0.62)], fill=(0, 0, 0, 0))  # window shows the sky
                for i in range(1, 4):
                    d.line([M(win - 0.14 + i * 0.07, 0.2), M(win - 0.14 + i * 0.07, 0.62)], fill=sil + (255,), width=max(1, round(S * 0.006)))
        elif name == "fg":
            fill = sil + (255,)
            plank = tuple(min(255, c + 16) for c in sil) + (255,)
            ground = rgb(self.st["ground"]) + (255,)
            d.rectangle([M(x0, GROUND_Y), M(x1, self.world_y[1])], fill=ground)
            d.rectangle([M(x0, GROUND_Y), M(x1, GROUND_Y + 0.006)], fill=fill)
            if sc.get("rice_dike"):
                d.rectangle([M(x0,GROUND_Y+.008),M(x1,GROUND_Y+.075)],fill=tuple(min(255,c+8) for c in ground[:3]))
                d.line([M(x0,GROUND_Y+.066),M(x1,GROUND_Y+.075)],fill=fill,width=max(1,round(S*.003)))
            porch = sc.get("porch")
            if porch and fam != "interior":
                if self.portal:
                    door = self.portal_geometry(0)
                    portal_porch(d, M, S, door["left"], door["right"], door["top"], door["ground"], sil,
                                 lamps if porch.get("lamp", True) else None)
                else:
                    porch_house(d, M, S, porch.get("x", 0.72), fill, plank, lamps if porch.get("lamp", True) else [])
            st = sc.get("stump")
            if st:
                stump(d, M, st.get("x", 0.4), fill, st.get("scale", 1.0))
            K = 1 / self.st["letterbox_ratio"]
            if sc.get("paddy"):
                paddy(d, M, S, x0, x1, fill, rng, K)
            for m in [m for m in sc.get("mosques", []) if m.get("plane", "mid") == "fg"]:
                warm = rgb(self.st["glow"]["color"]) + (255,)
                lamp = mosque(d, M, m.get("x", 0.6), GROUND_Y, m.get("scale", 0.5), K, fill, warm, m.get("lit", True), m.get("minaret", 1))
                if m.get("lamp", True):
                    lamps.append(lamp)
            if fam == "graveyard":
                for gx in np.arange(x0, x1, 0.09):
                    gravestone(d, M, gx + rng.uniform(0, 0.04), fill)
            for extra in sc.get("lamps", []):
                lamps.append((extra["x"], extra["y"]))
                d.line([M(extra["x"], extra["y"] - 0.05), M(extra["x"], extra["y"] - 0.01)], fill=fill, width=max(1, round(S * 0.003)))

    def _sample(self, name, t, parallax):
        img, x0, x1, zmax = self.world(name)
        l, tp, r, b = self.view(t, parallax)
        cx, cy, cw, ch = self.rect
        sx = img.width / (x1 - x0)
        y0,y1=self.world_y
        sy = img.height / (y1-y0)
        box = ((l - x0) * sx, (tp - y0) * sy, (r - x0) * sx, (b - y0) * sy)
        key = (name, tuple(round(v, 2) for v in box))
        hit = self._bg_cache.get(key)
        if hit is None:
            filt = Image.Resampling.BICUBIC if self.full_bleed else Image.Resampling.BILINEAR
            hit = img.transform((cw, ch), Image.Transform.EXTENT, box, filt)
            if len(self._bg_cache) > 24:
                self._bg_cache.clear()
            self._bg_cache[key] = hit
        return hit

    # ---- actors
    def actors(self, canvas, t, interior=False):
        cx, cy, cw, ch = self.rect
        _, z, _ = self.camera(t)
        for a in self.scene.get("actors", []):
            person = dict(self.by_id.get(a.get("id"), {}), **a.get("look", {}))
            if not person:
                person = {"kind": "human"}
            act = a.get("action", "idle")
            if act == "absence":
                continue
            if a.get("enter") is not None and t < a["enter"]:
                continue
            if a.get("exit") is not None and t > a["exit"]:
                continue
            ease = a.get("ease", "ease_in_out")
            xv = a.get("x", 0.4)
            x = float(_val(xv, t, ease))
            facing = a.get("facing", 1)
            if isinstance(xv, list) and xv and isinstance(xv[0], (list, tuple)) and "facing" not in a:
                facing = 1 if xv[-1][1] >= xv[0][1] else -1
            height_world = a.get("height", 0.34) * person.get("height", 1.0) if person.get("kind", "human") == "human" else a.get("height", 0.38)
            through = self.direction.get("actors", {}).get(a.get("id"), {}).get("through_door")
            inside = self.portal is not None and through is not None and t >= through
            if interior != inside:
                continue
            # A short recession after passing the jamb; pose/foot phase still use the same world path.
            depth = easing.smoothstep((t-through)/.7) if inside else 0
            hpx = height_world * self.unit_height * z * (1-.10*depth)
            dist = _path_distance(xv, t, ease) * cw / self.xs  # in px at zoom 1
            stride = a.get("stride", 0.8 if act != "pull" else 0.66) * a.get("height", 0.34) * self.unit_height
            phase = 2 * math.pi * dist / max(1e-6, stride) + a.get("phase", 0.0)
            if act in ("walk", "pull", "bike_push") and dist == 0 and a.get("in_place"):
                phase = 2 * math.pi * t / a.get("cycle", 1.15)
            extra = {}
            if act in ("bike", "cycle", "ride"):
                wheel_r = 0.17 * hpx
                extra["wheel"] = -math.degrees(dist * z / max(1e-6, wheel_r)) * facing
                extra["crank"] = extra["wheel"] / 2.4
            if act == "bike_push":
                extra["wheel"] = -math.degrees(dist * z / max(1e-6, 0.17 * hpx)) * facing
            strength = 1.0
            authored = self.direction.get("actors", {}).get(a.get("id"))
            visual=self.direction.get("visual",{})
            default_view=visual.get("view","profile") if visual.get("subject")==a.get("id") else "profile"
            extra["view"]=(authored or {}).get("view",default_view)
            if self.direction:
                extra["no_pattern"] = True
            if authored is not None and person.get("kind", "human") == "human" and act not in ("bike","cycle","ride","bike_push"):
                pose, status=self.authored_pose(a,person,t,height_world,x,facing)
                extra["authored_pose"]=pose
                facing=status["facing"]
            img, (ax, ay) = figure_image(person, act, t + a.get("t_offset", 0.0), hpx, facing, phase, self.st["silhouette"], extra, strength)
            if act in ("apparition", "reveal", "disappear"):
                k = easing.ease_in_out(t / 2.0)
                k = 1 - k if act == "disappear" else k
                img.putalpha(img.getchannel("A").point(lambda v: int(v * k)))
            sx, sy = self.to_screen(t, x, a.get("ground", GROUND_Y) - .014 * depth)
            canvas.alpha_composite(img, (round(sx - ax), round(sy - ay)))
            rope = a.get("rope_to")
            if rope is not None:
                d = ImageDraw.Draw(canvas)
                hx, hy = sx - facing * hpx * 0.17, sy - hpx * 0.43
                tx, ty = self.to_screen(t, x + rope[0], rope[1])
                d.line([(hx, hy), ((hx + tx) / 2, max(hy, ty) + hpx * 0.03), (tx, ty)], fill=rgb(self.st["silhouette"]), width=max(1, round(hpx * 0.012)))

    def authored_pose(self,a,person,t,height_world,x,facing):
        """Shared animation sample for both compositor and directing diagnostics."""
        from .silhouette_rig import BUILDS
        _,_,cw,ch=self.rect
        authored=self.direction["actors"][a["id"]]
        path=a.get("x",.4)
        ease=a.get("ease","ease_in_out")
        act=a.get("action","idle")
        body=height_world*BUILDS.get(person.get("build"),BUILDS["adult"])["height"]
        sz=body*self.unit_height
        physical=cinematic.distance(path,t,ease)*cw/self.xs/max(sz,1e-6)
        phase=2*math.pi*physical/.38+a.get("phase",0)
        facing=cinematic.held(authored.get("facing",facing),t)
        advance=float(_val(path,t+.02,ease))-float(_val(path,max(0,t-.02),ease))
        binding=authored.get("hand_prop")
        desired=None
        weight=0
        if binding:
            prop=next(p for p in self.scene["props"] if p.get("id")==binding)
            if prop is self.portal:
                targetx, targety = self.portal_geometry(t)["handle"]
            else:
                hinge,free,bottom,ph=self.door_geometry(t,prop)
                targetx=hinge+.82*(free-hinge)
                targety=bottom-ph*.5
            desired=[(targetx-x)*cw/self.xs/max(sz,1e-6)*facing,
                     (a.get("ground",GROUND_Y)-targety)*self.unit_height/max(sz,1e-6)]
            weight=cinematic.sample(authored.get("hand_weight",1),t)
            original=cinematic.sample(authored.get("hand",[.08,.52]),t,authored.get("ease","smooth"))
            authored=dict(authored,hand=[u+(v-u)*weight for u,v in zip(original,desired)])
        else:
            if "hand" in authored:
                desired=cinematic.sample(authored["hand"],t,authored.get("ease","smooth"))
                weight=1.
        pose=cinematic.weighted_pose(
            authored,t,phase,person.get("build","adult"),action=act,
            grounded=authored.get("contact",False),distance_units=physical,
            offset=a.get("phase",0)/(2*math.pi),backwards=advance*facing<0)
        status=dict(facing=facing,world_body=body,stance_phase=physical/.38+a.get("phase",0)/(2*math.pi),
                    advancing=abs(advance)>1e-5,desired_hand=desired,hand_weight=weight,
                    action=cinematic.held(authored.get("pose",act),t),contact=authored.get("contact",False))
        return pose,status

    def props(self, canvas, t, front=False):
        """Moving set pieces scripted per shot (e.g. a log being dragged)."""
        d = ImageDraw.Draw(canvas)
        sil = rgb(self.st["silhouette"])
        for p in self.scene.get("props", []):
            if (p.get("layer") == "front") != front:
                continue
            x = float(_val(p.get("x", 0.5), t, p.get("ease", "ease_in_out")))
            w, h = p.get("w", 0.2), p.get("h", 0.03)
            if p.get("kind", "log") == "log":
                a, b = self.to_screen(t, x, GROUND_Y - h), self.to_screen(t, x + w, GROUND_Y + 0.002)
                d.rectangle([a, b], fill=sil)
            elif p["kind"] == "tree":
                self._tree(canvas, t, p, x)
            elif p["kind"] == "door":
                if p is self.portal:
                    continue
                hinge,free,ground,h=self.door_geometry(t,p)
                self._draw_door(d,t,hinge,free,hinge,p.get("w",.09),h,ground,sil)
            elif p["kind"] == "kite":
                # diamond kite with a ragged tail, swaying a little on its snag
                y = float(_val(p.get("y", 0.4), t))
                sz = p.get("size", 0.05)
                K = 1 / self.st["letterbox_ratio"]
                sway = p.get("sway", 1.0) * 0.12 * math.sin(t * 1.7)
                c, sn = math.cos(sway), math.sin(sway)
                def R(dx, dy):
                    return self.to_screen(t, x + (dx * c - dy * sn) * K, y + dx * sn + dy * c)
                d.polygon([R(0, -sz), R(sz * 0.62, -sz * 0.15), R(0, sz * 0.75), R(-sz * 0.62, -sz * 0.15)], fill=sil)
                tail = [R(0, sz * 0.75)]
                for i in range(1, 9):
                    tail.append(R(0.012 * math.sin(t * 2.3 + i * 0.9), sz * 0.75 + i * sz * 0.22))
                d.line(tail, fill=sil, width=max(1, round(self.rect[3] * 0.002)))
                if p.get("string") is not None:
                    # flying kite: a thin sagging line down to a hand at world (x, y)
                    hx, hy = self.to_screen(t, *p["string"])
                    kx, ky = R(0, 0)
                    pts = []
                    for i in range(17):
                        u = i / 16
                        pts.append((kx + (hx - kx) * u, ky + (hy - ky) * u + math.sin(math.pi * u) * abs(hx - kx) * 0.12))
                    d.line(pts, fill=sil, width=max(1, round(self.rect[3] * 0.0012)))

    def door_geometry(self,t,p):
        ease=p.get("ease","smooth")
        hinge=float(_val(p.get("x",.5),t,ease))
        opened=easing.clamp(_val(p.get("open",0),t,ease))
        free=hinge+p.get("w",.09)*math.cos(1.46*opened)
        return hinge,free,p.get("ground",GROUND_Y),p.get("h",.4)

    def _draw_door(self, d, t, hinge, free, x, w, h, ground, sil):
        M=lambda a,b:self.to_screen(t,a,b)
        d.line([M(x,ground),M(x,ground-h),M(x+w,ground-h),M(x+w,ground)],
               fill=sil,width=max(1,round(self.rect[3]*.008)))
        d.polygon([M(hinge,ground),M(hinge,ground-h),M(free,ground-h*.96),
                   M(free,ground-.008)],fill=sil)
        px,py=M(hinge+.82*(free-hinge),ground-h*.5)
        radius=max(1,self.rect[3]*.004)
        d.ellipse((px-radius,py-radius,px+radius,py+radius),fill=(83,49,26))

    def portal_geometry(self, t):
        """Inward swing from a fixed right hinge, viewed nearly front-on (2.5D)."""
        p = self.portal
        x, w = p["x"], p["w"]
        ground, h = p.get("ground", GROUND_Y), p["h"]
        openness = easing.clamp(_val(p.get("open", 0), t, p.get("ease", "smooth")))
        angle = math.radians(83) * openness
        recede = math.sin(angle)
        free = x - w * math.cos(angle) * (1-.17*recede)
        # Uprights stay vertical; only the far edge recedes toward the picture's vanishing height.
        top = ground - h
        leaf = ((x, top), (free, top+.09*h*recede),
                (free, ground-.16*h*recede), (x, ground))
        def on_leaf(u, v):
            (ax, ay), (bx, by), (_, cy), (_, dy) = leaf
            return (ax+(bx-ax)*u, ay+(by-ay)*u+(dy-ay+(cy-by-dy+ay)*u)*v)
        return dict(left=x-w, right=x, top=top, ground=ground, leaf=leaf,
                    handle=on_leaf(.83,.54), on_leaf=on_leaf)

    def draw_portal(self, layer, t):
        """Interior plate, actual jamb occlusion, then the wooden slab in front."""
        p = self.portal_geometry(t)
        l,r,top,g = (p[k] for k in ("left", "right", "top", "ground"))
        M = lambda x,y: self.to_screen(t,x,y)
        sil=rgb(self.st["silhouette"])
        wood = lambda n: tuple(min(255, max(0, v+n)) for v in sil)
        d = ImageDraw.Draw(layer)
        d.rectangle([M(l,top), M(r,g)], fill=wood(15))
        d.polygon([M(l,top), M(r,top), M(r-.009,top+.025), M(r-.009,g-.018),
                   M(l+.010,g-.018), M(l+.010,top+.025)], fill=wood(-9))
        # Warm bounced light on the interior return/floor; there is no scenery behind the hole.
        level=cinematic.sample(self.direction.get("environment",{}).get("lamp",1),t)
        if level > 0:
            d.polygon([M(l,top),M(l+.011,top+.024),M(r-.020,top+.072),
                       M(r-.015,g-.031),M(l+.011,g-.026),M(l,g)],
                      fill=tuple(min(255, v+round(level*n)) for v,n in zip(wood(5),(24,15,7))))
        d.polygon([M(l,g), M(l+.011,g-.026), M(r-.011,g-.026), M(r,g)], fill=wood(8))
        # Only the physical opening admits the puppet after it passes the wall plane.
        # Updating where the actor walks does not move this set occluder.
        box=tuple(round(v) for q in (M(l+.003,top+.006),M(r-.003,g-.002)) for v in q)
        left,up,right,down = (max(0,box[0]),max(0,box[1]),
                             min(layer.width,box[2]),min(layer.height,box[3]))
        if left<right and up<down:
            inside=Image.new("RGBA",layer.size)
            self.actors(inside,t,interior=True)
            layer.alpha_composite(inside.crop((left,up,right,down)),(left,up))
        pts = [M(*point) for point in p["leaf"]]
        d.polygon(pts, fill=wood(22))
        d.line(pts + pts[:1], fill=wood(42), width=max(1,round(layer.height*.003)))
        leaf = p["on_leaf"]
        for u in (.2,.4,.6,.8):
            d.line([M(*leaf(u,.04)),M(*leaf(u,.96))], fill=wood(11),width=max(1,round(layer.height*.0015)))
        for v in (.12,.87):
            d.line([M(*leaf(.04,v)),M(*leaf(.96,v))], fill=wood(34),width=max(1,round(layer.height*.004)))
        # The knob is part of the moving slab and uses precisely the same target as the rig.
        hx,hy=M(*p["handle"])
        yrad=max(1,layer.height*.0048)
        xrad=min(yrad,abs(hx-pts[1][0])*.9)
        d.ellipse([hx-xrad,hy-yrad,hx+xrad,hy+yrad],fill=wood(62))
        jamb=max(1,round(layer.height*.009))
        rail=[M(l,g), M(l,top),M(r,top),M(r,g)]
        d.line(rail,fill=wood(7),width=jamb)
        d.line([M(l-.003,g),M(l-.003,top-.007),M(r+.003,top-.007),M(r+.003,g)],
               fill=wood(45),width=max(1,round(layer.height*.0034)))
        d.line([M(l-.004,g),M(r+.004,g)],fill=wood(28),width=max(1,round(layer.height*.004)))

    def optics(self, layer, plane, t):
        key=self.camera_tracks
        target=key.get("focus")
        if target is None:
            return layer
        nums={name:i for i,name in enumerate(cinematic.LAYERS)}
        c=cinematic.sample([[a,nums[b]] for a,b in target],t,key.get("ease","smooth")) if isinstance(target,list) else nums[target]
        radius=abs(nums[plane]-c)*cinematic.sample(key.get("blur",1.4),t,key.get("ease","smooth"))*self.rect[3]/600
        return layer.filter(ImageFilter.GaussianBlur(radius)) if radius>.12 else layer

    def _tree(self, canvas, t, p, x):
        """Tall tree pivoting about its base. `angle` keyframes (degrees, clockwise = falls
        toward +x) default to ease-in, so the fall starts slowly and accelerates."""
        cx, cy, cw, ch = self.rect
        _, z, _ = self.camera(t)
        H = int(p.get("height", 0.8) * self.unit_height * z)
        sprite = _tree_sprite(H, rgb(self.st["silhouette"]) + (255,), self.scene.get("seed", 7))
        ang = float(_val(p.get("angle", 0.0), t, p.get("angle_ease", "ease_in")))
        rot = sprite.rotate(-ang, resample=Image.Resampling.BICUBIC, center=(sprite.width / 2, sprite.height / 2))
        sx, sy = self.to_screen(t, x, p.get("ground", GROUND_Y) - p.get("sink", 0.0))
        canvas.alpha_composite(rot, (round(sx - sprite.width / 2), round(sy - sprite.height / 2)))

    def ground_shadows(self,layer,t,level):
        """A practical lamp casts approximate cutout shadows on the ground plane."""
        lamps=getattr(self,"lamps",[])
        if not lamps or level<=0:
            return
        shadow=Image.new("RGBA",layer.size)
        draw=ImageDraw.Draw(shadow)
        for a in self.scene.get("actors",[]):
            if a.get("action")=="absence" or t<a.get("enter",0) or t>a.get("exit",self.s["duration"]):
                continue
            x=float(_val(a.get("x",.4),t,a.get("ease","ease_in_out")))
            y=a.get("ground",GROUND_Y)
            px,py=self.to_screen(t,x,y)
            size=a.get("height",.34)
            lx,ly=min(lamps,key=lambda p:abs(p[0]-x))
            if ly>=y:
                continue
            direction=1 if x>=lx else -1
            length=min(.18,abs(x-lx)*size/max(.15,y-ly))
            endx,endy=self.to_screen(t,x+direction*length,y+length*.39)
            fade=int(min(130,level*100/(1+abs(x-lx)*4)))
            draw.polygon([(px-3,py),(px+3,py),(endx+1,endy+1),(endx-1,endy+1)],
                         fill=(11,6,4,fade))
        layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(max(.45,self.rect[3]*.002))))

    def rain_layer(self,layer,t,level,wind):
        """Repeatable angle/velocity streaks; no flash or sound is synthesized."""
        if level<=0:
            return
        w,h=layer.size
        rgba=Image.new("RGBA",(w,h))
        d=ImageDraw.Draw(rgba)
        rng=random.Random(self.scene.get("seed",7)+925)
        for _ in range(round(75*level)):
            v=rng.uniform(.45,.8)
            x=((rng.random()+wind*.10*t)%1)*w
            y=((rng.random()+v*t)%1)*h
            d.line((x,y,x-w*.016*wind,y+h*.044*v),fill=(215,169,118,37),width=1)
        layer.alpha_composite(rgba)

    # ---- glow
    def glow(self, arr, t):
        cx, cy, cw, ch = self.rect
        g = self.st["glow"]
        col = np.array(rgb(g["color"]), np.float32)
        core = np.array(rgb(g["core"]), np.float32)
        _, z, _ = self.camera(t)
        for i, (lx, ly) in enumerate(getattr(self, "lamps", [])):
            fl = fl2 = .5
            if not self.full_bleed:  # keep old lamp flicker for archived projects
                fl = easing.value_noise(self.c["seed"] + i, t * g["flicker_hz"])
                fl2 = easing.value_noise(self.c["seed"] + 99 + i, t * g["flicker_hz"] * 0.37)
            inten = g["flicker_min"] + (g["flicker_max"] - g["flicker_min"]) * (0.65 * fl + 0.35 * fl2)
            R = g["radius"] * self.unit_height * z * (1 + g["radius_wobble"] * (fl2 - 0.5) * 2)
            sx, sy = self.to_screen(t, lx, ly)
            x0, x1 = int(max(0, sx - R * 2.2)), int(min(cw, sx + R * 2.2))
            y0, y1 = int(max(0, sy - R * 2.2)), int(min(ch, sy + R * 2.2))
            if x1 <= x0 or y1 <= y0:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d2 = ((xx - sx) ** 2 + (yy - sy) ** 2) / (R * R)
            bloom = (np.exp(-d2 * 1.6) * 0.8 + np.exp(-d2 * 7) * 0.75 + np.exp(-d2 * 40) * 0.6) * inten
            rc = max(1.5, R * 0.085)
            bulb = np.clip(1.8 - np.sqrt(d2) * R / rc, 0, 1)
            sub = arr[y0:y1, x0:x1]
            sub += bloom[..., None] * col * 0.62
            sub[:] = sub * (1 - bulb[..., None]) + core * bulb[..., None]

    # ---- frame
    def frame(self, seconds, n=None, *, title_overlay=True):
        s, c = self.s, self.c
        w, h = self.size
        cx, cy, cw, ch = self.rect
        t = seconds
        if n is None:
            n = int(round(seconds * c["fps"]))
        if s.get("layout") in ("title",):
            return self.title_frame(t, n)
        arr = self.picture(t, n)
        out = Image.new("RGB", (w, h), (0, 0, 0))
        out.paste(Image.fromarray(arr), (cx, cy))
        if s.get("layout") == "end" or s.get("transition") == "fade_black":
            u = t / s["duration"]
            if s.get("layout") == "end" or s.get("transition") == "fade_black":
                k = easing.ease_in_out((u - 0.35) / 0.65)
                out = Image.blend(out, Image.new("RGB", out.size), k)
        if s.get("transition") == "fade_in" and t < 0.8:
            out = Image.blend(Image.new("RGB", out.size), out, easing.ease_in_out(t / 0.8))
        if self.direction.get("edit"):
            edit = self.direction["edit"]
            how, span = edit["kind"], edit.get("seconds", .55)
            if how == "fade_in" and t < span:
                out = Image.blend(Image.new("RGB", out.size),out,easing.smoothstep(t/span))
            elif how == "fade_out" and t > s["duration"]-span:
                out = Image.blend(out,Image.new("RGB",out.size),easing.smoothstep((t-s["duration"]+span)/span))
            elif how in ("crossfade","object_wipe") and t < span:
                plate = self.incoming_frame()
                if plate is not None and how == "crossfade":
                    out = Image.blend(plate,out,easing.smoothstep(t/span))
                elif plate is not None:
                    obj=next(p for p in self.scene["props"] if p.get("id")==edit["prop"])
                    x=float(_val(obj.get("x",.5),t,obj.get("ease","smooth")))
                    edge,_=self.to_screen(t,x,GROUND_Y)
                    edge,_=self.rolled(t,edge,ch/2)
                    edge=round(cx+edge)
                    mask=Image.new("L",out.size)
                    md=ImageDraw.Draw(mask)
                    if edit.get("direction","right")=="right":
                        if edge>0:md.rectangle((0,0,min(w,edge),h),fill=255)
                    elif edge<w:
                        md.rectangle((max(0,edge),0,w,h),fill=255)
                    out=Image.composite(out,plate,mask)
        if title_overlay and self.opening_title is not None:
            opening_title.burn(out,t,self.opening_title)
        self.overlay_text(out, t)
        return out

    def incoming_frame(self):
        if self._incoming is None:
            self._incoming = False
            path=self.ep/"shots.json"
            if path.exists():
                timeline=load(path)
                idx=next((i for i,r in enumerate(timeline) if r["id"]==self.s["id"]),0)
                if idx:
                    prior=timeline[idx-1]
                    stage=KelirStage(self.ep,prior,self.c,self.size)
                    sec=max(0,prior["duration"]-1/self.c["fps"])
                    cx,cy,_,_=stage.rect
                    plate=Image.new("RGB",self.size)
                    if prior.get("layout")=="title":
                        plate=stage.title_frame(sec, max(0,prior["frames"]-1))
                    else:
                        plate.paste(Image.fromarray(stage.picture(sec,max(0,prior["frames"]-1))),(cx,cy))
                    self._incoming=plate
        return self._incoming or None

    def picture(self, t, n):
        if self.screen is not None:
            return self.screen.picture(t)
        if self.perspective is not None:
            return self.perspective.picture(t)
        cx, cy, cw, ch = self.rect
        img = Image.fromarray(np.uint8(self.sky)).convert("RGBA")
        img.alpha_composite(self.optics(self._sample("far", t, self.depth_planes["far"]),"far",t))
        img.alpha_composite(self.optics(self._sample("mid", t, self.depth_planes["mid"]),"mid",t))
        arr = np.asarray(img.convert("RGB"), np.float32)
        x, z, _ = self.camera(t)
        fogc = self.fog_color()
        density = self.scene.get("fog", 1.0) * self.c.get("fog_density", 0.6) / 0.6
        env=self.direction.get("environment",{})
        density *= cinematic.sample(env.get("fog",1),t)
        wind=cinematic.sample(env.get("wind",1),t)
        drift=cinematic.integral(env.get("wind",1),t)
        fg = self.st["fog"]
        for idx, (tile, op, speed) in enumerate(((self.fog_tiles[0], fg["back_opacity"], fg["speed"]), (self.fog_tiles[1], fg["back_opacity"] * 0.6, fg["speed"] * 0.6))):
            off = int((drift * speed * cw + x * cw / self.xs * z) % tile.shape[1])
            a = np.roll(tile, -off, axis=1)[:, :cw] * op * density
            arr = arr * (1 - a[..., None]) + fogc * a[..., None]
        layer = Image.fromarray(np.uint8(np.clip(arr, 0, 255))).convert("RGBA")
        layer.alpha_composite(self._sample("fg", t, 1.0))
        self.ground_shadows(layer,t,cinematic.sample(env.get("shadow",0),t)
                            *cinematic.sample(env.get("lamp",1),t))
        self.props(layer, t)
        if self.portal:
            self.draw_portal(layer,t)
        if self.direction:
            puppet_plane=Image.new("RGBA",(cw,ch))
            self.actors(puppet_plane,t)
            layer.alpha_composite(self.optics(puppet_plane,"actor",t))
            occluders=Image.new("RGBA",(cw,ch))
            self.props(occluders,t,front=True)
            layer.alpha_composite(self.optics(occluders,"front",t))
        else:
            self.actors(layer, t)
        self.rain_layer(layer,t,cinematic.sample(env.get("rain",0),t),wind)
        arr = np.asarray(layer.convert("RGB"), np.float32)
        tile = self.fog_tiles[0]
        off = int((drift * fg["speed"] * 1.6 * cw + x * cw / self.xs * z * 1.1 + cw * 0.5) % tile.shape[1])
        a = np.roll(tile, -off, axis=1)[:, :cw] * fg["front_opacity"] * density
        arr = arr * (1 - a[..., None]) + fogc * a[..., None]
        arr = arr * self.vignette
        lamp = cinematic.sample(env.get("lamp",1),t)
        if lamp == 1:
            self.glow(arr, t)
        elif lamp > 0:
            lit=arr.copy()
            self.glow(lit,t)
            arr += (lit-arr)*lamp
        arr = arr + self.paper + self._grain_frame(n)
        return self.rotate_picture(np.uint8(np.clip(arr, 0, 255)),t)

    # ---- title card (plain fade; animated curtains were removed upstream)
    def title_frame(self, t, n):
        s = self.s
        w, h = self.size
        cx, cy, cw, ch = self.rect
        u = t / s["duration"]
        out = Image.new("RGB", (w, h), (0, 0, 0))
        reveal = self.next_stage()
        open_k = easing.ease_in_out((u - 0.62) / 0.38)
        if reveal is not None and open_k > 0:
            pic = Image.new("RGB", (w, h), (0, 0, 0))
            pic.paste(Image.fromarray(reveal.picture(0, n)), (cx, cy))
            out = Image.blend(out, pic, open_k)
        a_in = easing.ease_in_out(t / 0.9)
        a_out = 1 - easing.ease_in_out((u - 0.55) / 0.15)
        alpha = max(0.0, min(a_in, a_out))
        if alpha > 0:
            tt = self.st["title"]
            c = self.c
            scale = 1 + 0.05 * easing.sine_in_out(u)
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)
            title = s.get("title") or c.get("title") or ""
            title_font = c.get("title_font") or tt["font"]
            max_w = cw * 0.84
            ft = _fit(d, title_font, title, ch * tt.get("size", 0.12) * scale, max_w)
            mid_y = cy + ch * 0.46
            col = rgb(c.get("title_color") or tt["color"])
            d.text((w / 2, mid_y), title, font=ft, fill=col + (255,), anchor="ms")
            lw = min(max(cw * 0.21, d.textlength(title, font=ft) * 0.30), cw * 0.33) * scale
            ly = mid_y + ch * 0.065 * scale
            lc = rgb(tt["line_color"]) + (255,)
            d.line([(w / 2 - lw, ly), (w / 2 - ch * 0.012, ly)], fill=lc, width=max(1, round(ch / 360)))
            d.line([(w / 2 + ch * 0.012, ly), (w / 2 + lw, ly)], fill=lc, width=max(1, round(ch / 360)))
            r = ch * 0.006
            d.polygon([(w / 2, ly - r), (w / 2 + r, ly), (w / 2, ly + r), (w / 2 - r, ly)], fill=lc)
            # second line: the title-card subtitle (`subtitle_line`); the old `byline` key is a fallback alias
            sub_line = c.get("subtitle_line") or c.get("byline") or ""
            if sub_line:
                sf = c.get("subtitle_line_font") or tt.get("subtitle_font") or tt.get("byline_font")
                track = tt.get("subtitle_tracking", 0.3)   # letter spacing, in em
                size = ch * 0.036 * scale
                bf = _font(sf, size)
                while _tracked_width(d, sub_line.upper(), bf, track) > cw * 0.8 and bf.size > 8:
                    bf = _font(sf, bf.size - 1)
                sc = rgb(c.get("subtitle_line_color") or tt.get("subtitle_color", "#E3C9A0"))
                _draw_tracked(d, (w / 2, ly + ch * 0.085 * scale), sub_line.upper(), bf, track, sc + (255,))
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
            glow = layer.filter(ImageFilter.GaussianBlur(ch * tt.get("glow_radius", 0.008)))
            if tt.get("glow"):
                halo = Image.new("RGBA", layer.size, rgb(tt["glow"]) + (0,))
                halo.putalpha(glow.getchannel("A").point(lambda v: min(255, int(v * 2.2))))
                glow = halo
            base = out.convert("RGBA")
            if tt.get("glow"):
                off = max(1, round(ch * 0.004))
                sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
                sh.paste((0, 0, 0, 210), (off, off), layer.getchannel("A"))
                base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(ch * 0.004)))
            base.alpha_composite(glow)
            base.alpha_composite(layer)
            out = base.convert("RGB")
        self.overlay_text(out, t, subtitles=False)
        return out

    def next_stage(self):
        if self.timeline is None:
            try:
                rows = load(self.ep / "shots.json")
                idx = next(i for i, r in enumerate(rows) if r["id"] == self.s["id"])
                self.timeline = KelirStage(self.ep, rows[idx + 1], self.c, self.size) if idx + 1 < len(rows) else False
            except (StopIteration, FileNotFoundError, IndexError):
                self.timeline = False
        return self.timeline or None

    # ---- text
    def overlay_text(self, out, t, subtitles=True):
        w, h = out.size
        cx, cy, cw, ch = self.rect
        d = ImageDraw.Draw(out, "RGBA")
        sub = self.st["subtitle"]
        if subtitles and self.c.get("subtitles", True) and self.screen is not None:
            now=self.s["start"]+t
            if self.caption_rows is not None:
                for row in self.caption_rows:
                    if row["burn"] and row["start"]<=now<row["end"]:
                        if row["zone"]=="top":
                            from .caption_track import burn
                            burn(out,now,self.caption_rows)
                        else:
                            shadow_screen.caption(out,row["text"])
                        break
            else:
                for start,end,line,speaker,_ in self.styled_subs:
                    if start<=now<end:
                        shadow_screen.caption(out,(speaker+": " if speaker else "")+line)
                        break
        elif subtitles and self.c.get("subtitles",True) and self.caption_rows is not None:
            from .caption_track import burn
            burn(out,self.s["start"]+t,self.caption_rows)
        elif subtitles and self.c.get("subtitles", True):
            now = self.s["start"] + t
            for start, end, line, speaker, kind in self.styled_subs:
                if start <= now < end:
                    bar = h - (cy + ch)
                    size = h * sub["size"] if bar > h * 0.06 else h * sub["size"] * 0.9
                    ft = _font(sub["font"], size)
                    lines = line.splitlines()
                    if speaker:
                        lines[0] = speaker + ": " + lines[0]
                    yc = (cy + ch + h) / 2 if bar > h * 0.06 else cy + ch * 0.92
                    stroke = 0
                    if self.full_bleed:
                        max_w=w*.82
                        ft=_fit(d,sub["font"],max(lines,key=lambda x:d.textlength(x,font=ft)),h*sub["size"],max_w)
                        yc=h*.865
                        stroke=max(1,round(h*.0012))
                    step = ft.size * 1.2 if self.full_bleed else size * 1.2
                    for j, part in enumerate(lines):
                        y = yc + (j - (len(lines) - 1) / 2) * step
                        d.text((w / 2, y), part, font=ft, fill=rgb(sub["color"]) + (255,), anchor="mm",
                               stroke_width=stroke,stroke_fill=(14,8,5,255))
                    break
        wm = self.st["watermark"]
        text = self.c.get("watermark", wm.get("text", ""))
        if text:
            ft = _font(self.st["subtitle"]["font"], h * wm["size"])
            a = int(255 * wm["opacity"])
            idx = int(self.s["id"][2:]) if self.s["id"][2:].isdigit() else 0
            if idx % 3 == 2:
                pos, anchor = (cx + cw * 0.04, cy + ch * 0.36), "lm"
            else:
                pos, anchor = (w - cw * 0.03, max(cy / 2, h * 0.035)), "rm"
            d.text(pos, text, font=ft, fill=(235, 228, 216, a), anchor=anchor)
