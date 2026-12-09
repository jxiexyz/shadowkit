"""Reusable metric two-wheel rigs. Rear route, wheel contacts, rider joint targets."""
from bisect import bisect_right
from functools import lru_cache
from math import atan, cos, hypot, isfinite, pi, radians, sin, sqrt
import re

from .common import config
from .silhouette_rig import BUILDS

NAME=re.compile(r"[A-Za-z0-9_-]{1,48}\Z")
INK=(23,15,10)
BOUNDS=dict(wheel_radius=(.20,.43),wheelbase=(.82,1.52),saddle_height=(.68,1.12),
            saddle_forward=(.28,.72),bar_height=(.77,1.21),bar_forward=(.72,1.46),
            bar_width=(.36,.73))
EPS=1e-8


@lru_cache(maxsize=1)
def presets():
    return config("vehicle_rigs")


def number(v,lo,hi):
    return type(v) in (int,float) and isfinite(v) and lo<=v<=hi


def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,k): return tuple(x*k for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(a):
    n=sqrt(dot(a,a))
    return mul(a,1./n) if n>EPS else a


def check(rows,shot,cast_ids=None,actors=()):
    if not isinstance(rows,list) or len(rows)>6:
        raise ValueError("vehicles must be a list of up to six rigs")
    ids=set()
    riders=set(actors)
    for r in rows:
        if not isinstance(r,dict) or r.keys()-{"id","kind","rider","path","heading","phase_m","front_phase_m","dimensions","headlamp","ends"}:
            raise ValueError("unexpected fields in vehicle")
        name,kind=r.get("id"),r.get("kind")
        if not isinstance(name,str) or not NAME.fullmatch(name) or name in ids:
            raise ValueError("vehicles need unique id")
        ids.add(name)
        if not isinstance(kind,str) or kind not in presets():
            raise ValueError(f"{name}: choose bicycle or motorbike")
        who=r.get("rider")
        if who is not None:
            if not isinstance(who,str) or who in riders or who not in shot["characters"] or cast_ids is not None and who not in cast_ids:
                raise ValueError(f"{name}: rider must be unique, in the shot cast, and not also an actor path")
            riders.add(who)
        raw=r.get("path")
        if not isinstance(raw,list) or not 1<=len(raw)<=24:
            raise ValueError(f"{name}: path needs one to 24 [time,[x,z]] keys")
        last=-1
        for k in raw:
            if (not isinstance(k,list) or len(k)!=2 or not number(k[0],0,shot["duration"]+.001)
                or k[0]<=last or not isinstance(k[1],list) or len(k[1])!=2
                or not all(number(v,-78,78) for v in k[1])):
                raise ValueError(f"{name}: route needs increasing keys and metre coordinates")
            last=k[0]
        if raw[0][0]!=0:
            raise ValueError(f"{name}: route starts at zero")
        stationary=all(k[1]==raw[0][1] for k in raw)
        if "heading" in r and (not stationary or not number(r["heading"],-360,360)):
            raise ValueError(f"{name}: heading is only for a parked rig, in degrees")
        if stationary and "heading" not in r:
            raise ValueError(f"{name}: parked rig needs heading")
        ends=r.get("ends",["ease","ease"])
        if not isinstance(ends,list) or len(ends)!=2 or any(v not in ("ease","roll") for v in ends):
            raise ValueError(f"{name}: ends needs [ease|roll,ease|roll]")
        if not stationary and ends[1]=="roll" and abs(raw[-1][0]-shot["duration"])>.055:
            raise ValueError(f"{name}: a rolling exit needs a key at the cut")
        if not all(number(r.get(k,0),-10_000,10_000) for k in ("phase_m","front_phase_m")):
            raise ValueError(f"{name}: phase_m must be a finite starting odometer")
        d=r.get("dimensions",{})
        if not isinstance(d,dict) or any(k not in BOUNDS or not number(v,*BOUNDS[k]) for k,v in d.items()):
            raise ValueError(f"{name}: invalid vehicle dimension or non-metre value")
        dims={**presets()[kind],**d}
        if not .70*dims["wheelbase"]<=dims["bar_forward"]<=dims["wheelbase"]+.13:
            raise ValueError(f"{name}: bars must be around the front headset")
        if dims["saddle_forward"]>=dims["bar_forward"]-.27:
            raise ValueError(f"{name}: saddle is too close to the handlebars")
        if "headlamp" in r and (not isinstance(r["headlamp"],bool) or kind!="motorbike"):
            raise ValueError(f"{name}: only motorbike has a headlamp")
    return riders


class Route:
    """C1 Hermite ground track with an axle-distance lookup, no frame-state."""
    def __init__(self, keys, heading=0., wheelbase=1.06, ends=("ease","ease")):
        self.times=[t for t,_ in keys]
        self.points=[tuple(p) for _,p in keys]
        self.stationary=all(p==self.points[0] for p in self.points)
        q=radians(heading)
        self.start_dir=(sin(q),cos(q))
        self.tangent=[]
        self.table=[]
        if self.stationary:
            return
        count=len(self.points)
        for i,p in enumerate(self.points):
            if i==0 or i==count-1:
                j=0 if i==0 else i-1
                vel=mul(sub(self.points[j+1],self.points[j]),1/(self.times[j+1]-self.times[j]))
                self.tangent.append(vel if ends[0 if i==0 else 1]=="roll" else (0.,0.))
                continue
            left=sub(p,self.points[i-1]); right=sub(self.points[i+1],p)
            a,b=hypot(*left),hypot(*right)
            if min(a,b)<.00001 or dot(left,right)<-.1*a*b:
                self.tangent.append((0.,0.))
            else:
                q=unit(add(unit(left),unit(right)))
                rate=min(a/(self.times[i]-self.times[i-1]),b/(self.times[i+1]-self.times[i]))
                self.tangent.append(mul(q,rate))
        tm=[]; back=[]; front=[]
        dist=fd=0.
        prev=other=None
        for i in range(count-1):
            a,b=self.times[i:i+2]
            for j in range(32+(i==count-2)):
                u=j/32.
                pos,forward,_=self.segment(i,u)
                wheel=add(pos,mul(forward,wheelbase))
                if prev is not None:
                    dist+=hypot(*sub(pos,prev)); fd+=hypot(*sub(wheel,other))
                tm.append(a+(b-a)*u); back.append(dist); front.append(fd)
                prev,other=pos,wheel
        self.table=(tm,back,front)

    def segment(self,i,u):
        a,b=self.points[i:i+2]
        span=self.times[i+1]-self.times[i]
        v,w=(mul(x,span) for x in self.tangent[i:i+2])
        u2,u3=u*u,u*u*u
        pos=tuple((2*u3-3*u2+1)*x+(u3-2*u2+u)*j+(-2*u3+3*u2)*y+(u3-u2)*k
                  for x,y,j,k in zip(a,b,v,w))
        vel=tuple((6*u2-6*u)*x+(3*u2-4*u+1)*j+(-6*u2+6*u)*y+(3*u2-2*u)*k
                  for x,y,j,k in zip(a,b,v,w))
        acc=tuple((12*u-6)*x+(6*u-4)*j+(-12*u+6)*y+(6*u-2)*k
                  for x,y,j,k in zip(a,b,v,w))
        speed=hypot(*vel)
        forward=unit(vel) if speed>EPS else unit(sub(b,a))
        if hypot(*forward)<=EPS:
            neighbor=next((sub(y,x) for x,y in zip(self.points[i::-1],self.points[i+1::-1])
                           if hypot(*sub(y,x))>EPS),None)
            if neighbor is None:
                neighbor=next((sub(y,x) for x,y in zip(self.points[i:],self.points[i+1:])
                               if hypot(*sub(y,x))>EPS),self.start_dir)
            forward=unit(neighbor)
        turn=(vel[1]*acc[0]-vel[0]*acc[1])/speed**3 if speed>.075 else 0.
        return pos,forward,turn

    def frame(self,t):
        if self.stationary:
            return self.points[0],self.start_dir,0.,0.,0.
        t=max(0.,min(t,self.times[-1]))
        i=min(len(self.times)-2,bisect_right(self.times,t)-1)
        u=(t-self.times[i])/(self.times[i+1]-self.times[i])
        p,heading,turn=self.segment(i,u)
        tm,back,front=self.table
        j=min(len(tm)-2,bisect_right(tm,t)-1)
        x=(t-tm[j])/(tm[j+1]-tm[j])
        blend=lambda v: v[j]+(v[j+1]-v[j])*x
        return p,heading,turn,blend(back),blend(front)

    def speed_max(self):
        if self.stationary:
            return 0.
        tm,back,_=self.table
        return max((b-a)/(tb-ta) for a,b,ta,tb in zip(back,back[1:],tm,tm[1:]))


def bend(a,b,l1,l2,pole):
    """One deterministic elbow/knee bend, returning a real metric joint."""
    delta=sub(b,a)
    d=sqrt(dot(delta,delta))
    if d>l1+l2+.001 or d<abs(l1-l2)+.001:
        raise ValueError("rider contact exceeds limb reach; adjust seat/handles or route")
    d=max(d,1e-6)
    axis=mul(delta,1/d)
    side=unit(sub(pole,mul(axis,dot(pole,axis))))
    along=(l1*l1-l2*l2+d*d)/(2*d)
    off=sqrt(max(0,l1*l1-along*along))
    return add(a,add(mul(axis,along),mul(side,off)))


class Vehicle:
    def __init__(self,raw,rider=None):
        self.raw,self.rider=raw,rider
        self.kind=raw["kind"]
        self.d={**presets()[self.kind],**raw.get("dimensions",{})}
        self.wb=self.d["wheelbase"]
        self.radius=self.d["wheel_radius"]  # rolling OUTER radius, including rubber
        self.tire_width=.048 if self.kind=="bicycle" else .079
        self.route=Route(raw["path"],raw.get("heading",0.),self.wb,raw.get("ends",("ease","ease")))
        if rider and rider.get("kind","human")!="human":
            raise ValueError(f'{raw["id"]}: rideable rigs use the human cast only')
        if self.route.speed_max()>self.d["max_speed"]:
            raise ValueError(f'{raw["id"]}: timed path exceeds rig speed limit')
        if rider:
            # Sweep pedal/steering phase, not only the shot's first frame.
            for i in range(25):
                t=raw["path"][-1][0]*i/24
                self.geometry(t)

    def geometry(self,t):
        d=self.d
        (x,z),(fx,fz),curvature,rear_d,front_d=self.route.frame(t)
        r=self.radius
        drive=self.raw.get("phase_m",0.)
        wheel_r,wheel_f=(rear_d+drive)/r,(front_d+self.raw.get("front_phase_m",drive))/r
        steer=max(-.46,min(.46,atan(self.wb*curvature)))
        def point(forward,y,lateral):
            return (x+forward*fx+lateral*fz,y,z+forward*fz-lateral*fx)
        def wheel(forward,y,lateral):
            return point(self.wb+forward*cos(steer)-lateral*sin(steer),y,
                         forward*sin(steer)+lateral*cos(steer))
        rear=point(0.,r,0.)
        front=point(self.wb,r,0.)
        seat=point(d["saddle_forward"],d["saddle_height"],0.)
        handle=[wheel(d["bar_forward"]-self.wb,d["bar_height"],side*d["bar_width"]*.5)
                for side in (-1,1)]
        pedal=d["wheel_radius"]*.39
        pedal_angle=wheel_r/d["pedal_ratio"]
        crank=.40 if self.kind=="bicycle" else .35
        axle=point(.49,crank,0.)
        feet=[]
        for i,side in enumerate((-1,1)):
            angle=pedal_angle+i*pi
            if self.kind=="bicycle":
                feet.append(point(.49+pedal*sin(angle),crank+pedal*cos(angle),side*.165))
            else:
                feet.append(point(.51,.38,side*.232))
        joints={}
        if self.rider:
            design=self.rider.get("design",{})
            pp=design.get("proportions",{})
            build=BUILDS.get(self.rider.get("build","adult"),BUILDS["adult"])
            ht=design.get("height_m",1.66)*(1. if design else build["height"])
            hip=seat
            lean=.16 if self.kind=="bicycle" else .22
            shoulder=point(d["saddle_forward"]+lean,d["saddle_height"]+.247*ht,0.)
            head=point(d["saddle_forward"]+lean+.055,d["saddle_height"]+.347*ht,0.)
            arms=[]; legs=[]
            for i,side in enumerate((-1,1)):
                upper=point(d["saddle_forward"]+lean,d["saddle_height"]+.247*ht,side*.095*ht*pp.get("shoulder_width",1.))
                thigh=point(d["saddle_forward"],d["saddle_height"],side*.053*ht)
                arm_k=pp.get("arm_length",1.)
                leg_k=pp.get("leg_length",1.)
                elbow=bend(upper,handle[i],.176*ht*arm_k,.169*ht*arm_k,(side*fz,-.88,-side*fx))
                knee=bend(thigh,feet[i],.275*ht*leg_k,.255*ht*leg_k,(fx,.04,fz))
                arms.append((upper,elbow,handle[i])); legs.append((thigh,knee,feet[i]))
            joints=dict(hip=hip,shoulder=shoulder,head=head,arms=arms,legs=legs,height=ht)
        rider_top=add(joints["head"],(0.,.074*joints["height"],0.)) if joints else tuple(
            sum(p[i] for p in handle)/2 for i in range(3))
        return dict(rear=rear,front=front,seat=seat,handle=handle,feet=feet,axle=axle,joints=joints,rider_top=rider_top,
                    wheel_r=wheel_r,wheel_f=wheel_f,steer=steer,point=point,wheel=wheel,
                    rear_d=rear_d,front_d=front_d,heading=(fx,fz))

    def tire_faces(self,plane):
        """Two sidewalls and a curved tread of the true radius, including y=0."""
        r=self.radius
        inner=r-self.tire_width
        half=.019 if self.kind=="bicycle" else .037
        def ring(radius,a,w):
            return plane(radius*cos(a),r+radius*sin(a),w)
        for i in range(32):
            a,b=i*pi/16,(i+1)*pi/16
            for w in (-half,half):
                yield [ring(r,a,w),ring(r,b,w),ring(inner,b,w),ring(inner,a,w)]
            yield [ring(r,a,-half),ring(r,b,-half),ring(r,b,half),ring(r,a,half)]

    def marks(self,cam,t):
        g=self.geometry(t); p=g["point"]; f=g["wheel"]; r=self.radius
        visible=[]
        black=(27,17,11)
        tube=(34,22,16)
        rim=(97,66,41)
        spokes=(93,67,47) if self.kind=="bicycle" else (81,61,44)
        def line(points,width,col,bias=0.):
            xy=[cam.project(pt) for pt in points]
            if any(k is None for k in xy):
                return
            z=sum(k[2] for k in xy)/len(xy)
            verts=[(k[0],k[1]) for k in xy]
            if max(x for x,y in verts)<-30 or min(x for x,y in verts)>cam.w+30:
                return
            visible.append((z+bias,3,(verts,col,max(1,round(cam.f*width/z)))))
        def poly(points,col,bias=0.):
            xy=cam.polygon(points)
            if len(xy)>2:
                z=sum(cam.local(k)[2] for k in points)/len(points)
                visible.append((z+bias,0,(xy,col)))
        def ball(point,rx,ry,col,bias=0.):
            xy=cam.project(point)
            if xy:
                x,y,z=xy
                a,b=cam.f*rx/z,cam.f*ry/z
                visible.append((z+bias,4,((x-a,y-b,x+a,y+b),col)))
        for k in (0.,self.wb):
            center=p(k,.009,0.)
            ball(center,.069,.020,(29,19,14),.012)
        for tag,c,plane,angle in (("rear",g["rear"],p,g["wheel_r"]),("front",g["front"],f,g["wheel_f"])):
            thickness=self.tire_width
            for quad in self.tire_faces(plane):
                poly(quad,black)
            for k in range(30):
                a,b=k*pi/15,(k+1)*pi/15
                R=r-thickness*.58
                line([plane(R*cos(a),r+R*sin(a),.009),plane(R*cos(b),r+R*sin(b),.009)],.018,rim)
            for k in range(6 if self.kind=="bicycle" else 4):
                a=-angle+k*2*pi/(6 if self.kind=="bicycle" else 4)
                b=plane((r-.05)*cos(a),r+(r-.05)*sin(a),.011)
                line([c,b],.016 if self.kind=="bicycle" else .028,spokes)
            a=-angle
            y=plane((r-.027)*cos(a),r+(r-.027)*sin(a),0.)
            ball(y,.023,.023,(145,108,64))
            ball(c,.032,.032,black)
        handle=g["handle"]
        for k,side in enumerate((-1,1)):
            line([f(0.,r,side*.046),f(-.056,self.d["bar_height"]-.07,side*.043),handle[k]],.041,tube)
            line([g["axle"],g["feet"][k]],.021,rim)
            line([add(g["feet"][k],(0,0,-.032)),add(g["feet"][k],(0,0,.032))],.031,black)
        line(handle,.051,black)
        seat=g["seat"]
        line([p(self.d["saddle_forward"]-.11,self.d["saddle_height"],0),
              p(self.d["saddle_forward"]+.09,self.d["saddle_height"],0)],.076,black)
        if self.kind=="bicycle":
            neck=p(self.wb-.067,self.d["bar_height"]-.13,0.)
            for a,b in ((g["rear"],seat),(g["rear"],g["axle"]),(g["axle"],seat),(g["axle"],neck),(seat,neck)):
                line([a,b],.056,tube)
        else:
            for side in (-1,1):
                l=side*.14
                poly([p(.11,.62,l),p(.33,.74,l),p(.60,.81,l),p(.91,.80,l),p(1.13,.63,l),
                      p(.93,.48,l),p(.72,.29,l),p(.37,.32,l),p(.21,.49,l)],(46,31,23))
                poly([p(.36,.51,l*1.05),p(.83,.53,l*1.05),p(.79,.34,l*1.05),p(.38,.34,l*1.05)],(63,48,37))
                line([p(.15,.51,l),p(.48,.28,l)],.049,black)
            poly([p(.77,.63,-.135),p(.77,.63,.135),p(.64,.48,.135),p(.64,.48,-.135)],tube)
            if self.raw.get("headlamp",True):
                show=cam.facing((g["front"][0],g["front"][2]),g["heading"])[0]!="rear"
                if show:
                    ball(f(.045,.79,0.),.065,.052,(186,128,72),-.076)
            ball(p(.13,.67,0.),.032,.034,(141,67,49),-.05)
        rider=g["joints"]
        if rider:
            ht=rider["height"]
            for arm in rider["arms"]:
                line(arm,.049*ht,INK)
                ball(arm[-1],.024,.024,INK,-.008)
            for leg in rider["legs"]:
                line(leg,.055*ht,INK)
                ball(leg[-1],.038,.026,INK,-.008)
            line([rider["hip"],rider["shoulder"]],.137*ht,INK)
            line([rider["shoulder"],rider["head"]],.070*ht,INK)
            ball(rider["head"],.065*ht,.074*ht,INK,-.022)
            gear=self.rider.get("headgear","short_hair")
            if gear in {"headscarf","long_hair","ponytail"}:
                base=rider["head"]
                fx,fz=g["heading"]
                tail=add(base,(-.106*fx,-.143,-.106*fz))
                line([base,tail],.080 if gear=="ponytail" else .13,INK,-.022)
        return visible

def bind(shots):
    """Carry axles across a same-world cut only when they actually connect."""
    previous={}
    for shot in shots:
        p=shot.get("kelir",{}).get("perspective",{})
        world=p.get("world",{})
        world_key=(world.get("id",shot["location"]),world.get("preset"))
        seen={}
        rows=p.get("vehicles",[])
        if rows:
            # YAML aliases must not make one shot overwrite another cut's source.
            p["vehicles"]=[]
        for raw in rows:
            raw=dict(raw)
            p["vehicles"].append(raw)
            link=(world_key,raw["id"],raw["kind"],raw.get("rider"))
            prior=previous.get(link)
            if prior and hypot(*sub(raw["path"][0][1],prior.raw["path"][-1][1]))<.43:
                g=prior.geometry(prior.raw["path"][-1][0])
                raw.setdefault("phase_m",g["wheel_r"]*prior.radius)
                raw.setdefault("front_phase_m",g["wheel_f"]*prior.radius)
            seen[link]=Vehicle(raw)
        previous=seen
