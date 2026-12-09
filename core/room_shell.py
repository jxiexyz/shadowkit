"""Joined, metric enclosure for opt-in authored interior worlds."""
from math import isfinite

from PIL import Image, ImageDraw


def n(value,lo,hi):
    return type(value) in (int,float) and isfinite(value) and lo<=value<=hi


class Room:
    SIDES=("near","far","left","right")

    def __init__(self,raw,materials):
        if not isinstance(raw,dict) or raw.keys()-{"bounds","height","wall","floor","ceiling","frame","openings"}:
            raise ValueError("enclosure accepts bounds/height/wall/floor/ceiling/frame/openings")
        levels=raw.get("bounds")
        if (not isinstance(levels,list) or len(levels)!=2
            or not all(isinstance(a,list) and len(a)==2 and all(n(i,-60,60) for i in a) for a in levels)):
            raise ValueError("enclosure.bounds needs [[xmin,zmin],[xmax,zmax]]")
        (self.x0,self.z0),(self.x1,self.z1)=levels
        self.height=raw.get("height",2.8)
        if not (n(self.x1-self.x0,1.8,32) and n(self.z1-self.z0,1.8,38) and n(self.height,2.2,5.3)):
            raise ValueError("enclosure width/depth/height out of bounds")
        self.palette={}
        for key,default in (("wall","wall"),("floor","path"),("ceiling","roof"),("frame","wood")):
            name=raw.get(key,default)
            if not isinstance(name,str) or name not in materials:
                raise ValueError(f"enclosure has no {key} material named {name}")
            self.palette[key]=name
        self.holes={s:[] for s in self.SIDES}
        self.openings=raw.get("openings",[])
        if not isinstance(self.openings,list) or len(self.openings)>12:
            raise ValueError("enclosure.openings must be a list of up to twelve apertures")
        keys=set()
        for v in self.openings:
            if not isinstance(v,dict) or v.keys()-{"id","side","kind","center","width","sill","height"}:
                raise ValueError("enclosure opening has unknown fields")
            name,side,kind=v.get("id"),v.get("side"),v.get("kind")
            if not isinstance(name,str) or not name.strip() or name in keys or side not in self.SIDES or kind not in ("door","window"):
                raise ValueError("opening needs unique ID, valid side and door/window kind")
            keys.add(name)
            start,end=self.span(side)
            c,w,b,h=v.get("center"),v.get("width"),v.get("sill",0),v.get("height")
            if not (n(c,start,end) and n(w,.5,3.2) and n(b,0,self.height) and n(h,.45,3.1)):
                raise ValueError(f"{name}: invalid opening dimensions")
            u,v=c-w/2,c+w/2
            if (u<start+.15 or v>end-.15 or b+h>self.height-.12
                or kind=="door" and (b!=0 or h<1.75)
                or kind=="window" and b<.28):
                raise ValueError(f"{name}: opening clips a corner, ceiling or sill")
            if any(u<r+.13 and v>l-.13 and b<top+.13 and b+h>lo-.13 for l,r,lo,top in self.holes[side]):
                raise ValueError(f"{name}: overlapping or touching room openings")
            self.holes[side].append((u,v,b,b+h))
        self.faces=self.surfaces()

    def span(self,side):
        return (self.x0,self.x1) if side in ("near","far") else (self.z0,self.z1)

    def sidepoint(self,side,u,y,delta=0.):
        if side=="near" or side=="far":
            return u,y,(self.z0+delta if side=="near" else self.z1-delta)
        return (self.x0+delta if side=="left" else self.x1-delta),y,u

    def quad(self,s,a,b,y,z,offset=0.):
        return tuple(self.sidepoint(s,u,v,offset) for u,v in ((a,y),(b,y),(b,z),(a,z)))

    def surfaces(self):
        m=self.palette
        faces=[]
        for y,mat,tone in ((0.,m["floor"],1.02),(self.height,m["ceiling"],.69)):
            faces.append(([(self.x0,y,self.z0),(self.x1,y,self.z0),
                           (self.x1,y,self.z1),(self.x0,y,self.z1)],mat,tone))
        for side,tone in zip(self.SIDES,(.90,1.17,.88,.98)):
            a,b=self.span(side)
            holes=self.holes[side]
            ax=sorted({a,b,*[p[i] for p in holes for i in (0,1)]})
            ay=sorted({0.,self.height,*[p[i] for p in holes for i in (2,3)]})
            for l,r in zip(ax,ax[1:]):
                for lo,hi in zip(ay,ay[1:]):
                    u,y=(l+r)/2,(lo+hi)/2
                    if not any(a<u<b and c<y<d for a,b,c,d in holes):
                        faces.append((self.quad(side,l,r,lo,hi),m["wall"],tone))
            for lo,hi,y,z in holes:
                t=.05
                for x,u,v,w in ((lo-t,lo,y,z+t),(hi,hi+t,y,z+t),(lo,hi,z,z+t)):
                    faces.append((self.quad(side,x,u,v,w,.008),m["frame"],1.08))
                if y:
                    faces.append((self.quad(side,lo,hi,y-t,y,.008),m["frame"],1.05))
        return faces

    def point_inside(self,x,y,z,margin=-.075):
        return (self.x0+margin<=x<=self.x1-margin and self.z0+margin<=z<=self.z1-margin
                and -0.075<=y<=self.height+.075)

    def check_camera(self,cam):
        if not self.point_inside(cam.x,cam.eye,cam.z,.13) or not .35<=cam.eye<=self.height-.13:
            raise ValueError("camera/POV eye needs at least .13 m inside the room walls and ceiling")

    def aperture_mask(self,cam):
        m=Image.new("L",(cam.w,cam.h))
        d=ImageDraw.Draw(m)
        for side,holes in self.holes.items():
            for a,b,y,z in holes:
                xy=cam.polygon(self.quad(side,a,b,y,z))
                if len(xy)>2:
                    d.polygon(xy,fill=255)
        return m

    def coverage(self,cam):
        return self.aperture_mask(cam).histogram()[255]/(cam.w*cam.h)
