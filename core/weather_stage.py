"""Deterministic scene-clock weather and local practicals for metric Kelir sets."""
from functools import lru_cache
from math import cos, exp, isfinite, pi, radians, sin
import re
from random import Random

import numpy as np
from PIL import Image

from . import cinematic, easing

ID=re.compile(r"[A-Za-z0-9_-]{1,48}\Z")


def number(v,lo,hi):
    return type(v) in (int,float) and isfinite(v) and lo<=v<=hi


def track(value,test,span):
    if isinstance(value,list) and value and isinstance(value[0],list):
        if not all(isinstance(row,list) and len(row)==2 and number(row[0],0,span+.001)
                   and test(row[1]) for row in value):
            return False
        return value[0][0]==0 and all(a[0]<b[0] for a,b in zip(value,value[1:]))
    return test(value)


def check(raw,span):
    if not isinstance(raw,dict) or raw.keys()-{"id","seed","wind","rain","fog","practicals","flash"}:
        raise ValueError("unknown weather field")
    if "id" in raw and (not isinstance(raw["id"],str) or not ID.fullmatch(raw["id"])):
        raise ValueError("weather.id must be an identifier")
    if not number(raw.get("seed",19),0,2**31-1) or type(raw.get("seed",19)) is not int:
        raise ValueError("weather.seed must be a non-negative integer")
    blocks={
        "wind":dict(strength=(0,1),direction=(-360,360)),
        "rain":dict(density=(0,1)),
        "fog":dict(density=(0,.85),drift=(0,2.25),height=(.19,1.8)),
    }
    for name,points in blocks.items():
        a=raw.get(name,{})
        if not isinstance(a,dict) or a.keys()-points.keys():
            raise ValueError(f"unknown {name} field")
        for field,value in a.items():
            if not track(value,lambda n:number(n,*points[field]),span):
                raise ValueError(f"{name}.{field} needs valid values or ascending time keys from zero")
    lights=raw.get("practicals",[])
    if not isinstance(lights,list) or len(lights)>4:
        raise ValueError("weather.practicals needs up to four lamps")
    seen=set()
    for a in lights:
        if not isinstance(a,dict) or a.keys()-{"id","at","intensity","kelvin","radius"}:
            raise ValueError("invalid practical fields")
        name=a.get("id")
        if not isinstance(name,str) or not ID.fullmatch(name) or name in seen:
            raise ValueError("practicals need a unique id")
        seen.add(name)
        for field,default,bounds in (("intensity",.65,(0,1)),("kelvin",2900,(1900,5800)),("radius",2.8,(.6,7))):
            if not track(a.get(field,default),lambda n:number(n,*bounds),span):
                raise ValueError(f"{name}: invalid {field} track")
        if not track(a.get("at"),lambda p:isinstance(p,list) and len(p)==3 and all(
                number(v,*lo) for v,lo in zip(p,((-78,78),(.2,12),(-78,78)))),span):
            raise ValueError(f"{name}: at needs [x,y,z] or a keyed position")
    flash=raw.get("flash",[])
    if not isinstance(flash,list) or len(flash)>4:
        raise ValueError("weather.flash needs a list of isolated lightning events")
    end=-9.
    for a in flash:
        if not isinstance(a,dict) or a.keys()-{"at","duration","strength","bolt"}:
            raise ValueError("lightning needs at/duration/strength")
        start=a.get("at")
        d=a.get("duration",.47)
        if not number(start,0,span) or not number(d,.34,1.04) or not number(a.get("strength",.52),.08,.74):
            raise ValueError("lightning is one soft pulse at a known time")
        if start<end+1.35 or start+d>span+.001:
            raise ValueError("space lightning pulses by at least 1.35 s and finish inside the shot")
        if "bolt" in a and (not isinstance(a["bolt"],list) or len(a["bolt"])!=2
                            or not all(number(v,-60,70) for v in a["bolt"])):
            raise ValueError("lightning bolt needs a distant ground [x,z] anchor")
        end=start+d


def _tint(k):
    u=max(0,min(1,(k-1900)/3900))
    return (237-u*37,128+u*61,51+u*157)


def blend(a,b,k):
    return tuple(round(x+(y-x)*k) for x,y in zip(a,b))


def sample(track,t):
    return cinematic.sample(track,t,"smooth")


def wrap(v,origin,width):
    return origin+(v-origin)%width


@lru_cache(maxsize=50)
def shear_tile(seed):
    r=Random(seed)
    y,x=np.ogrid[-1:1:42j,-1:1:176j]
    a=np.zeros((42,176),np.float32)
    for i in range(15):
        a+=r.uniform(.12,.43)*np.exp(-((x-r.uniform(-.65,.65))/.32)**2-((y-r.uniform(-.61,.61))/.26)**2)
    envelope=np.maximum(0,1-x*x)**1.9*np.maximum(0,1-y*y)**1.75
    return Image.fromarray(np.uint8(np.clip(a*envelope*168,0,150)))


@lru_cache(maxsize=3)
def glow_tile():
    y,x=np.ogrid[-1:1:80j,-1:1:80j]
    a=(np.maximum(0,1-x*x-y*y)**3)
    return Image.fromarray(np.uint8(a*160))


class Weather:
    # Small, smooth seeded fields; no per-frame RNG state or random camera moves.
    def __init__(self,raw,shot_start,phase=None):
        self.raw=raw
        self.shot_start=shot_start
        import zlib
        self.seed=raw.get("seed",zlib.crc32(raw.get("id","kelir").encode()))
        self.phase=phase
        r=Random(self.seed)
        self.drops=[(r.uniform(-14.,14.),r.uniform(0.,6.),r.uniform(-19.,27.),
                     r.uniform(6.,9.4),r.random(),r.uniform(.037,.068)) for _ in range(715)]
        self.wisps=[(r.uniform(-9.,9.),r.uniform(-5.,32.),r.uniform(1.7,4.9),r.uniform(.04,.72),i)
                     for i in range(35)]
        self.rain=raw.get("rain",{}).get("density",0.)
        self.fog=raw.get("fog",{})
        self.wind=raw.get("wind",{})

    def wind_at(self,t):
        rad=radians(sample(self.wind.get("direction",32),t))
        return sample(self.wind.get("strength",0.),t),(sin(rad),cos(rad))

    def airflow(self,t):
        # Integrate a smooth wind vector in seconds so gusts/key direction
        # don't teleport the rain or fog when a later frame is sought first.
        strength=self.wind.get("strength",0.)
        direction=self.wind.get("direction",32)
        cuts=sorted({0.,t}|{a[0] for value in (strength,direction) if isinstance(value,list)
                            for a in value if 0<a[0]<t})
        ox=oz=0.
        for a,b in zip(cuts,cuts[1:]):
            for s,weight in ((a,1),((a+b)*.5,4),(b,1)):
                rate,(dx,dz)=self.wind_at(s)
                n=(b-a)*weight/6
                ox+=rate*dx*n; oz+=rate*dz*n
        if self.phase is not None:
            a,b=self.phase["wind"]
            return ox+a,oz+b
        v,(dx,dz)=self.wind_at(0)
        return ox+self.shot_start*v*dx,oz+self.shot_start*v*dz

    def fog_travel(self,t):
        value=self.fog.get("drift",.42)
        start=self.phase["fog"] if self.phase is not None else self.shot_start*sample(value,0.)
        return start+cinematic.integral(value,t,"smooth")

    def frame(self,t):
        now=self.shot_start+t
        strength,direction=self.wind_at(t)
        lights=[(a["id"],sample(a["at"],t),sample(a.get("intensity",.65),t),
                 _tint(sample(a.get("kelvin",2900),t)),sample(a.get("radius",2.8),t))
                 for a in self.raw.get("practicals",[])]
        flash=0.
        bolt=None
        for a in self.raw.get("flash",[]):
            u=(t-a["at"])/a.get("duration",.47)
            if 0<=u<=1:
                # One rounded rise/decay. Hard clipping and strobe patterns excluded.
                p=easing.smoothstep(u/.21) if u<.21 else exp(-4.5*(u-.21)/.79)*(1-easing.smoothstep((u-.21)/.79))
                flash=max(flash,p*a.get("strength",.52))
                if "bolt" in a and flash>.045:
                    bolt=a["bolt"]
        return WeatherFrame(self,t,now,strength,direction,lights,flash,bolt)


class WeatherFrame:
    def __init__(self,src,t,now,wind,direction,lights,flash,bolt):
        self.src,self.t,self.now=src,t,now
        self.wind,self.direction,self.lights,self.flash=wind,direction,lights,flash
        self.bolt=bolt

    def bend(self,point,root):
        x,y,z=point
        bx,bz,h=root
        if y<=.095 or self.wind<=0:
            return point
        leverage=min(1.2,(y-.095)/max(.3,h-.095))**2.05
        pulse=.71+.24*sin(self.now*3.5+bx*.37+bz*.48)+.08*sin(self.now*7.15+bz*.31)
        sway=leverage*self.wind*h*.115*pulse
        dx,dz=self.direction
        return x+sway*dx,y,z+sway*dz

    def tint(self,color,point):
        for _,pos,strength,light,radius in self.lights:
            d2=sum((x-y)**2 for x,y in zip(point,pos))
            a=min(.28, strength*.31*exp(-2.9*d2/(radius*radius)))
            color=blend(color,light,a)
        if self.flash:
            color=blend(color,(201,170,145),self.flash*.17)
        return color

    def marks(self,cam,*,interior=False):
        tasks=[]
        for _,at,k,color,r in self.lights:
            place=cam.project(at)
            if not place or k<.006:
                continue
            x,y,z=place
            rad=min(cam.w*.40,max(3,cam.f*r*.41/z))
            if not -rad<x<cam.w+rad or not -rad<y<cam.h+rad:
                continue
            s=max(3,round(2*rad))
            glow=Image.new("RGBA",(s,s),tuple(round(v) for v in color)+(0,))
            a=glow_tile().resize((s,s),Image.Resampling.BILINEAR).point(lambda n:round(n*k*.29))
            glow.putalpha(a)
            tasks.append((z,1,(glow,(round(x-rad),round(y-rad)))))
        if interior:
            return tasks
        if self.bolt:
            x,z=self.bolt
            src=[(x+u,y,z+.5*j) for j,(u,y) in enumerate(
                 ((.0,12.0),(-.36,10.7),(.22,9.22),(-.22,8.08),(.37,6.72),(.05,5.5)))]
            branches=[src,[src[2],(x+.91,8.31,z+1.43),(x+1.04,7.13,z+1.92)]]
            color=blend((118,90,69),(224,194,165),min(1.,self.flash*1.28))
            for a in branches:
                points=[cam.project(p) for p in a]
                if all(points):
                    depth=sum(p[2] for p in points)/len(points)
                    tasks.append((depth,3,([p[:2] for p in points],color,max(1,round(cam.w*.0019)))))
        dx,dz=self.direction
        move_x,move_z=self.src.airflow(self.t)
        density=sample(self.src.rain,self.t)
        if density>.001:
            for x,y,z,s,rank,tail in self.src.drops:
                if rank>density:
                    continue
                x=wrap(x+move_x*2.05,-14.,28.)
                y=wrap(y-self.now*s,0.,6.)
                z=wrap(z+move_z*2.05,-19.,46.)
                a=cam.project((x,y,z))
                b=cam.project((x-dx*self.wind*tail*2.1,y+tail*s,z-dz*self.wind*tail*2.1))
                if not a or not b or a[2]<.63 or a[2]>21:
                    continue
                if (not -30<a[0]<cam.w+30 or not -50<a[1]<cam.h+50):
                    continue
                glow=max(0,(15-a[2])/15)
                rain=self.tint(blend((107,82,63),(162,132,104),glow*.77),(x,y,z))
                tasks.append((a[2],3,([a[:2],b[:2]],rain,max(1,min(2,round(cam.w*.0025/a[2]))))))
        amount=sample(self.src.fog.get("density",0.),self.t)
        if amount>.001:
            high=sample(self.src.fog.get("height",.54),self.t)
            traveled=self.src.fog_travel(self.t)
            for x,z,span,seed,j in self.src.wisps:
                x=wrap(x+traveled*.86+move_x*.72,-9.,18.)
                z=wrap(z+traveled*.32+move_z*.72,-5.,37.)
                y=.14+high*seed+.09*sin(self.now*.85+j)
                b=cam.project((x,y,z))
                if not b or b[2]<.9 or b[2]>34:
                    continue
                px,py,depth=b
                w=min(cam.w*2,max(7,cam.f*span/depth))
                h=min(cam.h*.24,max(3,cam.f*(.13+high*.25)/depth))
                if not -w*.52<px<cam.w+w*.52 or not -h<py<cam.h+h:
                    continue
                sw,sh=max(3,round(w)),max(2,round(h))
                opacity=amount*(.56+.27*sin(self.now*.79+j*.93))
                if opacity<.018:
                    continue
                tint=self.tint((153,105,68),(x,y,z))
                patch=Image.new("RGBA",(sw,sh),tint+(0,))
                alpha=shear_tile(self.src.seed+j).resize((sw,sh),Image.Resampling.BILINEAR)
                patch.putalpha(alpha.point(lambda n:round(n*opacity)))
                tasks.append((depth,1,(patch,(round(px-w/2),round(py-h/2)))))
        return tasks

    def summary(self):
        return dict(t=round(self.t,3),wind=round(self.wind,3),
                    rain=round(sample(self.src.rain,self.t),3),
                    fog=round(sample(self.src.fog.get("density",0.),self.t),3),
                    flash=round(self.flash,3),
                    practicals=[dict(id=name,at=[round(v,3) for v in at],intensity=round(strength,3))
                                for name,at,strength,_,_ in self.lights])

def bind(shots):
    """Compile scene-continuous particle phase before render; leave old shots unchanged."""
    end=-9.
    previous=None
    for shot in shots:
        shot.pop("_weather_phase",None)
        p=shot.get("kelir",{}).get("perspective",{})
        raw=p.get("weather")
        if not raw:
            previous=None
            continue
        for f in raw.get("flash",[]):
            a=shot["start"]+f["at"]
            if a<end+1.35-.001:
                raise ValueError(f'{shot["id"]}: lightning too close across edited shots')
            end=a+f.get("duration",.47)
        world=p["world"]
        key=(world.get("id",shot["location"]),world["preset"],raw.get("id"),raw.get("seed"))
        phase=previous[1] if previous and key==previous[0] else {"wind":[0.,0.],"fog":0.}
        shot["_weather_phase"]=phase
        engine=Weather(raw,shot["start"],phase)
        previous=(key,dict(wind=list(engine.airflow(shot["duration"])),fog=engine.fog_travel(shot["duration"])))
