import os, re, shutil, platform
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import yaml
from .common import ROOT, config, load, save, validate, digest, run
from .resources import workers
from . import (
    story_engine,
    story_development,
    screenplay_engine,
    shot_planner,
    environment_engine,
    character_engine,
    prompt_engine,
    storyboard_engine,
    audio_engine,
    subtitle_engine,
    render_engine,
    quality_control,
    voice_audio,
)


def doctor():
    import sys

    return dict(
        os=platform.platform(),
        python=sys.version.split()[0],
        cpus=os.cpu_count(),
        cpu_model=next(
            (
                line.split(":", 1)[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            platform.machine(),
        ),
        gpu_vram=run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]
        ).strip()
        if shutil.which("nvidia-smi")
        else None,
        memory=Path("/proc/meminfo").read_text().splitlines()[0],
        cpu_quota=Path("/sys/fs/cgroup/cpu.max").read_text().strip()
        if Path("/sys/fs/cgroup/cpu.max").exists()
        else None,
        free_gib=round(shutil.disk_usage(ROOT).free / 2**30, 2),
        gpu=list(map(str, Path("/dev").glob("nvidia[0-9]*"))),
        tools={n: shutil.which(n) for n in ["ffmpeg", "ffprobe"]},
        provider="local CPU",
    )


def init(name, template=None, style=None):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("Invalid episode name")
    base = dict(config("project"), style_preset="kelir_malam")
    if template:
        base.update(load(ROOT / "templates" / template / "project.yaml"))
    if style:
        base["style_preset"] = style
    base.setdefault("location_first", True)
    if base["style_preset"] == "kelir_malam":
        base.setdefault("portrait_full_bleed", True)
        if base["portrait_full_bleed"]:
            base["film_grain"] = min(base.get("film_grain",.12),.12)
    render_engine.dimensions(base)
    validate("project", base)
    ep = ROOT / "episodes" / name
    ep.mkdir(exist_ok=False)
    for sub in [
        "assets",
        "recordings",
        "audio",
        "subtitles",
        "storyboard",
        "cache",
        "final",
        "approvals",
        "overrides",
    ]:
        (ep / sub).mkdir()
    (ep / "project.yaml").write_text(
        yaml.safe_dump(base, allow_unicode=True, sort_keys=False)
    )
    save(ep / "state.json", {"step": "init"})
    save(ROOT / ".active.json", name)
    return ep


def settings(ep):
    c = {**config("project"), **load(ep / "project.yaml")}
    render_engine.dimensions(c)
    validate("project", c)
    if c.get("allow_external"):
        c["_budget_path"] = str(ep / "provider_budget.json")
    if (ep / "story.json").exists() and not c["title"]:
        c["title"] = load(ep / "story.json")["title"]
    return c


def audio_timing(ep, rows, c):
    """Let supplied voice files (recordings/SHxxx-narration.mp3|wav ...) set shot lengths.

    Beat i becomes shot SH{i+1:03}. When at least one line has audio, every beat gets a
    weight in seconds (audio length + lead/tail; estimates for lines without audio; `weight`
    from the treatment, or 3 s title / 2 s end / 2 s omen otherwise) and the project
    duration becomes their sum. Set `audio_timing: false` to keep the written duration.
    """
    if (any("duration_frames" in r or r.get("direction",{}).get("narration_sync") for r in rows)
        or c.get("audio_timing", True) is False or not (ep / "recordings").is_dir()):
        return c, rows
    fixed = {"title": 3.0, "end": 2.0, "omen": 2.0, "teaser": 1.5}
    lengths, any_audio = [], False
    for i, r in enumerate(rows):
        sec, supplied = voice_audio.shot_length(ep, f"SH{i + 1:03}", r)
        any_audio |= supplied
        if not supplied:
            sec = r.get("weight") or (
                fixed[r["layout"]] if r["layout"] in fixed and not r["line"] else sec
            )
        lengths.append(float(sec))
    if not any_audio:
        return c, rows
    fps = c["fps"]
    total = max(8.0, round(sum(lengths) * fps) / fps)
    rows = [dict(r, weight=sec) for r, sec in zip(rows, lengths)]
    c = dict(c, duration=total)
    base = load(ep / "project.yaml")
    base["duration"] = total
    (ep / "project.yaml").write_text(yaml.safe_dump(base, allow_unicode=True, sort_keys=False))
    return c, rows


def plan(ep, text, c):
    story = story_engine.analyze(text, c)
    c = dict(c)
    if c.get("infer_actor_name", True):
        c["actor_name"] = story["protagonist"]
    brief = story_development.brief(ep, story, c)
    c["story_angle"] = brief["selected"]
    rows = screenplay_engine.screenplay(story, c)
    from . import story_editorial
    editorial = {}
    authored = ep / "treatment.yaml"
    if authored.exists():
        treatment = load(authored)
        validate("treatment", treatment)
        if treatment["source_hash"] != story["source_hash"]:
            raise ValueError(
                "treatment.yaml references a different story version. Refresh from brief or use a new episode."
            )
        rows = treatment["beats"]
        editorial = treatment.get("editorial",{})
    elif c["provider"] == "command":
        from providers.adapter import invoke

        invoke(
            c,
            "screenplay",
            {"story": story, "local_draft": rows, "angle": brief["candidates"][0]},
            ep / "provider-script.json",
        )
        rows = load(ep / "provider-script.json")
    validate("treatment", {"source_hash": story["source_hash"], "beats": rows})
    story_editorial.check(editorial,rows)
    c, rows = audio_timing(ep, rows, c)
    shots, scenes = shot_planner.plan(rows, c)
    if (ep / "direction.json").exists():
        edits = load(ep / "direction.json")
        for shot in shots:
            shot.update(edits.get(shot["id"], {}))
    quality_control.timeline(shots, c)
    from .caption_track import read as read_captions
    read_captions(ep,shots,c)
    characters = character_engine.bible(c, story=story, ep=ep)
    cast = {p["id"] for p in characters}
    if any(set(s["characters"]) - cast for s in shots):
        raise ValueError("Character ID in treatment/direction is not in the character bible")
    from .cinematic import check as check_direction
    from . import authored_world, narration_sync, opening_title, perspective_stage, shadow_screen, vehicle_stage, weather_stage
    env = load(ROOT / "assets/environments/catalog.json")
    worlds = authored_world.read(ep)
    from .spirit_stage import KINDS as spirit_kinds
    supernatural={p["id"] for p in characters if p.get("kind") in spirit_kinds}
    designed = {p["id"] for p in characters if p.get("design")}|supernatural
    for shot in shots:
        if shot.get("kelir", {}).get("direction_v2") is not None and c.get("style_preset")!="kelir_malam":
            raise ValueError(f'{shot["id"]} direction_v2 requires kelir_malam')
        check_direction(shot,cast)
        screen=shadow_screen.exists(shot)
        if screen:
            shadow_screen.check(shot,c,characters)
        if designed.intersection(shot["characters"]) and not (screen or shot.get("kelir",{}).get("perspective")):
            raise ValueError(f'{shot["id"]}: authored silhouette and spirit designs need metric or shadow screen blocking')
        if shot.get("kelir",{}).get("perspective") is not None:
            if c.get("style_preset")!="kelir_malam" or not c.get("portrait_full_bleed"):
                raise ValueError(f'{shot["id"]} perspective needs full-bleed Kelir Malam')
            perspective_stage.check(shot,cast,worlds)
            raw=shot["kelir"]["perspective"]
            shell=(raw["world"]["preset"]=="authored" and "enclosure" in
                   perspective_stage.authored_spec(raw["world"],worlds))
            if (raw.get("pov") or raw.get("vehicles") or shell or supernatural.intersection(shot["characters"])
                or any(a.get("motion") in {"hop","drift"} or "spirit_motion" in a
                       for a in shot["kelir"]["perspective"].get("actors",[]))):
                # Resolve the live eye/target geometry before writing manifests.
                perspective_stage.Perspective(shot,characters,(180,320),worlds)
        if env[shot["location"]].get("perspective_only") and not (screen or shot.get("kelir",{}).get("perspective")):
            raise ValueError(f'{shot["id"]}: {shot["location"]} needs an authored Kelir world or shadow screen')
        narration_sync.check(shot)
    opening_title.read(ep,shots,c)
    from . import voice_direction
    voice_directions=voice_direction.read(ep,shots)
    weather_stage.bind(shots)
    vehicle_stage.bind(shots)
    # Shot overrides can move a scene after planning; keep the derived manifest complete.
    for shot in shots:
        key=shot["scene_id"]
        if not any(sc["id"]==key and sc["location"]==shot["location"] for sc in scenes):
            prior=next(sc for sc in scenes if sc["id"]==key)
            revised=key+"_"+shot["location"]
            if not any(sc["id"]==revised for sc in scenes):
                scenes.append(dict(prior,id=revised,location=shot["location"]))
            shot["scene_id"]=revised
    save(
        ep / "story_comparison.json",
        story_development.comparison(shots, brief["history"]),
    )
    (ep / "story.txt").write_text(text)
    save(ep / "story.json", story)
    save(ep / "script.json", rows)
    for scene in scenes:
        validate("scene", scene)
    save(ep / "scenes.json", scenes)
    story_editorial.check(editorial,shots)
    story_pass=story_editorial.bind(editorial,shots,c.get("language","en"))
    save(ep / "shots.json", shots)
    story_editorial.write(ep,story_pass)
    save(ep / "characters.json", characters)
    save(ep / "environments.json", {s["location"]: env[s["location"]] for s in scenes})
    save(
        ep / "asset_requirements.json",
        {
            "cast": sorted({p for s in shots for p in s["characters"]}),
            "sets": sorted({s["location"] for s in shots}),
            "foley": sorted({s["sound"] for s in shots}),
        },
    )
    save(
        ep / "prompts.json",
        [
            prompt_engine.compile_prompt(
                s, c, characters, env[s["location"]], worlds
            )
            for s in shots
        ],
    )
    voice_audio.write_script(ep, shots)
    if voice_directions is not None:
        voice_direction.write(ep,voice_directions)
    narration_sync.write_sheet(ep, shots)
    save(ep / "state.json", {"step": "plan", "source_hash": story["source_hash"]})


def signature(ep, gate):
    files = [ep / "shots.json", ep / "project.yaml", ep / "characters.json"]
    from .opening_title import signatures as title_signatures
    files += title_signatures(ep)
    if (ep / 'sets.yaml').exists():
        files.append(ep / 'sets.yaml')
    if (ep/"worlds.yaml").is_file():
        files += [ep/"worlds.yaml",ROOT/"core/authored_world.py",ROOT/"schemas/authored_worlds.schema.json"]
    if (ep/"cast.yaml").is_file() and any(p.get("design") for p in load(ep/"characters.json")):
        files += [ep/"cast.yaml",ROOT/"core/character_design.py",ROOT/"schemas/character_design.schema.json"]

    if (ep / "script.json").exists():
        files.append(ep / "script.json")
    if (ep/"subtitles.yaml").is_file():
        from .caption_track import external_path
        cfg=load(ep/"subtitles.yaml")
        files += [ep/"subtitles.yaml",ROOT/"core/caption_track.py",ROOT/"core/subtitle_engine.py"]
        if cfg.get("source")=="srt":
            files.append(external_path(ep,cfg.get("file")))

    if gate in ("storyboard", "preview"):
        files += sorted((ep / "storyboard").glob("board*.jpg"))
    shots=load(ep/"shots.json")
    from . import shadow_screen
    if any(shadow_screen.exists(s) for s in shots):
        files += shadow_screen.signature_files()
    if gate == "preview":
        files += [ep / "final/preview.mp4"]
        if any(s.get("narration_sync") for s in shots):
            files += sorted(p for p in (ep/"recordings").glob("*") if p.is_file())
    if isinstance(shots,list) and any(row.get("kelir",{}).get("perspective") for row in shots):
        from .perspective_stage import signature_files
        files += signature_files()
    if isinstance(shots,list) and any(row.get("kelir",{}).get("direction_v2") or
                                     row.get("kelir",{}).get("perspective") for row in shots):
        files += [ROOT/"configs/cinematic_presets.yaml",
                  ROOT/"core/cinematic.py", ROOT/"core/kelir_stage.py",
                  ROOT/"core/silhouette_rig.py"]
        if (ep/"sfx.json").is_file():
            files.append(ep/"sfx.json")
        files += sorted(p for p in (ep/"sfx").rglob("*") if p.is_file())
    return digest(*files)


def approve(ep, gate):
    required = {
        "script": ep / "shots.json",
        "storyboard": ep / "storyboard/board-01.jpg",
        "preview": ep / "final/preview.mp4",
    }[gate]
    if not required.exists():
        raise ValueError("Generate " + gate + " first")
    save(ep / "approvals" / (gate + ".json"), signature(ep, gate))


def require(ep, c, gate):
    path = ep / "approvals" / (gate + ".json")
    if c["approval_mode"] == "manual" and (
        not path.exists() or load(path) != signature(ep, gate)
    ):
        raise ValueError("Review then approve " + gate)


def assets(ep, shots, c):
    from .providers_media import prepare

    recipes = {}
    if (ep / 'sets.yaml').exists():
        recipes = load(ep / 'sets.yaml')
        validate('set_recipes', recipes)
        unknown = recipes.keys() - load(ROOT / 'assets/environments/catalog.json').keys()
        if unknown:
            raise ValueError('Unknown base set: ' + ', '.join(sorted(unknown)))
    prepare(ep, shots, c)
    environments=load(ROOT/"assets/environments/catalog.json")
    from . import shadow_screen
    for loc, kind in sorted({(s["location"], s["lighting"]) for s in shots if not shadow_screen.exists(s)}):
        if not environments[loc].get("perspective_only"):
            environment_engine.build(ep / "assets" / loc / kind, loc, c, kind, recipes.get(loc, ()))
    for p in load(ep / "characters.json"):
        folder = ep / "assets" / p["id"]
        marker = folder / "key.json"
        key = digest(
            p, ROOT / "core/character_engine.py", ROOT / "core/animation_engine.py"
        )
        rigged=p.get("design") or "spirit" in p
        if rigged:
            key=digest(key,ROOT/"core/character_design.py",ROOT/"core/silhouette_rig.py",ROOT/"core/spirit_stage.py")
        if marker.exists() and load(marker) == key and (folder / ("profile.png" if rigged else "side.png")).exists():
            continue
        folder.mkdir(exist_ok=True)
        if rigged:
            from .silhouette_rig import figure_image
            for view in ("front","profile","rear"):
                figure_image(p,"stand",0,240,extra={"view":view})[0].save(folder/(view+".png"))
            figure_image(p,"walk",.48,240,extra={"view":"profile"})[0].save(folder/"walk.png")
            save(marker,key)
            continue
        for view in ["front", "side", "back", "three_quarter"]:
            img = character_engine.puppet(
                p, view=view, parts=folder / "parts" if view == "side" else None
            )
            img.save(folder / (view + ".png"))
        img.crop((40, 20, 145, 98)).save(folder / "head.png")
        for act in ["walk", "sit", "stand", "fear", "idle", "point", "reach", "sweep"]:
            character_engine.puppet(p, act, 0.3).save(folder / (act + ".png"))
        save(marker, key)


def storyboard(ep, c):
    require(ep, c, "script")
    shots = load(ep / "shots.json")
    assets(ep, shots, c)
    storyboard_engine.board(ep, shots, c)
    save(ep / "storyboard/key.json", signature(ep, "script"))


def render(ep, c, mode, one=None):
    require(ep, c, "script")
    shots = load(ep / "shots.json")
    quality_control.timeline(shots, c)
    from .opening_title import read as read_title
    read_title(ep,shots,c)
    if (
        not (ep / "storyboard/key.json").exists()
        or load(ep / "storyboard/key.json") != signature(ep, "script")
        or not (ep / "storyboard/board-01.jpg").exists()
    ):
        storyboard(ep, c)
    require(ep, c, "storyboard")
    if mode == "render":
        require(ep, c, "preview")
    assets(ep, shots, c)
    cues = audio_engine.produce(ep, shots, c)
    from .performance import score
    cast = load(ep / 'characters.json')
    save(ep / 'blocking.json', {s['id']: score(s, cues, cast) for s in shots})
    from .caption_track import compile as compile_captions
    captions=compile_captions(ep,shots,c)
    subtitle_engine.write(ep, cues, c, authored=captions)
    selected = [s for s in shots if not one or s["id"] == one]
    if not selected:
        raise ValueError("Unknown shot " + str(one))

    def make(s):
        return render_engine.shot_clip(ep, s, c, cues, caption_rows=captions["rows"] if captions else None)

    with ThreadPoolExecutor(max_workers=workers(c)) as pool:
        clips = list(pool.map(make, selected))
    if mode == "animate" or one:
        return clips
    listing = ep / "cache/concat.txt"
    # The MP4 container duration is rounded to milliseconds. Give the concat
    # demuxer frame-derived durations to avoid timestamp drift across cuts.
    listing.write_text(''.join(f"file '{p.name}'\nduration {s['frames'] / c['fps']:.9f}\n"
                               for p, s in zip(clips, selected)))
    name = "preview" if mode == "preview" else "episode"
    tmp = ep / "final" / (name + ".partial.mp4")
    out = ep / "final" / (name + ".mp4")
    run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            listing,
            "-i",
            ep / "audio/mix.wav",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            tmp,
        ]
    )
    report = quality_control.inspect(ep, tmp, shots, c, cues)
    failed = {k for k, value in report["checks"].items() if not value}
    if failed and failed <= {"integrated_lufs", "true_peak"}:
        # Short speech-only mixes can reach the peak ceiling before the integrated target.
        gain = max(-8, min(8, config("audio_presets")["lufs"] - float(report["lufs"])))
        adjusted = ep / "audio/mix.corrected.wav"
        run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                ep / "audio/mix.wav",
                "-af",
                f"volume={gain:.3f}dB,aresample=192000,alimiter=limit=0.815:level=0:latency=1,aresample=48000",
                adjusted,
            ]
        )
        repaired = tmp.with_suffix(".corrected.mp4")
        run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                tmp,
                "-i",
                adjusted,
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                repaired,
            ]
        )
        second = quality_control.inspect(ep, repaired, shots, c, cues)
        save(
            ep / "audio/mastering_retry.json",
            {
                "first_lufs": report["lufs"],
                "gain_db": gain,
                "final_lufs": second["lufs"],
            },
        )
        if second["passed"]:
            adjusted.replace(ep / "audio/mix.wav")
            repaired.replace(tmp)
        report = second
    if not report["passed"]:
        raise ValueError("QC failed; see quality_report.json")
    os.replace(tmp, out)
    render_engine.make_stage(
        ep,
        next((s for s in shots if s["layout"] == "encounter"), shots[0]),
        c,
        render_engine.preview_size(c, 960),
    ).frame(0.4).save(ep / "final/thumbnail.jpg", quality=92)
    save(
        ep / "state.json",
        {
            "step": mode,
            "quality": c["quality"],
            "output": str(out.relative_to(ep)),
            "checks": "pass",
        },
    )
    return out
