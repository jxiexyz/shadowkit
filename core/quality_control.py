import json, re, subprocess
import numpy as np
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


def black_frame_shots(shots, timestamps, fps):
    # ffmpeg reports decimal seconds; associate the event with its physical
    # frame, not the preceding shot due to decimal truncation at a cut.
    frames = {round(t * fps) for t in timestamps}
    flagged = []
    for shot in shots:
        start = round(shot["start"] * fps)
        directed_edit = shot.get("kelir", {}).get("direction_v2", {}).get("edit", {}).get("kind")
        if (shot.get("layout") == "title" or shot["transition"] in ("fade_black", "fade_in")
                or directed_edit in ("fade_in", "fade_out")):
            continue
        if any(start <= frame < start + shot["frames"] for frame in frames):
            flagged.append(shot["id"])
    return flagged


def matte_edges(gray):
    """Find flat, nearly black edge stripes, not dark objects inside the picture."""
    black=gray<=8
    rows=(black.mean(axis=1)>=.985)
    cols=(black.mean(axis=0)>=.985)
    return dict(top=bool(rows[:4].all()), bottom=bool(rows[-4:].all()),
                left=bool(cols[:3].all()), right=bool(cols[-3:].all()))


def encoded_mattes(path, shots, fps):
    w,h=90,160
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-an",
        "-vf",f"scale={w}:{h}:flags=area","-pix_fmt","gray","-f","rawvideo","-"])
    gray=np.frombuffer(raw,dtype=np.uint8).reshape((-1,h,w))
    offenders=[]
    for s in shots:
        if s["layout"]=="title" or s["transition"] in ("fade_black","fade_in"):
            continue  # explicit archived title or intentional fade
        first=round(s["start"]*fps)
        for i in range(first,min(len(gray),first+s["frames"])):
            edges=[k for k,v in matte_edges(gray[i]).items() if v]
            if edges:
                offenders.append(dict(shot=s["id"],frame=i,edges=edges))
                break
    return offenders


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
    bad = black_frame_shots(shots, black, c["fps"])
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

    from . import authored_world,shadow_screen
    people=load(ep/"characters.json")
    from .perspective_stage import check as check_perspective

    def set_available(s):
        if shadow_screen.exists(s):
            try:
                shadow_screen.check(s,c,people)
            except ValueError:
                return False
            return True
        if s.get("kelir",{}).get("perspective"):
            try:
                check_perspective(s,definitions=authored_world.read(ep))
            except ValueError:
                return False
            return True
        return all(
            (ep/"assets"/s["location"]/s["lighting"]/(n+".png")).exists() for n in NAMES
        )

    missing = [s["id"] for s in shots if not set_available(s)]
    checks["assets"] = not missing
    parts = {p["id"] for p in people}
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
    full_bleed=c.get("style_preset")=="kelir_malam" and c.get("portrait_full_bleed")
    if full_bleed:
        checks["portrait_display"]=(v.get("sample_aspect_ratio")=="1:1" and
                                    v.get("display_aspect_ratio")=="9:16" and
                                    not any(x.get("rotation",0) for x in v.get("side_data_list",[])))
        bars=encoded_mattes(path,shots,c["fps"])
        checks["no_embedded_mattes"]=not bars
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
    if c.get("location_first") or (ep/"opening_title.yaml").is_file() or any(s.get("kelir",{}).get("direction_v2") for s in shots):
        from .cinematic_review import analyze
        report["cinematic"] = analyze(ep, shots, c)
    if full_bleed:
        report["matte_frames"]=bars
    if (ep/"subtitles.yaml").is_file() and (ep/"subtitles/caption_plan.json").is_file():
        report["captions"]=load(ep/"subtitles/caption_plan.json")

    save(ep / "quality_report.json", report)
    (ep / "production_report.md").write_text(
        f"# {c['title']}\n\n{len(shots)} shots, {v['nb_frames']} frames. Output {v['width']} × {v['height']}, {v['avg_frame_rate']} fps, H.264 + AAC.\n\nLayered procedural assets. Narration from supplied recordings (silence where none). Loudness {report['lufs']} LUFS, true peak {report['true_peak_dbtp']} dBTP.\n\nTechnical check results: {checks}. Artistic review uses docs/review.md.\n"
    )
    if "cinematic" in report:
        rows=report["cinematic"]["findings"]
        out=ep/"production_report.md"
        with out.open("a",encoding="utf-8") as fp:
            fp.write("\n## Directing review (advisory)\n")
            for f in rows:
                fp.write(f'- {f["shot"] or "episode"} [{f["severity"]}/{f["category"]}] {f["description"]}. {f["suggested_correction"]}\n')
            if not rows:
                fp.write("No automated findings in sampled frames; still watch the full cut.\n")
    return report
