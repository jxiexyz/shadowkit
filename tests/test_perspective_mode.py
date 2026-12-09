import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np

from core import cinematic_review, orchestrator
from core.common import config, save
from core.kelir_stage import KelirStage
from core.perspective_stage import Camera, GroundPath, Perspective, check, continuity
from core.silhouette_rig import carry_index


class PerspectiveTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)
        self.person=dict(id="MIRA",kind="human",height=1.,build="adult",
                         headgear="headscarf",outfit="wrap_sash",prop="none")
        save(self.ep/"characters.json",[self.person])
        self.cfg=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True)

    def spec(self,camera=None,set_name="causeway"):
        return dict(id="SH001",location="footpath",layout="routine",shot_type="wide",movement="static",action="walk",
                    lighting="dusk",start=0.,duration=3.,frames=90,characters=["MIRA"],
                    kelir=dict(perspective=dict(
                        world=dict(id="Footpath",preset=set_name,landmarks=[dict(id="marker",kind="stake",position=[1.4,6])]),
                        camera=camera or dict(position=[0,0],aim=[0,9]),
                        actors=[dict(id="MIRA",motion="walk",path=[[0,[0.,8.]],[3,[0.,4.]]],
                                     view="auto",bucket="right",ease="linear")])))

    def test_camera_depth_scaling_and_reprojected_world(self):
        c=Camera(dict(position=[0,0],aim=[0,7]),(1080,1920),0)
        a=c.project((0,0,4)); b=c.project((0,0,8))
        self.assertAlmostEqual(a[0],b[0])
        self.assertGreater(a[1],b[1])
        self.assertAlmostEqual(a[1]-c.project((0,2,4))[1],2*(b[1]-c.project((0,2,8))[1]))
        self.assertIsNone(c.project((0,0,-1)))
        self.assertTrue(all(np.isfinite(v) for point in c.polygon([(-1,0,-2),(1,0,-2),(1,0,4),(-1,0,4)]) for v in point))
        side=Camera(dict(position=[5,6],aim=[0,6]),(1080,1920),0)
        self.assertNotEqual(c.project((1.4,0,6)),side.project((1.4,0,6)))

    def test_world_stance_and_automatic_front_rear_profile_for_same_actor(self):
        spec=self.spec()
        front=Perspective(spec,[self.person],(180,320))
        a,p,view,_=front.actors[0]
        self.assertEqual(view,"front")
        first=front.sample_actor(a,p,.11,front.camera(.11))
        second=front.sample_actor(a,p,.22,front.camera(.22))
        self.assertEqual(first[2][0],second[2][0])  # a planted world foot
        self.assertNotEqual(first[0],second[0])   # hips/camera projection still advances
        alt=self.spec(dict(position=[0,12],aim=[0,1]))
        rear=Perspective(alt,[self.person],(180,320))
        self.assertEqual(rear.actors[0][2],"rear")
        side=Perspective(self.spec(dict(position=[6,6],aim=[0,6])),[self.person],(180,320))
        self.assertEqual(side.actors[0][2],"profile")
        self.assertNotEqual(carry_index("front","right"),carry_index("rear","right"))

    def test_real_frame_material_and_styling_from_second_world(self):
        first=KelirStage(self.ep,self.spec(),self.cfg,(180,320))
        second=KelirStage(self.ep,self.spec(set_name="bamboo_arch"),self.cfg,(180,320))
        self.assertFalse(np.array_equal(np.asarray(first.frame(1)),np.asarray(second.frame(1))))
        self.assertFalse(np.array_equal(np.asarray(first.frame(.2)),np.asarray(first.frame(2.7))))
        self.assertEqual(first.camera_roll(1),0)
        with self.assertRaisesRegex(ValueError,"requires full-bleed"):
            KelirStage(self.ep,self.spec(),dict(self.cfg,portrait_full_bleed=False),(180,320))
        report=cinematic_review.analyze(self.ep,[self.spec()],self.cfg)
        self.assertEqual(report["shots"][0]["perspective"]["samples"][0]["view"],"front")

    def test_explicit_view_and_named_world_continuity(self):
        a=self.spec()
        b=copy.deepcopy(a)
        b["id"]="SH002"
        bb=b["kelir"]["perspective"]
        bb["actors"][0].update(path=[[0,[0.,4.]],[3,[0.,1.]]],view="profile")
        self.assertEqual(continuity(a,b),[])
        pp=Perspective(b,[self.person],(180,320))
        self.assertEqual(pp.actors[0][2],"profile")
        bb["actors"][0]["bucket"]="left"
        self.assertIn("changes their bucket hand",continuity(a,b)[0])
        bb["cut_reason"]="Mira shifts the handle just before the next shot."
        self.assertEqual(continuity(a,b),[])

    def test_invalid_metres_missing_cast_and_camera_fail_early(self):
        q=self.spec()
        check(q,{"MIRA"})
        with self.assertRaisesRegex(ValueError,"member of the shot cast"):
            check(q,{"LILA"})
        q["kelir"]["perspective"]["camera"]["aim"]=[0,0]
        with self.assertRaisesRegex(ValueError,"stay distinct"):
            check(q)
        p=GroundPath([[0,[0,0]],[2,[3,4]],[3,[6,8]]],ease="linear")
        self.assertEqual(p.total,10)
        self.assertEqual(p.point(5)[0],(3,4))
