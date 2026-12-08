from math import sin, cos, radians
from PIL import Image, ImageDraw, ImageOps
from .animation_engine import pose
from .common import save, validate

ARCHETYPES = [
    "sosok_berkain",
    "tanpa_wajah",
    "penunggu_sumur",
    "balik_pintu",
    "duduk_diam",
    "bahu_panjang",
    "balik_pohon",
]


def bible(cfg):
    people = [
        dict(
            id=cfg["actor_id"],
            name=cfg["actor_name"],
            kind="human",
            height=1.0,
            appearance="gelung rendah, ikat kepala bersimpul, selempang lurik, sarung gelap, membawa lentera",
        ),
        dict(
            id=cfg["entity_id"],
            name="Si Lipat",
            kind="sosok_berkain",
            height=1.08,
            appearance="kepala miring di bawah tudung lipat, tiga jahitan turun dari bahu kiri",
        ),
    ]
    for p in people:
        validate("character", p)
    return people


def puppet(person, action="stand", t=0, view="side", strength=1, parts=None):
    canvas = Image.new("RGBA", (180, 240))
    p = pose(action, t, strength)
    records = {}

    def layer(name, pivot):
        nonlocal im, d
        im = Image.new("RGBA", canvas.size)
        d = ImageDraw.Draw(im)
        records[name] = (im, pivot)

    im = None
    d = None

    def limb(name, origin, length, angle, width, color):
        px, py = origin
        a = radians(angle)
        ex, ey = px + length * sin(a), py + length * cos(a)
        vx, vy = width * cos(a) / 2, -width * sin(a) / 2
        layer(name, origin)
        d.polygon(
            [
                (px - vx, py - vy),
                (px + vx, py + vy),
                (ex + 0.66 * vx, ey + 0.66 * vy),
                (ex - 0.66 * vx, ey - 0.66 * vy),
            ],
            fill=color,
        )
        d.ellipse(
            (px - width / 2, py - width / 2, px + width / 2, py + width / 2), fill=color
        )
        return ex, ey

    if person["kind"] != "human":
        k = ARCHETYPES.index(person["kind"]) if person["kind"] in ARCHETYPES else 0
        length = 20 if k == 4 else 0
        layer("body", (89, 100))
        d.polygon([(75, 93), (101, 93), (109, 205), (73, 208)], fill="#241b16")
        layer("shroud", (89, 61))
        d.polygon(
            [
                (64, 221),
                (69, 179),
                (70, 89),
                (76 - k, 61),
                (81, 42),
                (91, 35),
                (102, 42),
                (107, 67),
                (113 + k * 2, 85),
                (110, 165),
                (119, 219),
                (98, 215),
                (88, 221),
            ],
            fill="#241c17",
        )
        for i in range(3):
            d.line(
                [(81 + i * 5, 54), (76 + i * 5, 94), (79 + i * 5, 145 - length)],
                fill="#55402b",
                width=1,
            )
        if k == 1:
            d.ellipse((74, 42, 104, 81), fill="#171512")
        elif k == 2:
            d.polygon(
                [(81, 41), (73, 65), (65, 153), (76, 131), (83, 66)], fill="#181510"
            )
        elif k == 3:
            d.rectangle((91, 32, 117, 222), fill=(0, 0, 0, 0))
        elif k == 5:
            d.polygon(
                [(78, 67), (57, 82), (54, 146), (63, 131), (69, 91), (82, 88)],
                fill="#251b16",
            )
        elif k == 6:
            d.polygon(
                [(82, 36), (78, 23), (87, 29), (91, 13), (97, 34)], fill="#241b15"
            )
        if action == "head_tilt":
            region = im.crop((62, 30, 111, 79))
            im.paste((0, 0, 0, 0), (62, 30, 111, 79))
            im.alpha_composite(
                region.rotate(
                    p["head"], resample=Image.Resampling.BICUBIC, center=(28, 44)
                ),
                (62, 30),
            )
        if action == "cloth":
            fabric = im.crop((59, 162, 128, 225))
            im.paste((0, 0, 0, 0), (59, 162, 128, 225))
            im.alpha_composite(fabric, (59 + round(3 * sin(t * 2)), 162))
        if length:
            im = im.resize((180, 205))
            records["shroud"] = (
                ImageOps.pad(im, (180, 240), color=(0, 0, 0, 0), centering=(0.5, 1)),
                (89, 61),
            )
    else:
        hip = (86, 142 + p["drop"])
        shoulder = (88 + p["lean"], 91 + p["drop"])
        for i, side in enumerate(["far", "near"]):
            col = ["#37281d", "#241b15"][i]
            a = p["leg"] * (1 if i else -1)
            knee = limb(side + "_thigh", hip, 37, a, 14, col)
            ankle = limb(
                side + "_shin", knee, 37, a * 0.6 - p["knee"] * (a < 0), 10, col
            )
            layer(side + "_foot", ankle)
            x, y = ankle
            d.polygon(
                [
                    (x - 5, y - 4),
                    (x + 3, y - 4),
                    (x + 8, y),
                    (x + 15, y + 3),
                    (x + 14, y + 5),
                    (x - 5, y + 4),
                ],
                fill=col,
            )
        layer("sarong", hip)
        x, y = hip
        d.polygon(
            [
                (x - 14, y - 14),
                (x + 13, y - 14),
                (x + 16, y + 38),
                (x + 2, y + 34),
                (x - 14, y + 39),
                (x - 18, y + 36),
            ],
            fill="#38281e",
        )
        for i in range(5):
            d.line([(x - 10 + i * 5, y - 7), (x - 12 + i * 6, y + 32)], fill="#5c4029")
        layer("torso", hip)
        x, y = shoulder
        d.polygon(
            [
                (x - 10, y - 4),
                (x + 7, y - 3),
                (x + 15, y + 14),
                (x + 9, y + 40),
                (x + 12, y + 53),
                (x - 18, y + 52),
                (x - 14, y + 28),
                (x - 18, y + 10),
            ],
            fill="#241c17",
        )
        layer("sash", shoulder)
        d.polygon(
            [(x - 13, y + 1), (x - 8, y - 3), (x + 12, y + 31), (x + 9, y + 40)],
            fill=person.get("sash_color", "#765336"),
        )
        d.line([(x - 11, y), (x + 10, y + 36)], fill="#bd8d56")
        layer("neck", shoulder)
        d.polygon(
            [(x - 6, y + 2), (x - 4, y - 17), (x + 5, y - 14), (x + 6, y + 3)],
            fill="#291d15",
        )
        for i, side in enumerate(["far", "near"]):
            angle = p["arm"] * (1 if i else -1) + (10 if i else -12)
            origin = (x - 4 + i * 3, y + 7)
            elbow = limb(side + "_upper_arm", origin, 25, angle, 12, "#32241b")
            wrist = limb(
                side + "_forearm",
                elbow,
                22,
                angle + p["elbow"] + (22 if i else -10),
                8,
                "#2b2019",
            )
            layer(side + "_hand", wrist)
            wx, wy = wrist
            d.ellipse((wx - 4, wy - 3, wx + 5, wy + 7), fill="#302218")
            if i:
                layer("lantern", wrist)
                d.arc(
                    (wx - 7, wy + 3, wx + 7, wy + 22), 180, 360, fill="#463322", width=2
                )
                d.polygon(
                    [
                        (wx - 9, wy + 15),
                        (wx + 9, wy + 15),
                        (wx + 7, wy + 36),
                        (wx - 7, wy + 36),
                    ],
                    fill="#2d2117",
                )
                d.rectangle((wx - 5, wy + 19, wx + 5, wy + 31), fill="#cf9357")
                d.ellipse((wx - 2, wy + 21, wx + 2, wy + 31), fill="#ffe0a1")
                d.line([(wx, wy + 17), (wx, wy + 33)], fill="#513522")
        hx = x + p["head"] * 0.35
        hy = y - 23
        layer("head", (hx, hy + 10))
        d.polygon(
            [
                (hx - 13, hy - 12),
                (hx - 9, hy - 20),
                (hx + 4, hy - 22),
                (hx + 12, hy - 15),
                (hx + 12, hy - 6),
                (hx + 18, hy + 1),
                (hx + 12, hy + 3),
                (hx + 12, hy + 9),
                (hx + 6, hy + 13),
                (hx - 8, hy + 9),
                (hx - 13, hy - 2),
            ],
            fill="#241913",
        )
        layer("hair", (hx, hy))
        d.ellipse((hx - 22, hy - 8, hx - 9, hy + 6), fill="#201813")
        d.pieslice((hx - 14, hy - 24, hx + 13, hy + 2), 165, 354, fill="#211915")
        layer("headband", (hx, hy))
        d.polygon(
            [
                (hx - 15, hy - 10),
                (hx + 10, hy - 17),
                (hx + 13, hy - 13),
                (hx - 12, hy - 6),
            ],
            fill="#85603d",
        )
        d.polygon(
            [
                (hx - 11, hy - 7),
                (hx - 23, hy - 12),
                (hx - 34, hy - 8),
                (hx - 21, hy - 7),
                (hx - 28, hy + 2),
            ],
            fill="#4d3423",
        )
    for name, (piece, pivot) in records.items():
        canvas.alpha_composite(piece)
        if parts:
            parts.mkdir(parents=True, exist_ok=True)
            piece.save(parts / (name + ".png"))
    if parts:
        save(parts / "pivots.json", {k: v[1] for k, v in records.items()})
    if view == "back" and person["kind"] == "human":
        d = ImageDraw.Draw(canvas)
        d.rectangle((hx - 36, hy - 27, hx + 19, hy + 12), fill=(0, 0, 0, 0))
        d.ellipse((hx - 14, hy - 23, hx + 13, hy + 8), fill="#211914")
        d.ellipse((hx - 9, hy - 4, hx + 8, hy + 11), fill="#35251c")
        d.arc((hx - 12, hy - 20, hx + 12, hy - 1), 0, 174, fill="#805c39", width=3)
        d.line((hx - 1, hy + 11, hx - 6, hy + 24), fill="#533a26", width=3)
    elif view == "back":
        canvas = ImageOps.mirror(canvas)
    elif view in ("front", "three_quarter"):
        # Front reference hides the side-profile nose and widens the torso.
        if view == "front" and person["kind"] == "human":
            head = records["head"][1]
            cx, cy = head
            crop = canvas.crop((int(cx - 14), int(cy - 36), int(cx + 1), int(cy + 5)))
            canvas.paste(ImageOps.mirror(crop), (int(cx + 1), int(cy - 36)))
        canvas = canvas.resize(
            (193 if view == "front" else 186, 240), Image.Resampling.BICUBIC
        )
    if p["stretch"] != 1:
        canvas = canvas.resize((canvas.width, round(canvas.height * p["stretch"])))
    if p["alpha"] < 1:
        canvas.putalpha(canvas.getchannel("A").point(lambda a: int(a * p["alpha"])))
    return canvas
