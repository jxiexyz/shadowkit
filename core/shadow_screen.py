"""Opt-in full-bleed, side-on projection on a portrait shadow screen."""
from functools import lru_cache
from math import cos, hypot, isfinite, pi, radians, sin
from textwrap import wrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import easing,screen_crossing
from .common import ROOT,config
from .silhouette_rig import P,figure_image,pose_at,skeleton,two_bone_ik

INK=(23,15,10)
CAPTION_Y=.738
STRATA=("distance","set","fore")
MARKS={"polygon":(3,64),"line":(2,64),"ellipse":(2,2)}
MOTIONS={"idle","stand","walk","run","reach","point","turn_head","head_tilt","sit",
         "kneel","fear","backstep","carry","pull","sweep","look_back","motionless"}


@lru_cache(maxsize=1)
def palettes():
    return config("shadow_screen")


def exists(s):
    return "screen" in s.get("kelir",{})


def signature_files():
    return [ROOT/"core/shadow_screen.py",ROOT/"core/screen_crossing.py",ROOT/"configs/shadow_screen.yaml"]


def number(x,lo,hi):
    return type(x) in (float,int) and isfinite(x) and lo<=x<=hi


def vec(x,lo,hi):
    return isinstance(x,list) and len(x)==2 and all(number(v,lo,hi) for v in x)


def check(s,c,people=None):
    if not exists(s):
        return
    kelir=s["kelir"]
    r=kelir["screen"]
    duration=s["duration"]
    def fail(msg):
        raise ValueError(s["id"]+" kelir.screen: "+msg)
    def keys(v,names,scope):
        if not isinstance(v,dict) or set(v)-set(names.split()):
            fail("unexpected fields in "+scope)
    def track(v,valid):
        if valid(v):
            return True
        if not isinstance(v,list) or not 1<=len(v)<=24:
            return False
        last=-1.
        for a in v:
            if not isinstance(a,list) or len(a)!=2 or not number(a[0],0,duration+.001) or a[0]<=last or not valid(a[1]):
                return False
            last=a[0]
        return v[0][0]==0
    if c.get("style_preset")!="kelir_malam" or not c.get("portrait_full_bleed"):
        fail("needs full-bleed Kelir Malam")
    if s.get("layout") in ("title","end") or s.get("movement") not in ("static","pan","track"):
        fail("use a real shot with static or deliberate lateral movement")
    if set(kelir)!={"screen"}:
        fail("screen cannot combine with perspective, legacy layer controls or direction_v2 in the same shot")
    keys(r,"view grade floor metre light falloff texture pan forms actors dust crossing","screen")
    if r.get("view","side") not in ("side","overhead") or r.get("grade","lamp") not in tuple(palettes()):
        fail("unknown grade or view")
    if not number(r.get("floor",.632),.52,.70):
        fail("floor should leave room for the portrait caption")
    if not number(r.get("metre",.081),.054,.113):
        fail("metre is one metre as a fraction of portrait height")
    for k,high in (("falloff",1.4),("texture",1.),("dust",.9)):
        if not number(r.get(k,.35),0.,high):
            fail(k+" outside bounds")
    if not track(r.get("light",1.),lambda v:number(v,.12,1.35)):
        fail("light must be a bounded scalar or time keys")
    if not track(r.get("pan",0.),lambda v:number(v,-.23,.23)):
        fail("pan is a signed screen-width offset, scalar or time keys")
    if s.get("movement")=="static" and isinstance(r.get("pan"),list) and len({key[1] for key in r["pan"]})>1:
        fail("a moving pan track must be labeled pan or track")
    if "crossing" in r:
        if r.get("view","side")!="side":
            fail("a bridge cross-section requires a side view")
        try:
            screen_crossing.check(r["crossing"],r.get("metre",.081))
        except ValueError as exc:
            fail(str(exc))
    forms=r.get("forms",[])
    actors=r.get("actors",[])
    if not isinstance(forms,list) or len(forms)>256 or not isinstance(actors,list) or len(actors)>16:
        fail("too many forms or actors")
    if not forms and "crossing" not in r:
        fail("author scene-specific forms; a lit blank screen is not an authored set")
    names=set()
    for f in forms:
        keys(f,"id kind points layer ink width opacity angle pivot shift","form")
        name=f.get("id")
        kind=f.get("kind")
        if not isinstance(name,str) or not name or name in names or not isinstance(kind,str) or kind not in MARKS:
            fail("forms need unique ids and polygon, line or ellipse")
        names.add(name)
        pts=f.get("points",[])
        a,b=MARKS[kind]
        if not isinstance(pts,list) or not a<=len(pts)<=b or not all(vec(p,-.75,1.75) for p in pts):
            fail("invalid "+name+" points")
        if kind=="ellipse" and (pts[0][0]>=pts[1][0] or pts[0][1]>=pts[1][1]):
            fail(name+" ellipse needs upper-left and lower-right")
        if kind=="ellipse" and "angle" in f:
            fail("an ellipse can shift, not rotate; use a polygon for rotating shapes")
        if f.get("layer","set") not in STRATA or not number(f.get("ink",.8),.05,1.) or not number(f.get("width",.003),.0005,.09):
            fail("invalid "+name+" layer/ink/width")
        if "pivot" in f and not vec(f["pivot"],-.75,1.75):
            fail("invalid "+name+" pivot")
        for key,default,predicate in (("angle",0.,lambda v:number(v,-360,360)),
                         ("shift",[0,0],lambda v:vec(v,-.45,.45)),
                         ("opacity",1.,lambda v:number(v,0.,1.))):
            if not track(f.get(key,default),predicate):
                fail("invalid "+name+" "+key)
    cast={p["id"]:p for p in people} if people is not None else {}
    form_ids=names
    names=set()
    if actors and r.get("view")=="overhead":
        fail("overhead is a designed prop insert, not a fake rotated human")
    for a in actors:
        keys(a,"id x height pose view facing phase arrange enter exit point_at","actor")
        name=a.get("id")
        if not isinstance(name,str) or name in names or name not in s.get("characters",[]) or (
          people is not None and (name not in cast or cast[name].get("kind","human")!="human")):
            fail("each actor must be a unique human on the shot's cast list")
        names.add(name)
        if a.get("pose","idle") not in MOTIONS or a.get("view","profile") not in ("profile","front","rear") or a.get("facing","auto") not in ("auto",1,-1):
            fail("invalid "+name+" pose, view or facing")
        if not track(a.get("x"),lambda v:number(v,-.25,1.25)) or not number(a.get("height",1.66),.80,2.28):
            fail("actor x needs a mark or local-time keys; height is metres")
        if "point_at" in a and (not isinstance(a["point_at"],str) or a["point_at"] not in form_ids
             or a.get("pose")!="point" or a.get("view","profile")!="profile"):
            fail("point_at needs a named on-screen form and a profile point pose")
        if not number(a.get("phase",0.),-18.,18.) or not number(a.get("arrange",0.),-.022,.022):
            fail("actor phase or ground offset outside bounds")
        if not number(a.get("enter",0.),0.,duration) or not number(a.get("exit",duration),0.,duration) or a.get("enter",0.)>=a.get("exit",duration):
            fail("invalid actor time interval")
    if names!=set(s.get("characters",[])):
        fail("screen actor marks must cover this shot's cast exactly")


def at(v,t):
    return easing.keyframes(v,t,"smooth") if isinstance(v,list) and v and isinstance(v[0],list) else v


def walk_distance(v,t):
    if not isinstance(v,list):
        return 0.
    knots=[p for p in v if p[0]<t]
    points=[p[1] for p in knots]+[at(v,t)]
    return sum(abs(a-b) for a,b in zip(points,points[1:]))


def locomotion_pose(pose,t,phase,speed,body):
    if pose not in ("walk","run","backstep","carry"):
        return None
    weight=easing.smoothstep(speed/max(1.,body*.52))
    move=pose_at(pose,t,phase)
    if weight>=1.:
        return move
    rest=pose_at("idle",t)
    for key in ("head","lean"):
        move[key]=rest[key]+(move[key]-rest[key])*weight
    for key in ("arms","legs"):
        move[key]=[tuple(a+(b-a)*weight for a,b in zip(n,m)) for n,m in zip(rest[key],move[key])]
    move["feet"]=[a+(b-a)*weight for a,b in zip(rest["feet"],move["feet"])]
    return move


def _rand(seed):
    return np.random.default_rng(seed & 0xffffffff)


@lru_cache(maxsize=4)
def paper(size,grade,floor,texture,falloff,seed,overhead):
    w,h=size
    colors=palettes()[grade]
    X,Y=np.meshgrid(np.linspace(0,1,w,dtype=np.float32),np.linspace(0,1,h,dtype=np.float32))
    cx,cy=colors["center"]; rx,ry=colors["radius"]
    if overhead:
        cy=.42
    q=((X-cx)/rx)**2+((Y-cy)/ry)**2
    lamp=np.exp(-q*1.34) * (1.-np.clip((Y-.60)/.46,0,1)*.52)
    edge=np.clip(1.14-falloff*((X-.5)**2*1.45+(Y-.42)**2*1.1),.38,1.)
    rng=_rand(seed)
    fine=rng.normal(0,1.6,size=(h,w)).astype(np.float32)
    folds=np.sin(X*2*pi*9.13+.4*np.sin(Y*12))*1.8
    fabric=.48*np.sin((X*w+Y*h)*pi/3.2)+.33*np.sin((X*w-Y*h)*pi/3.7)
    broad=(np.sin(X*33+Y*41)+np.sin(X*61-Y*69))*.63
    tooth=(fine+folds+fabric+broad)*texture
    background=np.empty((h,w,3),np.float32)
    illumination=np.empty_like(background)
    a=np.clip((Y-(floor-.001))/.004,0,1) if not overhead else 0.
    fade=np.exp(-np.maximum(Y-floor,0)*5.2)
    for j, (base,col) in enumerate(zip(colors["base"],colors["light"])):
        background[:,:,j]=(base+tooth*max(.38,1.-j*.24))*edge
        illumination[:,:,j]=((col-base)*lamp*.88*edge*(1-a)
               +a*(col-base)*colors["floor"]*edge*fade)
    background.setflags(write=False); illumination.setflags(write=False)
    return background,illumination


@lru_cache(maxsize=24)
def _font(size):
    return ImageFont.truetype(str(ROOT/"assets/fonts/AlegreyaSans-Medium.ttf"),max(8,size))


def caption(img,words):
    w,h=img.size
    font=_font(round(h*.026))
    d=ImageDraw.Draw(img)
    lines=[p for l in words.splitlines() for p in wrap(l,width=38)]
    if len(lines)>2:
        lines=words.splitlines()
    while font.size>9 and max((d.textlength(l,font=font) for l in lines),default=0)>w*.81:
        font=_font(font.size-1)
    for i,line in enumerate(lines):
        y=(CAPTION_Y+(i-(len(lines)-1)*.5)*.028)*h
        d.text((w/2,y),line,anchor="mm",font=font,fill=(237,226,209),stroke_width=max(1,round(h*.001)),
               stroke_fill=(31,19,12))


class Screen:
    def __init__(self,shot,cfg,size,people):
        check(shot,cfg,people)
        self.raw=shot["kelir"]["screen"]
        self.w,self.h=size
        self.cast={p["id"]:p for p in people}
        self.ground=self.raw.get("floor",.632)
        self.palette=self.raw.get("grade","lamp")
        self.overhead=self.raw.get("view")=="overhead"
        self.duration=shot["duration"]
        self.seed=cfg.get("seed",0)
        self.cached={}
        self.crossing=(screen_crossing.Crossing(self.raw["crossing"],size,palettes()[self.palette],self.seed,shot["start"])
                       if "crossing" in self.raw else None)
        self.form_ids={f["id"]:f for f in self.raw.get("forms",[])}
        rng=_rand(self.seed+41)
        self.motes=[(float(x),float(y),float(p),float(a)) for x,y,p,a in rng.random((76,4))]
        self.base,self.illumination=paper(size,self.palette,self.ground,self.raw.get("texture",.55),
                                         self.raw.get("falloff",.73),self.seed,self.overhead)

    def form_points(self,f,t,pan):
        w,h=self.w,self.h
        angle=radians(at(f.get("angle",0.),t)); co,si=cos(angle),sin(angle)
        sx,sy=at(f.get("shift",[0,0]),t)
        px,py=f.get("pivot",f["points"][0]); px*=w;py*=h
        points=[]
        for x,y in f["points"]:
            x,y=x*w-px,y*h-py
            points.append((px+co*x-si*y+(pan+sx)*w,py+si*x+co*y+sy*h))
        return points

    def _shape(self,img,f,t,pan):
        a=round(255*at(f.get("opacity",1.),t))
        if a<=0:
            return
        layer=img if a==255 else Image.new("RGBA",img.size)
        d=ImageDraw.Draw(layer)
        points=self.form_points(f,t,pan)
        kind=f["kind"]; ink=f.get("ink",.8)
        colors=palettes()[self.palette]
        light=colors["light"]
        color=tuple(round(INK[i]*ink+light[i]*(1-ink)*.73) for i in range(3))+(a,)
        if kind=="polygon": d.polygon(points,fill=color)
        elif kind=="ellipse": d.ellipse(points,fill=color)
        else: d.line(points,fill=color,width=max(1,round(self.h*f.get("width",.003))),joint="curve")
        if layer is not img:
            img.alpha_composite(layer)

    def shapes(self,t,pan,layer):
        rows=[f for f in self.raw.get("forms",[]) if f.get("layer","set")==layer]
        is_static=not isinstance(self.raw.get("pan"),list) and not any(
                          isinstance(f.get("angle"),list) or isinstance(f.get("opacity"),list) or
                          (isinstance(f.get("shift"),list) and isinstance(f["shift"][0],list)) for f in rows)
        if is_static and layer in self.cached:
            return self.cached[layer]
        img=Image.new("RGBA",(self.w,self.h))
        for f in rows: self._shape(img,f,t,pan)
        if is_static:
            self.cached[layer]=img
        return img

    def ground_at(self,x):
        return screen_crossing.support(self.raw["crossing"],x) if self.crossing else self.ground

    def actor_mark(self,a,t):
        person=self.cast[a["id"]]
        world_x=at(a["x"],t)
        ground=self.ground_at(world_x)+a.get("arrange",0.)
        x=world_x+at(self.raw.get("pan",0.),t)
        h=a.get("height",person.get("design",{}).get("height_m",1.66))*self.raw.get("metre",.081)
        return x,ground,h

    def aimed_pose(self,actor,person,t,phase,x,y,body,pan,direction):
        points=self.form_points(self.form_ids[actor["point_at"]],t,pan)
        tx=sum(p[0] for p in points)/len(points)
        ty=sum(p[1] for p in points)/len(points)
        pos=pose_at("idle",t,phase)
        design=person.get("design")
        joints=skeleton(pos,person.get("build","adult"),design)
        jx,jy=joints["shoulder"]
        dx=(tx-x*self.w)*direction/body-jx
        dy=(y*self.h-ty)/body-jy
        extent=hypot(dx,dy)
        if extent<.025:
            return pos
        k=(design or {}).get("proportions",{}).get("arm_length",1.)
        length=min(.92*(P["upper_arm"]+P["forearm"])*k,extent)
        target=(jx+dx/extent*length,jy+dy/extent*length)
        aim=two_bone_ik((jx,jy),target,P["upper_arm"]*k,P["forearm"]*k,False)
        blend=easing.smoothstep(t/.7)
        pos["arms"][0]=tuple(a+(b-a)*blend for a,b in zip(pos["arms"][0],aim))
        return pos

    def crossing_feet(self,person,pose,world_x,face,height):
        j=skeleton(pose,person.get("build","adult"),person.get("design"))
        anchor=self.ground_at(world_x)
        result=[]
        for _,(ax,ay) in j["legs"]:
            foot_x=world_x+ax*height*self.h*face/self.w
            dy=(anchor-self.ground_at(foot_x))/height
            result.append((ax,max(0.,ay-P["ankle"])+dy))
        return result

    def picture(self,t):
        pan=at(self.raw.get("pan",0.),t)
        light=at(self.raw.get("light",1.),t)
        if light not in self.cached:
            if sum(isinstance(k,float) for k in self.cached)>3:
                self.cached={k:v for k,v in self.cached.items() if isinstance(k,str)}
            self.cached[light]=Image.fromarray(np.clip(self.base+self.illumination*light,0,255).astype(np.uint8)).convert("RGBA")
        img=self.cached[light].copy()
        w,h=self.w,self.h
        for layer in ("distance","set"):
            img.alpha_composite(self.shapes(t,pan,layer))
        crossing_fore=None
        if self.crossing:
            surface,crossing_fore=self.crossing.paint(t,pan)
            img.alpha_composite(surface)
        dust=self.raw.get("dust",.25)
        if dust>0:
            d=ImageDraw.Draw(img)
            for x,y,p,a in self.motes:
                xx=((x+(t*.015*(.5+p)+pan*.28))%1.)*w
                yy=(.22+.39*((y-t*.016*p)%1.))*h
                q=max(1,round(w*(.00055+.0009*p)))
                z=(.5+.5*sin(t*(.8+a)+p*8))**2*dust
                if z>.08:
                    old=img.getpixel((min(w-1,int(xx)),min(h-1,int(yy))))
                    color=tuple(round(old[i]+(170-old[i])*z*.45) for i in range(3))
                    d.ellipse((xx-q,yy-q,xx+q,yy+q),fill=color)
        for actor in self.raw.get("actors",[]):
            if not actor.get("enter",0.)<=t<actor.get("exit",self.duration):
                continue
            person=self.cast[actor["id"]]
            x,y,b=self.actor_mark(actor,t)
            distance=walk_distance(actor["x"],t)*w
            # One cycle travels a walking stride; no phase motion for an idle hold.
            stride=max(1.,b*h*(.76 if actor.get("pose")=="run" else .67))
            phase=2*pi*distance/stride+actor.get("phase",0.)
            direction=actor.get("facing","auto")
            if direction=="auto":
                p=actor["x"]
                direction=1 if not isinstance(p,list) or at(p,min(self.duration,t+.02))>=at(p,max(0.,t-.02)) else -1
            d=ImageDraw.Draw(img)
            d.ellipse(((x-.012)*w,(y-.003)*h,(x+.012)*w,(y+.003)*h),fill=(25,13,8))
            t1,t2=max(0.,t-.06),min(self.duration,t+.06)
            speed=abs(at(actor["x"],t2)-at(actor["x"],t1))*w/max(.001,t2-t1)
            pose=actor.get("pose","idle")
            # An explicit stage height replaces the old build-height multiplier,
            # while retaining build and wardrobe in the shared silhouette rig.
            person=dict(person,design=person.get("design") or {"height_m":1.66})
            if actor.get("point_at"):
                pts=self.form_points(self.form_ids[actor["point_at"]],t,pan)
                if actor.get("facing","auto")=="auto":
                    direction=1 if sum(q[0] for q in pts)/len(pts)>=x*w else -1
                authored=self.aimed_pose(actor,person,t,phase,x,y,b*h,pan,direction)
            else:
                authored=locomotion_pose(pose,t,phase,speed,b*h)
            feet=None
            if self.crossing and actor.get("view","profile")=="profile":
                feet=self.crossing_feet(person,authored or pose_at(pose,t,phase),
                                        at(actor["x"],t),direction,b)
            sprite,(ax,ay)=figure_image(person,pose,t,b*h,direction,phase,"#170F0A",
               {"view":actor.get("view","profile"),"no_pattern":True,
                "authored_pose":authored,"projected_feet":feet})
            img.alpha_composite(sprite,(round(x*w-ax),round(y*h-ay)))
        if crossing_fore is not None:
            img.alpha_composite(crossing_fore)
        img.alpha_composite(self.shapes(t,pan,"fore"))
        return np.asarray(img.convert("RGB"))

    def summary(self):
        samples=[]
        for t in (0.,self.duration*.5,max(0.,self.duration-.035)):
            items=[]
            for a in self.raw.get("actors",[]):
                x,y,h=self.actor_mark(a,t)
                row=dict(id=a["id"],x=round(x,3),base=round(y,3),height=round(h,3))
                if a.get("point_at"):
                    row["points_to"]=a["point_at"]
                items.append(row)
            samples.append(dict(t=round(t,3),pan=round(at(self.raw.get("pan",0.),t),3),actors=items))
        out=dict(view=self.raw.get("view","side"),grade=self.palette,caption_center=CAPTION_Y,
                    floor=None if self.overhead else self.ground,metre=self.raw.get("metre",.081),
                    forms=len(self.raw.get("forms",[])),samples=samples)
        if self.crossing:
            out["crossing"]=screen_crossing.measure(self.raw["crossing"],out["metre"])
        return out
