"""User-supplied voice audio (e.g. exported from ElevenLabs). The kit never synthesises speech.

File convention, inside ``episodes/NAME/recordings/`` (MP3 or WAV, any rate/channels):

    SH003-narration.mp3     narrator line of shot SH003
    SH003-dialogue.mp3      spoken dialogue line of shot SH003
    SH003.mp3               shorthand for SH003-narration

Shot ids come from ``shots.json``; ``plan`` also writes ``voice_script.md`` with the exact
file name and text for every line. Missing files fall back to silence, with subtitle timing
estimated from the text, so renders always work.
"""

import subprocess
import numpy as np

EXTS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")
WORDS_PER_SECOND = 2.6  # silent fallback / planning estimate
LEAD = 0.15             # seconds before a line starts inside its shot
TAIL = 0.45             # breathing room after the last line of a shot


def find(ep, shot_id, kind):
    """Return the supplied audio file for a line, or None."""
    folder = ep / "recordings"
    names = [f"{shot_id}-{kind}"] + ([shot_id] if kind == "narration" else [])
    for name in names:
        for ext in EXTS:
            for cand in (folder / (name + ext), folder / (name + ext.upper())):
                if cand.is_file():
                    return cand
    return None


def estimate(text):
    """Seconds a line takes when spoken, used only when no audio file exists."""
    return max(1.2, len(text.split()) / WORDS_PER_SECOND + 0.3)


def load(path, sr, tempo=1.0):
    """Decode any supported audio file to mono float samples at `sr` (optionally sped up)."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr)]
    if abs(tempo - 1.0) > 1e-3:
        cmd += ["-af", f"atempo={tempo:.4f}"]
    cmd += ["-f", "f32le", "-"]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(out, "<f4").astype(float)


def trim(voice, sr):
    """Drop leading/trailing silence so shot timing follows the spoken words."""
    active = np.where(np.abs(voice) > 0.003)[0]
    if not len(active):
        return voice
    return voice[max(0, active[0] - int(0.01 * sr)) : min(len(voice), active[-1] + int(0.02 * sr))]


def seconds(path, sr=16000):
    return len(trim(load(path, sr), sr)) / sr


def lines(shot):
    return [(k, shot[k]) for k in ("narration", "dialogue") if shot.get(k)]


def shot_length(ep, shot_id, row, sr=16000):
    """Seconds a beat needs: sum of its audio files (or estimates) + lead and tail."""
    total, supplied = LEAD + TAIL, False
    for kind, text in (("narration", row.get("line", "")), ("dialogue", row.get("dialogue", ""))):
        if not text:
            continue
        f = find(ep, shot_id, kind)
        supplied |= f is not None
        total += (seconds(f, sr) if f else estimate(text)) + 0.025
    return total, supplied


def missing(ep, shots):
    """[(file stem, kind, text)] for every spoken line without a supplied file."""
    return [
        (f"{s['id']}-{k}", k, text)
        for s in shots
        for k, text in lines(s)
        if find(ep, s["id"], k) is None
    ]


def write_script(ep, shots):
    """voice_script.md: what to record, with the exact file name for each line."""
    rows = [
        "# Voice script",
        "",
        "Export each line from ElevenLabs (MP3 or WAV) and save it in `recordings/` under the",
        "file name below. Missing lines render as silence with estimated subtitle timing.",
        "Run `plan` again after adding files so shot durations follow the audio.",
        "",
        "| File (.mp3 or .wav) | Text |",
        "|---|---|",
    ]
    for s in shots:
        for k, text in lines(s):
            have = " ✓" if find(ep, s["id"], k) else ""
            rows.append(f"| `recordings/{s['id']}-{k}`{have} | {text.replace('|', '/')} |")
    (ep / "voice_script.md").write_text("\n".join(rows) + "\n", encoding="utf8")
