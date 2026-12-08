import numpy as np
from PIL import Image, ImageColor
from .common import config


def paper_sky(w, h, cfg, kind="dusk"):
    style = config("visual_style")
    palette = np.array(
        [ImageColor.getrgb(k) for k in cfg.get("palette", style["palette"])]
    )
    y, x = np.mgrid[0:h, 0:w]
    lx, ly = style["light"]
    r = np.sqrt(((x / w - lx) * 1.35) ** 2 + ((y / h - ly) * 0.85) ** 2)
    rng = np.random.default_rng(cfg["seed"])
    fiber = rng.normal(0, 0.005, (h, w)) * cfg["film_grain"]
    field = np.clip((1 - r * 0.91 + fiber) * config("lighting_presets")[kind], 0, 1) * 5
    return Image.fromarray(
        np.uint8(
            np.stack(
                [np.interp(field, np.arange(6), palette[:, i]) for i in range(3)],
                axis=-1,
            )
        )
    )


def fog_tile(w, h, seed, density):
    rng = np.random.default_rng(seed)
    grain = Image.fromarray(rng.integers(0, 255, (16, 40), dtype="uint8")).resize(
        (w, h), Image.Resampling.BICUBIC
    )
    y = np.arange(h)[:, None] / h
    # Low crossing banks, with a thinner ribbon high enough to silhouette
    # heads in a close-up. Keep the space between the banks translucent.
    x = np.arange(w)[None, :] / w
    bank = np.exp(-((y - 0.74 - 0.045 * np.sin(12 * x)) / 0.095) ** 2)
    ribbon = np.exp(-((y - 0.54 - 0.035 * np.cos(19 * x)) / 0.05) ** 2)
    a = np.asarray(grain) * (bank + 0.48 * ribbon) * density * 0.9
    fog = Image.new("RGBA", (w, h), (255, 209, 144))
    fog.putalpha(Image.fromarray(a.clip(0, 255).astype("uint8")))
    return fog
