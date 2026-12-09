"""Scale uses the photographed geometry, never a screen percentage as metres."""
from copy import deepcopy
from unittest import TestCase

from core.authored_world import check as check_world
from core.metric_scale import Reference, span
from core.perspective_stage import Camera, Perspective, check
from core.vehicle_stage import Vehicle


def panel(kind, points, ident="door"):
    return dict(id=ident,kind="surface",material="metal",scale_kind=kind,points=points)


def door(depth=8.2,height=2.1):
    return panel("doorway", [[1.7,0.,depth],[.78,0.,depth],[.78,height,depth],[1.7,height,depth]])


def setup(cast_height=1.7,built=None,kind="bicycle",cam=None):
    known=check_world(dict(worlds=dict(gate=dict(name="Independent scale scene",objects=built or [door()]))))
    q=dict(id="Q",location="authored",start=0.,duration=2.,frames=60,characters=["R","S"],shot_type="wide",
        kelir={"perspective":dict(world=dict(preset="authored",id="gate"),
              camera=cam or dict(position=[0.,0.],aim=[0.,8.],fov=55),
              actors=[dict(id="S",motion="stand",heading=0,path=[[0,[-1.26,8.2]]])],
              vehicles=[dict(id="V",kind=kind,heading=90, rider="R",path=[[0,[-.70,8.2]]])])})
    cast=[dict(id="R",kind="human",design={"height_m":cast_height},build="tall"),
          dict(id="S",kind="human",design={"height_m":cast_height},build="tall")]
    check(q,{"R","S"},known)
    return q,cast,known


class MetricScaleTest(TestCase):
    def test_same_depth_house_standing_and_both_ridden_rigs_keep_real_ratios(self):
        for name,diameter in (("bicycle",.67),("motorbike",.54)):
            q,people,known=setup(kind=name)
            p=Perspective(q,people,(1080,1920),known)
            self.assertEqual(p.actor_screen_metres(p.actors[0][0]),1.7)
            data=p.summary(q,{"fps":30})["metric_scale"]
            self.assertEqual(data["notes"],[])
            for row in data["samples"]:
                ref=row["same_depth_cue"]
                self.assertAlmostEqual(ref["depth_ratio"],1.,places=3)
                self.assertAlmostEqual(row["screen_height"]/ref["screen_height"],row["metres"]/2.1,places=2)
                if row["id"]=="V":
                    front=row["front_tire"]
                    self.assertAlmostEqual(front["metres"],diameter)
                    self.assertAlmostEqual(front["screen_height"]/ref["screen_height"],diameter/2.1,places=2)
            for eye,aim in (([0,0],[0,8]),([8,0],[0,8]),([-4,13],[0,8])):
                cam=Camera(dict(position=eye,aim=aim,fov=60),(1080,1920),0)
                rig=p.vehicles[0]
                g=rig.geometry(0)
                for wheel in (g["point"],g["wheel"]):
                    ys=[v[1] for shape in rig.tire_faces(wheel) for v in shape]
                    self.assertAlmostEqual(min(ys),0.)
                    self.assertAlmostEqual(max(ys),diameter)
                    # Actual world-coordinate top and ground projected by the same lens.
                    measured=span(cam,wheel(0,0,0),wheel(0,diameter,0))
                    self.assertIsNotNone(measured)
                    self.assertAlmostEqual(measured["screen_height"]*cam.h*measured["depth"]/cam.f,
                                           diameter,places=5)
                    self.assertEqual(g["joints"]["hip"],g["seat"])

    def test_foreground_vs_far_door_flag_not_illegal_size_or_mechanically_shrunk(self):
        q,people,known=setup(built=[door(28)])
        p=Perspective(q,people,(1080,1920),known)
        data=p.summary(q,{"fps":30})["metric_scale"]
        self.assertTrue(any("dwarfs" in n for n in data["notes"]))
        self.assertTrue(all("same_depth_cue" not in row and row["distant_cue"]["depth_ratio"]>3
                            for row in data["samples"]))
        q["shot_type"]="close_up"
        self.assertFalse(Perspective(q,people,(1080,1920),known).summary(q,{"fps":30})["metric_scale"]["notes"])
        q["shot_type"]="wide"
        q["kelir"]["perspective"]["scale_reason"]="Subject foreground close-up with the abandoned house deliberately distant."
        check(q,{"R","S"},known)
        intended=Perspective(q,people,(1080,1920),known).summary(q,{"fps":30})["metric_scale"]
        self.assertEqual(data["samples"],intended["samples"])
        self.assertFalse(intended["notes"])

    def test_module_cue_transforms_with_real_panel_and_bad_house_size_is_reported(self):
        inc=dict(id="rotated",kind="module",name="entry",at=[1.0,9.],yaw=90,scale=.52)
        known=check_world(dict(modules=dict(entry=[door(0)]),
            worlds=dict(gate=dict(name="Scale walls",objects=[inc]))))
        q,people,_=setup(cam=dict(position=[-5,6.],aim=[0,8.],fov=65))
        p=Perspective(q,people,(1080,1920),known)
        ref=p.dressing.scale_refs[0]
        self.assertEqual(ref.name,"rotated/door")
        self.assertAlmostEqual(ref.floor[0],1.)
        self.assertAlmostEqual(ref.metres,2.1*.52)
        self.assertAlmostEqual(ref.normal[0],-1.)
        self.assertTrue(any("unusual real-world doorway" in n for n in p.summary(q,{"fps":30})["metric_scale"]["notes"]))
        bad=deepcopy(known["modules"]["entry"][0])
        bad["points"][-1][1]=1.55
        with self.assertRaisesRegex(ValueError,"four-corner"):
            check_world(dict(worlds=dict(gate=dict(name="No false geometry",objects=[bad]))))

    def test_legacy_build_factors_apply_once_to_a_rider_and_never_to_authored_height(self):
        q,_,_=setup()
        raw=q["kelir"]["perspective"]["vehicles"][0]
        old=dict(id="R",kind="human",build="tall")
        authored=dict(old,design={"height_m":1.68})
        self.assertAlmostEqual(Vehicle(raw,old).geometry(0)["joints"]["height"],1.66*1.1)
        self.assertAlmostEqual(Vehicle(raw,authored).geometry(0)["joints"]["height"],1.68)
        with self.assertRaisesRegex(ValueError,"limb reach"):
            Vehicle(raw,dict(old,build="kid"))

    def test_foreground_wide_checks_do_not_turn_into_world_scale(self):
        cam=Camera(dict(position=[0,0],aim=[0,10],fov=55),(1080,1920),0)
        panel=Reference("door","doorway",(1,0,5),(1,2.1,5),(0,-1),.92)
        data=panel.project(cam)
        self.assertAlmostEqual(data["screen_height"]*cam.h*data["depth"]/cam.f,2.1)
        reverse=Camera(dict(position=[0,10],aim=[0,2],fov=55),(1080,1920),0)
        self.assertIsNone(panel.project(reverse))
