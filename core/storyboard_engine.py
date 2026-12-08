from PIL import Image, ImageDraw
from .common import font
from .render_engine import Stage


def board(ep, shots, cfg):
    folder = ep / "storyboard"
    folder.mkdir(exist_ok=True)
    cols = 3
    cell = (372, 248)
    for start in range(0, len(shots), 18):
        section = shots[start : start + 18]
        sheet = Image.new(
            "RGB",
            (cols * cell[0] + 40, 88 + ((len(section) + 2) // 3) * cell[1]),
            "#221912",
        )
        d = ImageDraw.Draw(sheet)
        d.text((22, 15), cfg["title"], font=font(28), fill="#f5dbaf")
        d.text(
            (23, 54),
            "SHADOW FOLKLORE STUDIO   /   PAPAN ADEGAN",
            font=font(12, False),
            fill="#be9767",
        )
        for i, s in enumerate(section):
            img = Stage(ep, s, cfg, (352, 198)).frame(s["duration"] * 0.62)
            img.save(folder / (s["id"] + ".jpg"), quality=90)
            x = 20 + (i % 3) * cell[0]
            y = 85 + (i // 3) * cell[1]
            sheet.paste(img, (x, y))
            d.text(
                (x, y + 204),
                f"{s['id']}   {s['emotion']}   ·   {s['duration']:.1f} s",
                font=font(15),
                fill="#e4c69d",
            )
        sheet.save(folder / f"board-{start // 18 + 1:02}.jpg", quality=92)
