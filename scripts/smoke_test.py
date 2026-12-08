"""End-to-end manual approval + cache test in an isolated disposable project."""

import json, shutil, subprocess, sys, tempfile
from pathlib import Path
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="shadow-studio-") as tmp:
        root = Path(tmp)
        for folder in ["core", "schemas", "configs", "templates", "providers"]:
            shutil.copytree(
                ROOT / folder,
                root / folder,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        for folder in ["episodes", "assets/environments", "logs"]:
            (root / folder).mkdir(parents=True)
        shutil.copy(
            ROOT / "assets/environments/catalog.json", root / "assets/environments"
        )
        shutil.copy(ROOT / "main.py", root / "main.py")

        def cli(*args, success=True):
            result = subprocess.run(
                [sys.executable, "main.py", *args],
                cwd=root,
                text=True,
                capture_output=True,
            )
            if (result.returncode == 0) != success:
                raise RuntimeError(f"{args}: {result.stdout} {result.stderr}")
            return result

        cli("doctor")
        cli("init", "--name", "test", "--template", "cinematic_intro")
        ep = root / "episodes/test"
        cfg = yaml.safe_load((ep / "project.yaml").read_text())
        cfg.update(approval_mode="manual", resolution=[144, 256], duration=10, fps=12)
        (ep / "project.yaml").write_text(yaml.safe_dump(cfg))
        cli("plan", "--story", "templates/horror_short/demo.txt")
        cli("storyboard", success=False)
        cli("approve", "script")
        cli("generate-assets")
        cli("storyboard")
        with Image.open(ep / "storyboard/SH001.jpg") as still:
            assert still.width * 16 == still.height * 9
        cli("preview", "--aspect", "1:1", success=False)
        cli("preview", success=False)
        cli("approve", "storyboard")
        cli("animate", "--shot", "SH001")
        cli("preview")
        cli("approve", "preview")
        cli("render")
        clips = {p.name: p.stat().st_mtime_ns for p in (ep / "cache").glob("*.mp4")}
        cli("resume")
        cli("validate")
        assert clips == {
            p.name: p.stat().st_mtime_ns for p in (ep / "cache").glob("*.mp4")
        }
        checks = json.loads((ep / "quality_report.json").read_text())
        assert checks["size"] == [144, 256]
        with Image.open(ep / "final/thumbnail.jpg") as thumbnail:
            assert thumbnail.width * 16 == thumbnail.height * 9
        assert checks["passed"] and checks["frames"] == "120"
        print(
            json.dumps(
                {
                    "commands": "doctor init plan generate-assets storyboard approve animate preview render resume validate",
                    "approval_blocks": 2,
                    "cache_reused": len(clips),
                    "quality": checks,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
