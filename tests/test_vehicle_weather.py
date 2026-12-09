import copy
import unittest

import numpy as np

from core import vehicle_stage as v, weather_stage as w
from core.authored_world import AuthoredWorld, check as check_world
from core.environment_world import World
from core.perspective_stage import Camera, Perspective, check, presets


class VehiclesTest(unittest.TestCase):
    def make(self,kind="bicycle"):
        return dict(id="V",kind=kind,rider="R",ends=["roll","roll"],
                    path=[[0,[0.,0.]],[2.,[.25,3.4]],[4.,[1.0,6.76]]])

    def test_odometer_and_real_contacts(self):
        for name in ("bicycle","motorbike"):
            rig=v.Vehicle(self.make(name),dict(id="R",kind="human",design={"height_m":1.69}))
            s=rig.geometry(2.4)
            self.assertAlmostEqual(s["wheel_r"]*rig.radius,s["rear_d"])
            self.assertAlmostEqual(s["wheel_f"]*rig.radius,s["front_d"])
            self.assertAlmostEqual(s["rear"][1],rig.radius)
            self.assertAlmostEqual(s["front"][1],rig.radius)
            self.assertEqual(s["joints"]["hip"],s["seat"])
            for j in range(2):
                self.assertEqual(s["joints"]["arms"][j][-1],s["handle"][j])
                self.assertEqual(s["joints"]["legs"][j][-1],s["feet"][j])
            t=rig.geometry(1.7)
            if name=="bicycle":
                self.assertNotAlmostEqual(s["feet"][0][1],t["feet"][0][1])
            else:
                self.assertEqual(s["feet"][0][1],t["feet"][0][1])

    def test_endpoint_phase_in_two_actual_axes(self):
        old=dict(id="SH1",location="garden",start=0.,duration=4.,
                 kelir={"perspective":{"world":{"preset":"orchard","id":"same"},"vehicles":[self.make()]}})
        new=copy.deepcopy(old)
        new.update(id="SH2",start=4.)
        new["kelir"]["perspective"]["vehicles"][0]["path"]=[[0,[1.,6.76]],[4.,[2.,12.]]]
        v.bind([old,new])
        a=v.Vehicle(old["kelir"]["perspective"]["vehicles"][0])
        b=v.Vehicle(new["kelir"]["perspective"]["vehicles"][0])
        x,y=a.geometry(4.),b.geometry(0.)
        self.assertAlmostEqual(x["wheel_f"],y["wheel_f"])
        self.assertAlmostEqual(x["wheel_r"],y["wheel_r"])
        self.assertAlmostEqual(x["rear"][2],y["rear"][2])
        # With a running turn the front has its own measured path.
        self.assertGreater(abs(x["front_d"]-x["rear_d"]),.004)

    def test_metric_cast_and_three_angles_no_clipped_hubs(self):
        raw=self.make()
        q=dict(id="SH01",location="garden",start=0.,duration=4.,frames=120,characters=["R"],
               kelir={"perspective":{"world":{"preset":"orchard"},"vehicles":[raw],
                    "camera":{"position":[0.,-4.],"aim":[.1,2.]}}})
        check(q,{"R"})
        p=Perspective(q,[dict(id="R",kind="human",design={"height_m":1.69})],(180,320))
        views=[]
        for eye in ([0.,-4.],[-4.,3.],[0.,10.]):
            cam=Camera(dict(position=eye,aim=[.5,3.4]),(180,320),0.)
            g=p.vehicles[0].geometry(2.)
            self.assertIsNotNone(cam.project(g["rear"]))
            self.assertIsNotNone(cam.project(g["front"]))
            views.append([cam.project(g[k])[:2] for k in ("rear","front")])
        self.assertNotEqual(views[0],views[1])
        self.assertNotEqual(views[1],views[2])
        raw["rider"]="OTHER"
        with self.assertRaisesRegex(ValueError,"rider"):
            check(q,{"R"})


class WeatherTest(unittest.TestCase):
    def make(self):
        return dict(id="test",seed=17,wind=dict(direction=87,strength=[[0,.1],[1,.95],[3,.5]]),
                    rain=dict(density=.81),fog=dict(density=.72,drift=.9,height=.65),
                    practicals=[dict(id="L",at=[[0,[1.,1.9,9.]],[3,[2.,2.,9.]]],
                                     intensity=[[0,.0],[2,.95]],kelvin=2700,radius=3.2)],
                    flash=[dict(at=1.,duration=.61,strength=.55,bolt=[.8,25.])])

    def test_wind_roots_fixed_and_seek_order_deterministic(self):
        raw=self.make(); w.check(raw,3.)
        fx=w.Weather(raw,0.)
        wet=fx.frame(1.)
        self.assertEqual(wet.bend((1,.04,9),(1,9,4)),(1,.04,9))
        self.assertGreater(abs(wet.bend((1,4,9),(1,9,4))[0]-1),.15)
        cam=Camera(dict(position=[0,-1],aim=[0,8]),(180,320),0.)
        a=fx.frame(2.21).marks(cam)
        fx.frame(.30).marks(cam)
        b=fx.frame(2.21).marks(cam)
        fingerprint=lambda marks:[(round(z,6),k,repr(obj) if k!=1 else (obj[0].tobytes(),obj[1])) for z,k,obj in marks]
        self.assertEqual(fingerprint(a),fingerprint(b))
        self.assertTrue(any(k==3 for _,k,_ in a))  # rain is a depth-sorted line
        self.assertTrue(any(k==1 for _,k,_ in a))  # practical glows and fog are spatial layers
        self.assertNotEqual([t[0] for t in a if t[1]==3],[t[0] for t in b if t[1]==1])
        self.assertEqual(fx.frame(0).flash,0.)
        self.assertGreater(fx.frame(1.128).flash,.45)
        self.assertEqual(fx.frame(2).flash,0.)

    def test_world_tree_moves_and_authored_module_preserves_root(self):
        built=World(presets()["orchard"],{})
        i,rt=next(iter(built.wind_roots.items()))
        self.assertGreater(len(built.wind_roots),50)
        fx=w.Weather(self.make(),0.).frame(1.)
        cam=Camera(dict(position=[0,-1],aim=[0,8]),(180,320),0.)
        self.assertNotEqual(built.marks(cam),built.marks(cam,weather=fx))
        data=check_world(dict(modules=dict(trees=[dict(id="P",kind="tree",form="round",at=[0.,0.],height=3.)]),
                              worlds=dict(pop=dict(name="Pop",objects=[dict(id="I",kind="module",name="trees",at=[2.,7.],scale=1.2)]))))
        custom=AuthoredWorld(data["worlds"]["pop"],data["modules"])
        x,z,h=next(iter(custom.wind_roots.values()))
        self.assertEqual((x,z),(2.,7.))
        self.assertAlmostEqual(h,3.6)

    def test_wall_occludes_rain_and_fog_behind_it_and_local_light_is_local(self):
        shot=dict(id="Q",location="authored",start=0.,duration=2.,frames=60,characters=[],
                  kelir={"perspective":{"world":{"preset":"authored","id":"outside"},
                         "camera":{"position":[0.,0.],"aim":[0.,9.]}}})
        world=dict(worlds=dict(outside=dict(name="Wall check",objects=[
             dict(id="wall",kind="box",at=[0,3],size=[7.,3.6,.15],material="wall")])))
        known=check_world(world)
        plain=Perspective(shot,[],(180,320),known)
        effect=copy.deepcopy(shot)
        raw=dict(rain=dict(density=1.),fog=dict(density=.8,drift=0.,height=.38))
        effect["kelir"]["perspective"]["weather"]=raw
        stage=Perspective(effect,[],(180,320),known)
        stage.weather.drops=[(0.05,1.6,9.5,6.5,0.,.058)]
        stage.weather.wisps=[(0.,10.,3.4,.27,5)]
        cam=stage.camera(0)
        tasks=stage.weather.frame(0).marks(cam)
        self.assertTrue(any(k==3 and depth>8 for depth,k,_ in tasks))
        self.assertTrue(any(k==1 and depth>8 for depth,k,_ in tasks))
        np.testing.assert_array_equal(plain.picture(0)[140:190,48:131],stage.picture(0)[140:190,48:131])
        shape=(49,31,16)
        light=w.Weather(dict(practicals=[dict(id="L",at=[[0,[0.,1.,3.]],[2,[1.5,1.,3.]]],
                                             intensity=[[0,.02],[2,.96]],kelvin=3100,radius=2.0)]),0.)
        self.assertNotEqual(light.frame(0).lights[0][1],light.frame(2).lights[0][1])
        self.assertNotEqual(light.frame(2).tint(shape,(1.5,1.,3.)),shape)
        self.assertEqual(light.frame(2).tint(shape,(1.5,1.,18.)),shape)

    def test_continuous_fog_wind_and_lightning_gap_across_cuts(self):
        raw=self.make()
        base=dict(start=0.,duration=3.,location="garden",id="SH1",
                  kelir={"perspective":{"world":{"id":"eve","preset":"orchard"},"weather":raw}})
        follow=copy.deepcopy(base)
        follow.update(start=3.,id="SH2")
        follow["kelir"]["perspective"]["weather"]["flash"]=[]
        w.bind([base,follow])
        a=w.Weather(raw,0.,base["_weather_phase"])
        b=w.Weather(follow["kelir"]["perspective"]["weather"],3.,follow["_weather_phase"])
        self.assertEqual(a.airflow(3.),b.airflow(0.))
        self.assertEqual(a.fog_travel(3.),b.fog_travel(0.))
        raw["flash"]=[dict(at=2.54,duration=.45)]
        follow["kelir"]["perspective"]["weather"]["flash"]=[dict(at=.04,duration=.44)]
        with self.assertRaisesRegex(ValueError,"lightning too close"):
            w.bind([base,follow])
