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

For the optional copy/paste ElevenLabs version with acting tags, use [external voice direction](voice_direction.md). Tags never enter the clean recording sheet, visible subtitles or timing cues.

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

## Sound design: `sfx.json` (optional)

Voice files are yours, and so can the rest of the soundtrack be. Put sound files (any format)
in `episodes/NAME/sfx/` and describe them in `episodes/NAME/sfx.json`:

```json
{
  "bed":  [{"file": "sfx/night_insects.wav", "gain": 0.16, "loop": true, "fade_in": 1.2,
            "end": 30.7, "fade_out": 0.8}],
  "cues": [{"file": "sfx/azan_distant.wav", "shot": "SH003", "at": 0.44, "gain": 0.075,
            "fade_in": 0.6, "fade_out": 3.5},
           {"file": "sfx/door.wav", "time": 12.3, "gain": 0.3}]
}
```

- `bed` items loop under the whole timeline (or `start`..`end` seconds) without the per-shot dips
  of the built-in ambience. They go to the ambience stem.
- `cues` start at `shot` + `at` seconds (or at absolute `time`) and can run across cuts, so a sound
  can land exactly on a word. Options: `gain` (or `gain_db`), `offset`/`length` to trim the file,
  `fade_in`, `fade_out`. They go to the foley stem.
- When `sfx.json` exists the automatic per-shot foley hits are switched off (`auto_foley: true` in
  `project.yaml` turns them back on). `procedural_ambience: false` mutes the built-in synthetic
  wind/crickets/lamp hum, and `music_intensity: 0` (or `--no-music`) mutes the drone.
- A narration line starts `0.15 s` into its shot (after leading silence is trimmed), so a word at
  `w` seconds in the voice file lands at `at = 0.15 + w`.
