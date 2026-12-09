import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np

from core import cinematic, cinematic_review
from core.common import config, save
from core.kelir_stage import GROUND_Y, KelirStage
from core.silhouette_rig import figure_image


class VisualSetupTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)
        self.cfg=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True)
        self.person=dict(id="LILA",kind="human",height=1,build="adult",headgear="headscarf",outfit="long_robe",prop="none")
        save(self.ep/"characters.json",[self.person])

    def shot(self, id_="SH001", place="footpath", line="Kabut menutup pematang.", cast=False):
        return dict(id=id_,layout="routine",location=place,shot_type="wide",movement="static",
                    action="stand",characters=["LILA"] if cast else [],narration=line,dialogue="",
                    duration=3.,frames=90,start=0.,focus_x=.49,lighting="dusk",
                    kelir=dict(direction_v2={"camera":{"x":.49,"zoom":.95},"events":{"beat":1}},
                        actors=[dict(id="LILA",x=.49)] if cast else []))

    def stage(self,s,size=(180,320)):
        return KelirStage(self.ep,s,self.cfg,size)

    def test_auto_settings_compile_actual_rice_and_bamboo_in_other_story(self):
        rice=self.shot()
        rd=rice["kelir"]["direction_v2"]
        rd.update(setup={"id":"paddy_lateral","center":.49},
                  visual={"setting":"auto","quote":"pematang","subject":"environment","action":"fog_drift"})
        rd.pop("camera")
        bamboo=self.shot("SH002","bamboo_grove","Lila menatap rumpun bambu.",True)
        bd=bamboo["kelir"]["direction_v2"]
        bd["visual"]={"setting":"auto","quote":"rumpun bambu","subject":"LILA","action":"stand","view":"rear"}
        r,b=self.stage(rice),self.stage(bamboo)
        self.assertTrue(r.scene["rice_dike"])
        self.assertFalse(r.scene["houses"])
        self.assertGreater(r.direction["environment"]["wind"],1)
        self.assertTrue(b.scene["bamboo"])
        self.assertFalse(b.scene["houses"])
        self.assertFalse(np.array_equal(np.asarray(r.frame(1)),np.asarray(b.frame(1))))
        data=cinematic_review.analyze(self.ep,[rice,bamboo],self.cfg)
        self.assertEqual(data["shots"][1]["visual"]["resolved_setting"],"bamboo_edge")
        self.assertEqual(data["shots"][1]["visual"]["effective_actor_view"],"rear")
        motion=[abs(r.view(2,p)[0]-r.view(0,p)[0]) for p in (r.depth_planes["far"],r.depth_planes["mid"],1.)]
        self.assertLess(motion[0],motion[1])
        self.assertLess(motion[1],motion[2])
        self.assertTrue(any(p["layer"]=="front" for p in r.scene["props"]))

    def test_entrance_uses_actual_gate_without_mutating_treatment(self):
        s=self.shot(cast=True)
        d=s["kelir"]["direction_v2"]
        d["setup"]={"id":"path_profile","center":.53,"travel":0}
        d["actors"]={"LILA":{"entrance":{"side":"right"},"contact":True}}
        s["kelir"]["actors"][0].update(x=[[.95,.55],[2.5,.46]],action="walk")
        before=copy.deepcopy(s)
        st=self.stage(s)
        self.assertEqual(s,before)
        from PIL import Image
        early=Image.new("RGBA",(180,320))
        end=early.copy()
        st.actors(early,0)
        st.actors(end,.95)
        self.assertIsNone(early.getbbox())
        self.assertIsNotNone(end.getbbox())
        self.assertGreater(st.scene["actors"][0]["x"][0][1],st.view(0)[2])

    def test_locale_evidence_and_intentional_override(self):
        s=self.shot()
        d=s["kelir"]["direction_v2"]
        d["visual"]={"setting":"bamboo_edge","quote":"pematang","subject":"environment","action":"reveal_place"}
        with self.assertRaisesRegex(ValueError,"contradicts"):
            cinematic.check(s)
        d["visual"]["override_reason"]="Pematang hanya disebut dalam ingatan; gambar masih di bambu."
        cinematic.check(s)
        d["visual"]={"setting":"auto","quote":"Kabut","subject":"environment","action":"fog_drift"}
        with self.assertRaisesRegex(ValueError,"one unambiguous place"):
            cinematic.check(s)

    def test_front_side_and_rear_are_distinct_silhouettes(self):
        results=[figure_image(self.person,"stand",.6,116,extra={"view":v})[0] for v in ("front","profile","rear")]
        self.assertEqual(len({r.getchannel("A").tobytes() for r in results}),3)
        for r in results:
            a=np.asarray(r)
            self.assertTrue(np.all(a[a[:,:,3]>0,:3]==[23,15,10]))

    def test_opening_warns_if_actor_pops_in_a_nearly_identical_gate(self):
        first=self.shot()
        after=self.shot("SH002",cast=True)
        self.assertTrue(cinematic_review.opening_cut_findings(self.ep,[first,after],self.cfg))
        after["kelir"]["direction_v2"]["camera"]["zoom"]=1.4
        self.assertFalse(cinematic_review.opening_cut_findings(self.ep,[first,after],self.cfg))
