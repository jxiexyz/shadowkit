import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from core import caption_track as ct, spirit_stage as sp, subtitle_engine
from core.authored_world import check as check_world
from core.perspective_stage import Camera, GroundPath, Perspective
from core.room_shell import Room
from core.silhouette_rig import figure_image


class CaptionTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep=Path(tmp.name)
        self.cfg=dict(fps=30,style_preset="kelir_malam",portrait_full_bleed=True,aspect="9:16")
        self.shots=[dict(id="SH1",start=0,duration=1,frames=30),dict(id="SH2",start=1,duration=4,frames=120)]
        self.yaml=self.ep/"subtitles.yaml"

    def test_caption_clock_and_sidecars_are_independent_of_audio(self):
        self.yaml.write_text("cues:\n - {shot: SH2, start: 0.15, end: 2.65, text: Ada kain di belakang gerbang.}\n")
        p=ct.compile(self.ep,self.shots,self.cfg)
        subtitle_engine.write(self.ep,[],dict(self.cfg,subtitles=False),authored=p)
        self.assertEqual(p["rows"][0]["start"],1.15)
        self.assertIn("00:00:01,150 --> 00:00:03,650",(self.ep/"subtitles/episode.srt").read_text())
        self.assertIn("line:84%",(self.ep/"subtitles/episode.vtt").read_text())
        self.assertIn("PlayResX: 1080",(self.ep/"subtitles/episode.ass").read_text())
        self.assertTrue((self.ep/"subtitles/caption_plan.json").is_file())
        im=Image.new("RGB",(270,480),"#22150e")
        a=np.array(im)
        ct.burn(im,2.,p["rows"])
        self.assertFalse(np.array_equal(a,np.array(im)))
        self.assertTrue(np.array_equal(a[:370],np.array(im)[:370]))

    def test_external_srt_verbatim_overlap_and_no_path_escape(self):
        self.yaml.write_text("source: srt\nfile: take.srt\n")
        (self.ep/"take.srt").write_text("1\n00:00:00,125 --> 00:00:02,600\nWaktu 23.50, jangan menoleh.\n")
        self.assertEqual(ct.compile(self.ep,self.shots,self.cfg)["rows"][0]["text"],"Waktu 23.50, jangan menoleh.")
        (self.ep/"take.srt").write_text("1\n00:00:00,125 --> 00:00:02,600\nSatu.\n\n2\n00:00:02,100 --> 00:00:03,000\nDua.")
        with self.assertRaisesRegex(ValueError,"overlap"):
            ct.compile(self.ep,self.shots,self.cfg)
        self.yaml.write_text("source: srt\nfile: ../another.srt\n")
        with self.assertRaisesRegex(ValueError,"inside"):
            ct.compile(self.ep,self.shots,self.cfg)

    def test_caption_yields_to_diegetic_screen(self):
        self.yaml.write_text("cues:\n - {shot: SH2, start: 0, end: 2, text: Satu ketukan lagi.}\n")
        with patch.object(ct,"_boxes",return_value={"SH2":[[.31,.36,.71,.885]]}):
            a=ct.compile(self.ep,self.shots,self.cfg)
        self.assertEqual(a["rows"][0]["zone"],"top")
        self.assertTrue(a["rows"][0]["burn"])
        with patch.object(ct,"_boxes",return_value={"SH2":[[.31,.07,.71,.885]]}):
            b=ct.compile(self.ep,self.shots,self.cfg)
        self.assertFalse(b["rows"][0]["burn"])
        self.assertIn("sidecars only",b["warnings"][0]["issue"])

    def test_long_caption_reflow_only_with_opt_in(self):
        line="Aku melihat kain tipis itu berputar di balik tiang yang lama sebelum mendengar ketukan yang jauh sekali di luar."
        self.yaml.write_text(f"cues:\n - {{start: 0, end: 4.8, text: {line}}}\n")
        with self.assertRaisesRegex(ValueError,"two lines"):
            ct.compile(self.ep,self.shots,self.cfg)
        self.yaml.write_text(f"overflow: split\ncues:\n - {{start: 0, end: 4.8, text: {line}}}\n")
        p=ct.compile(self.ep,self.shots,self.cfg)["rows"]
        self.assertGreater(len(p),1)
        self.assertEqual(" ".join(r["text"].replace("\n"," ") for r in p),line)
        self.assertEqual(p[-1]["end"],4.8)


class SpiritRoomTest(unittest.TestCase):
    def test_hop_ground_and_air_distinct_from_drift(self):
        p=GroundPath([[0,[0.,5.]],[2.7,[0.,3.2]]])
        self.assertEqual(sp.hop(p,.11,.58,.20)[:2],(0.,0.))
        self.assertGreater(sp.hop(p,.45,.58,.20)[1],.14)
        self.assertEqual(sp.hop(p,2.7,.58,.2)[1],0.)
        self.assertAlmostEqual(sp.hop(p,2.7,.58,.2)[0],1.8)
        self.assertGreater(sp.state(dict(motion="drift"),p,1.)["y"],.14)
        with self.assertRaisesRegex(ValueError,"paranormal"):
            sp.check_actor(dict(motion="drift"),{"kind":"human"},2.7,p)

    def test_ghost_three_views_and_color_is_optional(self):
        p=dict(id="A",kind="pocong",spirit=dict(garment="#ACA891",accent="#777D70"))
        frames=[np.asarray(figure_image(p,"stand",1,124,extra={"view":view})[0])
                for view in ("front","profile","rear")]
        self.assertFalse(np.array_equal(frames[0],frames[1]))
        self.assertFalse(np.array_equal(frames[0],frames[2]))
        p["spirit"]={}
        b=np.asarray(figure_image(p,"stand",1,124)[0])
        self.assertTrue(np.all(b[b[:,:,3]>235,:3]==(23,15,10)))
        with self.assertRaisesRegex(ValueError,"only for"):
            sp.check_design("human",{"garment":"#ff3010"})

    def test_room_is_closed_except_selected_aperture_from_either_side_angle(self):
        spec=dict(bounds=[[-2,-1],[2,9]],height=2.8)
        materials={"wall","path","roof","wood"}
        a=Room(spec,materials)
        forward=Camera(dict(position=[0,1],aim=[0,9]),(180,320),0)
        side=Camera(dict(position=[0,1],aim=[2,3]),(180,320),0)
        self.assertEqual(a.coverage(forward),0.)
        spec["openings"]=[dict(id="rear",side="far",kind="door",center=0,width=.88,height=2.1)]
        b=Room(spec,materials)
        self.assertGreater(b.coverage(forward),.01)
        self.assertEqual(b.coverage(side),0.)
        with self.assertRaisesRegex(ValueError,"inside"):
            b.check_camera(Camera(dict(position=[2.01,1],aim=[0,3]),(180,320),0))
        spec["openings"][0]["center"]=1.86
        with self.assertRaisesRegex(ValueError,"corner"):
            Room(spec,materials)

    def test_world_build_rejects_outside_objects_and_bad_camera(self):
        s=dict(id="S1",location="authored",duration=2,frames=60,characters=[],
               kelir={"perspective":{"world":{"id":"a","preset":"authored"}, "camera":{"position":[0,0],"aim":[0,7]}}})
        w={"worlds":{"a":{"name":"Interior","setting":"interior","enclosure":{"bounds":[[-2,-1],[2,9]]},
                       "objects":[dict(id="desk",kind="box",at=[0,4],size=[1.,.8,1.],material="wood")]}}}
        check_world(w)
        stage=Perspective(s,[],(180,320),w)
        self.assertEqual(stage.room.coverage(stage.camera(0)),0.)
        self.assertTrue(stage.picture(0)[0].any())
        bad=copy.deepcopy(w)
        bad["worlds"]["a"]["objects"][0]["at"]=[5,4]
        with self.assertRaisesRegex(ValueError,"outside"):
            Perspective(s,[],(180,320),bad)
        bad=copy.deepcopy(w)
        del bad["worlds"]["a"]["enclosure"]
        with self.assertRaisesRegex(ValueError,"requires enclosure"):
            check_world(bad)
