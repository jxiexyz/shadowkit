"""Physical eye/insert cameras and readable, world-space evidence surfaces."""
from functools import lru_cache
from math import atan2, cos, hypot, isfinite, radians, sin
import re
import unicodedata

import numpy as np
from PIL import Image, ImageDraw

from .common import font


ID = re.compile(r"[A-Za-z0-9_-]{1,40}\Z")


def number(value,lo,hi):
    return type(value) in (int,float) and isfinite(value) and lo<=value<=hi


def point(value):
    return (isinstance(value,list) and len(value)==3
            and all(number(v,*bounds) for v,bounds in zip(value,((-70,70),(.08,12),(-70,70)))))


def text(value,limit,lines=1):
    return (isinstance(value,str) and 0<len(value.strip())<=limit and value.count("\n")<lines
            and not any(unicodedata.category(c).startswith("C") and c!="\n" for c in value))


def evidence(items):
    if not isinstance(items,list) or len(items)>12:
        raise ValueError("world.evidence needs a list of up to twelve physical props")
    seen=set()
    for p in items:
        if not isinstance(p,dict) or p.keys()-{"id","kind","at","size","heading","pitch","display"}:
            raise ValueError("unknown physical evidence fields")
        name=p.get("id")
        if not isinstance(name,str) or not ID.fullmatch(name) or name in seen:
            raise ValueError("each evidence prop needs a unique ID")
        seen.add(name)
        kind=p.get("kind")
        if kind not in ("phone","note"):
            raise ValueError(f"{name}: evidence kind must be phone or note")
        if not point(p.get("at")) or not number(p.get("heading",180),-360,360) or not number(p.get("pitch",0),-68,68):
            raise ValueError(f"{name}: evidence needs [x,y,z] in meters, heading, and optional pitch")
        wh=p.get("size")
        valid=(isinstance(wh,list) and len(wh)==2 and all(number(q,.055,.65) for q in wh))
        if not valid or (kind=="phone" and not (.063<=wh[0]<=.14 and 1.65<=wh[1]/wh[0]<=2.42)):
            raise ValueError(f"{name}: invalid physical evidence width/height")
        d=p.get("display")
        if not isinstance(d,dict) or d.keys()-({"time","title","body"} if kind=="phone" else {"title","body"}):
            raise ValueError(f"{name}: invalid display fields")
        if "title" in d and not text(d["title"],37):
            raise ValueError(f"{name}: title needs 1–37 printable characters")
        if "body" in d and not text(d["body"],116,3):
            raise ValueError(f"{name}: body needs printable text (up to 116 characters and three source lines)")
        if kind=="phone":
            time=d.get("time")
            if not isinstance(time,str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3])[:.][0-5][0-9]",time):
                raise ValueError(f"{name}: phone time must use 24-hour HH:MM or HH.MM")
            if ("body" in d)!=("title" in d):
                raise ValueError(f"{name}: a notification needs both title and body")
        elif not ("body" in d and "title" in d):
            raise ValueError(f"{name}: a note needs a title and body")
        try:
            texture(kind,wh[1]/wh[0],d.get("time"),d.get("title"),d.get("body"))
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc


def check(spec, shot, raw):
    if not isinstance(spec,dict) or spec.keys()-{"mode","viewer","eye_point","eye","target","intent"}:
        raise ValueError("invalid pov fields")
    mode=spec.get("mode","eye")
    if mode not in ("eye","insert"):
        raise ValueError("pov.mode needs eye or insert")
    if mode=="eye":
        if not isinstance(spec.get("viewer"),str) or spec["viewer"] not in shot["characters"]:
            raise ValueError("POV viewer must have ground marks in this shot's cast")
        if "eye_point" in spec or "eye" in spec and not number(spec["eye"],.6,2.35):
            raise ValueError("eye POV uses viewer's ground path and optional eye height")
        if shot["shot_type"]!="point_of_view":
            raise ValueError("an eye POV needs shot_type: point_of_view")
    elif (not point(spec.get("eye_point")) or "viewer" in spec or "eye" in spec
          or shot["shot_type"] not in ("insert","low_insert")):
        raise ValueError("optical insert needs a world eye_point and shot_type: insert/low_insert")
    if not text(spec.get("intent"),160):
        raise ValueError("pov.intent needs a short, printable story reason for the cut")
    target=spec.get("target")
    known={p["id"] for p in raw["world"].get("evidence",[])}
    if not (isinstance(target,str) and target in known or point(target)):
        raise ValueError("pov.target needs a named evidence prop or a world [x,y,z] point")
    if shot.get("layout")=="title" or shot.get("movement","static")!="static":
        raise ValueError("POV uses an upright, stable camera and cannot be a title shot")


def _length(draw,s,ft):
    return draw.textlength(s,font=ft)


def _wrap(draw,value,ft,width):
    result=[]
    for para in value.split("\n"):
        row=""
        for word in para.split():
            if _length(draw,word,ft)>width:
                return None
            candidate=f"{row} {word}".strip()
            if row and _length(draw,candidate,ft)>width:
                result.append(row)
                row=word
            else:
                row=candidate
        result.append(row)
    return result


def _fit(draw,value,width,maximum,minimum,count,bold=False):
    from PIL import ImageFont
    for n in range(maximum,minimum-1,-2):
        ft=ImageFont.truetype("DejaVuSans-Bold.ttf",n) if bold else font(n,False)
        lines=_wrap(draw,value,ft,width)
        if lines and len(lines)<=count:
            return ft,lines
    raise ValueError("prop copy will not fit in readable type; shorten the words or line breaks")


def _letter(draw,xy,ft,lines,color,line_height=1.22):
    x,y=xy
    for i,row in enumerate(lines):
        draw.text((x,y+i*ft.size*line_height),row,font=ft,fill=color,anchor="lt")


@lru_cache(maxsize=128)
def texture(kind,ratio,time,title,body):
    """Original display design: no logos, names, OS chrome, or external fonts."""
    w=480
    h=max(80,round(w*ratio))
    rgba=Image.new("RGBA",(w,h))
    d=ImageDraw.Draw(rgba)
    if kind=="phone":
        d.rounded_rectangle((1,1,w-2,h-2),radius=53,fill="#211916",outline="#796052",width=4)
        d.rounded_rectangle((20,24,w-21,h-25),radius=34,fill="#e7e2d3")
        d.line((166,47,314,47),fill="#a6a298",width=5)
        ft=font(86,False)
        d.text((240,205),time,font=ft,anchor="mm",fill="#261f1d")
        if title:
            top=min(h-346,322)
            d.rounded_rectangle((43,top,w-43,top+254),radius=24,fill="#f3ebd9",outline="#d0ba94",width=3)
            d.ellipse((69,top+30,92,top+53),fill="#af782f")
            tf,tl=_fit(d,title,w-151,32,25,2,bold=True)
            _letter(d,(108,top+31),tf,tl,"#30251c")
            y=top+32+len(tl)*tf.size*1.22+19
            df,dl=_fit(d,body,w-144,33,26,4)
            if y+len(dl)*df.size*1.22>top+249:
                raise ValueError("phone message plus heading are too long")
            _letter(d,(68,y),df,dl,"#46382d")
        d.rounded_rectangle((183,h-49,297,h-40),radius=5,fill="#927b66")
    else:
        shape=[(2,5),(w-6,1),(w-1,h-6),(w*.68,h-2),(w*.38,h-8),(2,h-3)]
        d.polygon(shape,fill="#bf9b66",outline="#735639",width=4)
        d.line((21,20,w-21,17),fill="#dec092",width=2)
        # A dark punched hole belongs to the paper, not on-screen chrome.
        d.ellipse((w*.49-9,16,w*.49+9,35),fill="#513c27")
        tf,tl=_fit(d,title,w-76,43,29,2,bold=True)
        _letter(d,(37,49),tf,tl,"#241b12")
        y=49+len(tl)*tf.size*1.22+20
        d.line((34,y-9,w-38,y-9),fill="#876744",width=3)
        df,dl=_fit(d,body,w-76,38,26,5)
        if y+len(dl)*df.size*1.22>h-15:
            raise ValueError("note copy is too crowded for this paper shape")
        _letter(d,(37,y),df,dl,"#39291a")
    return rgba


def corners(p):
    """Top-left, top-right, bottom-right, bottom-left; y is up."""
    a,b=map(radians,(p.get("heading",180),p.get("pitch",0)))
    x,y,z=p["at"]
    w,h=p["size"]
    right=(-cos(a),0,sin(a))
    up=(-sin(a)*sin(b),cos(b),-cos(a)*sin(b))
    pts=tuple(tuple(c+right[i]*u*w/2+up[i]*v*h/2 for i,c in enumerate((x,y,z)))
              for u,v in ((-1,1),(1,1),(1,-1),(-1,-1)))
    return pts,(sin(a)*cos(b),sin(b),cos(a)*cos(b))


def projection(p,cam):
    pts,n=corners(p)
    a,b,c=p["at"]
    facing=(cam.x-a)*n[0]+(cam.eye-b)*n[1]+(cam.z-c)*n[2]
    warped=[cam.project(v) for v in pts]
    if any(u is None for u in warped):
        return None
    xy=[(x,y) for x,y,_ in warped]
    return xy,sum(z for _,_,z in warped)/4, facing>0


def geometry(origin,target):
    dx,dy,dz=[b-a for a,b in zip(origin,target)]
    ground=hypot(dx,dz)
    if ground<.075 or hypot(ground,dy)<.17:
        raise ValueError("POV eye and target are too close for a readable, upright lens")
    angle=atan2(dy,ground)
    if abs(angle)>radians(65):
        raise ValueError("POV tilt exceeds 65 degrees; change eye position or subject")
    return angle


def warp(p, view, size):
    """Inverse homography for a small clipped ROI, preserving edge alpha."""
    xy,_,front=view
    if not front:
        # Back of the phone/paper is real physical occlusion but carries no clue.
        return None
    w,h=size
    x0=max(0,int(min(x for x,_ in xy))-2); x1=min(w,int(max(x for x,_ in xy))+3)
    y0=max(0,int(min(y for _,y in xy))-2); y1=min(h,int(max(y for _,y in xy))+3)
    if x1-x0<3 or y1-y0<3:
        return None
    d=p["display"]
    src=texture(p["kind"],p["size"][1]/p["size"][0],d.get("time"),d.get("title"),d.get("body"))
    equations=[]
    for (sx,sy),(u,v) in zip(xy,((0,0),(src.width,0),(src.width,src.height),(0,src.height))):
        x,y=sx-x0,sy-y0
        equations.extend((([x,y,1,0,0,0,-u*x,-u*y],u),([0,0,0,x,y,1,-v*x,-v*y],v)))
    try:
        coeff=np.linalg.solve(np.asarray([a for a,_ in equations]),np.asarray([b for _,b in equations]))
    except np.linalg.LinAlgError:
        return None
    return src.transform((x1-x0,y1-y0),Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC),(x0,y0)


def reading_seconds(prop):
    d=prop["display"]
    n=len(((d.get("title") or "")+" "+(d.get("body") or "")).split())
    return round(max(1.25, .62+n/3.2+(0.17 if "time" in d else 0.)),2)
