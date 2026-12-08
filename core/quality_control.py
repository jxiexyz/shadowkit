import json, re, subprocess
from fractions import Fraction
from .common import run, save, validate, config, load
from .render_engine import dimensions


def timeline(shots, c):
    end = 0
    for s in shots:
        validate("shot", s)
        if (
            abs(s["start"] * c["fps"] - end) > 0.001
            or abs(s["duration"] * c["fps"] - s["frames"]) > 0.001
        ):
            raise ValueError("Timeline mismatch: " + s["id"])
        end += s["frames"]
    if end != round(c["duration"] * c["fps"]):
        raise ValueError("Total frames mismatch")


def inspect(ep, path, shots, c, cues):
    timeline(shots, c)
    data = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                path,
            ]
        )
    )
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    a = next(s for s in data["streams"] if s["codec_type"] == "audio")
    audio = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-vn",
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    measured = json.loads(re.findall(r"\{[^{}]+\}", audio.stderr)[-1])
    visual = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-an",
            "-vf",
            "scale=160:90,blackdetect=d=0.15:pix_th=0.025",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    black = [float(k) for k in re.findall(r"black_start:([\d.]+)", visual.stderr)]
    bad = [
        s["id"]
        for s in shots
        for t in black
        if s["start"] <= t < s["start"] + s["duration"]
        and s["transition"] not in ("fade_black", "fade_in")
        and s.get("layout") != "title"  # title cards sit on black now that curtains are gone
    ]
    checks = {
        "size": [v["width"], v["height"]] == list(dimensions(c)),
        "fps": Fraction(v["avg_frame_rate"]) == c["fps"],
        "video_codec": v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p",
        "audio_codec": a["codec_name"] == "aac" and a["sample_rate"] == "48000",
        "frames": int(v["nb_frames"]) == sum(s["frames"] for s in shots),
        "audio_sync": abs(float(a["duration"]) - float(v["duration"])) < 0.06,
        "cue_bounds": all(
            0 <= q["start"] < q["end"] <= float(v["duration"]) + 0.002 for q in cues
        ),
        "cue_order": all(
            i["end"] <= j["start"] + 0.001 for i, j in zip(cues, cues[1:])
        ),
        "true_peak": float(measured["input_tp"]) <= -1,
        "integrated_lufs": -16.1 <= float(measured["input_i"]) <= -13.9,
        "black_frames": not bad,
    }
    from .environment_engine import NAMES

    missing = [
        s["id"]
        for s in shots
        if not all(
            (ep / "assets" / s["location"] / s["lighting"] / (n + ".png")).exists()
            for n in NAMES
        )
    ]
    checks["assets"] = not missing
    parts = {p["id"] for p in load(ep / "characters.json")}
    checks["cast_ids"] = all(set(s["characters"]) <= parts for s in shots)
    checks["lighting_presets"] = all(
        s["lighting"] in config("lighting_presets") for s in shots
    )
    silence = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(path),
            "-vn",
            "-af",
            "silencedetect=noise=-58dB:d=2",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    quiet = [
        float(k) for k in re.findall(r"silence_duration: ([0-9.]+)", silence.stderr)
    ]
    checks["ambient_continuity"] = not any(
        q > max(4, c.get("allowed_silence", 4)) for q in quiet
    )
    checks["subtitle_files"] = all(
        (ep / "subtitles" / ("episode." + ext)).is_file()
        for ext in ["srt", "vtt", "ass"]
    )
    report = dict(
        passed=all(checks.values()),
        checks=checks,
        lufs=measured["input_i"],
        true_peak_dbtp=measured["input_tp"],
        duration=v["duration"],
        frames=v["nb_frames"],
        size=dimensions(c),
        suspect_shots=sorted(set(bad + missing)),
        silence_intervals_seconds=quiet,
        review="docs/review.md",
        source="procedural plates / supplied voice recordings (silent where none)",
    )
    save(ep / "quality_report.json", report)
    (ep / "production_report.md").write_text(
        f"# {c['title']}\n\n{len(shots)} shots, {v['nb_frames']} frames. Output {v['width']} × {v['height']}, {v['avg_frame_rate']} fps, H.264 + AAC.\n\nLayered procedural assets. Narration from supplied recordings (silence where none). Loudness {report['lufs']} LUFS, true peak {report['true_peak_dbtp']} dBTP.\n\nTechnical check results: {checks}. Artistic review uses docs/review.md.\n"
    )
    return report
