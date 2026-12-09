import re
from math import sin, cos, radians
from PIL import Image, ImageDraw, ImageOps
from .animation_engine import pose
from .common import config, load, save, validate

ARCHETYPES = [
    "shrouded_figure",
    "faceless_figure",
    "well_watcher",
    "behind_door",
    "still_sitter",
    "long_shoulder",
    "behind_tree",
    "plaid_shroud",
    "bound_shroud",
    "long_haired",
    "tall_shadow",
]


def parts_catalog():
    return config("character_parts")


def infer_human_traits(name, text=""):
    low = (name + " " + text).casefold()
    build = "adult"
    headgear = "knotted_bun"
    outfit = "wrap_sash"
    prop = "lantern"

    if any(w in low for w in ("elder", "grandfather", "grandmother", "old man", "old woman")):
        build = "elder"
    elif any(w in low for w in ("child", "boy", "girl", "kid")):
        build = "kid"
    elif any(w in low for w in ("stout", "heavy", "broad", "foreman")):
        build = "stout"
    elif any(w in low for w in ("tall", "lanky", "gaunt")):
        build = "tall"

    if any(w in low for w in ("mr ", "mr.", "uncle", "grandfather", "watchman", "night guard")):
        headgear = "skullcap"
        outfit = "wrap_shirt"
    elif any(w in low for w in ("farmer", "rice field", "field", "conical hat")):
        headgear = "conical_hat"
        outfit = "wrap_shirt"
    elif any(w in low for w in ("mrs ", "mrs.", "ms ", "ms.", "aunt", "grandmother", "wife", "headscarf", "veil")):
        headgear = "headscarf"
        outfit = "long_robe"
    elif any(w in low for w in ("broadcaster", "host", "radio", "ponytail")):
        headgear = "ponytail"
        outfit = "long_robe"
    elif any(w in low for w in ("turban", "puppeteer", "cleric")):
        headgear = "folded_turban"
        outfit = "wrap_shirt"
    elif any(w in low for w in ("youth", "young man", "guard", "security")):
        headgear = "short_hair"
        outfit = "trousers_jacket"

    if any(w in low for w in ("broom", "sweep", "sweeping", "swept", "yard")):
        prop = "broom"
    elif any(w in low for w in ("lantern", "oil lamp", "torch")):
        prop = "lantern"
    elif any(w in low for w in ("flashlight", "torchbeam")):
        prop = "flashlight"
    elif any(w in low for w in ("cane", "walking stick", "grandfather", "grandmother", "elder")):
        prop = "cane"
    elif any(w in low for w in ("slit drum", "patrol")):
        prop = "slit_drum"
    elif any(w in low for w in ("broadcaster", "radio", "peek", "peeking", "bedroom", "doorway")):
        prop = "none"

    return {
        "build": build,
        "headgear": headgear,
        "outfit": outfit,
        "prop": prop,
    }


def infer_entity_traits(text=""):
    low = text.casefold()
    kind = "shrouded_figure"
    name = "The Folded One"
    pattern = "stitches"
    height = 1.08

    if any(w in low for w in ("flat face", "faceless", "without a face", "no eyes")):
        kind = "faceless_figure"
        name = "The Faceless One"
        pattern = "plaid" if "wrap" in low or "plaid" in low else "plain"
    elif any(w in low for w in ("burial shroud", "bound shroud", "tied shroud")):
        kind = "bound_shroud"
        name = "The Bound Shroud"
        pattern = "stitches"
        height = 1.12
    elif any(w in low for w in ("plaid wrap", "plaid cloth", "stump")):
        kind = "plaid_shroud"
        name = "The Plaid Shroud"
        pattern = "plaid"
        height = 1.06
    elif any(w in low for w in ("long hair", "weeping in the tree", "long-haired")):
        kind = "long_haired"
        name = "The Long-Haired Figure"
        pattern = "plain"
        height = 1.05
    elif any(w in low for w in ("well", "bucket")):
        kind = "well_watcher"
        name = "The Well Watcher"
    elif any(w in low for w in ("behind the door", "door crack")):
        kind = "behind_door"
        name = "The Doorway Figure"
    elif any(w in low for w in ("sitting still", "bench", "chair")):
        kind = "still_sitter"
        name = "The Still Sitter"
    elif any(w in low for w in ("giant", "towering", "tall shadow")):
        kind = "tall_shadow"
        name = "The Tall Shadow"
        pattern = "plain"
        height = 1.24

    return {
        "name": name,
        "kind": kind,
        "height": height,
        "pattern": pattern,
    }


def make_character(
    char_id,
    name,
    kind="human",
    build="adult",
    headgear="knotted_bun",
    outfit="wrap_sash",
    prop="lantern",
    pattern="stitches",
    height=None,
    appearance="",
    accent_color="",
    design=None,
    spirit=None,
):
    cat = parts_catalog()
    build_info = cat["builds"].get(build, cat["builds"]["adult"])
    h = float(height if height is not None else build_info["height"])
    if not appearance:
        if kind == "human":
            appearance = f"{build} build, {headgear}, {outfit}, {prop} prop"
        else:
            appearance = f"{kind} entity, {pattern} pattern"
    person = dict(
        id=char_id,
        name=name,
        kind=kind,
        height=h,
        appearance=appearance,
        build=build,
        headgear=headgear,
        outfit=outfit,
        prop=prop,
        pattern=pattern,
    )
    if accent_color:
        person["accent_color"] = accent_color
    from .spirit_stage import KINDS, check_design as check_spirit
    if kind in KINDS or spirit is not None:
        person["spirit"]=check_spirit(kind,{} if spirit is None else spirit)
    if design is not None:
        from .character_design import validate_design
        if kind!="human":
            raise ValueError(f"{char_id}: an authored silhouette needs the human joint rig")
        validate_design(design)
        person["design"]=design
    validate("character", person)
    return person


def bible(cfg, story=None, ep=None):
    if ep is not None:
        custom = ep / "cast.yaml"
        if custom.exists():
            raw = load(custom)
            entries = raw["characters"] if isinstance(raw, dict) and "characters" in raw else raw
            cast = []
            for entry in entries:
                person = make_character(
                    char_id=entry["id"],
                    name=entry["name"],
                    kind=entry.get("kind", "human"),
                    build=entry.get("build", "adult"),
                    headgear=entry.get("headgear", "knotted_bun"),
                    outfit=entry.get("outfit", "wrap_sash"),
                    prop=entry.get("prop", "none" if entry.get("kind", "human") != "human" else "lantern"),
                    pattern=entry.get("pattern", "stitches"),
                    height=entry.get("height"),
                    appearance=entry.get("appearance", ""),
                    accent_color=entry.get("accent_color", ""),
                    design=entry.get("design"),
                    spirit=entry.get("spirit"),
                )
                cast.append(person)
            if len({p["id"] for p in cast})!=len(cast):
                raise ValueError("Duplicate character IDs in cast.yaml")
            if cast:
                return cast

    if story is not None and cfg.get("auto_cast", True):
        raw_text = story.get("raw", "") or " ".join(story.get("beats", []))
        human_traits = infer_human_traits(cfg["actor_name"], raw_text)
        entity_traits = infer_entity_traits(raw_text)
        people = [
            make_character(
                char_id=cfg["actor_id"],
                name=cfg["actor_name"],
                kind="human",
                build=human_traits["build"],
                headgear=human_traits["headgear"],
                outfit=human_traits["outfit"],
                prop=human_traits["prop"],
            ),
            make_character(
                char_id=cfg["entity_id"],
                name=entity_traits["name"],
                kind=entity_traits["kind"],
                height=entity_traits["height"],
                pattern=entity_traits["pattern"],
                prop="none",
            ),
        ]
        # Auto-discover secondary titled human characters (e.g., "Mrs. Clara", "Elder Thomas")
        seen_names = {cfg["actor_name"].casefold(), entity_traits["name"].casefold()}
        for match in re.finditer(r"\b(Mr|Mrs|Ms|Miss|Elder|Uncle|Aunt|Old)\.?\s+([A-Z][a-z]+)\b", raw_text):
            full = f"{match.group(1)} {match.group(2)}"
            if full.casefold() in seen_names:
                continue
            seen_names.add(full.casefold())
            cid = re.sub(r"[^A-Za-z0-9]+", "_", full).upper().strip("_")
            if cid in {p["id"] for p in people}:
                continue
            traits = infer_human_traits(full, "")
            people.append(
                make_character(
                    char_id=cid,
                    name=full,
                    kind="human",
                    build=traits["build"],
                    headgear=traits["headgear"],
                    outfit=traits["outfit"],
                    prop="none",
                )
            )
        return people

    people = [
        dict(
            id=cfg["actor_id"],
            name=cfg["actor_name"],
            kind="human",
            height=1.0,
            appearance="low bun, knotted headband, striped sash, dark wrap skirt, carrying a lantern",
        ),
        dict(
            id=cfg["entity_id"],
            name="The Folded One",
            kind="shrouded_figure",
            height=1.08,
            appearance="tilted head beneath a folded hood, three stitches trailing down from the left shoulder",
        ),
    ]
    for p in people:
        validate("character", p)
    return people


def _draw_entity_pattern(d, pattern, length=0):
    if pattern == "plaid":
        for i in range(5):
            x = 72 + i * 8
            d.line([(x, 42), (x, 212 - length)], fill="#5c432d", width=1)
        for y in range(52, 208 - length, 14):
            d.line([(69, y), (111, y)], fill="#5c432d", width=1)
    elif pattern == "striped":
        for i in range(6):
            x = 71 + i * 7
            d.line([(x, 48), (x - 2, 210 - length)], fill="#6e4e31", width=1)
    elif pattern == "stitches":
        for i in range(3):
            d.line(
                [(81 + i * 5, 54), (76 + i * 5, 94), (79 + i * 5, 145 - length)],
                fill="#55402b",
                width=1,
            )


def _draw_prop(layer_fn, prop, wrist):
    wx, wy = wrist
    if prop == "none":
        return
    d = layer_fn(prop, wrist)
    if prop == "lantern":
        d.arc((wx - 7, wy + 3, wx + 7, wy + 22), 180, 360, fill="#463322", width=2)
        d.polygon(
            [(wx - 9, wy + 15), (wx + 9, wy + 15), (wx + 7, wy + 36), (wx - 7, wy + 36)],
            fill="#2d2117",
        )
        d.rectangle((wx - 5, wy + 19, wx + 5, wy + 31), fill="#cf9357")
        d.ellipse((wx - 2, wy + 21, wx + 2, wy + 31), fill="#ffe0a1")
        d.line([(wx, wy + 17), (wx, wy + 33)], fill="#513522")
    elif prop == "broom":
        # Long angled broom handle + fan of palm-rib bristles at the ground.
        tx, ty = wx - 18, wy - 28
        bx, by = wx + 26, wy + 72
        d.line([(tx, ty), (bx, by)], fill="#6a4b30", width=3)
        for k in range(-4, 5):
            d.line(
                [(bx, by), (bx + 10 + k * 4, by + 26 - abs(k))],
                fill="#8a653f",
                width=2,
            )
    elif prop == "cane":
        d.arc((wx - 6, wy - 4, wx + 10, wy + 10), 180, 360, fill="#4d3421", width=3)
        d.line([(wx + 8, wy + 3), (wx + 12, wy + 84)], fill="#4d3421", width=3)
    elif prop == "slit_drum":
        d.polygon(
            [(wx - 6, wy + 4), (wx + 7, wy + 4), (wx + 9, wy + 40), (wx - 8, wy + 40)],
            fill="#3a271a",
        )
        d.line([(wx, wy + 10), (wx, wy + 34)], fill="#150d08", width=2)
    elif prop == "flashlight":
        d.polygon(
            [(wx - 4, wy - 2), (wx + 16, wy + 1), (wx + 16, wy + 7), (wx - 4, wy + 5)],
            fill="#2b2018",
        )
        d.polygon(
            [(wx + 16, wy + 1), (wx + 56, wy - 14), (wx + 56, wy + 22), (wx + 16, wy + 7)],
            fill=(244, 199, 125, 72),
        )
    elif prop == "cloth_bundle":
        d.polygon(
            [(wx - 8, wy + 2), (wx + 10, wy + 4), (wx + 14, wy + 38), (wx - 10, wy + 34)],
            fill="#2e2118",
        )
        for k in range(3):
            d.line([(wx - 5 + k * 6, wy + 4), (wx - 4 + k * 6, wy + 34)], fill="#6c4d32", width=1)


def _draw_headgear(layer_fn, headgear, hx, hy, accent):
    if headgear == "knotted_bun":
        d = layer_fn("hair", (hx, hy))
        d.ellipse((hx - 22, hy - 8, hx - 9, hy + 6), fill="#201813")
        d.pieslice((hx - 14, hy - 24, hx + 13, hy + 2), 165, 354, fill="#211915")
        d = layer_fn("headband", (hx, hy))
        d.polygon(
            [(hx - 15, hy - 10), (hx + 10, hy - 17), (hx + 13, hy - 13), (hx - 12, hy - 6)],
            fill=accent or "#85603d",
        )
        d.polygon(
            [(hx - 11, hy - 7), (hx - 23, hy - 12), (hx - 34, hy - 8), (hx - 21, hy - 7), (hx - 28, hy + 2)],
            fill="#4d3423",
        )
    elif headgear == "skullcap":
        d = layer_fn("skullcap", (hx, hy))
        d.polygon(
            [(hx - 14, hy - 10), (hx - 12, hy - 28), (hx + 11, hy - 27), (hx + 13, hy - 10)],
            fill="#1a120d",
        )
        d.line([(hx - 13, hy - 11), (hx + 12, hy - 11)], fill="#4a3524", width=1)
    elif headgear == "headscarf":
        d = layer_fn("headscarf", (hx, hy))
        d.polygon(
            [
                (hx - 16, hy - 12),
                (hx - 10, hy - 24),
                (hx + 8, hy - 23),
                (hx + 12, hy - 12),
                (hx + 7, hy + 14),
                (hx + 16, hy + 38),
                (hx - 22, hy + 38),
                (hx - 18, hy + 4),
            ],
            fill="#1f1611",
        )
    elif headgear == "conical_hat":
        d = layer_fn("conical_hat", (hx, hy))
        d.polygon(
            [(hx - 32, hy - 11), (hx, hy - 34), (hx + 34, hy - 11)],
            fill=accent or "#5b412a",
        )
        d.line([(hx - 32, hy - 11), (hx + 34, hy - 11)], fill="#2b1d12", width=2)
    elif headgear == "ponytail":
        d = layer_fn("hair", (hx, hy))
        d.pieslice((hx - 14, hy - 24, hx + 13, hy + 2), 165, 354, fill="#1f1713")
        d.polygon(
            [(hx - 14, hy - 6), (hx - 24, hy - 2), (hx - 22, hy + 18), (hx - 13, hy + 12)],
            fill="#1f1713",
        )
    elif headgear == "long_hair":
        d = layer_fn("hair", (hx, hy))
        d.pieslice((hx - 15, hy - 24, hx + 13, hy + 2), 165, 354, fill="#1c1410")
        d.polygon(
            [(hx - 16, hy - 8), (hx - 6, hy - 6), (hx - 10, hy + 48), (hx - 22, hy + 44)],
            fill="#1c1410",
        )
    elif headgear == "folded_turban":
        d = layer_fn("folded_turban", (hx, hy))
        d.polygon(
            [(hx - 16, hy - 9), (hx - 11, hy - 25), (hx + 11, hy - 23), (hx + 13, hy - 9)],
            fill="#3b281a",
        )
        d.ellipse((hx - 23, hy - 14, hx - 11, hy - 2), fill="#2e1f14")
    elif headgear == "short_hair":
        d = layer_fn("hair", (hx, hy))
        d.pieslice((hx - 14, hy - 24, hx + 12, hy + 1), 170, 350, fill="#1f1712")
    # "bald" draws no hair layer


def puppet(person, action="stand", t=0, view="side", strength=1, parts=None):
    canvas = Image.new("RGBA", (180, 240))
    p = pose(action, t, strength)
    records = {}

    def layer(name, pivot):
        nonlocal im, d
        im = Image.new("RGBA", canvas.size)
        d = ImageDraw.Draw(im)
        records[name] = (im, pivot)
        return d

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
        kind = person["kind"]
        k = ARCHETYPES.index(kind) if kind in ARCHETYPES else 0
        length = 20 if kind == "still_sitter" else 0
        pattern = person.get("pattern", "plaid" if kind == "plaid_shroud" else "stitches")
        layer("body", (89, 100))
        d.polygon([(75, 93), (101, 93), (109, 205), (73, 208)], fill="#241b16")
        layer("shroud", (89, 61))
        if kind == "bound_shroud":
            # Tied burial shroud silhouette with top knot.
            d.polygon(
                [
                    (80, 22), (88, 12), (96, 22), (92, 34),
                    (104, 46), (106, 70), (112, 92), (107, 178),
                    (100, 218), (80, 218), (74, 178), (70, 92), (76, 68), (77, 46),
                ],
                fill="#5d5247",
            )
            for ty in (35, 86, 152, 202):
                d.line([(72, ty), (108, ty)], fill="#261c15", width=3)
        elif kind == "faceless_figure":
            # Smooth flat-faced profile silhouette.
            d.polygon(
                [
                    (66, 220), (70, 96), (78, 74), (77, 46),
                    (86, 36), (100, 38), (101, 74), (112, 94),
                    (114, 219),
                ],
                fill="#1f1712",
            )
        elif kind == "long_haired":
            d.polygon(
                [
                    (64, 220), (68, 86), (74, 46), (89, 34),
                    (104, 46), (110, 88), (115, 220),
                ],
                fill="#221914",
            )
            for strand in range(-4, 5):
                sx = 89 + strand * 4
                d.line([(sx, 40), (sx + strand * 2, 176)], fill="#140e0a", width=2)
        elif kind == "tall_shadow":
            d.polygon(
                [
                    (60, 226), (62, 76), (74, 42), (89, 26),
                    (104, 42), (118, 76), (120, 226),
                ],
                fill="#19120e",
            )
        else:
            d.polygon(
                [
                    (64, 221),
                    (69, 179),
                    (70, 89),
                    (76 - min(k, 6), 61),
                    (81, 42),
                    (91, 35),
                    (102, 42),
                    (107, 67),
                    (113 + min(k, 6) * 2, 85),
                    (110, 165),
                    (119, 219),
                    (98, 215),
                    (88, 221),
                ],
                fill="#241c17",
            )
            _draw_entity_pattern(d, pattern, length)
            if kind == "well_watcher":
                d.polygon(
                    [(81, 41), (73, 65), (65, 153), (76, 131), (83, 66)], fill="#181510"
                )
            elif kind == "behind_door":
                d.rectangle((91, 32, 117, 222), fill=(0, 0, 0, 0))
            elif kind == "long_shoulder":
                d.polygon(
                    [(78, 67), (57, 82), (54, 146), (63, 131), (69, 91), (82, 88)],
                    fill="#251b16",
                )
            elif kind == "behind_tree":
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
        cat = parts_catalog()
        build_cfg = cat["builds"].get(person.get("build", "adult"), cat["builds"]["adult"])
        tw = build_cfg["torso_w"]
        hunch = build_cfg["hunch"]
        outfit = person.get("outfit", "wrap_sash")
        headgear = person.get("headgear", "knotted_bun")
        prop = person.get("prop", "lantern")
        accent = person.get("accent_color") or person.get("sash_color", "")

        hip = (86, 142 + p["drop"])
        shoulder = (88 + p["lean"] + hunch, 91 + p["drop"])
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
        layer("wrap_skirt", hip)
        x, y = hip
        if outfit == "long_robe":
            d.polygon(
                [
                    (x - 14 * tw, y - 14),
                    (x + 13 * tw, y - 14),
                    (x + 20 * tw, y + 66),
                    (x - 20 * tw, y + 66),
                ],
                fill="#291d16",
            )
        elif outfit == "cloak":
            d.polygon(
                [
                    (x - 16 * tw, y - 16),
                    (x + 15 * tw, y - 16),
                    (x + 22 * tw, y + 70),
                    (x - 22 * tw, y + 70),
                ],
                fill="#241a14",
            )
        elif outfit != "trousers_jacket":
            d.polygon(
                [
                    (x - 14 * tw, y - 14),
                    (x + 13 * tw, y - 14),
                    (x + 16 * tw, y + 38),
                    (x + 2, y + 34),
                    (x - 14 * tw, y + 39),
                    (x - 18 * tw, y + 36),
                ],
                fill="#38281e",
            )
            for i in range(5):
                d.line([(x - 10 + i * 5, y - 7), (x - 12 + i * 6, y + 32)], fill="#5c4029")
            if outfit == "wrap_shirt":
                for hy_line in (y + 2, y + 14, y + 26):
                    d.line([(x - 14 * tw, hy_line), (x + 14 * tw, hy_line)], fill="#5c4029")
        layer("torso", hip)
        x, y = shoulder
        d.polygon(
            [
                (x - 10 * tw, y - 4),
                (x + 7 * tw, y - 3),
                (x + 15 * tw, y + 14),
                (x + 9 * tw, y + 40),
                (x + 12 * tw, y + 53),
                (x - 18 * tw, y + 52),
                (x - 14 * tw, y + 28),
                (x - 18 * tw, y + 10),
            ],
            fill="#241c17",
        )
        if outfit == "wrap_sash":
            layer("sash", shoulder)
            d.polygon(
                [(x - 13, y + 1), (x - 8, y - 3), (x + 12, y + 31), (x + 9, y + 40)],
                fill=accent or "#765336",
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
                _draw_prop(layer, prop, wrist)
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
        _draw_headgear(layer, headgear, hx, hy, accent)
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
