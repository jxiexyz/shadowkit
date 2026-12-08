"""The fixed stage is wider than the camera gate. Coordinates belong to the set."""

from PIL import Image, ImageDraw, ImageFilter
import random
import math
from .common import ROOT, load, digest, save, config
from .set_dressing import dress
from .lighting_engine import paper_sky, fog_tile

W, H = 1080, 608
NAMES = [
    "sky",
    "distance",
    "vegetation",
    "structure",
    "fog",
    "interaction",
    "foreground",
    "overlay",
]


def plane():
    return Image.new("RGBA", (W, H))


def palm(d, x, y, size, col, rng):
    top = (x + size * 0.12, y - size)
    d.polygon(
        [(x - 3, y), (x + 4, y), (top[0] + 2, top[1]), (top[0] - 1, top[1])], fill=col
    )
    for side in [-1, 1]:
        for slope in [-0.33, -0.12, 0.16, 0.35]:
            prev = top
            for j in range(1, 16):
                u = j / 15
                px = top[0] + side * u * size * (0.37 + abs(slope) * 0.3)
                py = top[1] + size * (slope * u + 0.22 * u * u)
                d.line([prev, (px, py)], fill=col, width=2)
                length = size * 0.14 * math.sin(math.pi * u) ** 0.7
                d.polygon(
                    [
                        (px, py),
                        (px + side * 5, py + length * 0.2),
                        (px + side * length * 0.7, py + length),
                    ],
                    fill=col,
                )
                prev = (px, py)


def house(d, x, y, s, col, detail=False):
    def poly(pts, fill):
        d.polygon([(x + a * s, y + b * s) for a, b in pts], fill=fill)

    poly([(4, 0), (130, 0), (130, -68), (4, -68)], col)
    poly([(-15, -65), (24, -107), (78, -121), (148, -67), (144, -62)], col)
    if detail:
        for j in range(8, 129, 8):
            d.line([(x + j * s, y), (x + j * s, y - 64 * s)], fill="#43291c", width=1)
        poly([(47, 0), (77, 0), (77, -54), (47, -54)], "#26180f")
        poly([(89, -26), (116, -26), (116, -48), (89, -48)], "#a66d36")
        for j in range(90, 117, 6):
            d.line(
                [(x + j * s, y - 48 * s), (x + j * s, y - 26 * s)], fill=col, width=2
            )
        for j in range(6):
            off = j * 5
            d.line(
                [
                    (x + (-12 + off) * s, y - (66 + off) * s),
                    (x + (25 + off) * s, y - (104 + off * 0.36) * s),
                ],
                fill="#815733",
            )


def grove(d, rng, count, col):
    for _ in range(count):
        x = rng.randrange(W)
        h = rng.randrange(85, 270)
        base = H * 0.81
        d.line([(x, base), (x + 15, base - h)], fill=col, width=rng.randrange(2, 5))
        for j in range(6):
            py = base - h + j * h / 9
            side = (-1) ** j
            d.polygon(
                [(x + 13, py), (x + side * 26, py - 18), (x + side * 14, py - 5)],
                fill=col,
            )


def build(folder, loc, cfg, kind, cutouts=()):
    spec = load(ROOT / "assets/environments/catalog.json")[loc]
    folder.mkdir(parents=True, exist_ok=True)
    fingerprint = digest(
        cfg["seed"],
        cfg["film_grain"],
        cfg["fog_density"],
        cfg.get("palette"),
        kind,
        spec,
        cutouts,
        ROOT / "configs/visual_style.yaml",
        ROOT / "configs/lighting_presets.yaml",
        ROOT / "core/set_dressing.py",
        ROOT / "core/environment_engine.py",
        ROOT / "core/lighting_engine.py",
    )
    missing = set(NAMES)
    if (folder / "key.json").exists() and load(folder / "key.json") == fingerprint:
        for name in NAMES:
            try:
                with Image.open(folder / (name + ".png")) as plate:
                    if plate.size != (W, H):
                        continue
                    plate.verify()
                missing.remove(name)
            except (OSError, SyntaxError):
                pass
        if not missing:
            return
    rng = random.Random(cfg["seed"] + spec["variant"])
    layers = [plane() for _ in NAMES]
    layers[0] = paper_sky(W, H, cfg, kind).convert("RGBA")
    d = ImageDraw.Draw(layers[1])
    ridge = [
        (x, 342 + 15 * math.sin(x * 0.012) + 8 * math.cos(x * 0.027))
        for x in range(-5, W + 8, 7)
    ]
    d.polygon(ridge + [(W, H), (0, H)], fill="#a67443")
    for x in range(-40, W + 1, 142):
        house(d, x + rng.randrange(40), 437, rng.uniform(0.52, 0.82), "#95653b")
    for x in [40, 245, 306, 569, 688, 729, 987]:
        palm(d, x, 423, rng.randrange(98, 185), "#967044", rng)
    layers[1] = layers[1].filter(ImageFilter.GaussianBlur(1.35))
    d = ImageDraw.Draw(layers[2])
    if spec["family"] == "grove":
        grove(d, rng, 42, "#714c30")
    else:
        for x in [69, 122, 329, 972, 1050]:
            palm(d, x, 460, rng.randrange(135, 214), "#745033", rng)
    for _ in range(160):
        x = rng.randrange(W)
        y = rng.randrange(425, 466)
        d.polygon([(x - 7, 470), (x, y), (x + 9, 470)], fill="#785337")
    d = ImageDraw.Draw(layers[3])
    d.polygon(
        [(0, 455), (260, 450), (590, 454), (W, 442), (W, H), (0, H)], fill="#65442f"
    )
    d.polygon(
        [
            (0, 512),
            (185, 493),
            (720, 462),
            (W, 465),
            (W, 484),
            (450, 513),
            (190, H),
            (0, H),
        ],
        fill="#906442",
    )
    if spec["family"] == "village":
        house(d, 56, 450, 1.23, "#593923", True)
        house(d, 936, 448, 1.1, "#503521", True)
    if spec["family"] == "interior":
        for x in range(0, W, 45):
            if not 330 < x < 750:
                d.rectangle((x, 0, x + 43, 486), fill="#553622", outline="#342316")
        d.rectangle((330, 135, 750, 151), fill="#412919")
        d.rectangle((520, 135, 529, 453), fill="#4b3020")
    # Raised roadside watch pavilion and hollow slit drum
    x = 824
    d.polygon(
        [
            (x - 117, 321),
            (x - 67, 267),
            (x - 18, 245),
            (x + 15, 255),
            (x + 79, 307),
            (x + 106, 322),
        ],
        fill="#38281c",
    )
    for j in range(28):
        px = x - 112 + j * 7
        d.line(
            [
                (px, 320),
                (
                    max(x - 69, min(x + 50, px + 13)),
                    max(265, 316 - 38 * math.sin(j / 28 * math.pi)),
                ),
            ],
            fill="#60432a",
            width=2,
        )
        d.line([(px, 320), (px - 2, 324 + rng.randrange(4))], fill="#38281c", width=2)
    for px in [x - 77, x + 71]:
        d.rectangle((px, 319, px + 7, 475), fill="#3c2a1d")
    d.rectangle((x - 92, 451, x + 85, 458), fill="#3b291d")
    for px in [x + 28, x + 53]:
        d.line([(px, 321), (px, 358)], fill="#483420", width=2)
    d.rounded_rectangle((x + 18, 351, x + 64, 370), 8, fill="#382419")
    d.line([(x + 28, 361), (x + 56, 357)], fill="#b47d43", width=2)
    dress(layers[3], loc)
    layers[4] = fog_tile(W, H, cfg["seed"], cfg["fog_density"])
    d = ImageDraw.Draw(layers[6])
    for side in [1, -1]:
        off = 0 if side == 1 else W

        def pt(a, b):
            return (off + side * a, b)

        d.polygon(
            [
                pt(0, 520),
                pt(34, 476),
                pt(44, 216),
                pt(108, 107),
                pt(182, 44),
                pt(180, 38),
                pt(89, 93),
                pt(53, 136),
                pt(60, 0),
                pt(0, 0),
            ],
            fill="#221a13",
        )
        for j in range(115):
            px = rng.randrange(0, 192)
            py = rng.randrange(-35, 85) - px * 0.15
            d.polygon(
                [
                    pt(px, py),
                    pt(px + 20, py + 5),
                    pt(px + 32, py + 23),
                    pt(px + 8, py + 12),
                ],
                fill=rng.choice(["#302319", "#241b13", "#3f2c1c"]),
            )
    d.polygon(
        [(0, 555), (180, 550), (370, 565), (650, 556), (W, 534), (W, H), (0, H)],
        fill="#302319",
    )
    for _ in range(180):
        x = rng.randrange(W)
        y = 555 + 9 * math.sin(x / W * math.pi)
        d.polygon(
            [(x - 2, y + 8), (x + 2, y - rng.randrange(4, 18)), (x + 4, y + 7)],
            fill="#382719",
        )
    if cutouts:
        inks = cfg.get('palette') or config('visual_style')['palette']
        for shape in cutouts:
            layer = layers[NAMES.index(shape['plane'])]
            points = [(round(x * (W - 1)), round(y * (H - 1))) for x, y in shape['points']]
            ImageDraw.Draw(layer).polygon(points, fill=inks[shape['ink']])
    for n, im in zip(NAMES, layers):
        if n in missing:
            stage = folder / (n + ".partial.png")
            im.save(stage)
            stage.replace(folder / (n + ".png"))
    save(folder / "key.json", fingerprint)
