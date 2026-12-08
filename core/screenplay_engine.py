import re
from .common import config

ACTS = [
    "Bayang pertama",
    "Judul",
    "Rutinitas",
    "Gangguan",
    "Mendekat",
    "Penyingkapan",
    "Sesudahnya",
    "Penutup",
]


def screenplay(story, cfg):
    beats = story["beats"]
    if cfg.get("template") == "cinematic_intro":
        return [
            {"act": 0, "line": beats[0], "layout": "omen"},
            {"act": 1, "line": "", "layout": "title"},
        ]
    if cfg.get("template") == "cinematic_outro":
        return [
            {"act": 6, "line": beats[-1], "layout": "aftermath"},
            {"act": 7, "line": "", "layout": "end"},
        ]
    angles = config("story_angles")
    angle = angles[cfg.get("story_angle", "jejak")]
    opening = dict(
        act=0,
        line="",
        staging_text=beats[0],
        layout=angle["opening"],
        direction={"shot_type": angle["frame"], "movement": angle["movement"]},
    )
    title = dict(act=1, line="", layout="title")
    rows = [opening, title]
    for i, line in enumerate(beats):
        dialogue = re.search('[“"]([^”"]+)[”"]', line)
        words = line.casefold()
        if dialogue or any(
            w in words for w in ("menoleh", "mendengar", "terkejut", "sadar")
        ):
            layout, act = "reaction", 4
        elif any(w in words for w in ("hilang", "padam", "kosong", "lenyap")):
            layout, act = "empty", 5
        elif any(w in words for w in ("sosok", "seseorang", "berdiri di", "muncul")):
            layout, act = "encounter", 3
        elif i == 0:
            layout, act = "routine", 2
        elif i == len(beats) - 1:
            layout, act = "aftermath", 6
        else:
            layout, act = (
                ("encounter", 3)
                if rows[-1]["layout"] != "encounter"
                else ("reaction", 4)
            )
        rows.append(
            dict(
                act=act,
                layout=layout,
                line=line
                if not dialogue
                else line.replace(dialogue.group(0), "").strip(),
                dialogue=dialogue.group(1) if dialogue else "",
            )
        )
    if cfg.get("story_angle") == "saksi":
        # Let the first spoken testimony arrive before the title.
        rows.insert(2, rows.pop(1))
    elif cfg.get("story_angle") == "ambang":
        rows[0], rows[1] = rows[1], rows[0]
    rows.append(dict(act=6, line="", layout=angle["ending"]))
    return rows + [dict(act=7, line="", layout="end")]
