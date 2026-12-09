import unittest

import numpy as np

from core import kelir_look, perspective_stage
from core.authored_world import check
from core.quality_control import matte_edges


class AmberLookTest(unittest.TestCase):
    def base_shot(self, world=None):
        return dict(id="LOOK",location="garden",narration="",frames=60,duration=2,characters=[],
            kelir={"perspective":{"world":world or {"preset":"orchard"},"actors":[],
                "camera":{"position":[[0,[-.4,0]],[2,[.6,0]]],"aim":[0.,12.]}}})

    def test_grade_concentrates_amber_and_has_no_flat_matte(self):
        size=(180,320)
        for world,location in (({"preset":"orchard"},"garden"),({"preset":"housing_lane"},"residential"),
                               ({"preset":"city_street"},"city")):
            q=self.base_shot(world); q["location"]=location
            perspective_stage.check(q)
            scene=perspective_stage.Perspective(q,[],size)
            pic=scene.picture(0)
            hi=pic[115:184,45:135].mean()
            dark=pic[:42].mean()
            self.assertGreater(hi,dark*1.30)
            self.assertGreater(pic[:,:,0].mean(),pic[:,:,2].mean()*1.55)
            y=(pic[:,:,0]*.2126+pic[:,:,1]*.7152+pic[:,:,2]*.0722)
            self.assertFalse(any(matte_edges(y).values()))
            self.assertFalse(np.array_equal(pic,scene.picture(1.87)))

    def test_author_world_construction_retains_same_ground_plan_and_applies_look(self):
        q=self.base_shot({"preset":"authored","id":"sample"})
        q["location"]="authored"
        worlds=check({"worlds":{"sample":{"name":"Custom","palette":"urban_blue_hour",
            "objects":[dict(id="box",kind="box",at=[1.5,6],size=[1.1,2.1,1.6],material="wall")]}}})
        perspective_stage.check(q,definitions=worlds)
        scene=perspective_stage.Perspective(q,[],(180,320),worlds)
        raw=scene.raw
        raw["look"]=dict(backlight=.81,haze=.46,key=[2,0,12])
        changed=perspective_stage.Perspective(q,[],(180,320),worlds)
        self.assertEqual(scene.dressing.faces,changed.dressing.faces)
        self.assertEqual(scene.dressing.built,["box"])
        self.assertNotEqual(scene.look.summary(),changed.look.summary())
        self.assertNotEqual(changed.look.center(changed.camera(0)),changed.look.center(changed.camera(1.9)))
        self.assertFalse(np.array_equal(scene.picture(0),changed.picture(0)))
        q["kelir"]["perspective"]["look"]["falloff"]=1.4
        with self.assertRaisesRegex(ValueError,"look.falloff"):
            perspective_stage.check(q,definitions=worlds)

    def test_known_bamboo_and_sawah_have_no_automatic_look_migration(self):
        for name in ("bamboo_arch","causeway"):
            q=self.base_shot({"preset":name})
            stage=perspective_stage.Perspective(q,[],(180,320))
            self.assertIsNone(stage.look)
            q["kelir"]["perspective"]["look"]={}
            self.assertIsNotNone(perspective_stage.Perspective(q,[],(180,320)).look)

    def test_material_compresses_saturation_but_respects_value_and_emissive_budget(self):
        look=kelir_look.Look()
        turf=look.material((72,136,38),9,"leaf")
        blue=look.material((46,83,207),9,"wall")
        self.assertGreater(turf[0],turf[1])
        self.assertGreater(blue[0],blue[1])
        self.assertLess(abs(turf[0]-blue[0]),28)
        lit=look.material((231,161,88),9,"light")
        self.assertGreater(lit[0],turf[0])
        self.assertLess(lit[0],170)
        self.assertGreater(look.material((72,136,38),9,"leaf",fog_distance=12)[0],
                           look.material((72,136,38),9,"leaf",fog_distance=42)[0])
