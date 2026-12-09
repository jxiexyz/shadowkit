import re
from .common import config

ACTS = [
    "First Shadow",
    "Title",
    "Routine",
    "Disturbance",
    "Approaching",
    "Revelation",
    "Aftermath",
    "Closing",
]


def location_intro(first_line, angle="tracks"):
    # Use story evidence for orientation. Leave detailed visual authorship to the
    # treatment: the scaffold should not repeat a foreground "hook".
    sizes={"sound":"wide","threshold":"negative_space",
           "witness":"establishing","tracks":"extreme_wide"}
    motion={"sound":"drift","threshold":"pan","witness":"static","tracks":"drift"}
    return dict(act=0, line=first_line, staging_text=first_line, layout="routine", location_intro=True,
                direction=dict(characters=[],shot_type=sizes.get(angle,"establishing"),
                               movement=motion.get(angle,"static"),action="motionless"))


def screenplay(story, cfg):
    beats = story["beats"]
    location_first=cfg.get("location_first",True)
    if cfg.get("template") == "cinematic_intro":
        return [location_intro(beats[0], cfg.get("story_angle","tracks"))]
    if cfg.get("template") == "cinematic_outro":
        return [
            {"act": 6, "line": beats[-1], "layout": "aftermath"},
            closing(),
        ]
    angles = config("story_angles")
    angle = angles[cfg.get("story_angle", "tracks")]
    rows = []
    id_words=cfg.get("language")=="id"
    for i, line in enumerate(beats):
        dialogue = re.search('[“"]([^”"]+)[”"]', line)
        words = line.casefold()
        if dialogue or any(
            w in words for w in ("turns", "turned", "hears", "heard", "startled", "realizes", "realized", "looks back", "looked back")
            + (("menoleh","mendengar","terkejut","tersentak","terdiam") if id_words else ())
        ):
            layout, act = "reaction", 4
        elif any(w in words for w in ("gone", "vanished", "extinguished", "went out", "empty", "disappeared", "faded")
                 + (("kosong","padam","raib","hilang","tak ada siapa") if id_words else ())):
            layout, act = "empty", 5
        elif any(w in words for w in ("figure", "someone", "standing at", "standing by", "appears", "appeared")
                 + (("sosok","seseorang","bayangan","muncul") if id_words else ())):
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
        spoken=line if not dialogue else line.replace(dialogue.group(0), "").strip()
        if i==0 and location_first:
            intro=location_intro(spoken, cfg.get("story_angle","tracks"))
            intro["staging_text"]=line
            rows.append(intro)
            if not dialogue:
                continue
            spoken=""
        rows.append(
            dict(
                act=act,
                layout=layout,
                line=spoken,
                dialogue=dialogue.group(1) if dialogue else "",
            )
        )
    rows.append(dict(act=6, line="", layout=angle["ending"]))
    return rows + [closing()]


def closing():
    # Plain picture fade, not the classic "end" layout's branded title.
    return dict(act=7, line="", layout="aftermath", weight=.42,
                direction=dict(transition="fade_black",characters=[]))
