import textwrap


def stamp(sec, sep="."):
    ms = round(sec * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"


def styled_pages(cues, cfg):
    result = []
    for cue in cues:
        width = cfg.get("subtitle_wrap") or (28 if cfg["aspect"] == "9:16" else 45)
        trans = cfg.get("subtitle_translation", {}).get(cue["text"])
        lines = textwrap.wrap(cue["text"], width=width)
        groups = [lines[i : i + 2] for i in range(0, len(lines), 2)]
        if trans:
            other = textwrap.wrap(trans, width=width)
            groups = [
                [lines[i] if i < len(lines) else "", other[i] if i < len(other) else ""]
                for i in range(max(len(lines), len(other)))
            ]
        speaker = cue.get("speaker", "")
        kind = cue.get("kind", "narration")
        for i, group in enumerate(groups):
            d = (cue["end"] - cue["start"]) / len(groups)
            result.append(
                (
                    cue["start"] + i * d,
                    cue["start"] + (i + 1) * d,
                    "\n".join(group),
                    speaker,
                    kind,
                )
            )
    return result


def pages(cues, cfg):
    return [(a, b, text) for a, b, text, _, _ in styled_pages(cues, cfg)]


def write(ep, cues, cfg, authored=None):
    folder = ep / "subtitles"
    folder.mkdir(exist_ok=True)
    p = [(r["start"],r["end"],r["text"]) for r in authored["rows"]] if authored else pages(cues, cfg)
    (folder / "episode.srt").write_text(
        "\n\n".join(
            f"{i + 1}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}"
            for i, (a, b, t) in enumerate(p)
        )
        + "\n", encoding="utf-8"
    )
    (folder/"episode.vtt").write_text("WEBVTT\n\n"+"\n\n".join(
        f"{stamp(a)} --> {stamp(b)}" + (
            (" line:12% align:center" if authored["rows"][i]["zone"]=="top" else " line:84% align:center")
            if authored else "") + f"\n{t}"
        for i,(a,b,t) in enumerate(p)) + "\n",encoding="utf-8")
    if authored:
        from .caption_track import plan_file
        plan_file(ep,authored)
        write_ass(folder/"episode.ass",authored["rows"])
        return
    from .common import run

    if p:
        run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                folder / "episode.srt",
                folder / "episode.ass",
            ]
        )
    else:
        (folder / "episode.ass").write_text("[Script Info]\nScriptType: v4.00+\n")



def write_ass(path,rows):
    from .caption_track import CENTER
    header=("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n"
            "\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
            "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Kelir,DejaVu Sans,46,&H00D7ECF7,&H00D7ECF7,&H00100B08,&H3520110D,0,0,0,0,100,100,0,0,3,3,0,5,108,108,0,1\n"
            "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    lines=[]
    for row in rows:
        a,b=(stamp(t)[:-1] for t in (row["start"],row["end"]))
        placement=r"{\an5\pos(540,"+str(round(1920*CENTER[row["zone"]]))+")}"
        lines.append(f"Dialogue: 0,{a},{b},Kelir,,0,0,0,,"+placement+row["text"].replace("\n",r"\N"))
    path.write_text(header+"\n".join(lines)+"\n",encoding="utf-8")
