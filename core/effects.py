import math
from PIL import Image, ImageDraw, ImageFilter


def environment(img, shot, seconds, u, box):
    """Coordinates for hanging objects follow the structure camera plane."""
    l, t, r, b = box
    w, h = img.size

    def xy(x, y):
        return ((x - l) * w / (r - l), (y - t) * h / (b - t))

    flags = shot["background_action"].split()
    d = ImageDraw.Draw(img)
    if "lamp" in flags:
        x, y = xy(888, 342)
        rad = max(1, h / (b - t) * 2)
        pulse = 0.86 + 0.09 * math.sin(seconds * 4.7) + 0.05 * math.sin(seconds * 2.3)
        d.line([xy(888, 319), xy(888, 339)], fill="#473322", width=1)
        d.ellipse(
            (x - rad, y - rad * 1.7, x + rad, y + rad * 1.7),
            fill=(int(252 * pulse), int(201 * pulse), 119),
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
            fill="#362319",
        )
    if "leaves" in flags or "wind" in flags:
        for i in range(5):
            x, y = xy(
                (i * 217 + seconds * 11) % 1080, 140 + (i * 71 + seconds * 18) % 320
            )
            d.polygon([(x - 3, y - 2), (x + 4, y), (x + 2, y + 2)], fill="#805735")
    if "shadows" in flags:
        x, y = xy(747, 457)
        d.polygon(
            [(x, y), (x + 5, y), (x + 45 + 6 * math.sin(seconds), y + 11)],
            fill="#573b27",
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
