#!/usr/bin/env python3
import argparse, fcntl, json, sys, traceback, datetime
from pathlib import Path
from core import orchestrator as studio
from core.common import ROOT, load, save


def main():
    p = argparse.ArgumentParser(description="Shadow Folklore Studio • teater bayang")
    p.add_argument(
        "command",
        choices="doctor init brief learn plan cast storyboard generate-assets animate preview render resume validate approve auto".split(),
    )
    p.add_argument("gate", nargs="?", choices=["script", "storyboard", "preview"])
    p.add_argument(
        "--template",
        choices=[
            "horror_short",
            "folklore_episode",
            "cinematic_intro",
            "cinematic_outro",
            "kelir_narrative",
        ],
    )
    p.add_argument(
        "--draft", action="store_true", help="Buat treatment.yaml awal bila belum ada"
    )
    p.add_argument("--name")
    p.add_argument("--episode")
    p.add_argument("--story", type=Path)
    p.add_argument("--refresh", action="store_true", help="Perbarui riwayat pada brief")
    p.add_argument(
        "--avoid-opening",
        action="store_true",
        help="Kurangi prioritas framing pembuka ini pada cerita berikutnya",
    )
    p.add_argument(
        "--lesson", help="Observasi shot dan percobaan untuk episode berikutnya"
    )
    p.add_argument("--quality", choices=["low", "standard", "high"])
    p.add_argument("--duration", type=float)
    p.add_argument("--shot")
    p.add_argument("--aspect", choices=["9:16"])
    p.add_argument("--clean", action="store_true")
    p.add_argument("--no-music", action="store_true")
    # Modular character builder flags (command: cast)
    p.add_argument("--presets", action="store_true", help="Tampilkan katalog part karakter")
    p.add_argument("--list", action="store_true", help="Tampilkan cast episode aktif")
    p.add_argument("--add", action="store_true", help="Tambahkan/ubah karakter di cast.yaml episode")
    p.add_argument("--id", dest="char_id", help="ID karakter (mis. PAK_SUKIR)")
    p.add_argument("--char-name", help="Nama karakter (mis. Pak Sukir)")
    p.add_argument("--kind", default="human", help="human atau arketipe entitas")
    p.add_argument("--build", default="adult", help="adult|tall|stout|slim|elder|kid")
    p.add_argument("--headgear", default="gelung_ikat", help="peci|hijab|caping|ponytail|short_hair|long_hair|blangkon|bald|gelung_ikat")
    p.add_argument("--outfit", default="sarung_selempang", help="sarung_kemeja|gamis_rok|celana_jaket|jubah|sarung_selempang")
    p.add_argument("--prop", default="lantern", help="broom|lantern|cane|kentongan|flashlight|sarong_bundle|none")
    p.add_argument("--pattern", default="stitches", help="stitches|plaid|lurik|plain")
    p.add_argument("--height", type=float, help="Skala tinggi karakter")
    a = p.parse_args()
    cmd = a.command
    if cmd == "doctor":
        print(json.dumps(studio.doctor(), indent=2))
        return
    if cmd == "cast" and a.presets:
        print(json.dumps(studio.character_engine.parts_catalog(), indent=2, ensure_ascii=False))
        return
    if cmd == "init":
        print(studio.init(a.name or "episode_001", a.template))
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
                    raise ValueError("Gunakan --id dan --char-name saat memakai cast --add")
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
            studio.story_development.record(ep, a.lesson, a.shot, a.avoid_opening)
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
            c["title"] = load(ep / "story.json")["title"]
            if cmd == "plan":
                return
        if cmd == "approve":
            studio.approve(ep, a.gate)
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
