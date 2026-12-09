import copy
import unittest

import numpy as np

from core import screen_crossing as cross,shadow_screen as sc
from core.common import config
from core.silhouette_rig import P,pose_at,skeleton


SPAN=dict(id="creek_bridge",banks=[.21,.79],deck=.527,landing=.555,
          waterline=.650,approach=.19,state="flow",velocity=.49)
PERSON=dict(id="A",kind="human",build="adult",design=dict(height_m=1.6))
CFG=dict(config("project"),style_preset="kelir_malam",portrait_full_bleed=True)


def side(raw=None,start=0):
    return dict(id="SH002",start=start,duration=4.,frames=120,movement="static",layout="routine",
                characters=["A"],shot_type="wide",
                kelir=dict(screen=dict(metre=.064,grade="lamp",floor=.650,dust=0.,
               crossing=copy.deepcopy(SPAN if raw is None else raw),
               actors=[dict(id="A",x=[[0,-.1],[1.,.085],[2.,.42],[4.,.6]],pose="walk")])))


class BridgeLogicTest(unittest.TestCase):
    def test_refuse_fence_at_waterline_or_broken_landings(self):
        for edits,msg in ((dict(waterline=.574),"recessed channel"),
                         (dict(landing=.629),"abrupt"),
                         (dict(deck=.594,landing=.604,waterline=.650),"open clearance"),
                         (dict(state="dry"),"nonzero")):
            with self.assertRaisesRegex(ValueError,msg):
                sc.check(side(dict(SPAN,**edits)),CFG,[PERSON])
        cross.check({**SPAN,"state":"dry","velocity":0.},.064)

    def test_walk_marks_and_planted_feet_find_actual_support(self):
        stage=sc.Screen(side(),CFG,(180,320),[PERSON])
        a=stage.raw["actors"][0]
        xa,bank,h=stage.actor_mark(a,0)
        xb,slope,_=stage.actor_mark(a,1)
        xc,deck,_=stage.actor_mark(a,2)
        self.assertGreater(xc,xb)
        self.assertEqual(bank,SPAN["landing"])
        self.assertTrue(deck<slope<bank)
        self.assertEqual(deck,SPAN["deck"])
        self.assertAlmostEqual(cross.support(SPAN,.98),SPAN["landing"])
        pose=pose_at("walk",1.,1.3)
        feet=stage.crossing_feet(PERSON,pose,xb,1,h)
        actual=skeleton(pose,PERSON["build"],PERSON["design"])["legs"]
        for (fx,fy),(_,(_,ankle)) in zip(feet,actual):
            floor=stage.ground_at(xb+fx*h*320/180)
            self.assertAlmostEqual(slope-fy*h,floor-max(0.,ankle-P["ankle"])*h)
        self.assertGreater(stage.summary()["crossing"]["clearance_m"],1.6)

    def test_opacity_and_stream_motion_distinguish_the_channel_from_the_deck(self):
        a=cross.Crossing(SPAN,(180,320),sc.palettes()["lamp"],101,0)
        b=cross.Crossing(SPAN,(180,320),sc.palettes()["lamp"],101,4)
        surface,foreground=a.paint(.8,0)
        aa=np.asarray(surface)
        self.assertGreater(np.abs(aa[216,62,:3].astype(int)-aa[198,10,:3].astype(int)).sum(),15)
        # An opaque rail at deck-.053 can occlude feet/clothes drawn behind it.
        self.assertGreater(np.asarray(foreground)[round((SPAN["deck"]-.053)*320),63,3],230)
        self.assertFalse(np.array_equal(aa[210:235],np.asarray(a.paint(2.0,0)[0])[210:235]))
        self.assertEqual(a.paint(4,0)[0].tobytes(),b.paint(0,0)[0].tobytes())
        still=cross.Crossing(dict(SPAN,state="still",velocity=0.),(180,320),sc.palettes()["lamp"],101,0)
        self.assertEqual(still.paint(.8,0)[0].tobytes(),still.paint(2.,0)[0].tobytes())

    def test_named_crossing_continuity_detects_changed_bank_or_flow(self):
        a=side(); b=side(start=4)
        self.assertIsNone(cross.cut_issue(a,b))
        b["kelir"]["screen"]["crossing"]["waterline"]+=.02
        self.assertIn("waterline",cross.cut_issue(a,b))
        b["kelir"]["screen"]["crossing"]["reason"]="The flood has risen overnight."
        self.assertIsNone(cross.cut_issue(a,b))

    def test_pointing_is_a_real_downward_target_not_generic_arm_motion(self):
        s=side()
        r=s["kelir"]["screen"]; del r["crossing"]
        r["forms"]=[dict(id="target",kind="ellipse",points=[[.79,.60],[.83,.64]])]
        r["actors"]=[dict(id="A",x=.47,pose="point",point_at="target")]
        stage=sc.Screen(s,CFG,(180,320),[PERSON]);a=r["actors"][0]
        x,y,b=stage.actor_mark(a,2)
        pose=stage.aimed_pose(a,PERSON,2,0,x,y,b*320,0,1)
        j=skeleton(pose,PERSON["build"],PERSON["design"])
        sx,sy=j["shoulder"];wx,wy=j["arms"][0][1]
        self.assertGreater(wx,sx)
        self.assertLess(wy,sy)
        a["point_at"]="missing"
        with self.assertRaisesRegex(ValueError,"named on-screen form"):
            sc.check(s,CFG,[PERSON])


if __name__=="__main__":
    unittest.main()
