"""Opt-in Kelir ground-space blocking. Flat silhouettes, real shared projection."""
from bisect import bisect_right
from functools import lru_cache
from math import atan2, cos, floor, hypot, isfinite, pi, radians, sin, tan

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import authored_world, cinematic, easing, environment_world, kelir_look, metric_scale, pov_stage, spirit_stage, vehicle_stage, weather_stage
from .common import config
from .silhouette_rig import BUILDS, carry_index, figure_image, pose_at

NEAR=.40
VIEWS={"auto","front","profile","rear"}
MOVES={"stand","walk","run","hop","drift"}


@lru_cache(maxsize=1)
def presets():
    return config("perspective_sets")


def setting_evidence(quote):
    return cinematic.match_places(quote,{key:spec.get("evidence",()) for key,spec in presets().items()})


def resolve(world):
    if world["preset"]!="auto":
        return world["preset"]
    matches=setting_evidence(world.get("quote",""))
    if len(matches)!=1:
        raise ValueError("world preset auto needs one unambiguous catalog place in the exact narration quote")
    return matches[0]


def authored_spec(world, definitions):
    key=world.get("id")
    spec=(definitions or {}).get("worlds",{}).get(key)
    if spec is None:
        raise ValueError("authored world needs an id defined in this episode's worlds.yaml")
    return spec


def authored(shot):
    return shot.get("kelir",{}).get("perspective",{}).get("world",{}).get("preset")=="authored"


def dressing_signature(world):
    preset=resolve(world)
    if preset=="authored":
        return dict(preset=preset,id=world.get("id"))
    spec=presets()[preset]
    base = {k:world.get(k,spec.get(k,d)) for k,d in
            (("seed",None),("density",1.),("haze",1.),("palette",None))}
    return {"preset":preset,**base}


def signature_files():
    from .common import ROOT
    return [ROOT/"core/perspective_stage.py",ROOT/"core/environment_world.py",ROOT/"core/kelir_look.py",ROOT/"core/pov_stage.py",ROOT/"core/spirit_stage.py",ROOT/"core/room_shell.py",ROOT/"core/vehicle_stage.py",ROOT/"core/weather_stage.py",
            ROOT/"configs/vehicle_rigs.yaml",
            ROOT/"configs/perspective_sets.yaml",ROOT/"configs/kelir_look.yaml"]


def continuity(before, after):
    """Compare shared ground marks across a cut, independent of framing."""
    a=before.get("kelir",{}).get("perspective")
    b=after.get("kelir",{}).get("perspective")
    if not a or not b or b.get("cut_reason"):
        return []
    wa,wb=a["world"],b["world"]
    if "id" in wa or "id" in wb:
        same=wa.get("id")==wb.get("id")
    else:
        same=before["location"]==after["location"] and resolve(wa)==resolve(wb)
    if not same:
        return []
    issues=[]
    if dressing_signature(wa)!=dressing_signature(wb) or {p["id"]:p for p in wa.get("landmarks",[])} != {
            p["id"]:p for p in wb.get("landmarks",[])}:
        issues.append("A named location changed recipe/dressing or a landmark changed across the cut")
    old_props={p["id"]:p for p in wa.get("evidence",[])}
    new_props={p["id"]:p for p in wb.get("evidence",[])}
    for key in old_props.keys()-new_props.keys():
        issues.append(f"{key} disappears from the physical set across the cut")
    for p in new_props.values():
        q=old_props.get(p["id"])
        if q and any(p.get(key)!=q.get(key) for key in ("at","size","heading","pitch","kind")):
            issues.append(f"{p['id']} physically jumps across the cut")
    old_vehicle={v["id"]:v for v in a.get("vehicles",[])}
    for v in b.get("vehicles",[]):
        old_v=old_vehicle.get(v["id"])
        if not old_v:
            continue
        x,z=old_v["path"][-1][1]
        u,w=v["path"][0][1]
        if hypot(x-u,z-w)>.42 or old_v.get("rider")!=v.get("rider") or old_v["kind"]!=v["kind"]:
            issues.append(f"{v['id']} jumps or changes rider/type across the cut")
    old={p["id"]:p for p in a.get("actors",[])}
    for p in b.get("actors",[]):
        q=old.get(p["id"])
        if not q:
            continue
        x,z=q["path"][-1][1]
        nx,nz=p["path"][0][1]
        if hypot(nx-x,nz-z)>.50:
            issues.append(f"{p['id']} jumps ground marks across the cut")
        if q.get("bucket")!=p.get("bucket"):
            issues.append(f"{p['id']} changes their bucket hand across the cut")
    return issues


def _number(v, a, b):
    return type(v) in (int,float) and isfinite(v) and a<=v<=b


def _vec(v):
    return isinstance(v,list) and len(v)==2 and all(_number(i,-80,80) for i in v)


def _keys(v,duration):
    return (isinstance(v,list) and bool(v) and all(isinstance(row,list) and
            len(row)==2 and _number(row[0],0,duration+.001) and _vec(row[1]) for row in v)
            and v[0][0]==0 and all(a[0]<b[0] for a,b in zip(v,v[1:])))


def check(shot, cast_ids=None, definitions=None):
    raw=shot.get("kelir",{}).get("perspective")
    if raw is None:
        return
    def fail(msg):
        raise ValueError(f'{shot["id"]} kelir.perspective: '+msg)
    def keys(obj,allowed,label):
        if not isinstance(obj,dict) or set(obj)-set(allowed):
            fail("invalid "+label)
    keys(raw,("world","camera","actors","cut_reason","look","pov","vehicles","weather","scale_reason"),"fields")
    if "look" in raw:
        try:
            kelir_look.check(raw["look"])
        except ValueError as exc:
            fail(str(exc))
    if "scale_reason" in raw and (not isinstance(raw["scale_reason"],str) or not raw["scale_reason"].strip()):
        fail("scale_reason needs a concrete framing or size explanation")
    if "cut_reason" in raw and (not isinstance(raw["cut_reason"],str) or not raw["cut_reason"].strip()):
        fail("cut_reason needs an explanation")
    world=raw.get("world")
    keys(world,("id","preset","landmarks","quote","override_reason","seed","density","haze","palette","evidence"),"world")
    if "id" in world and (not isinstance(world["id"],str) or not world["id"].strip()):
        fail("world ID must be a non-empty name")
    if not isinstance(world.get("preset"),str) or world["preset"] not in {*presets(),"auto","authored"}:
        fail("unknown world preset")
    for key in ("quote","override_reason"):
        if key in world and (not isinstance(world[key],str) or not world[key].strip()):
            fail(key+" needs text")
    quote=world.get("quote","")
    if quote and quote not in shot.get("narration",""):
        fail("world quote must be an exact excerpt of this shot's narration")
    try:
        preset=resolve(world)
    except ValueError as exc:
        fail(str(exc))
    controls={"seed","density","haze","palette"}
    if shot["location"]=="authored" and preset!="authored":
        fail("location: authored requires an episode-local world preset")
    if preset=="authored":
        try:
            authored_spec(world,definitions)
        except ValueError as exc:
            fail(str(exc))
        if shot["location"]!="authored" or world.keys() & controls:
            fail("authored worlds need location: authored; set the materials/seed in worlds.yaml")
    else:
        spec=presets()[preset]
        if spec["kind"] not in environment_world.KINDS | {"paddy","bamboo"}:
            fail("world recipe has no supported drawing generator")
        evidence=setting_evidence(quote)
        mismatch=(evidence and evidence!=[preset]
                  or "locations" in spec and shot["location"] not in spec["locations"])
        if mismatch and not world.get("override_reason"):
            fail("world recipe disagrees with location or narration; stage the matching place or give override_reason")
        if world.keys() & controls and spec["kind"] not in environment_world.KINDS:
            fail("dressing controls require a composed world recipe")
        if "seed" in world and (type(world["seed"]) is not int or not 0<=world["seed"]<=2**31-1):
            fail("seed must be an integer between 0 and 2147483647")
        for name,lo,hi in (("density",.60,1.40),("haze",.55,1.70)):
            if name in world and not _number(world[name],lo,hi):
                fail(name+" out of bounds")
        if "palette" in world and (not isinstance(world["palette"],str) or world["palette"] not in environment_world.PALETTES):
            fail("unknown world palette")
    props=world.get("landmarks",[])
    if not isinstance(props,list):
        fail("landmarks must be a list")
    ids=set()
    for p in props:
        keys(p,("id","position","kind"),"landmark")
        if not isinstance(p.get("id"),str) or not p["id"] or p["id"] in ids:
            fail("landmarks need unique names")
        if p.get("kind") not in ("stake","lantern") or not _vec(p.get("position")):
            fail("landmark needs stake/lantern and [x,z]")
        ids.add(p["id"])
    pov=raw.get("pov")
    try:
        pov_stage.evidence(world.get("evidence",[]))
        if "pov" in raw:
            pov_stage.check(pov,shot,raw)
    except ValueError as exc:
        fail(str(exc))
    camera=raw.get("camera",{})
    if pov:
        keys(camera,("fov","horizon"),"POV camera lens")
    else:
        keys(camera,("position","aim","eye","fov","horizon","ease"),"camera")
        for name in ("position","aim"):
            if not (_vec(camera.get(name)) or _keys(camera.get(name),shot["duration"])):
                fail("camera "+name+" needs [x,z] or time keys")
        if not _number(camera.get("eye",1.65),.65,4):
            fail("camera eye out of bounds")
        if camera.get("ease","sine") not in easing.EASES:
            fail("unknown camera easing")
        for t in np.linspace(0,shot["duration"],33):
            a=_at(camera["position"],t,camera.get("ease","sine"))
            b=_at(camera["aim"],t,camera.get("ease","sine"))
            if hypot(b[0]-a[0],b[1]-a[1])<.4:
                fail("camera aim and position must stay distinct")
    for name,default,lo,hi in (("fov",43,14 if pov else 24,68),("horizon",.47,.29,.64)):
        if not _number(camera.get(name,default),lo,hi):
            fail("camera "+name+" out of bounds")
    actors=raw.get("actors",[])
    if not isinstance(actors,list):
        fail("actors must be a list")
    present=set()
    for a in actors:
        keys(a,("id","path","motion","height","heading","view","view_at","phase_m","bucket","ease","acting","spirit_motion"),"actor")
        name=a.get("id")
        if (not isinstance(name,str) or name in present or name not in shot["characters"]
            or cast_ids is not None and name not in cast_ids):
            fail("actor must match a unique member of the shot cast")
        present.add(name)
        if not _keys(a.get("path"),shot["duration"]):
            fail("actor path must start at second zero with [x,z] keys")
        if (not isinstance(a.get("motion","stand"),str) or a.get("motion","stand") not in MOVES
          or not isinstance(a.get("view","auto"),str) or a.get("view","auto") not in VIEWS):
            fail("actor needs stand/walk/run/hop/drift and auto/front/profile/rear")
        if (a.get("heading","auto")!="auto" and not _number(a["heading"],-360,360)
            or len(a["path"])==1 and a.get("heading","auto")=="auto"):
            fail("a stationary actor needs a heading in degrees")
        body=GroundPath(a["path"],a.get("ease","sine"))
        if a.get("motion","stand") in ("walk","run") and body.total < .03:
            fail("a walk/run needs an actual ground distance")
        if body.total<.03 and a.get("heading","auto")=="auto":
            fail("a stationary actor needs a heading in degrees")
        if a.get("ease","sine") not in easing.EASES:
            fail("unknown actor easing")
        for key,default,lo,hi in (("height",1.66,.85,2.4),("phase_m",0,-80,80),("view_at",0,0,shot["duration"])):
            if not _number(a.get(key,default),lo,hi):
                fail("actor "+key+" out of bounds")
        if a.get("bucket") not in (None,"left","right"):
            fail("bucket must name the actor's left or right hand")
        if "acting" in a:
            acting=a["acting"]
            keys(acting,("preset","ease","head","lean","arm","far_arm","gesture"),"metric acting tracks")
            proxy={**shot,"characters":[name],"kelir":{"direction_v2":{"actors":{name:acting}}}}
            try:
                cinematic.check(proxy,cast_ids)
            except ValueError as exc:
                fail(str(exc))
    try:
        present=vehicle_stage.check(raw.get("vehicles",[]),shot,cast_ids,present)
        if "weather" in raw:
            weather_stage.check(raw["weather"],shot["duration"])
    except ValueError as exc:
        fail(str(exc))
    if set(shot["characters"])!=present:
        fail("all visible cast need metric actor or rider marks in perspective mode")
    if pov and pov.get("viewer") and pov["viewer"] not in {a["id"] for a in actors}:
        fail("eye POV needs a ground actor; cut to a still eye mark when the rider parks")


def _at(v,t,ease="sine"):
    return tuple(cinematic.sample(v,t,ease))


class GroundPath:
    """Arc length is independent of the camera and of keyframe spacing."""
    def __init__(self, keys, ease="linear"):
        self.times=[t for t,_ in keys]
        self.points=[tuple(p) for _,p in keys]
        self.s=[0.]
        self.ease=ease
        for a,b in zip(self.points,self.points[1:]):
            self.s.append(self.s[-1]+hypot(b[0]-a[0],b[1]-a[1]))
        self.total=self.s[-1]

    def distance(self,t):
        return float(cinematic.sample([[a,b] for a,b in zip(self.times,self.s)],t,self.ease))

    def point(self,d):
        if self.total==0:
            return self.points[0],(0.,1.)
        index=max(0,min(len(self.s)-2,bisect_right(self.s,d)-1))
        if self.s[index+1]-self.s[index]<1e-7:
            index=next(i for i in reversed(range(len(self.s)-1)) if self.s[i+1]>self.s[i])
        a,b=self.points[index:index+2]
        length=self.s[index+1]-self.s[index]
        vx,vz=(b[0]-a[0])/length,(b[1]-a[1])/length
        f=d-self.s[index]
        return ((a[0]+vx*f,a[1]+vz*f),(vx,vz))


class Camera:
    """Upright square-pixel pinhole projection with a shared ground plane."""
    def __init__(self,raw,size,t,*,pitch=0.,near=NEAR):
        self.w,self.h=size
        ease=raw.get("ease","sine")
        self.x,self.z=_at(raw["position"],t,ease)
        ax,az=_at(raw["aim"],t,ease)
        delta=hypot(ax-self.x,az-self.z)
        self.s,self.c=(ax-self.x)/delta,(az-self.z)/delta
        self.eye=raw.get("eye",1.65)
        self.pitch,self.near=pitch,near
        self.pc,self.ps=cos(pitch),sin(pitch)
        self.horizon=self.h*raw.get("horizon",.47)
        self.f=self.w*.5/tan(radians(raw.get("fov",43))/2)

    def local(self,point):
        x,y,z=point
        dx,dz=x-self.x,z-self.z
        lateral,depth=dx*self.c-dz*self.s,dx*self.s+dz*self.c
        if not self.pitch:
            return lateral,y,depth
        up=y-self.eye
        return lateral,self.eye+up*self.pc-depth*self.ps,depth*self.pc+up*self.ps

    def pixels(self,point):
        x,y,z=point
        return self.w*.5+self.f*x/z,self.horizon+self.f*(self.eye-y)/z

    def project(self,point):
        local=self.local(point)
        return (*self.pixels(local),local[2]) if local[2]>=self.near else None

    def polygon(self,points):
        return self.clip_local([self.local(p) for p in points])

    def clip_local(self,src):
        dest=[]
        for a,b in zip(src[-1:]+src[:-1],src):
            ia,ib=a[2]>=self.near,b[2]>=self.near
            if ia!=ib:
                p=(self.near-a[2])/(b[2]-a[2])
                dest.append((a[0]+(b[0]-a[0])*p,a[1]+(b[1]-a[1])*p,self.near))
            if ib:
                dest.append(b)
        return [self.pixels(p) for p in dest]

    def facing(self,actor,heading):
        x,z=actor
        hx,hz=heading
        vx,vz=self.x-x,self.z-z
        n=hypot(vx,vz)
        dot=(vx*hx+vz*hz)/max(1e-8,n)
        view="front" if dot>=.70 else "rear" if dot<=-.70 else "profile"
        sign=1 if hx*self.c-hz*self.s>=0 else -1
        return view,sign


def _mix(a,b,k):
    return tuple(round(x+(y-x)*k) for x,y in zip(a,b))


class Perspective:
    def __init__(self,shot,people,size,definitions=None):
        self.raw=shot["kelir"]["perspective"]
        self.size=size
        self.people={p["id"]:p for p in people}
        self.world=self.raw["world"]
        self.preset=resolve(self.world)
        self.original=None
        if self.preset=="authored":
            self.original=authored_spec(self.world,definitions)
            self.dressing=authored_world.AuthoredWorld(self.original,definitions.get("modules",{}))
            self.set=dict(kind="authored",start_z=0,end_z=0,path_half_width=1,
                          fog_distance=self.original.get("fog_distance",27))
        else:
            self.set=presets()[self.preset]
            self.dressing=(environment_world.World(self.set,self.world)
                           if self.set["kind"] in environment_world.KINDS else None)
        self.look=(kelir_look.Look(self.raw.get("look"),self.dressing.palette if self.dressing else None)
                   if self.dressing or "look" in self.raw else None)
        self.evidence={p["id"]:p for p in self.world.get("evidence",[])}
        self.room=getattr(self.dressing,"room",None)
        weather=self.raw.get("weather")
        self.weather=(weather_stage.Weather(weather,shot.get("start",0.),shot.get("_weather_phase"))
                      if weather else None)
        self.vehicles=[]
        for v in self.raw.get("vehicles",[]):
            try:
                self.vehicles.append(vehicle_stage.Vehicle(v,self.people.get(v.get("rider"))))
            except ValueError as exc:
                raise ValueError(f'{shot["id"]} {v["id"]}: {exc}') from exc
        if self.room and (self.vehicles or weather and any(weather.get(k) for k in ("rain","fog","flash"))):
            raise ValueError(f'{shot["id"]}: vehicle/rain/fog/lightning track is exterior; use a separately lit enclosure')

        if self.room:
            for prop in self.evidence.values():
                if any(not self.room.point_inside(*q) for q in pov_stage.corners(prop)[0]):
                    raise ValueError(f'{shot["id"]}: {prop["id"]} leaves its enclosure')

        self.pov=self.raw.get("pov")
        self.viewer=self.pov.get("viewer") if self.pov else None
        self.paths={a["id"]:(a,GroundPath(a["path"],a.get("ease","sine")))
                    for a in self.raw.get("actors",[])}
        self.actors=[]
        self.plates={}
        for name,(actor,path) in self.paths.items():
            try:
                spirit_stage.check_actor(actor,self.people[name],shot["duration"],path)
            except ValueError as exc:
                raise ValueError(f'{shot["id"]} {name}: {exc}') from exc

        if self.room:
            for actor,path in self.paths.values():
                if any(not self.room.point_inside(x,0,z) for x,z in path.points):
                    raise ValueError(f'{shot["id"]}: {actor["id"]} leaves its enclosure')
        if self.pov or self.room:
            try:
                for t in np.linspace(0,shot["duration"],17):
                    self.camera(t)
            except ValueError as exc:
                raise ValueError(f'{shot["id"]} kelir.perspective: {exc}') from exc
        for actor,p in self.paths.values():
            if actor["id"]==self.viewer:
                continue  # the lens now occupies this actor's eyes
            t=actor.get("view_at",min(.25,shot["duration"]/2))
            point,h=self.position(actor,p,t)
            automatic,sign=self.camera(t).facing(point,h)
            view=automatic if actor.get("view","auto")=="auto" else actor["view"]
            self.actors.append((actor,p,view,sign))

    def actor_height(self,a):
        person=self.people[a["id"]]
        default=person.get("spirit",{}).get("height_m",person.get("design",{}).get("height_m",1.66))
        return a.get("height",default)

    def actor_screen_metres(self,a):
        person=self.people[a["id"]]
        # Only legacy silhouettes have a secondary build-size multiplier;
        # authored metric heights are never re-scaled by build.
        factor=1. if person.get("design") else BUILDS.get(person.get("build","adult"),BUILDS["adult"])["height"]
        return self.actor_height(a)*factor

    def camera(self,t):
        if not self.pov:
            return self.inside(Camera(self.raw["camera"],self.size,t))
        if self.viewer:
            a,p=self.paths[self.viewer]
            x,z=self.position(a,p,t)[0]
            origin=(x,self.pov.get("eye",self.actor_height(a)*.937),z)
        else:
            origin=self.pov["eye_point"]
        target=self.pov["target"]
        if isinstance(target,str):
            target=self.evidence[target]["at"]
        x,y,z=origin
        lens={**self.raw.get("camera",{}),"position":[x,z],"aim":[target[0],target[2]],"eye":y}
        return self.inside(Camera(lens,self.size,t,pitch=pov_stage.geometry(origin,target),near=.09))

    def inside(self,cam):
        if self.room:
            self.room.check_camera(cam)
        return cam

    def pov_diagnostics(self,shot,cfg):
        if not self.pov:
            return None
        target=self.pov["target"]
        prop=self.evidence.get(target) if isinstance(target,str) else None
        samples=[]
        for i in (0,shot["frames"]//2,shot["frames"]-1):
            cam=self.camera(i/cfg["fps"])
            row=dict(t=round(i/cfg["fps"],3),eye=[round(v,3) for v in (cam.x,cam.eye,cam.z)])
            view=pov_stage.projection(prop,cam) if prop else None
            if view:
                xy,_,front=view
                x=[u/cam.w for u,_ in xy]
                y=[v/cam.h for _,v in xy]
                row.update(front=front,bounds=[round(v,4) for v in (min(x),min(y),max(x),max(y))])
            samples.append(row)
        return dict(mode=self.pov.get("mode","eye"),viewer=self.viewer,target=target,
                    intent=self.pov["intent"],kind=prop["kind"] if prop else None,
                    minimum_hold=pov_stage.reading_seconds(prop) if prop else 0.,samples=samples)

    @staticmethod
    def position(a,p,t):
        xy,h=p.point(p.distance(t))
        if a.get("heading","auto")!="auto":
            heading=radians(a["heading"])
            h=(sin(heading),cos(heading))
        return xy,h

    def spirit_pose(self,a,p,t):
        if self.people[a["id"]].get("kind") not in spirit_stage.KINDS:
            return None
        v=spirit_stage.state(a,p,t)
        v["xz"]=p.point(v["d"])[0]
        return v

    def sample_actor(self,a,p,t,cam):
        (x,z),h=self.position(a,p,t)
        d=p.distance(t)
        spirit=self.spirit_pose(a,p,t)
        y=0.
        if spirit:
            (x,z),y=spirit["xz"],spirit["y"]
        base=cam.project((x,y,z))
        head=cam.project((x,self.actor_height(a)+y,z))
        if base is None or head is None:
            return None
        if spirit:
            return base,head,[],spirit["d"],1.
        phase=d+a.get("phase_m",0)
        stride=1.55 if a.get("motion")=="run" else 1.22
        foot=[]
        for i,side in enumerate((1,-1)):
            if a.get("motion","stand")=="stand":
                fx,fz,y=x,z,0.
            else:
                # A stance foot retains its world mark until the swing starts.
                phi=phase/stride+i*.5
                u=phi-floor(phi)
                station=(floor(phi)-i*.5)*stride-a.get("phase_m",0)+stride*.25
                if u>.58:
                    u=(u-.58)/.42
                    station+=stride*easing.smoothstep(u)
                    y=(.18 if a["motion"]=="run" else .107)*sin(pi*u)
                else:
                    y=0.
                (fx,fz),_=p.point(station)
            offset=.103*side
            foot.append((fx+h[1]*offset,y,fz-h[0]*offset))
        return base,head,foot,phase,stride

    def summary(self,shot,cfg):
        rows=[]
        for i in (0,shot["frames"]//2,shot["frames"]-1):
            t=i/cfg["fps"]
            cam=self.camera(t)
            for a,p,view,_ in self.actors:
                sample=self.sample_actor(a,p,t,cam)
                if sample is not None:
                    base,head,*_=sample
                    rows.append(dict(actor=a["id"],view=view,t=round(t,3),depth=round(base[2],3),
                        screen_base=[round(base[0]/self.size[0],4),round(base[1]/self.size[1],4)],
                        screen_height=round((base[1]-head[1])/self.size[1],4)))
                    v=self.spirit_pose(a,p,t)
                    if v:
                        rows[-1].update(spirit=self.people[a["id"]]["kind"],lift_m=round(v["y"],3),
                                        visibility=round(v["opacity"],3),contact=v["y"]<.001)

        result=dict(set=self.preset,landmarks=[a["id"] for a in self.world.get("landmarks",[])],samples=rows)
        if self.dressing or self.world.get("quote"):
            result.update(dressing=dressing_signature(self.world),features=self.dressing.features if self.dressing else {},
                          setting_quote=self.world.get("quote"),override_reason=self.world.get("override_reason"))
        if self.original:
            result.update(world_id=self.world["id"],world_name=self.original["name"],pieces=self.dressing.built)
        if self.look:
            result["look"]=self.look.summary()
        if self.pov:
            result["pov"]=self.pov_diagnostics(shot,cfg)
        if self.vehicles:
            result["vehicles"]=[]
            for v in self.vehicles:
                track=[]
                for i in (0,shot["frames"]//2,shot["frames"]-1):
                    t=i/cfg["fps"]
                    g=v.geometry(t)
                    track.append(dict(t=round(t,3),rear_m=round(g["rear_d"],3),front_m=round(g["front_d"],3),
                                     wheel_r=round(g["wheel_r"],3),wheel_f=round(g["wheel_f"],3),
                                     steer=round(g["steer"],3),seat=[round(q,3) for q in g["seat"]]))
                result["vehicles"].append(dict(id=v.raw["id"],kind=v.kind,rider=v.raw.get("rider"),track=track))
        scale=metric_scale.review(self,shot,cfg)
        if scale:
            result["metric_scale"]=scale
        if self.weather:
            ts={0.,shot["duration"]*.5,(shot["frames"]-1)/cfg["fps"]}
            ts|={a["at"]+a.get("duration",.47)*.21 for a in self.weather.raw.get("flash",[])}
            result["weather"]=[self.weather.frame(t).summary() for t in sorted(ts)]
        if self.room:
            result["enclosure"]=dict(walls=4,openings=[p["id"] for p in self.room.openings],
                open_frame_samples=[round(self.room.coverage(self.camera(t)),5)
                  for t in (0.,shot["duration"]*.50,(shot["frames"]-1)/cfg["fps"])])
        return result

    @staticmethod
    def _terrain(cam, style, spec):
        w,h=cam.w,cam.h
        yy,xx=np.mgrid[:h,:w]
        y=(yy-cam.horizon)/h
        x=(xx-w*.50)/w
        vignette=np.clip((x*x*2.5+(y+.04)**2*2.7),0.,1.)
        haze=np.exp(-((y/.25)**2+(x/.65)**2))
        dark=np.array([41,21,15],dtype=np.float32)
        amber=np.array([211,104,48],dtype=np.float32)
        plane=(1-vignette*.40)[...,None]*(dark+haze[...,None]*(amber-dark))
        ground=np.where(y>=0, .72+.22*np.exp(-(y/.16)**2), 1)
        return Image.fromarray(np.uint8(np.clip(plane*ground[...,None],0,255)),mode="RGB")

    def _set_marks(self,cam,style,weather=None):
        w,h=cam.w,cam.h
        slab=[]
        spec=self.set
        kind=spec["kind"]
        start,end=spec["start_z"],spec["end_z"]
        half=spec["path_half_width"]
        fog=spec["fog_distance"]
        tone=(25,13,9)
        dust=(109,53,24)
        def tint(z):
            return _mix(tone,dust,1-np.exp(-max(0,z)/fog))
        def poly(layer, coords, c, material="wood"):
            xy=cam.polygon(coords)
            if len(xy)>=3:
                depth=sum(cam.local(p)[2] for p in coords)/len(coords)
                shaded=self.look.material(c,depth,material,layer==0,fog_distance=fog) if self.look else c
                if weather and (weather.lights or weather.flash):
                    shaded=weather.tint(shaded,tuple(sum(values)/len(coords) for values in zip(*coords)))
                slab.append((layer,depth,xy,shaded))
        # Broken strips on the dirt path establish perspective while keeping edge-to-edge picture.
        for i in range(floor(start),floor(end),2) if self.dressing is None else ():
            for side in (-1,1):
                lo,hi=sorted((side*(half-.03),side*(half+.025)))
                color=(55,27,15) if kind=="bamboo" else (81,47,29)
                poly(0,[(lo,.01,i),(hi,.01,i),(hi,.01,i+2),(lo,.01,i+2)],color)
        if kind=="paddy":
            for i in range(floor(start),floor(end),3):
                for side in (-1,1):
                    lo,hi=sorted((side*(half+.15),side*(half+9)))
                    c=(99,54,32) if i%2 else (112,63,38)
                    poly(0,[(lo,0,i),(hi,0,i),(hi,0,i+2.75),(lo,0,i+2.75)],c)
                    for j in range(18):
                        x=side*(half+.35+j*.45)
                        z=i+.52+j%2*.27
                        poly(1,[(x,0,z),(x+.017,.26,z+.02),(x+.043,0,z+.02)],(57,31,19))
        if kind=="bamboo":
            for i,z in enumerate(np.arange(start,end,spec["spacing"])):
                for side in (-1,1):
                    width=.060+.016*((i+side)%3)
                    height=spec["arch_height"]+(.14*((i+side)%4)-.24)
                    base=spec["stand_off"]+.16*((i+side)%3)
                    bend=.635+(.073*((i+side)%5))
                    rootz=z+.22*side
                    def stem(u):
                        return (side*(base-bend*u**1.06-base*.83*u*u), height*u,rootz+.28*u*u)
                    for j in range(18):
                        u,v=j/18,(j+1)/18
                        x,y,zz=stem(u)
                        ax,ay,az=stem(v)
                        a,b=width*(1-u*.65),width*(1-v*.65)
                        poly(1,[(x-a,y,zz),(x+a,y,zz),(ax+b,ay,az),(ax-b,ay,az)],tint(cam.local((x,y,zz))[2]))
                    for k in range(4):
                        u=.59+k*.095+(.015*(i%3))
                        x,y,zz=stem(u)
                        for j in range(4):
                            dy=.065*j
                            reach=(.31+.12*((i+j)%3))*side*(-1 if k%3 else 1)
                            tip=(x+reach,y-.22-dy,zz+.16*j)
                            poly(1,[(x,y-dy,zz),tip,(x+reach*.48,y-.062-dy,zz+.12)],
                                 tint(cam.local((x,y,zz))[2]+1.2))
        if self.dressing:
            slab.extend(self.dressing.marks(cam,self.look,weather))
            if self.room:
                slab.extend(self.dressing.shell_marks(cam,self.look,weather))
        for p in self.world.get("landmarks",[]):
            x,z=p["position"]
            col=tint(cam.local((x,0,z))[2])
            height=1.24 if p["kind"]=="lantern" else .93
            poly(1,[(x-.055,0,z),(x+.06,0,z),(x+.06,height,z),(x-.055,height,z)],col)
            if p["kind"]=="lantern":
                poly(1,[(x-.145,.86,z),(x+.15,.86,z),(x+.15,1.12,z),(x-.145,1.12,z)],(204,117,52),"light")
        return slab

    def picture(self,t):
        cam=self.camera(t)
        weather=self.weather.frame(t) if self.weather else None
        key=tuple(round(v,5) for v in (cam.x,cam.z,cam.c,cam.s,cam.eye,cam.pitch))
        if weather and (weather.wind or weather.lights or weather.flash):
            key+=(round(t,6),)
        if key not in self.plates:
            if len(self.plates)>=6:
                self.plates.clear()
            image=(self.look.layers(cam)[0] if self.look else self._terrain(cam,None,self.set)).convert("RGBA")
            if self.room:
                # No exposed outdoor pixel can come from a rasterized corner seam.
                rgb=image.convert("RGB")
                backing=Image.new("RGB",self.size,(48,29,19))
                image=Image.composite(rgb,backing,self.room.aperture_mask(cam)).convert("RGBA")
            d=ImageDraw.Draw(image)
            marks=self._set_marks(cam,None,weather)
            for layer,depth,pts,c in sorted(marks,key=lambda x:(x[0],-x[1])):
                if layer<=0:
                    d.polygon(pts,fill=c)
            self.plates[key]=(image,[m for m in marks if m[0]==1])
        plate,marks=self.plates[key]
        image=plate.copy()
        tasks=[(z,0,(pts,c)) for _,z,pts,c in marks]
        d=ImageDraw.Draw(image)
        for a,p,view,sign in self.actors:
            info=self.sample_actor(a,p,t,cam)
            if not info:
                continue
            base,head,feet,phase,stride=info
            sx,sy,depth=base
            ht=sy-head[1]
            if ht<6 or ht>3*cam.h or not -ht<sx<cam.w+ht:
                continue
            person=self.people[a["id"]]
            spirit=self.spirit_pose(a,p,t)
            if spirit:
                if spirit["opacity"]<=.001:
                    continue
                sprite,anchor=spirit_stage.sprite(person,ht,view,sign if view=="profile" else 1,t,spirit)
                gx,gz=spirit["xz"]
                ground=cam.project((gx,0,gz))
                if ground:
                    tx,ty,_=ground
                    radius=max(3,ht*(.11-min(.066,spirit["y"]*.13)))
                    shade=_mix((47,23,14),(29,18,12),1-spirit["opacity"]*.8)
                    d.ellipse((tx-radius,ty-radius*.19,tx+radius,ty+radius*.18),fill=shade)
                tasks.append((depth,1,(sprite,(round(sx-anchor[0]),round(sy-anchor[1])))))
                continue
            hts=ht*(1. if person.get("design") else BUILDS.get(person.get("build","adult"),BUILDS["adult"])["height"])
            facing=sign if view=="profile" else 1
            ank=[]
            for foot in feet:
                xy=cam.project(foot)
                ank.append(((xy[0]-sx)*facing/hts,(sy-xy[1])/hts) if xy else (0.,0.))
            action=a.get("motion","stand")
            phase_rad=2*pi*phase/stride
            pose=(cinematic.weighted_pose(a["acting"],t,phase_rad,person.get("build","adult"),action=action)
                  if a.get("acting") else pose_at(action,t,phase_rad))
            if a.get("bucket"):
                pose["arms"][carry_index(view,a["bucket"],facing)]=(3+6*sin(2*pi*phase/stride),10)
            fill=kelir_look.INK if self.look else _mix((23,15,10),(74,37,21),min(.47,max(0,(depth-5)/26)))
            sprite,anchor=figure_image(person,a.get("motion","stand"),t,ht,facing,
                                        color="#%02x%02x%02x"%fill,
                                        extra={"view":view,"authored_pose":pose,"projected_feet":ank,
                                               "bucket":a.get("bucket"),"no_pattern":True,
                                               "bucket_light":.69 if self.look else 1.})
            radius=max(3,ht*.125)
            for j in (1.,.68,.40):
                r=radius*j
                d.ellipse((sx-r,sy-r*.14,sx+r,sy+r*.16),fill=_mix((46,23,13),(24,14,9),1-j) if self.look else _mix((67,28,15),(38,18,12),1-j))
            tasks.append((depth,1,(sprite,(round(sx-anchor[0]),round(sy-anchor[1])))))
        for prop in self.evidence.values():
            view=pov_stage.projection(prop,cam)
            if view is None:
                continue
            if not view[2]:
                tasks.append((view[1],0,(view[0],(48,31,24))))
                continue
            pasted=pov_stage.warp(prop,view,self.size)
            if pasted is not None:
                tasks.append((view[1],2,pasted))
        for v in self.vehicles:
            tasks.extend(v.marks(cam,t))
        if weather:
            tasks.extend(weather.marks(cam,interior=bool(self.room)))
        for _,kind,item in sorted(tasks,key=lambda x:-x[0]):
            if kind==0:
                d.polygon(item[0],fill=item[1])
            elif kind==3:
                pts,color,width=item
                d.line(pts,fill=color,width=width,joint="curve")
            elif kind==4:
                d.ellipse(item[0],fill=item[1])
            else:
                image.alpha_composite(*item)
        final=self.look.finish(image,cam) if self.look else image.convert("RGB")
        if weather and weather.flash:
            final=Image.blend(final,Image.new("RGB",self.size,(201,169,147)),weather.flash*.086)
        return np.asarray(final)
