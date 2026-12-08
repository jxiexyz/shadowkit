"""User-supplied voice audio replaces the old built-in TTS."""

import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from core import voice_audio
from core.common import ROOT


def tone(path, seconds, ext):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=300:duration={seconds}",
         "-af", "volume=0.5", str(path)],
        check=True,
    )


class VoiceAudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ep = Path(self.tmp.name)
        (self.ep / "recordings").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_tts_left_in_the_kit(self):
        self.assertFalse((ROOT / "providers/tts").exists())
        self.assertNotIn("espeak", (ROOT / "requirements.txt").read_text().lower())
        self.assertFalse(hasattr(__import__("core.audio_engine", fromlist=["x"]), "speak"))

    def test_find_mp3_wav_and_shorthand(self):
        tone(self.ep / "recordings/SH001-narration.mp3", 1, "mp3")
        tone(self.ep / "recordings/SH002.wav", 1, "wav")
        tone(self.ep / "recordings/SH003-dialogue.WAV", 1, "wav")
        self.assertEqual(voice_audio.find(self.ep, "SH001", "narration").suffix, ".mp3")
        self.assertEqual(voice_audio.find(self.ep, "SH002", "narration").name, "SH002.wav")
        self.assertIsNotNone(voice_audio.find(self.ep, "SH003", "dialogue"))
        self.assertIsNone(voice_audio.find(self.ep, "SH003", "narration"))
        self.assertIsNone(voice_audio.find(self.ep, "SH004", "narration"))

    def test_duration_from_files_and_estimate(self):
        tone(self.ep / "recordings/SH001-narration.mp3", 2, "mp3")
        sec, supplied = voice_audio.shot_length(self.ep, "SH001", {"line": "halo"})
        self.assertTrue(supplied)
        self.assertAlmostEqual(sec, 2 + voice_audio.LEAD + voice_audio.TAIL + 0.025, delta=0.2)
        sec, supplied = voice_audio.shot_length(self.ep, "SH009", {"line": "satu dua tiga empat lima enam tujuh"})
        self.assertFalse(supplied)
        self.assertGreater(sec, voice_audio.estimate("satu dua tiga empat lima enam tujuh"))

    def test_missing_report_and_script(self):
        shots = [
            {"id": "SH001", "narration": "Satu.", "dialogue": ""},
            {"id": "SH002", "narration": "Dua.", "dialogue": "Halo."},
        ]
        tone(self.ep / "recordings/SH001-narration.mp3", 1, "mp3")
        gone = voice_audio.missing(self.ep, shots)
        self.assertEqual([m[0] for m in gone], ["SH002-narration", "SH002-dialogue"])
        voice_audio.write_script(self.ep, shots)
        text = (self.ep / "voice_script.md").read_text()
        self.assertIn("recordings/SH001-narration` ✓", text)
        self.assertIn("recordings/SH002-dialogue`", text)

    def test_load_decodes_to_mono_float(self):
        tone(self.ep / "recordings/a.mp3", 1, "mp3")
        x = voice_audio.load(self.ep / "recordings/a.mp3", 24000)
        self.assertAlmostEqual(len(x) / 24000, 1.0, delta=0.15)
        self.assertGreater(np.abs(x).max(), 0.03)
        fast = voice_audio.load(self.ep / "recordings/a.mp3", 24000, tempo=1.25)
        self.assertLess(len(fast), len(x))

    def test_sfx_json_places_cues_on_the_timeline(self):
        from core import audio_engine
        (self.ep / "sfx").mkdir()
        tone(self.ep / "sfx/hit.wav", 0.3, "wav")
        tone(self.ep / "sfx/bed.wav", 0.5, "wav")
        (self.ep / "sfx.json").write_text(
            '{"bed": [{"file": "sfx/bed.wav", "gain": 0.1, "loop": true, "fade_in": 0, "fade_out": 0}],'
            ' "cues": [{"file": "sfx/hit.wav", "shot": "SH002", "at": 0.5, "gain": 1.0, "fade_in": 0, "fade_out": 0},'
            '          {"file": "sfx/missing.wav", "time": 0.1}]}'
        )
        shots = [{"id": "SH001", "start": 0.0, "duration": 1.0}, {"id": "SH002", "start": 1.0, "duration": 1.0}]
        bed, cues = audio_engine.sound_layer(self.ep, shots, 8000)
        self.assertEqual(len(bed), 16000)
        self.assertGreater(np.abs(bed[15000:]).max(), 0.003)       # looped to the end
        hit = np.where(np.abs(cues) > 0.01)[0]
        self.assertAlmostEqual(hit[0] / 8000, 1.5, delta=0.01)     # shot start + at
        self.assertAlmostEqual(hit[-1] / 8000, 1.8, delta=0.02)
        self.assertIsNone(audio_engine.sound_layer(Path(self.tmp.name) / "recordings", shots, 8000))


if __name__ == "__main__":
    unittest.main()
