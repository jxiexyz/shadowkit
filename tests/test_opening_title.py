import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from PIL import Image
import yaml

from core import opening_title as op, shot_planner
from core.common import config,save
from core.cinematic_review import opening_title_review
from core.render_engine import make_stage


class OpeningTitleTest(TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)
        self.cfg=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True,
                      location_first=True,subtitles=True,duration=4.2)
        beat=dict(act=0,line="Di rumpun bambu, pelita menyala sendiri.",layout="routine",
            duration_frames=126,direction=dict(location="bamboo_grove",characters=[],
            shot_type="establishing",movement="static",kelir=dict(perspective=dict(
                world=dict(preset="bamboo_arch",id="rumpun"),camera=dict(position=[.2,-.7],aim=[0,8])))))
        self.shots=shot_planner.plan([beat],self.cfg)[0]
        self.s=self.shots[0]
        save(self.ep/"characters.json",[])
        self.raw=dict(shot=self.s["id"],location="bamboo_grove",world="rumpun",
                      text="Pintu di Rumpun",quote="rumpun bambu",start=.6,end=3.7)
        self.file=self.ep/"opening_title.yaml"

    def write(self,**edits):
        self.file.write_text(yaml.safe_dump({**self.raw,**edits}),encoding="utf-8")

    def test_opt_in_same_scene_uses_native_horror_face_and_keeps_original_outside_cue(self):
        self.assertIsNone(op.read(self.ep,self.shots,self.cfg))
        normal=make_stage(self.ep,self.s,self.cfg,(270,480))
        self.write(backing="soft")
        cue=op.read(self.ep,self.shots,self.cfg)
        self.assertEqual(cue.font_name,"Creepster")
        staged=make_stage(self.ep,self.s,self.cfg,(270,480))
        for t in (0.,.6,3.7,4.1):
            self.assertEqual(normal.frame(t).tobytes(),staged.frame(t).tobytes())
        self.assertNotEqual(staged.frame(2).tobytes(),normal.frame(2).tobytes())
        self.assertEqual(staged.frame(2,title_overlay=False).tobytes(),normal.frame(2).tobytes())
        self.assertEqual(staged.frame(2).crop((0,0,270,60)).tobytes(),
                         normal.frame(2).crop((0,0,270,60)).tobytes())
        for t,r in ((.75,.5),(2.,1.),(3.52,.5)):
            self.assertAlmostEqual(cue.opacity(t),r)

    def test_rejects_stale_reference_and_no_black_card_or_override_as_plate(self):
        for kw,msg in ((dict(shot="SH099"),"no longer exists"),(dict(location="city"),"stale location"),
                       (dict(world="elsewhere"),"stale world"),(dict(quote="jembatan"),"exact excerpt"),
                       (dict(end=5.),"fit its existing shot"),(dict(fade_out=float("nan")),"finite"),
                       (dict(text="one\ntwo\nthree"),"one or two"),(dict(text="W"*53,end=4.19),"too wide")):
            self.write(**kw)
            with self.assertRaisesRegex(ValueError,msg):
                op.read(self.ep,self.shots,self.cfg)
        self.write()
        with self.assertRaisesRegex(ValueError,"legacy title"):
            op.read(self.ep,[{**self.s,"layout":"title"}],self.cfg)
        missing=self.ep/"overrides";missing.mkdir()
        (missing/(self.s["id"]+".source.mp4")).touch()
        with self.assertRaisesRegex(ValueError,"video override"):
            op.read(self.ep,self.shots,self.cfg)

    def test_safe_latin_font_fallback_and_safe_reserved_caption_space(self):
        self.write(color="crimson",position="lower",text="Jangan Buka\nSebelum Subuh")
        with patch.object(op,"HORROR",self.ep/"no-font.ttf"):
            cue=op.read(self.ep,self.shots,self.cfg)
        self.assertEqual(cue.font_name,"Alegreya Sans")
        _,_,box,words=op.plate(cue,(1080,1920))
        self.assertEqual(words,("Jangan Buka","Sebelum Subuh"))
        self.assertGreater(box[1]/1920,.183)
        self.assertLess(box[3]/1920,.784)
        with self.assertRaisesRegex(ValueError,"bundled font"):
            op.face("⍟ 🐈")

    def test_review_reports_caption_overlap_without_removing_dialogue(self):
        self.write()
        (self.ep/"subtitles.yaml").write_text(yaml.safe_dump(dict(cues=[dict(
            shot=self.s["id"],start=.4,end=2.7,text="Di rumpun bambu.",zone="top")])),encoding="utf-8")
        data,issues=opening_title_review(self.ep,self.shots,self.cfg)
        self.assertEqual(data["simultaneous_caption_cues"],[1])
        self.assertEqual(data["font"],"Creepster")
        self.assertTrue(any("captions briefly compete" in x["description"] for x in issues))
        self.assertIn(self.file,op.signatures(self.ep))

    def test_background_sample_accounts_for_soft_local_backing(self):
        image=Image.new("RGB",(540,960),(140,119,101))
        self.write(backing="soft")
        cue=op.read(self.ep,self.shots,self.cfg)
        q=op.sample(cue,image)
        self.assertLess(q["behind_luma_p90"],q["ungraded_luma_p90"]-20)
