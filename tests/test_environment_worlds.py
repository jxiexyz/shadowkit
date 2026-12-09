import copy
import unittest

import numpy as np

from core import environment_world, perspective_stage
from core.common import load, ROOT
from core.prompt_engine import compile_prompt


class EnvironmentWorldTest(unittest.TestCase):
    def shot(self,preset="auto",quote="kebun buah",location="garden"):
        return dict(id="SH001",location=location,duration=2.,frames=60,characters=[],
                    narration="Laras melewati "+quote+".",
                    kelir={"perspective":{
                        "world":dict(id="example",preset=preset,quote=quote),
                        "camera":dict(position=[[0,[-.52,0]],[2,[.52,0]]],aim=[0,12]),
                        "actors":[]}})

    def test_exact_quote_place_match_rejects_ambiguity_and_wrong_location(self):
        p=perspective_stage
        self.assertEqual(p.setting_evidence("kebun bambu"),["bamboo_arch"])
        self.assertEqual(p.setting_evidence("KEBUN  MANGGA"),["orchard"])
        self.assertEqual(p.setting_evidence("pematang sawah"),["causeway"])
        self.assertEqual(p.setting_evidence("permukiman"),["housing_lane"])
        self.assertEqual(p.setting_evidence("jalan kota"),["city_street"])
        self.assertEqual(p.setting_evidence("pekebunan"),[])
        with self.assertRaisesRegex(ValueError,"unambiguous"):
            p.check(self.shot(quote="kebun di ujung kota"))
        with self.assertRaisesRegex(ValueError,"disagrees"):
            p.check(self.shot(preset="orchard",quote="gang perumahan",location="residential"))
        q=self.shot()
        q["narration"]=""
        with self.assertRaisesRegex(ValueError,"exact excerpt"):
            p.check(q)
        q=self.shot(preset="orchard",quote="gang perumahan",location="residential")
        q["kelir"]["perspective"]["world"]["override_reason"]="Kilas balik ke kebun."
        p.check(q)

    def test_beats_build_distinct_recipes_and_project_real_layers(self):
        p=perspective_stage
        frames=[]
        for location,quote,expected,features in (
            ("garden","kebun buah","orchard",("planting_rows","banana_trees","column_trees")),
            ("residential","perumahan","housing_lane",("fences","houses","gable_roofs","hip_roofs")),
            ("city","pusat kota","city_street",("buildings","crosswalks","shop_awnings","setback_towers")),
        ):
            shot=self.shot(quote=quote,location=location)
            p.check(shot)
            stage=p.Perspective(shot,[],(108,192))
            self.assertEqual(stage.preset,expected)
            for f in features:
                self.assertGreater(stage.dressing.features[f],0)
            a,b=stage.camera(0),stage.camera(2)
            near=abs(a.project((.71,0,3))[0]-b.project((.71,0,3))[0])
            far=abs(a.project((.71,0,18))[0]-b.project((.71,0,18))[0])
            self.assertGreater(near,far*4)
            im=stage.picture(0)
            self.assertTrue(im[0].any() and im[-1].any())
            self.assertFalse(np.array_equal(im,stage.picture(1.78)))
            frames.append(im)
        self.assertTrue(all(not np.array_equal(x,y) for x,y in zip(frames,frames[1:])))

    def test_deterministic_geometry_controls_and_same_world_cut_review(self):
        p=perspective_stage
        q=self.shot()
        original=p.Perspective(q,[],(108,192))
        b=copy.deepcopy(q); b["id"]="SH002"
        w=b["kelir"]["perspective"]["world"]
        w.update(preset="orchard",density=1.,seed=483,haze=1.)
        b["kelir"]["perspective"]["camera"]["position"]=[2,0]
        other=p.Perspective(b,[],(108,192))
        self.assertEqual(original.dressing.faces,other.dressing.faces)
        self.assertEqual(p.continuity(q,b),[])
        w["density"]=.64
        reduced=p.Perspective(b,[],(108,192)).dressing
        self.assertLess(len(reduced.faces),len(original.dressing.faces))
        self.assertIn("recipe/dressing",p.continuity(q,b)[0])
        w["seed"]=-1
        with self.assertRaisesRegex(ValueError,"seed"):
            p.check(b)

    def test_front_world_geometry_can_occlude_a_cast_member(self):
        q=self.shot()
        q["characters"]= ["LARAS"]
        raw=q["kelir"]["perspective"]
        raw["camera"]=dict(position=[0,0],aim=[0,10])
        raw["actors"]=[dict(id="LARAS",path=[[0,[0,6]]],heading=180)]
        actor=dict(id="LARAS",kind="human",height=1.,build="adult",
                   headgear="short_hair",outfit="trousers_jacket")
        stage=perspective_stage.Perspective(q,[actor],(108,192))
        stage.dressing.faces.clear()
        clean=stage.picture(0)
        stage.dressing.wall((-.8,4),(.8,4),0,3,"trim")
        stage.plates.clear()
        mask=stage.picture(0)
        base=stage.camera(0).project((0,0,6))
        x=int(base[0]); y=int(base[1])-20
        self.assertNotEqual(tuple(mask[y,x]),tuple(clean[y,x]))
        no_actor=perspective_stage.Perspective({**q,"kelir":{"perspective":{**raw,"actors":[]}}},[],(108,192))
        no_actor.dressing.faces[:]=stage.dressing.faces
        np.testing.assert_array_equal(mask[y-6:y+6,x-5:x+6],no_actor.picture(0)[y-6:y+6,x-5:x+6])

    def test_city_provider_prompt_no_longer_forbids_city_and_recipe_shape_valid(self):
        s=self.shot(location="city",quote="jalan kota")
        s.update(shot_type="wide",angle="depan",action="stand",lighting="night",foreground="",
                 continuity="",movement="static",scale_start=1,scale_end=1,background_action="")
        prompt=compile_prompt(s,dict(style="Kelir",aspect="9:16"),[],load(ROOT/"assets/environments/catalog.json")["city"])
        self.assertEqual(prompt["perspective_world"]["preset"],"city_street")
        self.assertNotIn("modern city",prompt["negative"])
        for spec in perspective_stage.presets().values():
            if spec["kind"]=="orchard":
                self.assertTrue(set(spec["planting"]["trees"]) <= environment_world.TREES)
            elif spec["kind"] in {"residential","city"}:
                self.assertTrue(set(spec["parcels"]["roofs"]) <= environment_world.ROOFS)
