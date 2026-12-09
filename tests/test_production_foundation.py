import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from core import authored_world, character_design, orchestrator, perspective_stage, silhouette_rig
from core.common import ROOT, digest, load
from core.kelir_stage import KelirStage


EXAMPLES=ROOT/"examples/foundation"


class FoundationTest(unittest.TestCase):
    def test_empty_episode_can_build_two_original_casts_and_worlds(self):
        data=[]
        with tempfile.TemporaryDirectory() as place:
            for name in ("greenhouse","dock"):
                src=EXAMPLES/name
                out=Path(place)/name; out.mkdir()
                for file in ("cast.yaml","worlds.yaml"):
                    (out/file).write_bytes((src/file).read_bytes())
                story=(src/"story.md").read_text()
                treatment=load(src/"shots.yaml")
                treatment["source_hash"]=digest(story)
                (out/"treatment.yaml").write_text(yaml.safe_dump(treatment))
                cfg=orchestrator.settings(self.fake_project(out,treatment))
                orchestrator.plan(out,story,cfg)
                shots=load(out/"shots.json")
                cast=load(out/"characters.json")
                self.assertEqual(len(shots),4)
                self.assertIn("design",cast[0])
                self.assertFalse(shots[0]["characters"])
                assets=KelirStage(out,shots[1],cfg,(135,240))
                before=np.asarray(assets.frame(0))
                after=np.asarray(assets.frame(1.6))
                self.assertFalse(np.array_equal(before,after))
                self.assertTrue(before[0].any() and before[-1].any())
                d=assets.perspective.summary(shots[1],cfg)
                self.assertEqual(d["dressing"]["preset"],"authored")
                self.assertGreater(len(d["pieces"]),30)
                self.assertTrue(any("/" in p for p in d["pieces"]))
                self.assertEqual(assets.camera_roll(0),0)
                character_design.sheet(out/"sheet",cast)
                with Image.open(out/"sheet"/(cast[0]["id"]+".jpg")) as sheet:
                    self.assertEqual(sheet.size,(810,565))
                data.append((cast[0]["id"],d["world_id"],before))
        self.assertNotEqual(data[0][:2],data[1][:2])
        self.assertFalse(np.array_equal(data[0][2],data[1][2]))

    @staticmethod
    def fake_project(out,treatment):
        from core.common import config
        base=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True,
                  title="",language="id",duration=sum(x["duration_frames"] for x in treatment["beats"])/30,
                  audio_timing=False,infer_actor_name=False)
        (out/"project.yaml").write_text(yaml.safe_dump(base))
        return out

    def test_shape_validation_and_kinematics(self):
        n=load(EXAMPLES/"greenhouse/cast.yaml")["characters"][0]
        q=n["design"]
        character_design.validate_design(q)
        old=silhouette_rig.skeleton(silhouette_rig.neutral(),"adult")
        new=silhouette_rig.skeleton(silhouette_rig.neutral(),"adult",q)
        self.assertGreater(new["hip"][1],old["hip"][1])
        self.assertAlmostEqual(new["legs"][0][1][1],old["legs"][0][1][1])
        a=copy.deepcopy(n); del a["design"]
        for view in character_design.VIEWS:
            o,anchor=silhouette_rig.figure_image(a,"stand",0,100,extra={"view":view})
            d,other=silhouette_rig.figure_image(n,"stand",0,100,extra={"view":view})
            self.assertGreater(np.count_nonzero(np.asarray(d.getchannel("A"))),0)
            ob=o.getbbox(); db=d.getbbox()
            self.assertGreater(abs(db[1]-other[1]),abs(ob[1]-anchor[1]))
        q["parts"].append(q["parts"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            character_design.validate_design(q)

    def test_world_validation_and_instance_transforms(self):
        data=load(EXAMPLES/"dock/worlds.yaml")
        authored_world.check(data)
        r=data["worlds"]["dermaga"]
        model=authored_world.AuthoredWorld(r,data["modules"])
        self.assertIn("rakit_kanan/palang",model.built)
        self.assertIn("bilah_8/tepi",model.built)
        self.assertGreater(model.features["module_instances"],12)
        f=copy.deepcopy(data)
        f["worlds"]["dermaga"]["objects"][1]["material"]="not_a_material"
        with self.assertRaisesRegex(ValueError,"unknown material"):
            authored_world.check(f)
        f=copy.deepcopy(data)
        f["worlds"]["dermaga"]["objects"][0]["points"][0][1]=1
        with self.assertRaisesRegex(ValueError,"coplanar"):
            authored_world.check(f)
        f=copy.deepcopy(data)
        f["worlds"]["dermaga"]["objects"][5]["name"]="missing"
        with self.assertRaisesRegex(ValueError,"unknown module"):
            authored_world.check(f)
        # Ground declaration order wins even if a huge base polygon's mean
        # depth is closer than the later trim on the far edge.
        scene={"name":"layer-test","objects":[
            dict(id="base",kind="surface",material="soil",layer="ground",points=[[-7,0,-8],[7,0,-8],[7,0,16],[-7,0,16]]),
            dict(id="detail",kind="surface",material="light",layer="ground",points=[[-.3,0,8],[.3,0,8],[.3,0,9],[-.3,0,9]])]}
        w=authored_world.AuthoredWorld(scene,{})
        c=perspective_stage.Camera(dict(position=[0,0],aim=[0,10]),(90,160),0)
        order=w.marks(c)
        self.assertEqual(len(order),2)
        self.assertGreater(order[0][1],order[1][1])

    def test_metric_acting_tracks_reject_impossible_times(self):
        src=load(EXAMPLES/"greenhouse/shots.yaml")["beats"][3]
        s={**src["direction"],"id":"SH004","duration":2.05,"narration":src["line"]}
        worlds=load(EXAMPLES/"greenhouse/worlds.yaml")
        with self.assertRaisesRegex(ValueError,"worlds.yaml"):
            perspective_stage.check(s,{"NISA"})
        perspective_stage.check(s,{"NISA"},worlds)
        a=s["kelir"]["perspective"]["actors"][0]["acting"]
        a["head"]=[[0,0],[3,5]]
        with self.assertRaisesRegex(ValueError,"keyframe times"):
            perspective_stage.check(s,{"NISA"},worlds)
