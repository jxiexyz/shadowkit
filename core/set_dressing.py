"""Fixed foreground landmarks for each site. All drawings are in stage coordinates."""

from PIL import ImageDraw


def dress(layer, loc):
    d = ImageDraw.Draw(layer)
    wood = "#442e1e"
    rim = "#93643c"
    dark = "#302119"
    if loc in ("kamar_tidur", "rumah_kayu", "rumah_kosong"):
        x = 300
        d.rectangle((x, 402, x + 255, 423), fill=wood)
        for px in (x, x + 247):
            d.rectangle((px, 384, px + 8, 465), fill=dark)
        d.polygon(
            [(x, 404), (x + 16, 385), (x + 224, 385), (x + 250, 404)], fill="#8b6644"
        )
        for px in range(x + 26, x + 210, 9):
            d.line((px, 390, px - 8, 402), fill="#735135")
    elif loc in ("dapur", "ruang_tamu", "teras"):
        d.rectangle((347, 379, 509, 389), fill=dark)
        for x in (354, 493):
            d.rectangle((x, 389, x + 8, 456), fill=wood)
        if loc == "dapur":
            d.ellipse((390, 346, 437, 379), fill=wood)
            d.ellipse((386, 345, 441, 353), fill=dark)
            d.line((412, 345, 414, 313), fill=wood, width=3)
        else:
            d.line((440, 374, 440, 341), fill=wood, width=3)
            d.ellipse((431, 328, 449, 355), fill="#b58a51", outline=wood)
    elif loc in ("lorong", "pintu_kayu", "jendela"):
        x = 445
        d.rectangle((x, 183, x + 125, 454), fill=dark, outline=rim, width=6)
        if loc == "jendela":
            d.rectangle((x + 8, 202, x + 117, 327), fill="#bd8a52")
            d.line((x + 64, 202, x + 64, 327), fill=wood, width=7)
        else:
            d.polygon(
                [(x + 6, 189), (x + 92, 202), (x + 92, 445), (x + 6, 450)], fill=wood
            )
            d.ellipse((x + 81, 326, x + 87, 332), fill=rim)
    elif loc in ("pohon_besar", "tunggul", "kebun"):
        d.polygon(
            [(258, 456), (281, 421), (286, 363), (310, 358), (325, 424), (364, 457)],
            fill=wood,
        )
        if loc == "pohon_besar":
            d.polygon(
                [
                    (281, 391),
                    (290, 194),
                    (242, 111),
                    (255, 106),
                    (300, 157),
                    (324, 50),
                    (338, 52),
                    (311, 252),
                    (316, 380),
                ],
                fill=wood,
            )
        if loc == "kebun":
            for i in range(8):
                x = 325 + i * 28
                d.line((x, 456, x + 5, 409), fill=wood, width=2)
                d.polygon([(x + 2, 435), (x - 11, 416), (x, 421)], fill="#56452b")
    elif loc == "pemakaman":
        for i in range(9):
            x = 275 + i * 54
            y = 446 + (i % 3) * 5
            d.polygon(
                [
                    (x - 10, y),
                    (x - 6, y - 17),
                    (x - 8, y - 26),
                    (x, y - 34),
                    (x + 8, y - 26),
                    (x + 6, y - 17),
                    (x + 10, y),
                ],
                fill=wood,
            )
    elif loc in ("persimpangan", "jalan_setapak"):
        d.polygon([(0, 475), (369, 457), (517, 454), (104, 498)], fill="#9b704b")
        if loc == "persimpangan":
            d.rectangle((504, 389, 510, 458), fill=wood)
            d.polygon(
                [(484, 389), (528, 389), (539, 395), (527, 402), (484, 402)], fill=wood
            )
    elif loc == "kampung_senja":
        for x in (241, 264, 286, 308, 330):
            d.rectangle((x, 407, x + 4, 454), fill=wood)
        d.rectangle((235, 418, 340, 422), fill=wood)
