from PIL import Image, ImageDraw
from .common import font
from .render_engine import make_stage, preview_size


def board(ep, shots, cfg):
    folder = ep / "storyboard"
    folder.mkdir(exist_ok=True)
    frame = preview_size(cfg, 480)
    cols = 3 if frame[0] <= frame[1] else 2
    cell = (frame[0] + 20, frame[1] + 40)
    for start in range(0, len(shots), 18):
        section = shots[start : start + 18]
        sheet = Image.new(
            "RGB",
            (cols * cell[0] + 40, 88 + ((len(section) + cols - 1) // cols) * cell[1]),
            "#221912",
        )
        d = ImageDraw.Draw(sheet)
        d.text((22, 15), cfg["title"], font=font(28), fill="#f5dbaf")
        d.text(
            (23, 54),
            "SHADOW FOLKLORE STUDIO   /   STORYBOARD",
            font=font(12, False),
            fill="#be9767",
        )
        for i, s in enumerate(section):
            stage=make_stage(ep,s,cfg,frame)
            title=getattr(stage,"opening_title",None)
            img=stage.frame(title.samples()[1] if title else s["duration"]*.62)
            img.save(folder / (s["id"] + ".jpg"), quality=90)
            x = 20 + (i % cols) * cell[0]
            y = 85 + (i // cols) * cell[1]
            sheet.paste(img, (x, y))
            d.text(
                (x, y + frame[1] + 6),
                f"{s['id']}   {s['emotion']}   ·   {s['duration']:.1f} s",
                font=font(15),
                fill="#e4c69d",
            )
        sheet.save(folder / f"board-{start // 18 + 1:02}.jpg", quality=92)
