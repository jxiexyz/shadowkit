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


def write(ep, cues, cfg):
    folder = ep / "subtitles"
    folder.mkdir(exist_ok=True)
    p = pages(cues, cfg)
    (folder / "episode.srt").write_text(
        "\n\n".join(
            f"{i + 1}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}"
            for i, (a, b, t) in enumerate(p)
        )
        + "\n"
    )
    (folder / "episode.vtt").write_text(
        "WEBVTT\n\n"
        + "\n\n".join(f"{stamp(a)} --> {stamp(b)}\n{t}" for a, b, t in p)
        + "\n"
    )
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
