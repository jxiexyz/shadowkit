#!/usr/bin/env python3
import argparse, fcntl, json, sys, traceback, datetime
from pathlib import Path
from core import orchestrator as studio
from core.common import ROOT, load, save


def main():
    p = argparse.ArgumentParser(description="Shadow Folklore Studio • teater bayang")
    p.add_argument(
        "command",
        choices="doctor init plan storyboard generate-assets animate preview render resume validate approve auto".split(),
    )
    p.add_argument("gate", nargs="?", choices=["script", "storyboard", "preview"])
    p.add_argument(
        "--template",
        choices=[
            "horror_short",
            "folklore_episode",
            "cinematic_intro",
            "cinematic_outro",
        ],
    )
    p.add_argument("--name")
    p.add_argument("--episode")
    p.add_argument("--story", type=Path)
    p.add_argument("--quality", choices=["low", "standard", "high"])
    p.add_argument("--duration", type=float)
    p.add_argument("--shot")
    p.add_argument("--aspect", choices=["16:9", "9:16", "1:1"])
    p.add_argument("--clean", action="store_true")
    p.add_argument("--no-music", action="store_true")
    a = p.parse_args()
    cmd = a.command
    if cmd == "doctor":
        print(json.dumps(studio.doctor(), indent=2))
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
    except Exception:
        import subprocess

        message = traceback.format_exc()
        err = sys.exc_info()[1]
        if isinstance(err, subprocess.CalledProcessError):
            message += "\n" + str(err.stderr)
        (ROOT / "logs").mkdir(exist_ok=True)
        with (ROOT / "logs/errors.log").open("a") as f:
            f.write(
                str(datetime.datetime.now(datetime.timezone.utc)) + " " + message + "\n"
            )
        sys.exit(message)
