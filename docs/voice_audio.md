# Voice audio (ElevenLabs or any recording)

Shadowkit does **not** synthesise voices. Narration and dialogue come from audio files you
make elsewhere (e.g. ElevenLabs). Subtitles always come from the script text.

## File names

Put the files in `episodes/NAME/recordings/`. MP3 and WAV are accepted (also M4A, FLAC, OGG,
AAC); any sample rate, mono or stereo. Name them by shot id:

| File | Line |
|---|---|
| `SH003-narration.mp3` | narrator line of shot SH003 (`SH003.mp3` is accepted as shorthand) |
| `SH003-dialogue.wav` | spoken dialogue of SH003 (subtitle gets the speaker name) |

Shot ids are `SH001`, `SH002`, ... in beat order (see `shots.json`). Each beat has at most one
narration and one dialogue line.

Run `python main.py plan --episode NAME --story story.txt`: it writes
`episodes/NAME/voice_script.md`, a table with the exact file name and text of every line
(lines that already have a file are ticked). Paste each text into ElevenLabs, export, and save
under that name.

## Timing

- **Audio drives shot length.** When at least one line has a file, `plan` sets every beat's
  length from the audio duration (leading/trailing silence trimmed, plus 0.15 s lead and
  0.45 s tail) and sets the project `duration` to the total. Beats without audio use a
  text-based estimate (about 2.6 words per second), or their treatment `weight` read as
  seconds. Title/end beats default to 3 s / 2 s. Re-run `plan` after adding or replacing files.
- Set `audio_timing: false` in `project.yaml` to keep the written `duration` instead. A line
  longer than its shot is sped up slightly (pitch preserved, up to 1.3x), then cut with a short
  fade, and a warning is printed.
- Music is ducked under speech; ambience, foley and SFX are unchanged.

## When audio is missing

Renders still work. A line without a file is silent, its subtitle is timed from the text
estimate, and `render` prints a warning listing every missing file name:

```
warning: 3 spoken line(s) have no audio in .../recordings and render as silence with estimated subtitle timing. Expected files (MP3 or WAV):
  recordings/SH002-narration.mp3   "Di depan rumah Pak Darmo ada tunggul..."
```

## Example

```
episodes/pohon_randu/recordings/SH002-narration.mp3
episodes/pohon_randu/recordings/SH003-narration.mp3
...
python main.py plan   --episode pohon_randu --story episodes/pohon_randu/story.txt
python main.py render --episode pohon_randu
```
