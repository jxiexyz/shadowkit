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
Linux x86-64 uses the local eSpeak NG wheel. Other systems can use the `espeak-ng` executable with the configured `voice` (default `en`). Without either, the engine inserts timed silence with text labeled `[Guide narration]`. For natural voices, place mono PCM16 WAV recordings in `recordings/`. FFmpeg is provided by the user's system. Actual environment checks are recorded in `hardware.md` and `testing.md`. Once dependencies are installed, local production runs completely offline.
