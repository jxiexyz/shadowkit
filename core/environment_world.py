"""Reusable metric scenery for perspective shots; geometry is built once, not rerolled per frame."""

from dataclasses import dataclass
from math import cos, exp, pi, sin
from random import Random

import numpy as np
from PIL import Image

from .metric_scale import Reference


# Color is attached to material, not to the camera angle. Fog unifies distant layers.
PALETTES = {
    "orchard_dusk": dict(sky=(34, 32, 26), glow=(177, 125, 66), mist=(119, 91, 55),
        soil=(62, 49, 32), path=(98, 72, 44), trim=(77, 59, 38), leaf=(38, 50, 30),
        wood=(49, 34, 24), wall=(97, 71, 48), roof=(56, 40, 31),
        metal=(52, 43, 33), glass=(111, 91, 56), light=(216, 153, 72)),
    "neighborhood_dusk": dict(sky=(38, 32, 36), glow=(179, 111, 76), mist=(112, 84, 76),
        soil=(60, 47, 43), path=(70, 55, 55), trim=(117, 87, 71), leaf=(42, 45, 37),
        wood=(55, 40, 37), wall=(123, 84, 64), roof=(65, 44, 43),
        metal=(52, 44, 46), glass=(117, 86, 76), light=(220, 150, 82)),
    "urban_blue_hour": dict(sky=(24, 30, 48), glow=(124, 123, 147), mist=(76, 81, 107),
        soil=(46, 49, 61), path=(50, 52, 65), trim=(103, 100, 111), leaf=(33, 44, 41),
        wood=(50, 43, 46), wall=(92, 87, 105), roof=(51, 49, 65),
        metal=(42, 43, 54), glass=(109, 108, 122), light=(231, 161, 88)),
}
KINDS = {"orchard", "residential", "city"}
ROOFS = {"gable", "hip", "shed", "flat"}
TREES = {"round", "column", "banana"}


def tint(rgb, scalar):
    return tuple(max(0, min(255, round(n * scalar))) for n in rgb)


def mix(a, b, u):
    return tuple(round(x + (y - x) * u) for x, y in zip(a, b))


@dataclass(frozen=True)
class Face:
    points: tuple
    material: str
    tone: float
    layer: int
    bias: float
    normal: tuple | None
    sort_at: tuple | None


class World:
    def __init__(self, spec, options):
        self.spec = spec
        self.kind = spec["kind"]
        self.density = options.get("density", 1.)
        self.haze = options.get("haze", 1.)
        self.palette = PALETTES[options.get("palette", spec["palette"])]
        self.rng = Random(options.get("seed", spec["seed"]))
        self.faces = []
        self.wind_roots = {}
        self.scale_refs = []
        self.features = {}
        self.ground_images = {}
        self._ground()
        {"orchard": self._orchard, "residential": self._neighborhood,
         "city": self._city}[self.kind]()

    def mark(self, category):
        self.features[category] = self.features.get(category, 0) + 1

    def face(self, points, material, tone=1., layer=1, bias=0., *, normal=None, sort_at=None):
        self.faces.append(Face(tuple(points), material, tone, layer, bias, normal, sort_at))

    def slab(self, x, u, z, v, material, tone=1., y=.005):
        self.face(((x,y,z),(u,y,z),(u,y,v),(x,y,v)), material, tone, 0)

    def pool(self,x,z,radius,length,material,tone):
        # Layered polygons approximate a soft pool without screen-space drift.
        for k,scale in enumerate((1.,.84,.68,.53,.38,.23)):
            y=.015+k*.0001
            points=[(x+cos(i*pi/10)*radius*scale,y,z+sin(i*pi/10)*length*scale) for i in range(20)]
            self.face(points,material,tone*(.92+k*.055),0,-.08-k*.005)


    def wall(self, a, b, floor, ceil, mat, shade=1., bias=0., **extra):
        x,z=a
        u,v=b
        self.face(((x,floor,z),(u,floor,v),(u,ceil,v),(x,ceil,z)),mat,shade,bias=bias,**extra)

    def box(self,x,z,w,d,lo,hi,mat,shade=1.,roof=True):
        u,v=x+w,z+d
        for a,b,scale,n in (((x,z),(u,z),1.10,(0,-1)),((u,z),(u,v),.83,(1,0)),
                            ((u,v),(x,v),.92,(0,1)),((x,v),(x,z),1.0,(-1,0))):
            self.wall(a,b,lo,hi,mat,shade*scale,normal=n)
        if roof:
            self.face(((x,hi,z),(u,hi,z),(u,hi,v),(x,hi,v)),mat,shade*1.12)

    def _ground(self):
        a,b=self.spec["start_z"],self.spec["end_z"]
        w=self.spec["path_half_width"]
        rng=self.rng
        for z in range(int(a),int(b),2):
            for s in (-1,1):
                width=rng.uniform(.02,.09) if self.kind=="orchard" else .018
                l,r=sorted((s*w-width,s*w+width))
                self.slab(l,r,z,z+2,"trim",rng.uniform(.84,1.06))
                l,r=sorted((s*(w+.085),s*(w+(1.55 if self.kind=="city" else .43))))
                self.slab(l,r,z,z+2,"soil" if self.kind=="orchard" else "trim",.82)
                if self.kind!="orchard":
                    self.slab(l,r,z+.01,z+.035,"metal",.91,y=.009)
                    if self.kind=="city":
                        x=s*(w+.062)
                        self.wall((x,z),(x,z+2),.008,.125,"trim",.91)
                        self.slab(l,r,z+.075,z+2,"trim",.94,y=.124)
                        self.slab(l,r,z+.08,z+.105,"metal",1.08,y=.126)
            self.slab(-w,w,z,z+2,"path",rng.uniform(.97,1.022),y=.002)
            if self.kind=="city" and z%4==0:
                self.slab(-.043,.043,z+.18,z+1.59,"trim",1.31,y=.014)
            if self.kind=="orchard":
                for _ in range(14):
                    x=rng.uniform(-w,w); zz=z+rng.random()*2
                    self.slab(x,x+rng.uniform(.026,.18),zz,zz+rng.uniform(.022,.16),
                              "path",rng.uniform(.82,1.23),y=.011)

    def tree(self,x,z,h,form,tone=1.):
        start=len(self.faces)
        self._tree(x,z,h,form,tone)
        self.wind_roots.update({i:(x,z,h) for i in range(start,len(self.faces))})

    def _tree(self,x,z,h,form,tone=1.):
        r=self.rng
        w=h*(.073 if form=="banana" else .104)
        height=h*(.82 if form=="banana" else .73)
        self.box(x-w*.25,z-w*.18,w*.48,w*.36,0,height,"wood",tone)
        self.mark(form+"_trees")
        for j in range(3):
            a=j*2*pi/3
            u,v=cos(a)*w*.67,sin(a)*w*.67
            self.face(((x-.04,0,z),(x+.04,0,z),(x+u,.01,z+v),(x,.18,z)),
                      "wood",.84*tone)

        if form=="banana":
            for k in range(7):
                angle=k*2*pi/7+r.uniform(-.21,.21)
                dx,dz=cos(angle),sin(angle)
                span=h*r.uniform(.26,.42)
                for lo,hi in zip((0,.32,.66),(.32,.66,1)):
                    def end(u,side):
                        v=sin(pi*u)*h*.062*side
                        return x+dx*span*u-dz*v,height+h*(.22*sin(pi*u*.85)-.12*u),z+dz*span*u+dx*v
                    self.face((end(lo,-1),end(hi,-1),end(hi,1),end(lo,1)),
                              "leaf",tone*r.uniform(.93,1.28))
            return
        reach=h*(.36 if form=="round" else .19)
        for k in range(3):
            angle=(k*.84+.3)*pi
            dx,dz=cos(angle),sin(angle)
            j=x+reach*dx*.79; l=z+reach*dz*.79
            self.face(((x-w*.12,.40*h,z),(x+w*.12,.43*h,z),
                       (j+w*.08,.81*h,l),(j-w*.08,.81*h,l)), "wood",tone)
        for i in range(7 if form=="round" else 5):
            a=i*2.39996
            cx=x+cos(a)*reach*r.uniform(.15,.64)
            cz=z+sin(a)*reach*r.uniform(.12,.57)
            cy=h*(r.uniform(.66,.87) if form=="round" else (.55+i*.087))
            rad=reach*r.uniform(.61,.94)
            scale=r.uniform(.85,1.30)*tone
            # Two crossed, irregular canopy planes stay visible from different camera positions.
            for az in (a,a+pi/2):
                outline=[]
                for j in range(10):
                    p=j*pi/5; u=r.uniform(.80,1.18)
                    dx=cos(p)*rad*u
                    outline.append((cx+cos(az)*dx,cy+sin(p)*rad*u*.73,cz+sin(az)*dx))
                self.face(outline,"leaf",scale)
            # Little side clusters make canopy density read at silhouette scale.
            if i%2==0:
                for j in range(3):
                    a1=a+j*2.03
                    bx=cx+cos(a1)*rad*.81; bz=cz+sin(a1)*rad*.81
                    by=cy-rad*r.uniform(.12,.60)
                    rr=rad*r.uniform(.18,.34)
                    self.face([(bx+cos(a1)*cos(k*pi/4)*rr,by+sin(k*pi/4)*rr,
                                bz+sin(a1)*cos(k*pi/4)*rr) for k in range(8)],
                              "leaf",scale*r.uniform(.86,1.14))

    def planting(self,x,z,h,count):
        r=self.rng
        for _ in range(count):
            x1=x+r.uniform(-.21,.21); z1=z+r.uniform(-.28,.28)
            a=r.uniform(-.31,.31)
            self.face(((x1-.024,0,z1),(x1+.024,0,z1),(x1+a,h*r.uniform(.56,1.35),z1+.23)),
                      "leaf", r.uniform(.90,1.31))

    def _orchard(self):
        s=self.spec
        r=self.rng
        start,end=s["start_z"],s["end_z"]
        p=s["planting"]
        w=s["path_half_width"]
        for side in (-1,1):
            for row in range(p["rows"]):
                x=side*(w+p["setback"]+row*p["row_spacing"])
                z=start+(row%2)*p["spacing"]*.42+r.uniform(0,1.0)
                self.mark("planting_rows")
                while z<end:
                    form=r.choice(p["trees"])
                    self.tree(x+r.uniform(-.37,.37),z,r.uniform(*p["height"][form]),form)
                    z+=p["spacing"]/self.density*r.uniform(.82,1.19)
            for z in range(int(start),int(end)):
                low=side*(w+r.uniform(.15,.53))
                self.planting(low,z,r.uniform(.14,.52),round(6*self.density))
                if z%2==0:
                    self.planting(side*(w+1.55),z+.54,r.uniform(.32,.83),round(7*self.density))
            # Drip ditch and exposed ground rows make this a planted orchard, not a generic forest.
            for z in range(int(start),int(end),3):
                lo,hi=sorted((side*(w+.58),side*(w+.78)))
                self.slab(lo,hi,z,z+2.96,"wood",.89,y=.013)
            self.mark("drainage_ditches")

    def _facade(self,x,z,w,d,h,side,style,scale):
        u,v=x+w,z+d
        front=x if side>0 else u
        fx=front-side*.009
        back=u if side>0 else x
        # Split the visible wall into bays. Each bay and its mounted details
        # share a depth anchor, while doors/windows are painted just in front.
        count=max(3,round(d/1.47))
        if count%2==0:
            count+=1
        dz=d/count
        levels=1 if self.kind=="residential" else min(8,int(h/2.65))
        rng=self.rng
        self.wall((back,z),(back,v),.015,h,"wall",scale*.76,normal=(side,0))
        self.wall((x,z),(u,z),.015,h,"wall",scale*1.13,normal=(0,-1))
        self.wall((x,v),(u,v),.015,h,"wall",scale*.95,normal=(0,1))
        for j in range(count):
            a,b=z+j*dz,z+(j+1)*dz
            mid=(a+b)/2
            extra=dict(normal=(-side,0),sort_at=(front,0,mid))
            self.wall((front,a),(front,b),.015,h,"wall",scale*(1+.032*((j%3)-1)),**extra)
            def stripe(y0,y1,material,tone,bias=.010):
                self.wall((fx,a),(fx,b),y0,y1,material,tone,bias=bias,**extra)
            if self.kind=="residential":
                stripe(.024,.26,"trim",.86*scale)
                stripe(h-.21,h-.075,"wood",.92*scale)
                if style in ("gable","shed"):
                    for y in np.arange(.36,h-.25,.30):
                        stripe(y,y+.020,"trim",.79*scale)
            else:
                for y in np.arange(2.72,h-.40,2.65):
                    stripe(y,y+.10,"roof",.99*scale)
                if j==0 or j==count-1:
                    self.wall((fx,a+.06),(fx,a+.16),.29,h-.13,"trim",.78*scale,bias=.014,**extra)
            def detail(width,lo,hi,mat,tone,bias):
                self.wall((fx,mid-width/2),(fx,mid+width/2),lo,hi,mat,tone,bias=bias,**extra)
            central=j==count//2
            if central:
                door_width=min(.98,dz*.65)
                sill,lintel=.012,min(2.16,h-.4)
                detail(door_width,sill,lintel,"metal",.68,.024)
                if self.kind=="residential":
                    name=f"door_{side}_{z:.2f}"
                    self.scale_refs.append(Reference(name,"doorway",(fx,sill,mid),(fx,lintel,mid),
                                                     (-side,0.),door_width))
                    self.scale_refs.append(Reference(name.replace("door","eave"),"eave",
                                                     (front,sill,mid),(front,h,mid),(-side,0.)))
            for level in range(0 if self.kind=="residential" else 1,levels):
                y=(level+.36)*2.65
                if h<y+.95 or (self.kind=="residential" and central):
                    continue
                width=min(.83,dz*.72)
                detail(width,y,y+rng.uniform(.64,.94),"metal",.92,.014)
                detail(width*.77,y+.093,y+.51,"light" if rng.random()<.21 else "glass",
                       rng.uniform(.62,.93),.025)
                detail(.038,y+.085,y+.59,"metal",.84,.028)
                detail(width*1.12,y-.06,y,"trim",.79,.033)
            if self.kind=="city" and not central:
                detail(min(.98,dz*.73),.45,2.28,"glass",rng.uniform(.54,.95),.021)
        door=z+d*.50
        if self.kind=="residential":
            self.box(min(fx,fx-side*.67),door-.91,.67,1.82,.01,.19,"trim",.72)
            self.face(((fx,2.58,door-1.08),(fx,2.58,door+1.08),
                       (fx-side*.95,2.39,door+1.08),(fx-side*.95,2.39,door-1.08)),
                      "roof",.86)
        elif style in ("flat","shed"):
            for j in range(6):
                a=z+j*d/6; b=z+(j+1)*d/6
                self.face(((fx,2.87,a),(fx,2.87,b),
                           (fx-side*.89,2.56,b),(fx-side*.89,2.56,a)),
                          "trim",.62 if j%2 else 1.06)
            self.mark("shop_awnings")

    def building(self,x,z,w,d,h,side,style):
        r=self.rng
        shade=r.uniform(.84,1.17)
        self._facade(x,z,w,d,h,side,style,shade)
        a,b=x-.22,x+w+.22
        c,e=z-.22,z+d+.22
        peak=(r.uniform(.86,1.47) if self.kind=="residential" else r.uniform(.44,1.15))
        if style=="gable":
            # Ridge parallel to the street; fill the two gable triangles under the roof.
            u=(a+b)/2
            self.face(((a,h,c),(u,h+peak,c),(u,h+peak,e),(a,h,e)),"roof",1.02)
            self.face(((u,h+peak,c),(b,h,c),(b,h,e),(u,h+peak,e)),"roof",1.37)
            for lo,hi in ((a,u),(b,u)):
                for j in range(1,5):
                    k=j/5
                    at=lo+(hi-lo)*k
                    yy=h+peak*k+.008
                    self.face(((at,yy,c),(at,yy,e),(at+(hi-lo)*.016,yy+.015,e),
                               (at+(hi-lo)*.016,yy+.015,c)),"roof",.83,bias=.015)
            for zz in (z,z+d):
                self.face(((x,h,zz),(u,h+peak*.91,zz),(x+w,h,zz)),"wall",shade*.87)
        elif style=="hip":
            self.face(((a,h,c),(b,h,c),(b,h,e),(a,h,e)),"roof",.91)
            u=(a+b)/2; t=min(d*.28,w*.36)
            p,q=(u,h+peak,c+t),(u,h+peak,e-t)
            for points,k in ((((a,h,c),p,q,(a,h,e)),.94),
                             (((b,h,c),p,q,(b,h,e)),1.26),
                             (((a,h,c),(b,h,c),p),1.43),
                             (((a,h,e),(b,h,e),q),1.04)):
                self.face(points,"roof",k)
        elif style=="shed":
            self.face(((a,h+peak,c),(b,h,c),(b,h,e),(a,h+peak,e)),"roof",1.20)
            self.wall((x,z),(x,z+d),h,h+peak*.93,"wall",.85*shade)
            for zz in (z,z+d):
                self.face(((x,h,zz),(x,h+peak*.93,zz),(x+w,h,zz)),"wall",shade*.95)
        else:
            self.box(x-.13,z-.13,w+.26,d+.26,h-.27,h+.16,"roof",1.0)
            self.box(x+w*.22,z+d*.22,w*.30,d*.32,h+.16,h+peak,"metal",.95)
        self.mark(style+"_roofs")
        self.mark("houses" if self.kind=="residential" else "buildings")

    def fence(self,x,z,length,rhythm):
        n=max(2,round(length/.52))
        self.wall((x,z),(x,z+length),.22,.32,"wood",1.11)
        self.wall((x,z),(x,z+length),.57,.64,"wood",1.20)
        for i in range(n+1):
            at=z+i*length/n
            self.box(x-.065,at-.044,.13,.088,.01,.73+rhythm*(i%2),"metal",.96)
        self.mark("fences")

    def lamp(self,x,z,side,height):
        self.box(x-.044,z-.044,.088,.088,.07,height,"metal",.78)
        self.box(x-.09,z-.09,.18,.18,.01,.29,"trim",.86)
        edge=x-side*.71
        a,b=sorted((edge,x))
        self.box(a,z-.038,max(.10,b-a),.076,height-.09,height-.006,"metal",.90)
        self.box(edge-.19,z-.11,.38,.22,height-.16,height-.068,"metal",.82)
        self.box(edge-.14,z-.084,.28,.168,height-.19,height-.154,"light",1.03)
        self.pool(edge+side*.33,z,.92,1.30,"path",1.10 if self.kind=="city" else 1.03)
        self.mark("street_lamps")

    def _neighborhood(self):
        s=self.spec
        r=self.rng
        p=s["parcels"]
        w=s["path_half_width"]
        for side in (-1,1):
            z=s["start_z"]+r.uniform(0,p["spacing"]*.85)
            i=0
            while z<s["end_z"]-2:
                frontage=r.uniform(*p["frontage"])
                d=min(frontage,p["spacing"]*.82)
                width=r.uniform(*p["depth"])
                setback=r.uniform(*p["setback"])
                x=side*(w+setback)-(width if side<0 else 0.)
                self.building(x,z,width,d,r.uniform(*p["height"]),side,p["roofs"][(i+(side<0))%len(p["roofs"])])
                if i%2==0:
                    self.tree(side*(w+setback*.72),z+d+.72,r.uniform(2.7,4.0),"round",1.08)
                curb=side*(w+.31)
                self.fence(curb,z+.11,d*.30,.071)
                self.fence(curb,z+d*.64,d*.36,.022)
                a,b=sorted((curb,side*(w+setback)))
                self.slab(a,b,z+d*.35,z+d*.64,"trim",.79,y=.011)
                if i%2==0:
                    self.lamp(side*(w+.63),z+d+.50,side,3.4)
                if i%3==1:
                    xx=side*(w+.70)
                    self.box(xx-.14,z+.68,.28,.27,0,.54,"leaf",1.11)
                    self.box(xx-.16,z+.65,.33,.31,.52,.63,"metal",1.09)
                    self.mark("street_bins")
                z+=max(d+.84,p["spacing"]/self.density*r.uniform(.90,1.12))
                i+=1

    def signal(self,x,z):
        self.box(x-.047,z-.047,.094,.094,0,3.08,"metal",.85)
        self.box(x-.20,z-.16,.40,.32,2.32,3.22,"metal",.73)
        for zz in (z-.162,z+.162):
            self.wall((x-.074,zz),(x+.074,zz),2.95,3.08,"light",.80,bias=.022)
        self.mark("traffic_signals")

    def _city(self):
        s=self.spec
        r=self.rng
        p=s["parcels"]
        w=s["path_half_width"]
        crossing=s["crossing_z"]
        for i in range(-4,5):
            self.slab(i*.52-.114,i*.52+.114,crossing-.48,crossing+.48,"trim",1.33,y=.018)
        self.mark("crosswalks")
        for side in (-1,1):
            self.signal(side*(w+.59),crossing+(1.2 if side>0 else -1.2))
            z=s["start_z"]+r.uniform(0,p["spacing"]*.42)
            i=0
            while z<s["end_z"]-4:
                frontage=r.uniform(*p["frontage"])
                d=min(frontage,p["spacing"]*.87)
                width=r.uniform(*p["depth"])
                setback=r.uniform(*p["setback"])
                x=side*(w+setback)-(width if side<0 else 0.)
                self.building(x,z,width,d,r.uniform(*p["height"]),side,p["roofs"][(i+(side<0))%len(p["roofs"])])
                if i%2==0:
                    # Set-back skyline volumes show between closer, lower blocks.
                    far=x+side*(width+3.2)
                    self.box(far,z+2.3,width*.72,d*.75,.01,r.uniform(*p["skyline"]),"wall",r.uniform(.69,.86))
                    self.mark("setback_towers")
                self.lamp(side*(w+.37),z+d+.43,side,4.85)
                for n in range(3):
                    zz=z+n*.52
                    xx=side*(w+.22)
                    self.box(xx-.047,zz-.051,.094,.10,.01,.53,"metal",.83)
                self.mark("bollard_groups")
                if i%2==1:
                    self.tree(side*(w+1.03),z+d+.74,r.uniform(2.30,3.15),"column",.99)
                z+=max(d+.73,p["spacing"]/self.density*r.uniform(.86,1.16))
                i+=1

    def terrain(self,cam):
        key=(cam.w,cam.h,cam.horizon)
        if key in self.ground_images:
            return self.ground_images[key]
        yy,xx=np.ogrid[:cam.h,:cam.w]
        y=(yy-cam.horizon)/cam.h
        x=(xx-cam.w*.5)/cam.w
        glow=np.exp(-((x/.68)**2+(y/.27)**2))
        fade=np.clip((x*x*1.55+y*y*1.35),0,1)
        base=np.where(y[...,None]>=0,self.palette["soil"],self.palette["sky"])
        rgb=(1-fade[...,None]*.34)*(base+glow[...,None]*(np.array(self.palette["glow"])-base))
        self.ground_images[key]=Image.fromarray(np.uint8(np.clip(rgb,0,255)),mode="RGB")
        return self.ground_images[key]

    def marks(self,cam,look=None,weather=None):
        result=[]
        fog=self.spec["fog_distance"]/self.haze
        mist=self.palette["mist"]
        authored_start=getattr(self,"authored_start",len(self.faces))
        for i,f in enumerate(self.faces):
            root=self.wind_roots.get(i) if weather and weather.wind else None
            points=tuple(weather.bend(p,root) for p in f.points) if root else f.points
            if f.normal:
                x,_,z=points[0]
                nx,nz=f.normal
                if (cam.x-x)*nx+(cam.z-z)*nz<=0:
                    continue
            local=[cam.local(p) for p in points]
            depths=[q[2] for q in local]
            if max(depths)<cam.near:
                continue
            # Frustum culling uses homogeneous coordinates, so it is safe at the near plane.
            if (all(cam.f*x+cam.w*.54*z<0 for x,_,z in local)
                or all(cam.f*x-cam.w*.54*z>0 for x,_,z in local)):
                continue
            xy=cam.clip_local(local)
            if len(xy)<3 or max(v for _,v in xy)<0 or min(v for _,v in xy)>cam.h:
                continue
            depth=(cam.local(f.sort_at)[2] if f.sort_at else sum(depths)/len(depths))-f.bias
            color=tint(self.palette[f.material],f.tone)
            air=1-exp(-max(0,depth)/fog)
            if f.material=="light":
                air*=.80
            # Authored ground uses declared stack order (water, deck, seams).
            # Depth remains physical for distance shading, occluders and actors.
            order=-10000-i if f.layer==0 and i>=authored_start else depth
            effective=(look.material(color,depth,f.material,f.layer==0,fog_distance=fog)
                       if look else mix(color,mist,air*.89))
            if weather and (weather.lights or weather.flash):
                center=tuple(sum(values)/len(points) for values in zip(*points))
                effective=weather.tint(effective,center)
            result.append((f.layer,order,xy,effective))
        return result
