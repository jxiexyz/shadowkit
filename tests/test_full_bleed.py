import unittest

import numpy as np

from core.common import ROOT, config, load
from core.kelir_stage import KelirStage, content_rect, preset
from core.quality_control import matte_edges
from core.render_engine import raster_size


class FullBleedTest(unittest.TestCase):
    def test_native_standard_not_upsampled_and_legacy_unchanged(self):
        c=dict(config("project"),style_preset="kelir_malam",quality="standard")
        self.assertEqual(raster_size(c),(720,1280))
        c["portrait_full_bleed"]=True
        self.assertEqual(raster_size(c),(1080,1920))
        self.assertEqual(content_rect((1080,1920),preset(c),True),(0,0,1080,1920))
        self.assertEqual(content_rect((1080,1920),preset(c)),(0,285,1080,1350))

    def test_new_gate_adds_picture_instead_of_stretching_actor_or_rolling(self):
        ep=ROOT/"episodes/hitungan_magrib"
        source=load(ep/"shots.json")[1]
        source["kelir"]["direction_v2"]={"camera":{"roll":[[0,0],[.5,7]]}}
        c=load(ep/"project.yaml")
        old=KelirStage(ep,source,c,(360,640))
        new=KelirStage(ep,source,dict(c,portrait_full_bleed=True),(360,640))
        t=.5
        self.assertEqual(new.camera_roll(t),0)
        self.assertEqual(old.camera_roll(t),7)
        self.assertEqual(old.unit_height,new.unit_height)
        self.assertEqual(new.to_screen(t,.53,.51)[0],old.to_screen(t,.53,.51)[0])
        self.assertAlmostEqual(new.to_screen(t,.53,.51)[1]-old.to_screen(t,.53,.51)[1],old.rect[1])
        for _,value in matte_edges(np.asarray(new.frame(.7).convert("L"))).items():
            self.assertFalse(value)

    def test_dark_interior_is_not_a_matte_but_flat_border_is(self):
        img=np.full((160,90),16,dtype=np.uint8)
        img[16:48,18:47]=2 # deep shadow inside the picture
        self.assertFalse(any(matte_edges(img).values()))
        img[:12,:]=0
        img[:,-4:]=1
        checks=matte_edges(img)
        self.assertTrue(checks["top"])
        self.assertTrue(checks["right"])
        self.assertFalse(checks["bottom"])
        self.assertFalse(checks["left"])

    def test_title_and_legacy_camera_remain_opt_in_to_archived_gate(self):
        from core.screenplay_engine import screenplay
        from core.story_engine import analyze
        c=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True)
        rows=screenplay(analyze("Kabut bergerak di pematang. Nara menoleh.",c),c)
        self.assertFalse(any(r["layout"]=="title" for r in rows))
