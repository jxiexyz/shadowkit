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

from . import easing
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


def content_rect(size, st):
    w, h = size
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
        scene.update(custom)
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
    def __init__(self, ep, shot, cfg, size, cues=()):
        self.ep, self.s, self.c, self.size = ep, shot, cfg, size
        self.st = preset(cfg)
        self.people = load(ep / "characters.json")
        self.by_id = {p["id"]: p for p in self.people}
        self.styled_subs = styled_pages(cues, cfg)
        self.rect = content_rect(size, self.st)
        _, _, cw0, ch0 = self.rect
        # World x is in landscape picture widths. A portrait picture shows a narrower
        # slice of the same stage so sets, domes and actors keep their proportions.
        self.xs = 1.0 if cw0 >= ch0 else self.st.get("portrait_view_width") or (cw0 / ch0) / self.st["letterbox_ratio"]
        self.scene = scene_for(shot, cfg, self.people)
        if self.xs < 1 and not shot.get("kelir"):
            self._portrait_compress()
        self.timeline = None
        self._world = {}
        self._bg_cache = {}
        self._grain = None
        cx, cy, cw, ch = self.rect
        self.sky = self._sky(cw, ch)
        self.vignette = self._vignette(cw, ch)
        self.fog_tiles = self._fog(cw, ch)
        self.paper = self._paper(cw, ch)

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
        ay = float(cam.get("anchor_y", 0.66))
        half = 0.5 * self.xs / z
        x = min(max(x, half + self.scene.get("world_min", -0.6)), self.scene.get("world_max", 1.8) - half)
        return x, z, ay

    def view(self, t, parallax=1.0):
        x, z, ay = self.camera(t)
        x0 = 0.5 + (x - 0.5) * parallax
        return (x0 - 0.5 * self.xs / z, ay - ay / z, x0 + 0.5 * self.xs / z, ay + (1 - ay) / z)

    def to_screen(self, t, x, y):
        l, tp, r, b = self.view(t)
        cx, cy, cw, ch = self.rect
        return ((x - l) / (r - l) * cw, (y - tp) / (b - tp) * ch)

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
        if name == "far":
            x0, x1 = 0.5 + (x0 - 0.5) * 0.75 - 0.05, 0.5 + (x1 - 0.5) * 0.75 + 0.05
        if name == "mid":
            x0, x1 = 0.5 + (x0 - 0.5) * 0.9 - 0.05, 0.5 + (x1 - 0.5) * 0.9 + 0.05
        ss = 2 if cw / self.xs * zmax * (x1 - x0) * 2 < 7000 else 1
        ppw, pph = cw * zmax * ss / self.xs, ch * zmax * ss
        Y0, Y1 = -0.25, 1.25  # vertical world range (covers zoom < 1)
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
                d.rectangle([M(x0, -0.25), M(x1, 1.25)], fill=sil + (90,))
            if fam in ("village", "grove", "graveyard") and sc.get("palms", True):
                x = x0 - rng.uniform(0, 0.2)
                while x < x1 + 0.2:
                    palm(d, M, S, x, HOUSE_BASE, rng.uniform(0.62, 0.8), rng, col, lean=rng.uniform(-0.05, 0.07))
                    x += rng.uniform(0.26, 0.4)
            for m in [m for m in sc.get("mosques", []) if m.get("plane") == "far"]:
                mosque(d, M, m.get("x", 0.6), HOUSE_BASE - 0.02, m.get("scale", 0.3), 1 / self.st["letterbox_ratio"], col, hazed(min(1.2, haze["far"] + 0.35)), m.get("lit", True), m.get("minaret", 1))
            if fam == "grove":
                x = x0
                while x < x1:
                    tree(d, M, S, x, HOUSE_BASE, rng.uniform(0.35, 0.55), col, rng)
                    x += rng.uniform(0.12, 0.2)
        elif name == "mid":
            col = hazed(haze["mid"])
            hole = hazed(min(0.95, haze["mid"] + 0.28))
            if fam in ("village", "graveyard", "grove"):
                x = x0 - rng.uniform(0.05, 0.2)
                while x < x1 + 0.1:
                    hs = sc.get("house_scale", 1.0)
                    wdt = rng.uniform(0.2, 0.25) * hs
                    hgt = rng.uniform(0.5, 0.58) * hs
                    if fam != "grove" or rng.random() < 0.4:
                        house(d, M, x, HOUSE_BASE, wdt, hgt, col, hole, fence=rng.random() < 0.6)
                    x += wdt + rng.uniform(0.04, 0.1) * hs
            d.rectangle([M(x0, HOUSE_BASE), M(x1, 1.25)], fill=hazed(haze["mid"] + (1 - haze["mid"]) * 0.25))
            K = 1 / self.st["letterbox_ratio"]
            for m in [m for m in sc.get("mosques", []) if m.get("plane", "mid") == "mid"]:
                mosque(d, M, m.get("x", 0.6), HOUSE_BASE + 0.002, m.get("scale", 0.4), K, hazed(m.get("haze", haze["mid"] * 0.8)),
                       hazed(min(1.2, haze["mid"] + 0.55)), m.get("lit", True), m.get("minaret", 1))
            if fam == "interior":
                d.rectangle([M(x0, -0.25), M(x1, 1.25)], fill=sil + (200,))
                win = sc.get("window_x", 0.5)
                d.rectangle([M(win - 0.14, 0.2), M(win + 0.14, 0.62)], fill=(0, 0, 0, 0))  # window shows the sky
                for i in range(1, 4):
                    d.line([M(win - 0.14 + i * 0.07, 0.2), M(win - 0.14 + i * 0.07, 0.62)], fill=sil + (255,), width=max(1, round(S * 0.006)))
        elif name == "fg":
            fill = sil + (255,)
            plank = tuple(min(255, c + 16) for c in sil) + (255,)
            ground = rgb(self.st["ground"]) + (255,)
            d.rectangle([M(x0, GROUND_Y), M(x1, 1.25)], fill=ground)
            d.rectangle([M(x0, GROUND_Y), M(x1, GROUND_Y + 0.006)], fill=fill)
            porch = sc.get("porch")
            if porch and fam != "interior":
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
        sy = img.height / 1.5
        box = ((l - x0) * sx, (tp + 0.25) * sy, (r - x0) * sx, (b + 0.25) * sy)
        key = (name, tuple(round(v, 2) for v in box))
        hit = self._bg_cache.get(key)
        if hit is None:
            hit = img.transform((cw, ch), Image.Transform.EXTENT, box, Image.Resampling.BILINEAR)
            if len(self._bg_cache) > 24:
                self._bg_cache.clear()
            self._bg_cache[key] = hit
        return hit

    # ---- actors
    def actors(self, canvas, t):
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
            hpx = height_world * ch * z
            dist = _path_distance(xv, t, ease) * cw / self.xs  # in px at zoom 1
            stride = a.get("stride", 0.8 if act != "pull" else 0.66) * a.get("height", 0.34) * ch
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
            img, (ax, ay) = figure_image(person, act, t + a.get("t_offset", 0.0), hpx, facing, phase, self.st["silhouette"], extra, strength)
            if act in ("apparition", "reveal", "disappear"):
                k = easing.ease_in_out(t / 2.0)
                k = 1 - k if act == "disappear" else k
                img.putalpha(img.getchannel("A").point(lambda v: int(v * k)))
            sx, sy = self.to_screen(t, x, a.get("ground", GROUND_Y))
            canvas.alpha_composite(img, (round(sx - ax), round(sy - ay)))
            rope = a.get("rope_to")
            if rope is not None:
                d = ImageDraw.Draw(canvas)
                hx, hy = sx - facing * hpx * 0.17, sy - hpx * 0.43
                tx, ty = self.to_screen(t, x + rope[0], rope[1])
                d.line([(hx, hy), ((hx + tx) / 2, max(hy, ty) + hpx * 0.03), (tx, ty)], fill=rgb(self.st["silhouette"]), width=max(1, round(hpx * 0.012)))

    def props(self, canvas, t):
        """Moving set pieces scripted per shot (e.g. a log being dragged)."""
        d = ImageDraw.Draw(canvas)
        sil = rgb(self.st["silhouette"])
        for p in self.scene.get("props", []):
            x = float(_val(p.get("x", 0.5), t, p.get("ease", "ease_in_out")))
            w, h = p.get("w", 0.2), p.get("h", 0.03)
            if p.get("kind", "log") == "log":
                a, b = self.to_screen(t, x, GROUND_Y - h), self.to_screen(t, x + w, GROUND_Y + 0.002)
                d.rectangle([a, b], fill=sil)
            elif p["kind"] == "tree":
                self._tree(canvas, t, p, x)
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

    def _tree(self, canvas, t, p, x):
        """Tall tree pivoting about its base. `angle` keyframes (degrees, clockwise = falls
        toward +x) default to ease-in, so the fall starts slowly and accelerates."""
        cx, cy, cw, ch = self.rect
        _, z, _ = self.camera(t)
        H = int(p.get("height", 0.8) * ch * z)
        sprite = _tree_sprite(H, rgb(self.st["silhouette"]) + (255,), self.scene.get("seed", 7))
        ang = float(_val(p.get("angle", 0.0), t, p.get("angle_ease", "ease_in")))
        rot = sprite.rotate(-ang, resample=Image.Resampling.BICUBIC, center=(sprite.width / 2, sprite.height / 2))
        sx, sy = self.to_screen(t, x, p.get("ground", GROUND_Y) - p.get("sink", 0.0))
        canvas.alpha_composite(rot, (round(sx - sprite.width / 2), round(sy - sprite.height / 2)))

    # ---- glow
    def glow(self, arr, t):
        cx, cy, cw, ch = self.rect
        g = self.st["glow"]
        col = np.array(rgb(g["color"]), np.float32)
        core = np.array(rgb(g["core"]), np.float32)
        _, z, _ = self.camera(t)
        for i, (lx, ly) in enumerate(getattr(self, "lamps", [])):
            fl = easing.value_noise(self.c["seed"] + i, t * g["flicker_hz"])
            fl2 = easing.value_noise(self.c["seed"] + 99 + i, t * g["flicker_hz"] * 0.37)
            inten = g["flicker_min"] + (g["flicker_max"] - g["flicker_min"]) * (0.65 * fl + 0.35 * fl2)
            R = g["radius"] * ch * z * (1 + g["radius_wobble"] * (fl2 - 0.5) * 2)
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
    def frame(self, seconds, n=None):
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
        self.overlay_text(out, t)
        return out

    def picture(self, t, n):
        cx, cy, cw, ch = self.rect
        img = Image.fromarray(np.uint8(self.sky)).convert("RGBA")
        img.alpha_composite(self._sample("far", t, 0.75))
        img.alpha_composite(self._sample("mid", t, 0.9))
        arr = np.asarray(img.convert("RGB"), np.float32)
        x, z, _ = self.camera(t)
        fogc = self.fog_color()
        density = self.scene.get("fog", 1.0) * self.c.get("fog_density", 0.6) / 0.6
        fg = self.st["fog"]
        for idx, (tile, op, speed) in enumerate(((self.fog_tiles[0], fg["back_opacity"], fg["speed"]), (self.fog_tiles[1], fg["back_opacity"] * 0.6, fg["speed"] * 0.6))):
            off = int((t * speed * cw + x * cw / self.xs * z) % tile.shape[1])
            a = np.roll(tile, -off, axis=1)[:, :cw] * op * density
            arr = arr * (1 - a[..., None]) + fogc * a[..., None]
        layer = Image.fromarray(np.uint8(np.clip(arr, 0, 255))).convert("RGBA")
        layer.alpha_composite(self._sample("fg", t, 1.0))
        self.props(layer, t)
        self.actors(layer, t)
        arr = np.asarray(layer.convert("RGB"), np.float32)
        tile = self.fog_tiles[0]
        off = int((t * fg["speed"] * 1.6 * cw + x * cw / self.xs * z * 1.1 + cw * 0.5) % tile.shape[1])
        a = np.roll(tile, -off, axis=1)[:, :cw] * fg["front_opacity"] * density
        arr = arr * (1 - a[..., None]) + fogc * a[..., None]
        arr = arr * self.vignette
        self.glow(arr, t)  # practical lights sit "in" the scene, after the lens vignette
        arr = arr + self.paper + self._grain_frame(n)
        return np.uint8(np.clip(arr, 0, 255))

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
        if subtitles and self.c.get("subtitles", True):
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
                    step = size * 1.2
                    for j, part in enumerate(lines):
                        y = yc + (j - (len(lines) - 1) / 2) * step
                        d.text((w / 2, y), part, font=ft, fill=rgb(sub["color"]) + (255,), anchor="mm")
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
