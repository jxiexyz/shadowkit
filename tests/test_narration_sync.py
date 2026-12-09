import tempfile
import unittest
from pathlib import Path

import numpy as np

from core import audio_engine, narration_sync, screenplay_engine, shot_planner, story_engine
from core.common import config


class NarrationSyncTest(unittest.TestCase):
    def shot(self):
        return dict(id="SH001",duration=2.0,start=0.,frames=60,layout="routine",sound="wind",
                    shot_type="extreme_wide",movement="drift",angle="pandangan jauh",
                    action="motionless",narration="Pematang sepi. Kabut bergerak.",dialogue="",
                    kelir={"direction_v2":{"events":{"place":.35,"fog":1.43}}},
                    narration_sync={"cues":[
                        dict(text="Pematang sepi.",event="place",visual="Wide sawah",**{"in":0.,"out":.88}),
                        dict(text="Kabut bergerak.",event="fog",visual="Fog drift",**{"in":1.12,"out":1.92}),
                    ]})

    def test_new_templates_do_not_generate_title_cards(self):
        for style in ("kelir_malam","classic"):
            for template in ("kelir_malam","cinematic_intro","cinematic_outro"):
                cfg=dict(config("project"),style_preset=style,template=template,location_first=True,
                         language="id", duration=8.)
                story=story_engine.analyze("Pematang itu kosong. Nara mendengar suara dari teras.",cfg)
                beats=screenplay_engine.screenplay(story,cfg)
                shots,_=shot_planner.plan(beats,cfg)
                self.assertFalse(any(s["layout"] in ("title","end") for s in shots))
                if template!="cinematic_outro":
                    self.assertFalse(shots[0]["characters"])
                    self.assertTrue(shots[0]["narration"])
                    self.assertEqual(shots[0]["location"],"footpath")
        shots,_=shot_planner.plan([dict(act=1,layout="title",line="")],dict(config("project"),duration=8.))
        self.assertEqual(shots[0]["layout"],"title")

    def test_cue_checks_require_real_event_and_matching_line(self):
        s=self.shot()
        narration_sync.check(s)
        s["kelir"]["direction_v2"]["events"]["fog"]=.93
        with self.assertRaisesRegex(ValueError,"must exist.*land within"):
            narration_sync.check(s)
        s=self.shot()
        s["narration_sync"]["cues"][0]["text"]="Teks lain."
        with self.assertRaisesRegex(ValueError,"must match"):
            narration_sync.check(s)
        s=self.shot()
        s["narration_sync"]["cues"][1]["in"]=.4
        with self.assertRaisesRegex(ValueError,"nonoverlapping"):
            narration_sync.check(s)

    def test_file_audio_and_subtitles_keep_external_waveform_times(self):
        s=self.shot()
        cfg=dict(config("project"),music_intensity=0.,procedural_ambience=False,auto_foley=False)
        sr=config("audio_presets")["working_rate"]
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)
            (ep/"recordings").mkdir()
            cues=audio_engine.produce(ep,[s],cfg)
            self.assertEqual([(c["start"],c["end"]) for c in cues],[(0,.88),(1.12,1.92)])
            self.assertFalse(np.any(audio_engine.readwav(ep/"audio/narration.wav",sr)))
            self.assertIn("(belum ada)",(ep/"narration_cues.md").read_text())
            signal=np.zeros(sr*2)
            for a,b in ((.25,.7),(1.28,1.7)):
                x,y=round(a*sr),round(b*sr)
                signal[x:y]=.15*np.sin(2*np.pi*430*np.arange(y-x)/sr)
            path=ep/"recordings/SH001-narration.wav"
            audio_engine.wav(path,signal,sr)  # signal for timing verification, never used in demo
            supplied=audio_engine.produce(ep,[s],cfg)
            stem=audio_engine.readwav(ep/"audio/narration.wav",sr)
            passing=np.flatnonzero(abs(stem)>.015)
            self.assertEqual(supplied,cues)
            self.assertAlmostEqual(passing[0]/sr,.25,delta=.003)
            self.assertAlmostEqual(passing[-1]/sr,1.70,delta=.003)
            self.assertEqual(narration_sync.sheet(ep,[s])[0]["recording"],"recordings/SH001-narration.wav")
            audio_engine.wav(path,np.zeros(round(1.5*sr)),sr)
            with self.assertRaisesRegex(ValueError,"through its last cue"):
                narration_sync.audio_segments(ep,s,sr)

    def test_frame_locked_treatment_is_not_stretched_by_audio(self):
        from core.orchestrator import audio_timing
        rows=[dict(act=0,layout="routine",line="A",duration_frames=96),
              dict(act=2,layout="routine",line="B",duration_frames=144)]
        c=dict(config("project"),duration=8.,fps=30)
        shots,_=shot_planner.plan(rows,c)
        self.assertEqual([s["frames"] for s in shots],[96,144])
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)
            (ep/"recordings").mkdir()
            (ep/"recordings/SH001-narration.wav").touch()
            self.assertEqual(audio_timing(ep,rows,c),(c,rows))
        rows[0]["duration_frames"]=95
        with self.assertRaisesRegex(ValueError,"must sum"):
            shot_planner.plan(rows,c)
