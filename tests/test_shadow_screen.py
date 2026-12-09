import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from core import shadow_screen as sc
from core.common import config, save
from core.render_engine import make_stage


class ShadowScreenTests(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True,
                      subtitles=True)
        self.actor=dict(id="A",kind="human",build="adult",headgear="short_hair")
        self.shot=dict(id="SH001",start=0.,duration=4.,frames=120,location="footpath",lighting="dusk",
                       movement="static",layout="routine",shot_type="wide",action="idle",characters=["A"],
                       transition="hard_cut",narration="Kuncinya berayun.",dialogue="",kelir={"screen":{
                         "grade":"lamp","floor":.631,"metre":.083,"dust":0.,
                         "forms":[{"id":"ground","kind":"line","points":[[-.1,.636],[1.1,.636]],"ink":.91}],
                         "actors":[{"id":"A","x":[[0,.17],[4.,.64]],"pose":"walk","height":1.63}]
                       }})

    def test_shadow_screen_standard_kelir_pipeline_and_caption_height(self):
        with tempfile.TemporaryDirectory() as folder:
            ep=Path(folder);save(ep/"characters.json",[self.actor])
            caps=[dict(start=0.,end=4.,text="Kuncinya berayun.",zone="bottom",burn=True)]
            stage=make_stage(ep,self.shot,self.cfg,(180,320),caption_rows=caps)
            image=np.asarray(stage.frame(1.5))
            self.assertLess(abs(stage.screen.summary()["floor"]-.631),.001)
            white=(image[:,:,0]>163)&(image[:,:,1]>149)&(image[:,:,2]>130)
            ys=np.where(white)[0]
            self.assertTrue(len(ys)>10)
            self.assertLess(abs(np.median(ys)/320-sc.CAPTION_Y),.016)
            self.assertNotEqual(stage.frame(.4).tobytes(),stage.frame(2.4).tobytes())
            self.assertEqual(stage.frame(.4).tobytes(),stage.frame(.4).tobytes())
            self.assertEqual(stage.frame(.4).size,(180,320))

    def test_ground_anchor_and_metres_shared_not_scaled_by_x(self):
        stage=sc.Screen(self.shot,self.cfg,(180,320),[self.actor])
        a=stage.raw["actors"][0]
        x,g,h=stage.actor_mark(a,0)
        x2,g2,h2=stage.actor_mark(a,2)
        self.assertGreater(x2,x)
        self.assertEqual(g,g2)
        self.assertAlmostEqual(h,h2)
        self.assertAlmostEqual(h,1.63*.083)
        self.assertAlmostEqual(sc.walk_distance([[0,.15],[1.,.45],[2.,.20]],2.),.55)

    def test_overhead_rotates_geometry_no_fake_human_turn(self):
        s=copy.deepcopy(self.shot)
        raw=s["kelir"]["screen"];raw["view"]="overhead"
        with self.assertRaisesRegex(ValueError,"not a fake rotated human"):
            sc.check(s,self.cfg,[self.actor])
        s["characters"]=[];raw["actors"]=[]
        raw["forms"]=[dict(id="key",kind="polygon",points=[[.46,.33],[.52,.33],[.55,.5],[.46,.47]],
                           ink=1.,pivot=[.49,.33],angle=[[0,-18],[4,18]])]
        stage=sc.Screen(s,self.cfg,(180,320),[])
        self.assertNotEqual(stage.picture(.5).tobytes(),stage.picture(3.5).tobytes())
        middle=stage.picture(2.).tobytes()
        stage.picture(3.)
        self.assertEqual(middle,stage.picture(2.).tobytes())

    def test_walk_settles_to_idle_when_the_foot_mark_stops(self):
        from core.silhouette_rig import pose_at
        rest=pose_at("idle",1.6)
        move=sc.locomotion_pose("walk",1.6,2.1,150,190)
        stop=sc.locomotion_pose("walk",1.6,2.1,0,190)
        self.assertEqual(rest["legs"],stop["legs"])
        self.assertLess(sum(abs(x) for pair in stop["legs"] for x in pair),
                        sum(abs(x) for pair in move["legs"] for x in pair))

    def test_invalid_combinations_are_not_silently_ignored(self):
        for bad in (dict(style_preset="classic",portrait_full_bleed=True),dict(style_preset="kelir_malam",portrait_full_bleed=False)):
            with self.assertRaisesRegex(ValueError,"full-bleed"):
                sc.check(self.shot,bad)
        s=copy.deepcopy(self.shot)
        s["kelir"]["perspective"]={}
        with self.assertRaisesRegex(ValueError,"cannot combine"):
            sc.check(s,self.cfg)
        s=copy.deepcopy(self.shot)
        s["movement"]="shake"
        with self.assertRaisesRegex(ValueError,"deliberate lateral"):
            sc.check(s,self.cfg)
        s=copy.deepcopy(self.shot)
        s["kelir"]["screen"]["actors"][0]["x"]=[[0,.3],[2,.4],[1,.6]]
        with self.assertRaisesRegex(ValueError,"local-time keys"):
            sc.check(s,self.cfg)

    def test_reference_shaped_full_bleed_no_rectangular_matte(self):
        s=copy.deepcopy(self.shot)
        stage=sc.Screen(s,self.cfg,(180,320),[self.actor])
        image=stage.picture(.5)
        self.assertGreater(np.std(image[2,:,0]),2)
        self.assertGreater(float(np.mean(image[93:140,50:130,0])),
                           float(np.mean(image[285:313,50:130,0]))+40)
        self.assertTrue(np.any(image[-2,:,0]>15))


if __name__=="__main__":
    unittest.main()
