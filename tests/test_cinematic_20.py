import tempfile
import unittest
from pathlib import Path

import numpy as np
from core import cinematic, cinematic_review, orchestrator
from core.common import ROOT, load, save
from core.kelir_stage import KelirStage
from core.silhouette_rig import skeleton

BASE = ROOT/"episodes/hitungan_magrib"

class Cinematic20Tests(unittest.TestCase):
    def shot(self):
        s=dict(load(BASE/"shots.json")[1])
        s["kelir"]=dict(s["kelir"])
        s["kelir"]["direction_v2"] = {
            "actors":{"RASIMIN":{"contact": True,"head": [[0,0],[2,12]],"arm":[30,60]}},
            "camera":{"follow":"RASIMIN","zoom":[[0,.9],[3,1.15]],
                      "anchor_y":[[0,.66],[3,.72]],"focus":[[0,"mid"],[3,"actor"]]},
            "story":{"purpose":"Tokoh mendengar sesuatu."},"events":{"ketuk":1.2},
        }
        return s

    def stage(self,s):
        return KelirStage(BASE,s,load(BASE/"project.yaml"),(180,320))

    def test_indonesian_draft_uses_location_actor_and_evidence(self):
        from core.common import config
        from core.story_engine import analyze
        from core.story_development import brief
        from core.screenplay_engine import screenplay
        from core.shot_planner import plan
        cfg=dict(config("project"),language="id")
        story=analyze("Pak Dimas berjalan ke teras. Ia mendengar suara ketukan.",cfg)
        self.assertEqual(story["protagonist"],"Pak Dimas")
        with tempfile.TemporaryDirectory() as tmp:
            b=brief(Path(tmp),story,cfg)
        self.assertEqual(b["selected"],"sound")
        shots,_=plan(screenplay(story,dict(cfg,story_angle=b["selected"])),cfg)
        self.assertTrue(any(s["location"]=="porch" and s["action"]=="walk" for s in shots))

    def test_new_location_first_draft_does_not_start_with_hero(self):
        from core.common import config
        from core.story_engine import analyze
        from core.screenplay_engine import screenplay
        from core.shot_planner import plan
        for angle in ("sound","tracks","threshold","witness"):
            cfg=dict(config("project"), style_preset="kelir_malam", language="id",
                     location_first=True, story_angle=angle)
            story=analyze("Dina berdiri di teras. Ia mendengar ketukan.",cfg)
            shots,_=plan(screenplay(story,cfg),cfg)
            self.assertFalse(shots[0]["characters"])
            self.assertEqual(shots[0]["location"],"porch")
            self.assertIn(shots[0]["shot_type"],{"establishing","wide","extreme_wide","negative_space"})

    def test_authored_foreground_opener_warns_only_in_new_review(self):
        from core.orchestrator import settings
        s=self.shot()
        s["shot_type"]="close_up"
        warnings=cinematic_review.opening_findings(BASE,[s],settings(BASE))
        self.assertTrue(any(w["category"]=="opening" for w in warnings))
        s["kelir"].pop("direction_v2")
        self.assertEqual(cinematic_review.opening_findings(BASE,[s],settings(BASE)),[])

    def test_title_black_start_is_not_attributed_to_previous_shot(self):
        from core.quality_control import black_frame_shots
        a={"id":"SH001","start":0,"frames":49,"layout":"routine","transition":"hard_cut"}
        title={"id":"SH002","start":49/30,"frames":47,"layout":"title","transition":"hard_cut"}
        self.assertEqual(black_frame_shots([a,title],[1.633333],30),[])
        self.assertEqual(black_frame_shots([a,title],[1.600000],30),["SH001"])

    def test_legacy_kelir_output_is_unchanged_by_absent_contract(self):
        s=dict(load(BASE/"shots.json")[1])
        a=self.stage(s).frame(1.)
        b=self.stage(dict(s)).frame(1.)
        self.assertEqual(a.tobytes(),b.tobytes())

    def test_real_mux_compositing_tracks(self):
        s=self.shot()
        st=self.stage(s)
        self.assertNotEqual(st.camera(0),st.camera(3))
        self.assertLess(st.camera(3)[0],st.camera(0)[0])
        self.assertAlmostEqual(st.camera(3)[2],.72)
        self.assertEqual(st.frame(1).size,(180,320))
        self.assertNotEqual(st.frame(1).tobytes(),st.frame(2).tobytes())

    def test_independent_arms_and_planted_world_foot(self):
        x=[]
        joints=[]
        for dist in (.04,.13):
            p=cinematic.weighted_pose({"head":14,"arm":[30,60]},0,0,"adult",
                        action="walk",grounded=True,distance_units=dist)
            j=skeleton(p,"adult")
            x.append(dist+j["legs"][0][1][0])
            joints.append(j)
            self.assertEqual(p["head"],14)
            self.assertEqual(p["arms"][0],(30,60))
            self.assertAlmostEqual(j["legs"][0][1][1],.035)
        self.assertAlmostEqual(*x)
        self.assertNotEqual(joints[0]["legs"][1],joints[1]["legs"][1])

    def test_roll_maps_picture_and_does_not_change_world_camera(self):
        s=self.shot()
        a=self.stage(s)
        s["kelir"]["direction_v2"]["camera"]["roll"]=9
        b=self.stage(s)
        self.assertEqual(a.camera(1),b.camera(1))
        self.assertNotEqual(b.rolled(1,40,60),(40,60))
        self.assertNotEqual(a.frame(1).tobytes(),b.frame(1).tobytes())
        self.assertEqual(b.frame(1).size,(180,320))

    def test_gesture_changes_arm_not_planted_foot(self):
        plain=cinematic.weighted_pose({},.5,0,"adult",action="walk",grounded=True,distance_units=.04)
        wave=cinematic.weighted_pose({"gesture":{"id":"wave","start":0,"end":1}},.5,0,
                                    "adult",action="walk",grounded=True,distance_units=.04)
        self.assertNotEqual(plain["arms"],wave["arms"])
        self.assertEqual(plain["legs"],wave["legs"])
        self.assertAlmostEqual(cinematic.integral([[0,1],[2,0]],2),1.)

    def test_ground_shadow_and_rain_reach_renderer(self):
        s=self.shot()
        s["kelir"]["porch"]={"x":.5}
        original=self.stage(s).frame(1)
        s["kelir"]["direction_v2"]["environment"]={"shadow":1,"rain":1}
        directed=self.stage(s).frame(1)
        self.assertNotEqual(original.tobytes(),directed.tobytes())
        self.assertEqual(directed.tobytes(),self.stage(s).frame(1).tobytes())

    def test_object_wipe_uses_a_real_frame_and_prop(self):
        from PIL import Image
        s=self.shot()
        s["kelir"]["direction_v2"]["edit"]={"kind":"object_wipe","prop":"LOG","seconds":1}
        s["kelir"]["props"]=[{"id":"LOG","kind":"log","x":[[0,.3],[1,.77]]}]
        st=self.stage(s)
        self.assertEqual(st.direction["edit"]["kind"],"object_wipe")
        prev=Image.new("RGB",st.size,(255,230,50))
        st._incoming=prev
        partial=st.frame(.5)
        self.assertNotEqual(partial.tobytes(),prev.tobytes())
        self.assertTrue(np.any(np.all(np.asarray(partial)==[255,230,50],axis=-1)))
        self.assertFalse(np.any(np.all(np.asarray(st.frame(1.5))==[255,230,50],axis=-1)))

    def portal_shot(self):
        s=self.shot()
        s["kelir"]["direction_v2"]["actors"]["RASIMIN"].update(
            hand_prop="PINTU", hand_weight=1., through_door=1.8)
        s["kelir"]["props"]=[dict(id="PINTU",kind="door",x=.61,w=.075,h=.411,
                                 open=[[0,0],[1,0],[1.8,1]])]
        s["kelir"]["set"]="village"
        s["kelir"]["porch"]={"portal":"PINTU"}
        s["kelir"]["actors"][0]["x"]=[[0,.515],[1.8,.575],[3,.68]]
        return s

    def test_portal_fixed_hinge_and_handle_share_leaf_projection(self):
        s=self.portal_shot()
        st=self.stage(s)
        shut, mid, opened=(st.portal_geometry(t) for t in (.7,1.4,2))
        for geom in (shut,mid,opened):
            self.assertEqual(shut["leaf"][0],geom["leaf"][0])
            self.assertEqual(shut["leaf"][3],geom["leaf"][3])
            self.assertLess(geom["leaf"][1][0],geom["handle"][0])
            self.assertLess(geom["handle"][0],geom["right"])
        self.assertEqual(shut["leaf"][1][0],shut["left"])
        self.assertGreater(opened["leaf"][1][0],mid["leaf"][1][0])
        self.assertLess(opened["leaf"][2][1],mid["leaf"][2][1])
        actor=st.scene["actors"][0]
        person=st.by_id[actor["id"]]
        _,sample=st.authored_pose(actor,person,1.4,.33,.55,1)
        aim=sample["desired_hand"]
        self.assertAlmostEqual(.55+aim[0]*sample["world_body"]*st.rect[3]*st.xs/st.rect[2],mid["handle"][0])
        self.assertAlmostEqual(.915-aim[1]*sample["world_body"],mid["handle"][1])

    def test_portal_crossing_is_occluded_by_physical_jamb(self):
        from PIL import Image, ImageDraw
        s=self.portal_shot()
        st=self.stage(s)
        use=st.actors
        _,_,w,h=st.rect
        before=Image.new("RGBA",(w,h)); inside=before.copy(); exterior=before.copy()
        use(before,1.75); use(inside,1.85,interior=True); use(exterior,1.85)
        self.assertTrue(before.getbbox())
        self.assertTrue(inside.getbbox())
        self.assertIsNone(exterior.getbbox())
        def witness(canvas, t, interior=False):
            if interior:
                ImageDraw.Draw(canvas).rectangle((0,0,w,h),fill=(255,0,255,255))
        st.actors=witness
        painted=Image.new("RGBA",(w,h))
        st.draw_portal(painted,2)
        portal=st.portal_geometry(2)
        x1,y1=st.to_screen(2,portal["left"],portal["top"])
        x2,y2=st.to_screen(2,portal["right"],portal["ground"])
        yy,xx=np.where(np.all(np.asarray(painted)==[255,0,255,255],axis=-1))
        self.assertGreater(len(xx),0)
        self.assertTrue(np.all((x1<=xx)&(xx<=x2)&(y1<=yy)&(yy<=y2)))

    def test_portal_rejects_unattached_crossing_and_animated_hinge(self):
        s=self.portal_shot()
        s["kelir"]["porch"]={}
        with self.assertRaisesRegex(ValueError,"through_door needs a porch.portal"):
            cinematic.check(s)
        s=self.portal_shot()
        s["kelir"]["props"][0]["x"]=[[0,.61],[1,.7]]
        s["kelir"].pop("direction_v2")
        with self.assertRaisesRegex(ValueError,"needs fixed x"):
            cinematic.check(s)

    def test_distance_counts_reversal(self):
        path=[[0,.2],[1,.5],[2,.2]]
        self.assertAlmostEqual(cinematic.distance(path,0,"linear"),0.)
        self.assertAlmostEqual(cinematic.distance(path,1.5,"linear"),.45)
        self.assertAlmostEqual(cinematic.distance(path,2,"linear"),.6)

    def test_bad_nested_track_rejected(self):
        s=self.shot()
        s["kelir"]["direction_v2"]["camera"]["zoom"]=[[0,1],[0,2]]
        with self.assertRaisesRegex(ValueError,"keyframe times"):
            cinematic.check(s)
        s=self.shot()
        s["kelir"]["direction_v2"]["actors"]["MISSING"]={}
        with self.assertRaisesRegex(ValueError,"unknown actor"):
            cinematic.check(s)

    def test_authored_event_sfx_hits_and_ducks_only_bed(self):
        from core.audio_engine import sound_layer, sound_time
        s=self.shot()
        self.assertAlmostEqual(sound_time({"shot":s["id"],"event":"ketuk"},{s["id"]:s}),s["start"]+1.2)
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)
            import shutil
            shutil.copyfile(ROOT/"assets/sfx/wood.wav",ep/"cue.wav")
            bed={"file":"cue.wav","gain":.2,"loop":True}
            cue={"file":"cue.wav","shot":s["id"],"event":"ketuk","duck_bed":.8,
                 "length":.4,"fade_in":.01,"fade_out":.01}
            save(ep/"sfx.json",{"bed":[bed],"cues":[cue]})
            a,b=sound_layer(ep,[s],8000)
            save(ep/"sfx.json",{"bed":[bed]})
            normal,_=sound_layer(ep,[s],8000)
            i=round((s["start"]+1.2)*8000)
            self.assertEqual(np.count_nonzero(b[:i]),0)
            self.assertGreater(np.count_nonzero(b[i:i+3200]),0)
            self.assertLess(np.linalg.norm(a[i:i+3200]),np.linalg.norm(normal[i:i+3200]))

    def test_named_sound_pan_exports_distinct_channels(self):
        from core.audio_engine import sound_layer
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)
            shutil.copyfile(ROOT/"assets/sfx/wood.wav",ep/"cue.wav")
            rows=[{"id":"S","start":0.,"duration":2.}]
            save(ep/"sfx.json",{"cues":[{"file":"cue.wav","pan":-1,"time":.2,"length":.4}]})
            _,mix=sound_layer(ep,rows,8000,stereo=True)
            self.assertEqual(mix.shape,(16000,2))
            self.assertGreater(np.linalg.norm(mix[:,0]),0)
            self.assertEqual(np.linalg.norm(mix[:,1]),0)
            self.assertEqual(np.count_nonzero(mix[:1600]),0)

    def test_continuity_flags_reversal_and_prop_change(self):
        a=self.shot()
        b=self.shot()
        a["kelir"]["direction_v2"]["continuity"]={"space":"teras","axis":1,"props":{"door":{"state":"closed"}}}
        b["kelir"]["direction_v2"]["continuity"]={"space":"teras","axis":-1,"props":{"door":{"state":"open"}}}
        notes=cinematic_review.continuity([a,b])
        self.assertTrue(any("camera axis" in x["description"] for x in notes))
        self.assertTrue(any("door state" in x["description"] for x in notes))
        b["kelir"]["direction_v2"]["continuity"]["intentional"]="Arah pandang dibalik saat masuk."
        self.assertFalse(cinematic_review.continuity([a,b]))

    def test_review_flags_a_known_unreachable_hand(self):
        shot=self.shot()
        shot["kelir"]["direction_v2"]["actors"]["RASIMIN"]["hand"]=[1.5,.95]
        stage=self.stage(shot)
        findings,n=cinematic_review.motion_checks(stage,shot,30)
        self.assertGreater(n,10)
        self.assertTrue(any(item["category"]=="contact" for item in findings))

    def test_real_cinematic_review_snapshots(self):
        s=self.shot()
        with tempfile.TemporaryDirectory() as tmp:
            ep=Path(tmp)
            save(ep/"characters.json",load(BASE/"characters.json"))
            r=cinematic_review.write(ep,[s],load(BASE/"project.yaml"))
            self.assertEqual(r["shots"][0]["events"]["ketuk"],1.2)
            self.assertEqual(len(list((ep/"cinematic_review").glob("*.jpg"))),3)
