"""Create local review sheets and a timestamped worksheet for an agent."""
import argparse
import json
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path, help="Direktori baru untuk satu referensi")
    args = parser.parse_args()
    video = args.video.resolve(strict=True)
    streams = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video
    ]))
    stream = next(s for s in streams["streams"] if s["codec_type"] == "video")
    duration = float(stream.get("duration") or streams["format"]["duration"])
    args.output.mkdir(parents=True, exist_ok=False)
    # Uniform strips expose dissolves and missed cuts. The second pass flags hard cuts,
    # including flash shots shorter than the sampling interval.
    base = ["ffmpeg", "-nostdin", "-hide_banner", "-i", video, "-map", "0:v:0", "-an"]
    subprocess.run(base + [
        "-loglevel", "error", "-vf",
        "fps=2:start_time=0,scale=240:160:force_original_aspect_ratio=decrease,"
        "pad=240:160:(ow-iw)/2:(oh-ih)/2,drawtext=text='%{pts\\:hms}':"
        "fontsize=14:fontcolor=white:box=1:boxcolor=black@0.8,tile=5x6",
        "-q:v", "3", args.output / "sheet-%04d.jpg"
    ], check=True)
    times = [0.0]
    with subprocess.Popen(base + [
        "-nostats", "-vf", "setpts=PTS-STARTPTS,scale=320:-2,select='gt(scene,0.055)',showinfo",
        "-f", "null", "-"
    ], stderr=subprocess.PIPE, text=True) as proc:
        for line in proc.stderr:
            match = re.search(r"pts_time:([0-9.]+)", line)
            if match:
                t = float(match[1])
                if times[-1] < t < duration:
                    times.append(t)
        if proc.wait():
            raise RuntimeError("Gagal mendeteksi kandidat cut")
    rows = [dict(start_s=a, end_s=b, shot="", angle="", camera="", subject="",
                 environment="", assets=[], evidence="") for a, b in zip(times, times[1:] + [duration])]
    study = dict(source=video.name, width=stream["width"], height=stream["height"],
                 fps=stream["avg_frame_rate"], duration_s=duration, candidates=rows)
    (args.output / "study.json").write_text(json.dumps(study, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
