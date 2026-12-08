"""Run an explicitly selected command adapter and save a local result."""

import sys, argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.common import load
from providers.adapter import invoke
from providers.image.command import plate
from providers.video.command import clip
from providers.audio.command import stem

p = argparse.ArgumentParser()
p.add_argument("kind", choices=["image", "video", "audio", "tts", "screenplay"])
p.add_argument("config", type=Path)
p.add_argument("request", type=Path)
p.add_argument("output", type=Path)
a = p.parse_args()
cfg = load(a.config)
cfg["_budget_path"] = str(a.config.parent / "provider_budget.json")
req = load(a.request)
if a.output.exists():
    p.error("Choose a new output path")
if a.kind in ("image", "video", "audio"):
    {"image": plate, "video": clip, "audio": stem}[a.kind](cfg, req, a.output)
else:
    invoke(cfg, a.kind, req, a.output)
