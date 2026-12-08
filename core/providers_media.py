"""Explicit, zero-budget command providers may replace selected local assets."""

from .common import load, save, digest
from providers.adapter import invoke
from providers.image.command import plate
from providers.audio.command import stem
from providers.video.command import clip


def prepare(ep, shots, c):
    kinds = c.get("media_providers", [])
    if not kinds:
        return
    prompts = {p["shot"]: p for p in load(ep / "prompts.json")}
    folder = ep / "overrides"
    folder.mkdir(exist_ok=True)
    for s in shots:
        for kind in kinds:
            if kind == "tts" and not s["narration"]:
                continue
            if kind not in ("image", "video", "tts", "audio"):
                raise ValueError("Unsupported media provider " + kind)
            dest = {
                "image": folder / (s["id"] + ".background.png"),
                "video": folder / (s["id"] + ".source.mp4"),
                "tts": ep / "recordings" / (s["id"] + "-narration.wav"),
                "audio": folder / (s["id"] + ".environment.wav"),
            }[kind]
            key_file = folder / (s["id"] + "-" + kind + ".key.json")
            payload = {
                "metadata": s,
                "prompt": prompts[s["id"]],
                "voice": c["voice"],
                "language": c["language"],
            }
            key = digest(payload, c["external_command"], kind)
            if key_file.exists() and load(key_file) == key and dest.is_file():
                continue
            if dest.exists() and not key_file.exists():
                continue
            temp = dest.with_name(dest.stem + ".partial" + dest.suffix)
            if kind in ("image", "video", "audio"):
                {"image": plate, "video": clip, "audio": stem}[kind](c, payload, temp)
            else:
                invoke(c, kind, payload, temp)
            temp.replace(dest)
            save(key_file, key)
