#!/usr/bin/env python3
import argparse, fcntl, json, sys, traceback, datetime
from pathlib import Path
from core import orchestrator as studio
from core.common import ROOT, load, save


def main():
    p = argparse.ArgumentParser(description="Shadow Folklore Studio • shadow theater")
    p.add_argument(
        "command",
        choices="doctor init brief learn plan cast design captions voice-script review storyboard generate-assets animate preview render resume validate approve auto".split(),
    )
    p.add_argument("gate", nargs="?", choices=["script", "storyboard", "preview"])
    p.add_argument(
        "--template",
        choices=[
            "horror_short",
            "folklore_episode",
            "cinematic_intro",
            "cinematic_outro",
            "shadow_narrative",
            "kelir_malam",
        ],
        help="Project template. `init` defaults to kelir_malam (9:16 letterboxed silhouette style).",
    )
    p.add_argument(
        "--draft", action="store_true", help="Create an initial treatment.yaml if one does not exist"
    )
    p.add_argument("--name")
    p.add_argument("--episode")
    p.add_argument("--story", type=Path)
    p.add_argument("--refresh", action="store_true", help="Refresh history in the creative brief")
    p.add_argument(
        "--avoid-opening",
        action="store_true",
        help="Lower priority of this opening framing in future stories",
    )
    p.add_argument(
        "--lesson", help="Shot observation and next experiment for future episodes"
    )
    p.add_argument("--subsystem", choices=["story","animation","camera","lighting","environment","continuity","sound","render"])
    p.add_argument("--problem", help="Observed review problem")
    p.add_argument("--correction", help="Authored correction")
    p.add_argument("--applied", action="store_true", help="Mark a correction already applied by the reviewer")
    p.add_argument("--quality", choices=["low", "standard", "high"])
    p.add_argument("--duration", type=float)
    p.add_argument("--shot")
    p.add_argument("--aspect", choices=["9:16"])
    p.add_argument(
        "--style",
        choices=["classic", "kelir_malam"],
        help="Override the render style preset (configs/style_presets.yaml)",
    )
    p.add_argument("--clean", action="store_true")
    p.add_argument("--no-music", action="store_true")
    # Modular character builder flags (command: cast)
    p.add_argument("--presets", action="store_true", help="Show character parts catalog")
    p.add_argument("--list", action="store_true", help="Show active episode cast")
    p.add_argument("--add", action="store_true", help="Add or update a character in episode cast.yaml")
    p.add_argument("--id", dest="char_id", help="Character ID (e.g. ELDER_THOMAS)")
    p.add_argument("--char-name", help="Character name (e.g. Elder Thomas)")
    p.add_argument("--kind", default="human", help="human or entity archetype")
    p.add_argument("--build", default="adult", help="adult|tall|stout|slim|elder|kid")
    p.add_argument("--headgear", default="knotted_bun", help="knotted_bun|skullcap|headscarf|conical_hat|ponytail|short_hair|long_hair|folded_turban|bald")
    p.add_argument("--outfit", default="wrap_sash", help="wrap_shirt|long_robe|trousers_jacket|cloak|wrap_sash")
    p.add_argument("--prop", default="lantern", help="broom|lantern|cane|slit_drum|flashlight|cloth_bundle|none")
    p.add_argument("--pattern", default="stitches", help="stitches|plaid|striped|plain")
    p.add_argument("--height", type=float, help="Character height scale")
    a = p.parse_args()
    cmd = a.command
    if cmd == "doctor":
        print(json.dumps(studio.doctor(), indent=2))
        return
    if cmd == "cast" and a.presets:
        print(json.dumps(studio.character_engine.parts_catalog(), indent=2, ensure_ascii=False))
        return
    if cmd == "init":
        print(studio.init(a.name or "episode_001", a.template or "kelir_malam", a.style))
        return
    import re

    name = a.episode or load(ROOT / ".active.json")
    if not re.fullmatch("[A-Za-z0-9_-]+", name):
        raise ValueError("Invalid episode")
    ep = ROOT / "episodes" / name
    with (ep / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        c = studio.settings(ep)
        if a.duration:
            c["duration"] = a.duration
        if a.style:
            c["style_preset"] = a.style
        if a.aspect:
            c["aspect"] = a.aspect
        if a.quality:
            c["quality"] = a.quality
        if cmd == "preview":
            c["quality"] = "low"
        if a.clean:
            c["subtitles"] = False
        if a.no_music:
            c["music_intensity"] = 0
        from core.common import validate

        validate("project", c)
        if cmd == "cast":
            import yaml

            cast_file = ep / "cast.yaml"
            if a.add:
                if not a.char_id or not a.char_name:
                    raise ValueError("Use --id and --char-name when using cast --add")
                existing = (
                    load(cast_file)["characters"]
                    if cast_file.exists() and isinstance(load(cast_file), dict)
                    else (load(cast_file) if cast_file.exists() else studio.character_engine.bible(c, ep=ep))
                )
                person = studio.character_engine.make_character(
                    char_id=a.char_id,
                    name=a.char_name,
                    kind=a.kind,
                    build=a.build,
                    headgear=a.headgear,
                    outfit=a.outfit,
                    prop=a.prop,
                    pattern=a.pattern,
                    height=a.height,
                    design=next((row.get("design") for row in existing if row["id"]==a.char_id),None),
                    spirit=next((row.get("spirit") for row in existing if row["id"]==a.char_id and row.get("kind")==a.kind),None),
                )
                existing = [row for row in existing if row["id"] != person["id"]]
                existing.append(person)
                cast_file.write_text(
                    yaml.safe_dump({"characters": existing}, allow_unicode=True, sort_keys=False)
                )
                save(ep / "characters.json", existing)
                print(json.dumps(person, indent=2, ensure_ascii=False))
                return
            current = (
                load(ep / "characters.json")
                if (ep / "characters.json").exists()
                else studio.character_engine.bible(c, ep=ep)
            )
            print(json.dumps(current, indent=2, ensure_ascii=False))
            return
        if cmd == "captions":
            from core.caption_track import compile as compile_captions
            from core.subtitle_engine import write
            plan=compile_captions(ep,load(ep/"shots.json"),c)
            if plan is None:
                raise ValueError("Add subtitles.yaml to author or import a timed track")
            write(ep,[],c,authored=plan)
            print(json.dumps(plan,indent=2,ensure_ascii=False))
            return
        if cmd == "design":
            from core import authored_world, character_design
            people=studio.character_engine.bible(c,ep=ep)
            worlds=authored_world.read(ep)
            out=ep/"design_review"
            character_design.sheet(out,people)
            save(out/"inventory.json",dict(cast=[p["id"] for p in people],
                worlds={key:dict(name=w["name"],objects=[n["id"] for n in w["objects"]])
                        for key,w in worlds.get("worlds",{}).items()}))
            print(out)
            return
        if cmd == "brief":
            if not a.story:
                raise ValueError("Missing --story")
            story = studio.story_engine.analyze(a.story.read_text(), c)
            brief = studio.story_development.brief(ep, story, c, a.refresh)
            if a.draft:
                import yaml

                rows = studio.screenplay_engine.screenplay(
                    story, dict(c, story_angle=brief["selected"])
                )
                with (ep / "treatment.yaml").open("x", encoding="utf8") as f:
                    yaml.safe_dump(
                        {
                            "source_hash": story["source_hash"],
                            "intent": "",
                            "editorial": {},
                            "beats": rows,
                        },
                        f,
                        allow_unicode=True,
                        sort_keys=False,
                    )
            print(json.dumps(brief, indent=2, ensure_ascii=False))
            return
        if cmd == "learn":
            if not a.lesson:
                raise ValueError("Missing --lesson")
            studio.story_development.record(ep, a.lesson, a.shot, a.avoid_opening, subsystem=a.subsystem, problem=a.problem, correction=a.correction, applied=a.applied)
            return
        if cmd in ("plan", "auto"):
            if not a.story:
                raise ValueError("Missing --story")
            import yaml

            if a.duration or a.aspect or a.quality:
                base = load(ep / "project.yaml")
                base.update({k: c[k] for k in ("duration", "aspect", "quality")})
                (ep / "project.yaml").write_text(
                    yaml.safe_dump(base, allow_unicode=True)
                )
            if not load(ep / "project.yaml").get("title"):
                c["title"] = ""
            studio.plan(ep, a.story.read_text(), c)
            c["duration"] = load(ep / "project.yaml")["duration"]  # audio timing may change it
            c["title"] = load(ep / "story.json")["title"]
            if cmd == "plan":
                return
        if cmd == "approve":
            studio.approve(ep, a.gate)
            return
        if cmd == "voice-script":
            from core import voice_audio,voice_direction
            if not (ep/"shots.json").is_file():
                raise ValueError("Run plan before voice-script")
            shots=load(ep/"shots.json")
            directions=voice_direction.read(ep,shots)
            voice_audio.write_script(ep,shots)
            print(voice_direction.write(ep,directions) if directions is not None else ep/"voice_script.md")
            return
        if cmd == "review":
            from core.cinematic_review import write
            shots=load(ep/"shots.json")
            print(json.dumps(write(ep,shots,c),indent=2,ensure_ascii=False))
            return
        if cmd == "storyboard":
            studio.storyboard(ep, c)
            return
        if cmd == "generate-assets":
            studio.require(ep, c, "script")
            studio.assets(ep, load(ep / "shots.json"), c)
            return
        if cmd == "validate":
            spec = load(ep / "last-render.json")
            print(
                studio.quality_control.inspect(
                    ep,
                    ep / spec["file"],
                    load(ep / "shots.json"),
                    spec["settings"],
                    load(ep / "cues.json"),
                )
            )
            if not load(ep / "quality_report.json")["passed"]:
                raise ValueError("QC failed")
            return
        if cmd == "resume":
            job = load(ep / "job.json")
            cmd = job["mode"]
            c = job["settings"]
            validate("project", c)
            studio.render_engine.dimensions(c)
            a.shot = job["shot"]
        mode = "render" if cmd == "auto" else cmd
        save(ep / "job.json", {"mode": mode, "settings": c, "shot": a.shot})
        out = studio.render(ep, c, mode, a.shot)
        if isinstance(out, Path):
            save(
                ep / "last-render.json",
                {"file": str(out.relative_to(ep)), "settings": c},
            )
        print(out)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log = ROOT / "logs" / "last_error.log"
        log.parent.mkdir(exist_ok=True)
        log.write_text(
            f"{datetime.datetime.now().isoformat()}\n{traceback.format_exc()}"
        )
        print("Error:", exc, file=sys.stderr)
        sys.exit(1)
