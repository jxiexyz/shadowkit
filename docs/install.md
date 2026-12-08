# Linux Installation
Use Python 3.10+ with `venv`, FFmpeg and FFprobe on `PATH`, `libx264` and `AAC` encoders, `loudnorm` and `acompressor` filters, and DejaVu Serif and Sans fonts. On Ubuntu, the distribution packages are `ffmpeg`, `fonts-dejavu-core`, and `python3-venv`. Install prerequisites following your administrator procedures if not already available. The kit does not modify system configuration.
```bash
cd shadow-folklore-studio
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python main.py doctor
python -m unittest discover -s tests -v
```
The kit does not synthesise speech and needs no TTS engine. Export narration from ElevenLabs (or record it) and drop the MP3/WAV files into the episode's `recordings/` folder; see [Voice audio](voice_audio.md). Without audio files, narration is silent and subtitles are timed from the text. FFmpeg (system) decodes the audio. Actual environment checks are recorded in `hardware.md` and `testing.md`. Once dependencies are installed, local production runs completely offline.
