"""Regenerate the editable local library independently of a production."""

import numpy as np
from PIL import Image
from .common import ROOT, config, save, load
from .lighting_engine import paper_sky, fog_tile
from .character_engine import bible, ARCHETYPES, puppet
from .environment_engine import build
from .audio_engine import effect, wav


def build_library():
    root = ROOT / "assets"
    cfg = config("project")
    rng = np.random.default_rng(cfg["seed"])
    y, x = np.mgrid[:256, :256]
    noise = rng.normal(0, 1, x.shape)
    patterns = {
        "aged_paper": noise * 6 + 3 * np.sin(x / 11),
        "woven_fabric": 4 * np.cos(x * 2) + 4 * np.cos(y * 2),
        "wrap_cloth": 14 * ((x % 24 < 2) | (y % 34 < 2)) + 3 * np.sin(x),
        "wood": 9 * np.sin(x / 3 + np.sin(y / 36)) + noise * 3,
        "dust": (rng.random(x.shape) > 0.998) * 66,
        "grain": noise * 12,
        "smoke": 12 * np.cos(x / 21 + np.sin(y / 21)),
        "ground_fog": 13 * np.sin(y / 34 + np.cos(x / 53)),
        "curtain": 22 * np.sin(x / 12) + noise * 2,
        "paper_edge": 15
        * (y > 125 + 4 * np.sin(x / 6) + rng.integers(-2, 3, (1, 256))),
    }
    for name, pattern in patterns.items():
        Image.fromarray(
            np.uint8(np.clip(np.array([116, 82, 53]) + pattern[:, :, None], 0, 255))
        ).save(root / "textures" / (name + ".png"))
    fog_tile(512, 288, cfg["seed"], 0.8).save(root / "fog/mist.png")
    for kind in config("lighting_presets"):
        paper_sky(512, 288, cfg, kind).save(root / "lighting" / (kind + ".png"))
    im = Image.new("RGBA", (256, 256), (30, 20, 15))
    im.putalpha(
        Image.fromarray(
            np.uint8(np.minimum(100, 100 * ((x - 128) ** 2 + (y - 128) ** 2) / 25000))
        )
    )
    im.save(root / "overlays/vignette.png")
    for p in bible(cfg):
        folder = root / "characters" / p["id"]
        folder.mkdir(exist_ok=True)
        for view in ["side", "front", "three_quarter", "back"]:
            puppet(
                p, view=view, parts=folder / "parts" if view == "side" else None
            ).save(folder / (view + ".png"))
        save(folder / "bible.json", p)
    for kind in ARCHETYPES:
        p = dict(bible(cfg)[1], kind=kind, id=kind)
        puppet(p).save(root / "supernatural" / (kind + ".png"))
    p = bible(cfg)[0]
    puppet(p, parts=root / "characters" / p["id"] / "parts")
    lantern = Image.open(root / "characters" / p["id"] / "parts/lantern.png")
    lantern.crop(lantern.getbbox()).save(root / "props/lantern.png")
    for loc in load(root / "environments/catalog.json"):
        build(
            root / "environments" / loc,
            loc,
            cfg,
            "interior" if loc in ["kitchen", "bedroom", "living_room"] else "dusk",
        )
    for n in [
        "wind",
        "crickets",
        "footsteps",
        "broom",
        "wood",
        "door",
        "cloth",
        "leaves",
        "lamp",
        "breath",
        "drone",
        "whisper",
        "eerie",
        "slit_drum",
    ]:
        t = np.arange(48000) / 24000
        wav(root / "sfx" / (n + ".wav"), effect(n, t, rng), 24000)
    t = np.arange(144000) / 24000
    wav(root / "music/pedal.wav", effect("drone", t, rng), 24000)


if __name__ == "__main__":
    build_library()
