import copy
import unittest
from math import degrees

from core import cinematic_review, perspective_stage, pov_stage
from core.authored_world import check


class PovTest(unittest.TestCase):
    def make(self):
        p=dict(id="TEL",kind="phone",at=[0.,1.22,5.54],size=[.09,.18],heading=180,pitch=34,
               display=dict(time="00.07",title="Pesan baru",body="Lihat gantungan kunci."))
        a=dict(id="ARI",motion="stand",heading=0,path=[[0,[0.,5.]]])
        q=dict(id="SH001",location="authored",narration="",frames=93,duration=3.1,
               shot_type="point_of_view",movement="static",characters=["ARI"],
               kelir={"perspective":dict(world=dict(id="bay",preset="authored",evidence=[p]),
                     camera=dict(fov=17.,horizon=.423),actors=[a],
                     pov=dict(viewer="ARI",target="TEL",intent="Ari changes direction after reading."))})
        worlds=check({"worlds":{"bay":{"name":"Bay","objects":[
            dict(id="ground",kind="surface",material="wood",layer="ground",
                 points=[[-3,0,0],[3,0,0],[3,0,15],[-3,0,15]])]}}})
        person=dict(id="ARI",name="Ari",kind="human",height=1.,design={"height_m":1.70})
        return q,worlds,[person]

    def test_eye_origin_and_aim_are_physical_not_the_label(self):
        q,w,p=self.make()
        perspective_stage.check(q,{"ARI"},w)
        stage=perspective_stage.Perspective(q,p,(180,320),w)
        cam=stage.camera(0)
        self.assertEqual((cam.x,cam.z),(0.,5.))
        self.assertAlmostEqual(cam.eye,1.70*.937)
        self.assertLess(degrees(cam.pitch),-25.)
        x,y,_=cam.project(stage.evidence["TEL"]["at"])
        self.assertAlmostEqual(x,90)
        self.assertAlmostEqual(y,320*.423)
        self.assertEqual(stage.actors,[])
        a=stage.pov_diagnostics(q,{"fps":30})
        self.assertTrue(a["samples"][0]["front"])
        self.assertTrue(a["samples"][0]["bounds"][0]>.15)
        self.assertEqual(a["kind"],"phone")
        self.assertGreater(a["minimum_hold"],2.)

    def test_world_direction_without_a_prop_and_reject_label_only(self):
        q,w,p=self.make()
        raw=q["kelir"]["perspective"]
        raw["pov"]["target"]=[.1,1.35,6.0]
        raw["world"]["evidence"]=[]
        perspective_stage.check(q,{"ARI"},w)
        stage=perspective_stage.Perspective(q,p,(180,320),w)
        self.assertIsNone(stage.pov_diagnostics(q,{"fps":30})["kind"])
        raw["pov"]["target"]="MISSING"
        with self.assertRaisesRegex(ValueError,"target"):
            perspective_stage.check(q,{"ARI"},w)
        raw["pov"]["target"]=[0,1.58,5.03]
        with self.assertRaisesRegex(ValueError,"too close"):
            perspective_stage.Perspective(q,p,(180,320),w)

    def test_door_in_front_really_occludes_the_phone_and_back_is_unreadable(self):
        q,w,p=self.make()
        size=(240,426)
        stage=perspective_stage.Perspective(q,p,size,w)
        bright=stage.picture(0)
        w2=copy.deepcopy(w)
        w2["worlds"]["bay"]["objects"].append(dict(id="occluder",kind="box",at=[0,5.26],
                                             size=[.35,.62,.04],base_y=1.08,material="wood"))
        obscured=perspective_stage.Perspective(q,p,size,w2).picture(0)
        self.assertGreater(bright[145:223,83:154].mean(),obscured[145:223,83:154].mean()+38)
        flipped=copy.deepcopy(q)
        flipped["kelir"]["perspective"]["world"]["evidence"][0]["heading"]=0
        back=perspective_stage.Perspective(flipped,p,size,w).picture(0)
        self.assertGreater(bright[145:223,83:154].mean(),back[145:223,83:154].mean()+38)

    def test_insert_uses_its_own_eye_and_does_not_need_cast(self):
        q,w,p=self.make()
        q.update(shot_type="insert",characters=[])
        raw=q["kelir"]["perspective"]
        raw["actors"]=[]
        raw["pov"]=dict(mode="insert",eye_point=[.02,1.49,4.93],target="TEL",intent="Isolate time.")
        raw["camera"]["fov"]=19
        perspective_stage.check(q,set(),w)
        result=perspective_stage.Perspective(q,[],(180,320),w)
        self.assertAlmostEqual(result.camera(0).x,.02)
        self.assertIsNone(result.viewer)

    def test_typography_fit_review_and_cross_cut_evidence(self):
        q,w,p=self.make()
        prop=q["kelir"]["perspective"]["world"]["evidence"][0]
        pov_stage.evidence([prop])
        bad=copy.deepcopy(prop)
        bad["display"]["time"]="29.15"
        with self.assertRaisesRegex(ValueError,"24-hour"):
            pov_stage.evidence([bad])
        bad=copy.deepcopy(prop)
        bad["display"]["body"]="x"*109
        with self.assertRaisesRegex(ValueError,"fit"):
            pov_stage.evidence([bad])
        other=copy.deepcopy(q)
        other["kelir"]["perspective"]["world"]["evidence"][0]["at"][0]=.3
        self.assertIn("physically jumps",perspective_stage.continuity(q,other)[0])
        stage=perspective_stage.Perspective(q,p,(180,320),w)
        di=stage.pov_diagnostics(q,{"fps":30})
        q["duration"]=.9
        issues=cinematic_review.pov_findings([q],0,di,{"subtitles":True})
        self.assertTrue(any("long enough" in i["description"] for i in issues))
