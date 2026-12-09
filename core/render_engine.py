import math, random, subprocess, os
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from .perspective_stage import authored as is_authored_world
from .perspective_stage import signature_files as perspective_signature_files
from .common import ROOT, config, load, digest, font, run
from .camera_engine import gate
from .performance import score
from .effects import environment, blend_cut
from .character_engine import puppet
from .environment_engine import NAMES, W, H
from .subtitle_engine import pages, styled_pages
from . import opening_title, shadow_screen


def style(cfg):
    """Active style preset (configs/style_presets.yaml)."""
    return config("style_presets")[cfg.get("style_preset", "classic")]


def dimensions(cfg):
    if cfg["aspect"] != "9:16":
        raise ValueError("Shadowkit only supports 9:16 portrait; set aspect: '9:16'")
    w, h = cfg.get("resolution") or config("render_presets")[cfg["quality"]]
    if w * 16 != h * 9:
        raise ValueError("Shadowkit requires 9:16 portrait resolution [width, height], e.g. [1080, 1920]")
    if min(w, h) < 64 or w % 2 or h % 2:
        raise ValueError("Dimensions must be even and >=64")
    return w, h


def preview_size(cfg, longest):
    """Even-sized frame with the project's aspect whose longest side is `longest`."""
    w, h = dimensions(cfg)
    k = longest / max(w, h)
    return max(2, round(w * k / 2) * 2), max(2, round(h * k / 2) * 2)


def make_stage(ep, shot, cfg, size, cues=(), caption_rows=None):
    """Pick the renderer for the project's style preset."""
    if shadow_screen.exists(shot):
        shadow_screen.check(shot,cfg)
    if style(cfg).get("renderer") == "kelir":
        from .kelir_stage import KelirStage

        return KelirStage(ep, shot, cfg, size, cues, caption_rows=caption_rows)
    return Stage(ep, shot, cfg, size, cues)


def fittext(d, text, width, size):
    ft = font(size)
    while d.textlength(text, font=ft) > width and size > 9:
        size -= 1
        ft = font(size)
    return ft


def centered(d, x, y, text, ft, color):
    d.text((round(x), round(y)), text, font=ft, fill=color, anchor="mm")


def emblem(d, cx, cy, r, col):
    # A carved seed around the slit in the wooden watch drum.
    for k in (-1, 1):
        pts = [
            (
                cx + k * r * math.sin(math.pi * j / 24) ** 0.8,
                cy - r * 1.5 + 3 * r * j / 24,
            )
            for j in range(25)
        ]
        d.line(pts, fill=col, width=2)
    d.line((cx, cy - r, cx, cy + r), fill=col, width=2)


class Stage:
    def __init__(self, ep, shot, cfg, size, cues=()):
        self.s = shot
        self.c = cfg
        self.size = size
        self.ep = ep
        self.people = load(ep / "characters.json")
        self.beats = score(shot, cues, self.people)
        self.people_by_id = {p["id"]: idx for idx, p in enumerate(self.people)}
        self.subs = pages(cues, cfg)
        self.styled_subs = styled_pages(cues, cfg)
        self.depth = config("visual_style")["depth"]
        folder = ep / "assets" / shot["location"] / shot["lighting"]
        self.layers = [Image.open(folder / (n + ".png")).convert("RGBA") for n in NAMES]
        override = ep / "overrides" / (shot["id"] + ".background.png")
        if override.exists():
            self.layers[0] = Image.open(override).convert("RGBA").resize((W, H))
        self.previous = None
        if shot["transition"] in (
            "cross_dissolve",
            "foreground_wipe",
            "doorway_reveal",
        ):
            timeline = load(ep / "shots.json")
            idx = next(i for i, row in enumerate(timeline) if row["id"] == shot["id"])
            if idx:
                prior = dict(timeline[idx - 1], transition="hard_cut")
                self.previous = Stage(ep, prior, cfg, size).frame(
                    max(0, prior["duration"] - 1 / cfg["fps"])
                )
        # Stage-fixed optical shading covers the final gate including actors.
        import numpy as np

        yy, xx = np.mgrid[: size[1], : size[0]]
        rr = ((xx / size[0] - 0.52) / 0.64) ** 2 + ((yy / size[1] - 0.48) / 0.72) ** 2
        self.vignette = Image.new("RGBA", size, (21, 13, 8, 0))
        self.vignette.putalpha(
            Image.fromarray(np.uint8(np.clip((rr - 0.12) * 56, 0, 105)))
        )
        self.sprites = {}
        self.static = {}
        rng = random.Random(cfg["seed"])
        self.motes = [(rng.random(), rng.random(), rng.random()) for _ in range(24)]

    def actor(self, i, action, t):
        k = (i, action, round(t, 3))
        if k not in self.sprites:
            if len(self.sprites) > 120:
                self.sprites.clear()
            self.sprites[k] = puppet(
                self.people[i], action, t, strength=self.c["animation_intensity"]
            )
        return self.sprites[k]

    def frame(self, seconds):
        s = self.s
        c = self.c
        w, h = self.size
        u = min(1, seconds / s["duration"])
        asp = w / h
        title = s["layout"] in ("title", "end")
        beat = next((b for b in self.beats if b['start'] <= seconds < b['end']), None)
        accent = 0
        if beat and s['movement'] != 'static':
            phase = (seconds - beat['start']) / (beat['end'] - beat['start'])
            accent = math.sin(math.pi * phase) ** 2 * (-1 if beat['accent'] == 'retreat' else 1)
        boxes = [gate(s, u, dep, asp, c["camera_intensity"], accent) for dep in self.depth]
        img = Image.new("RGBA", (w, h))
        for i, layer in enumerate(self.layers):
            if i == 7:
                continue
            box = boxes[i]
            if i == 4 and "fog" in s["background_action"]:
                shift = 28 * math.sin(seconds * 0.24) + 9 * math.sin(seconds * 0.51)
                box = (box[0] + shift, box[1], box[2] + shift, box[3])
            if i == 2 and "tree_sway" in s["background_action"]:
                shift = 1.2 * math.sin(seconds * 0.9)
                box = (box[0] + shift, box[1], box[2] + shift, box[3])
            if i == 4:
                environment(img, s, seconds, u, boxes[3])
            if i == 5:
                l, t, r, b = box
                tick = math.floor(seconds * c["pose_fps"]) / c["pose_fps"]
                positions = s.get("positions", {})
                actions_map = s.get("character_actions", {})
                entities = []
                humans = []
                for cid in s["characters"]:
                    idx = self.people_by_id.get(cid)
                    if idx is None:
                        continue
                    person = self.people[idx]
                    if person["kind"] != "human":
                        entities.append((idx, cid))
                    else:
                        humans.append((idx, cid))
                people = []
                for e_slot, (idx, cid) in enumerate(entities):
                    ex = positions.get(cid, s.get("entity_x", 0.755) - e_slot * 0.14)
                    e_act = actions_map.get(cid, s.get("entity_action", "motionless"))
                    people.append((idx, e_act, ex, 454, 118, True))
                if s["shot_type"] != "point_of_view":
                    for h_slot, (idx, cid) in enumerate(humans):
                        default_x = s.get("actor_x", 0.39) + h_slot * 0.17
                        if h_slot == 0 and s["action"] == "walk" and cid not in positions:
                            default_x = 0.32 + min(0.16, seconds * 0.025)
                        hx = positions.get(cid, default_x)
                        h_act = actions_map.get(
                            cid,
                            (s["action"] if s["action"] != "absence" else "freeze")
                            if h_slot == 0
                            else "idle",
                        )
                        people.append((idx, h_act, hx, 486, 212, False))
                for actor, act, x, base, height, is_entity in people:
                    if s.get("distant_cast"):
                        base-=H*.065
                        height*=.49
                    pose_time = tick
                    if beat and beat['actor'] == self.people[actor]['id']:
                        act = beat['action']
                        pose_time = math.floor((seconds - beat['start']) * c['pose_fps']) / c['pose_fps']
                    spr = self.actor(actor, act, pose_time if act != "motionless" else 0)
                    ht = round(
                        height
                        / (b - t)
                        * h
                        * self.people[actor]["height"]
                        / (1.08 if is_entity else 1)
                    )
                    sw = round(ht * spr.width / spr.height)
                    spr = spr.resize((max(1, sw), max(1, ht)), Image.Resampling.BICUBIC)
                    if s["movement"] == "reverse_focus" and not is_entity:
                        spr = spr.filter(ImageFilter.GaussianBlur(2.2))
                    img.alpha_composite(
                        spr,
                        (
                            round((x * W - l) / (r - l) * w - sw * 0.5),
                            round((base - t) / (b - t) * h - ht * 0.93),
                        ),
                    )
                continue
            key = (i, tuple(round(a, 1) for a in box))
            tile = self.static.get(key)
            if tile is None:
                tile = layer.transform(
                    (w, h), Image.Transform.EXTENT, box, Image.Resampling.BILINEAR
                )
                if s["movement"] == "rack_focus" and i in [1, 6]:
                    tile = tile.filter(
                        ImageFilter.GaussianBlur(abs(u - (0 if i == 1 else 1)) * 2)
                    )
                elif s["movement"] == "reverse_focus" and i in [1, 2, 3]:
                    tile = tile.filter(ImageFilter.GaussianBlur(1.8))
                if len(self.static) > 14:
                    self.static.clear()
                self.static[key] = tile
            img.alpha_composite(tile)
        if s["shot_type"] == "over_shoulder":
            lead_idx = next(
                (idx for idx, p in enumerate(self.people) if p["kind"] == "human"), 0
            )
            profile = (
                self.actor(lead_idx, "freeze", 0)
                .crop((50, 34, 136, 132))
                .resize((round(h * 0.73), h), Image.Resampling.BICUBIC)
            )
            img.alpha_composite(
                profile.filter(ImageFilter.GaussianBlur(2)),
                (-round(h * 0.23), round(h * 0.38)),
            )
        elif s["shot_type"] == "doorway_frame":
            jamb = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            jd = ImageDraw.Draw(jamb, "RGBA")
            slit_left = round(w * 0.22)
            slit_right = round(w * 0.78)
            jd.rectangle((0, 0, slit_left, h), fill=(16, 10, 6, 245))
            jd.rectangle((slit_right, 0, w, h), fill=(16, 10, 6, 245))
            jd.rectangle((0, 0, w, round(h * 0.08)), fill=(16, 10, 6, 220))
            img.alpha_composite(jamb.filter(ImageFilter.GaussianBlur(2.5)))
        img.alpha_composite(self.vignette)
        d = ImageDraw.Draw(img, "RGBA")
        if not title:
            for x, y, v in self.motes:
                px = ((x + 0.003 * seconds * (1 + v)) % 1) * w
                py = (y + 0.008 * math.sin(seconds * 0.6 + x * 24)) * h
                if 0.15 * h < py < 0.85 * h and "dust" in s["background_action"]:
                    d.point((px, py), fill="#c3955d")
        if title:
            img = Image.blend(
                img,
                Image.new("RGBA", img.size, "#150f0c"),
                0.87 if s["layout"] == "end" else 0.78,
            )
            d = ImageDraw.Draw(img)
            radius = min(w, h) * 0.033
            emblem(d, w * 0.5, h * 0.31, radius, "#cda164")
            centered(
                d,
                w * 0.5,
                h * 0.405,
                "S H A D O W   F O L K L O R E   S T U D I O",
                font(min(h * 0.023, w * 0.035), False),
                "#d8b984",
            )
            text = s["title"] if "title" in s else c["title"]
            centered(
                d,
                w * 0.5,
                h * 0.52,
                text,
                fittext(d, text, w * 0.84, h * 0.105),
                "#f3d7a5",
            )
            d.line((w * 0.42, h * 0.61, w * 0.58, h * 0.61), fill="#927047", width=1)
            centered(
                d,
                w * 0.5,
                h * 0.675,
                "S H A D O W   T H E A T E R" if s["layout"] == "title" else "T H E   E N D",
                font(h * 0.025, False),
                "#d6b581",
            )
        if self.previous is not None and seconds < 1:
            img = blend_cut(
                img, self.previous.convert("RGBA"), s["transition"], u, seconds
            )
            d = ImageDraw.Draw(img)
        if c.get("subtitles", True) and not title:
            now = s["start"] + seconds
            for start, end, line, speaker, kind in self.styled_subs:
                if start <= now < end:
                    lines = line.splitlines()
                    ft = fittext(
                        d, max(lines, key=len), w * 0.88, h * c["subtitle_size"]
                    )
                    top_line_y = h * 0.926 - (len(lines) - 1) * h * 0.054
                    if speaker:
                        sp_ft = font(max(9, h * c["subtitle_size"] * 0.62), False)
                        sp_label = " ".join(speaker.upper())
                        d.text(
                            (w * 0.5, top_line_y - h * 0.044),
                            sp_label,
                            font=sp_ft,
                            fill="#d8b984",
                            anchor="mm",
                            stroke_width=max(1, round(h / 420)),
                            stroke_fill="#21170e",
                        )
                    for j, part in enumerate(lines):
                        d.text(
                            (w * 0.5, h * 0.926 - (len(lines) - 1 - j) * h * 0.054),
                            part,
                            font=ft,
                            fill=c["subtitle_color"],
                            anchor="mm",
                            stroke_width=max(1, round(h / 340)),
                            stroke_fill="#21170e",
                        )
                    break
        fade = 1
        if s["transition"] == "fade_black":
            fade = min(1, (1 - u) * 5)
        if s["transition"] in ("fade_in", "darkness_reveal"):
            fade = min(1, u * 5)
        if fade < 1:
            img = ImageEnhance.Brightness(img).enhance(max(0.015, fade))
        return img.convert("RGB")


def raster_size(c):
    w,h=dimensions(c)
    st=style(c)
    if st["renderer"]=="kelir" and c.get("portrait_full_bleed"):
        return w,h
    work=st.get("work_size",{}).get(c["quality"]) or (960 if c["quality"]!="high" else 1440)
    factor=min(1,work/max(w,h))
    return max(2,round(w*factor/2)*2),max(2,round(h*factor/2)*2)


def shot_clip(ep, s, c, cues, caption_rows=None):
    w,h=dimensions(c)
    size=raster_size(c)
    native=style(c)["renderer"]=="kelir" and c.get("portrait_full_bleed")
    folder = ep / "cache"
    folder.mkdir(exist_ok=True)
    local_cues = [k for k in cues if k["shot"] == s["id"]]
    local_captions=([r for r in caption_rows if r["start"]<s["start"]+s["duration"] and r["end"]>s["start"]]
                    if caption_rows is not None else None)
    source = ep / "assets" / s["location"] / s["lighting"]
    metric = s.get("kelir",{}).get("perspective")
    screen = shadow_screen.exists(s)
    people=load(ep/"characters.json")
    key = digest(
        s,
        c,
        local_cues,
        *(opening_title.signatures(ep) if (opening_title.source(ep) or {}).get("shot")==s["id"] else []),
        *([local_captions,ROOT/"core/caption_track.py"] if local_captions is not None else []),
        people,
        *([ROOT/"core/character_design.py"] if any(p.get("design") for p in people if p["id"] in s["characters"]) else []),
        *([ep/"worlds.yaml",ROOT/"core/authored_world.py"] if is_authored_world(s) else []),
        *[source / (n + ".png") for n in NAMES if not metric and not screen],
        *(shadow_screen.signature_files() if screen else []),
        *sorted((ep / "overrides").glob(s["id"] + ".*")),
        load(ep / "shots.json")
        if (s["layout"] == "title" or s["transition"] in ("cross_dissolve", "foreground_wipe", "doorway_reveal")
            or s.get("kelir",{}).get("direction_v2",{}).get("edit",{}).get("kind") in ("crossfade","object_wipe"))
        else None,
        *[
            ROOT / "core" / (n + ".py")
            for n in (
                "effects",
                "performance",
                "render_engine",
                "character_engine",
                "animation_engine",
                "camera_engine",
                "subtitle_engine",
                "kelir_stage",
                "silhouette_rig",
                "easing",
                "cinematic",
            )
        ],
        ROOT / "configs/camera_presets.yaml",
        ROOT / "configs/visual_style.yaml",
        ROOT / "configs/style_presets.yaml",
        ROOT / "configs/cinematic_presets.yaml",
        *(perspective_signature_files()
          if s.get("kelir",{}).get("perspective") else []),
    )
    target = folder / (s["id"] + "-" + key[:16] + ".mp4")
    if target.exists():
        try:
            frames = run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v",
                    "-show_entries",
                    "stream=nb_frames",
                    "-of",
                    "csv=p=0",
                    target,
                ]
            )
            if int(frames.strip()) == s["frames"]:
                return target
        except (ValueError, subprocess.CalledProcessError):
            pass
    stage = make_stage(ep, s, c, size, local_cues,caption_rows=local_captions)
    external = ep / "overrides" / (s["id"] + ".source.mp4")
    if external.is_file() and screen:
        raise ValueError(f"{s['id']}: screen composition and external full shot override cannot coexist")
    if external.is_file() and getattr(stage,"opening_title",None):
        raise ValueError("opening_title.yaml: place-based title review needs a rendered set, not a video override")
    external_filter=(f"fps={c['fps']},scale={size[0]}:{size[1]}:force_original_aspect_ratio=decrease,"
                     f"pad={size[0]}:{size[1]}:(ow-iw)/2:(oh-ih)/2")
    if native and external.is_file():
        import json
        info=json.loads(run(["ffprobe","-v","error","-select_streams","v:0",
                             "-show_streams","-of","json",external]))["streams"][0]
        if (info["width"]*16!=info["height"]*9 or info.get("sample_aspect_ratio","1:1") not in ("1:1","N/A")
                or any(x.get("rotation",0) for x in info.get("side_data_list",[]))):
            raise ValueError(f"{external.name}: export upright 9:16 with square pixels; full-bleed never pads an override")
        external_filter=f"fps={c['fps']},scale={size[0]}:{size[1]}:flags=lanczos,setsar=1"
    tmp = target.with_suffix(".partial.mp4")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        str(c["fps"]),
        "-i",
        "-",
        "-vf",
        "setsar=1" if size==(w,h) else f"scale={w}:{h}:flags=bicubic,setsar=1",
        "-filter_threads",
        "1",
        "-threads",
        "2",
        "-c:v",
        "libx264",
        "-preset",
        "medium" if native else "veryfast",
        "-crf",
        "18" if native else "19",
        "-pix_fmt",
        "yuv420p",
        str(tmp),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    reader = None
    try:
        if external.is_file():
            reader = subprocess.Popen(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(external),
                    "-an",
                    "-vf",
                    external_filter,
                    "-threads",
                    "1",
                    "-frames:v",
                    str(s["frames"]),
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-",
                ],
                stdout=subprocess.PIPE,
            )
        for n in range(s["frames"]):
            sec = n / c["fps"]
            if reader:
                frame = Image.frombytes(
                    "RGB", size, reader.stdout.read(size[0] * size[1] * 3)
                )
                if c["subtitles"] and local_captions is not None:
                    from .caption_track import burn
                    burn(frame,s["start"]+sec,local_captions)
                elif c["subtitles"]:
                    draw = ImageDraw.Draw(frame)
                    for start, end, words in stage.subs:
                        if start <= s["start"] + sec < end:
                            draw.multiline_text(
                                (size[0] * 0.5, size[1] * 0.90),
                                words,
                                font=font(size[1] * c["subtitle_size"]),
                                anchor="mm",
                                align="center",
                                fill=c["subtitle_color"],
                                stroke_width=1,
                                stroke_fill="#21170e",
                            )
            elif hasattr(stage, "picture"):
                frame = stage.frame(sec, n)
            else:
                frame = stage.frame(sec)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"FFmpeg failed: {s['id']}")
        os.replace(tmp, target)
    finally:
        if reader:
            reader.stdout.close()
            if reader.poll() is None:
                reader.terminate()
            reader.wait()
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        tmp.unlink(missing_ok=True)
    return target
