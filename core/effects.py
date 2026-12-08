import math
from PIL import Image, ImageDraw, ImageFilter


def environment(img, shot, seconds, u, box):
    """Coordinates for hanging objects follow the structure camera plane."""
    l, t, r, b = box
    w, h = img.size

    def xy(x, y):
        return ((x - l) * w / (r - l), (y - t) * h / (b - t))

    flags = shot["background_action"].split()
    d = ImageDraw.Draw(img, "RGBA")
    if "lamp" in flags:
        x, y = xy(888, 342)
        rad = max(1, h / (b - t) * 2)
        pulse = 0.86 + 0.09 * math.sin(seconds * 4.7) + 0.05 * math.sin(seconds * 2.3)
        for mult, alpha in ((14.0, 14), (8.5, 24), (4.5, 42)):
            hr = rad * mult * pulse
            d.ellipse(
                (x - hr, y - hr, x + hr, y + hr),
                fill=(244, 178, 92, alpha),
            )
        d.line([xy(888, 319), xy(888, 339)], fill=(71, 51, 34, 255), width=1)
        d.ellipse(
            (x - rad, y - rad * 1.7, x + rad, y + rad * 1.7),
            fill=(int(252 * pulse), int(201 * pulse), 119, 255),
        )
    if "door" in flags:
        x, y = xy(114, 450)
        width = 42 * w / (r - l)
        height = 60 * h / (b - t)
        d.polygon(
            [
                (x, y),
                (x + width * math.cos(u * 1.45), y - 3),
                (x + width * math.cos(u * 1.45), y - height),
                (x, y - height),
            ],
            fill=(54, 35, 25, 255),
        )
    if "door_spill" in flags:
        pulse = 0.92 + 0.08 * math.sin(seconds * 2.1)
        cx = w * 0.5
        top_y = h * 0.62
        bot_y = h * 0.96
        d.polygon(
            [
                (cx - w * 0.16, top_y),
                (cx + w * 0.16, top_y),
                (cx + w * 0.34, bot_y),
                (cx - w * 0.34, bot_y),
            ],
            fill=(int(232 * pulse), int(164 * pulse), int(84 * pulse), 95),
        )
        d.rectangle(
            (cx - w * 0.16, top_y - max(2, h * 0.008), cx + w * 0.16, top_y + 2),
            fill=(252, 212, 134, 195),
        )
        if "shadow_sweep" in flags:
            # Broom bristle shadow sweeps across the threshold then halts abruptly.
            stop_u = min(1.0, u / 0.65)
            sway = (1.0 - stop_u) * math.sin(seconds * 6.0) * w * 0.09
            bx = cx + sway
            for k in range(-5, 6):
                offset = k * max(2, w * 0.011)
                d.line(
                    [(bx + offset * 0.55, top_y), (bx + offset * 1.4, bot_y)],
                    fill=(24, 15, 10, 155),
                    width=max(1, round(w * 0.004)),
                )
    if "leaves" in flags or "wind" in flags:
        for i in range(5):
            x, y = xy(
                (i * 217 + seconds * 11) % 1080, 140 + (i * 71 + seconds * 18) % 320
            )
            d.polygon(
                [(x - 3, y - 2), (x + 4, y), (x + 2, y + 2)], fill=(128, 87, 53, 255)
            )
    if "shadows" in flags:
        x, y = xy(747, 457)
        d.polygon(
            [(x, y), (x + 5, y), (x + 45 + 6 * math.sin(seconds), y + 11)],
            fill=(87, 59, 39, 255),
        )


def blend_cut(current, previous, name, u, seconds):
    if name == "cross_dissolve":
        return Image.blend(previous, current, min(1, seconds / 0.65))
    if name in ("foreground_wipe", "doorway_reveal"):
        w, h = current.size
        k = min(1, seconds / (0.65 if name == "foreground_wipe" else 0.9))
        mask = Image.new("L", (w, h))
        d = ImageDraw.Draw(mask)
        if name == "foreground_wipe":
            d.polygon([(-w, 0), (w * k, 0), (w * k - 20, h), (-w, h)], fill=255)
        else:
            d.rectangle((w / 2 - w * k / 2, 0, w / 2 + w * k / 2, h), fill=255)
        return Image.composite(
            current, previous, mask.filter(ImageFilter.GaussianBlur(2))
        )
    return current
