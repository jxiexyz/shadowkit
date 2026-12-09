"""Optional diegetic-scene opening composition, independent of old title cards."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from math import isfinite
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import easing
from .common import ROOT, load, validate

HORROR=ROOT/"assets/fonts/Creepster-Regular.ttf"
FALLBACK=ROOT/"assets/fonts/AlegreyaSans-Medium.ttf"
SOURCE=ROOT/"core/opening_title.py"
SCHEMA=ROOT/"schemas/opening_title.schema.json"
CENTERS={"upper":.32,"center":.46,"lower":.61}
COLORS={"blood":(213,62,68),"ember":(226,82,71),"crimson":(197,49,63)}
WIDE={"establishing","extreme_wide","wide","negative_space"}


def signatures(ep):
    cue=ep/"opening_title.yaml"
    return [cue,SOURCE,SCHEMA,*[p for p in (HORROR,FALLBACK) if p.is_file()]] if cue.is_file() else []


@lru_cache(maxsize=12)
def _raw(path,_stamp,_size):
    raw=load(path)
    validate("opening_title",raw)
    return raw


def source(ep):
    path=ep/"opening_title.yaml"
    if not path.is_file():
        return None
    st=path.stat()
    if st.st_size>8192:
        raise ValueError("opening_title.yaml must be a short episode-local cue")
    return _raw(path,st.st_mtime_ns,st.st_size)


@lru_cache(maxsize=192)
def _font(path,size):
    return ImageFont.truetype(str(path),size)


def face(text):
    for path in (HORROR,FALLBACK):
        try:
            f=_font(path,72)
        except OSError:
            continue
        missing=f.getmask(chr(0x10ffff))
        missing_signature=missing.size,bytes(missing)
        if all((m.size,bytes(m))!=missing_signature for ch in set(text) if not ch.isspace()
               for m in (f.getmask(ch),)):
            return path,f.getname()[0]
    raise ValueError("opening title does not have a licensed bundled font for these glyphs")


def _lines(d,text,ft,width):
    if "\n" in text:
        lines=text.split("\n")
        return lines if max(d.textlength(s,font=ft) for s in lines)<=width else None
    if d.textlength(text,font=ft)<=width:
        return [text]
    words=text.split(" ")
    pairs=[(" ".join(words[:i])," ".join(words[i:])) for i in range(1,len(words))]
    valid=[pair for pair in pairs if max(d.textlength(s,font=ft) for s in pair)<=width]
    return min(valid,key=lambda p:(abs(d.textlength(p[0],font=ft)-d.textlength(p[1],font=ft)),
                                    len(p[1]))) if valid else None


@dataclass(frozen=True)
class Cue:
    text: str
    shot: str
    start: float
    end: float
    fade_in: float
    fade_out: float
    position: str
    color: str
    backing: str
    font_path: Path
    font_name: str
    world: str | None

    def opacity(self,t):
        if not self.start<t<self.end:
            return 0.
        return min(easing.smoothstep((t-self.start)/self.fade_in),
                   easing.smoothstep((self.end-t)/self.fade_out))

    def samples(self):
        a,b=self.start+self.fade_in,self.end-self.fade_out
        return (a,(a+b)/2,b)


def bind(raw,shot,cfg):
    error=lambda message:ValueError("opening_title.yaml: "+message)
    if cfg.get("style_preset")!="kelir_malam" or not cfg.get("portrait_full_bleed"):
        raise error("scene overlay needs full-bleed Kelir Malam")
    if shot.get("layout") in ("title","end"):
        raise error("choose a real opening scene, not a legacy card")
    if shot.get("shot_type") not in WIDE or shot.get("kelir",{}).get("perspective",{}).get("pov"):
        raise error("choose an establishing, wide or negative-space scene, not an insert")
    if shot["location"]!=raw["location"]:
        raise error(f'{raw["shot"]} is now {shot["location"]}; update the stale location reference')
    world=shot.get("kelir",{}).get("perspective",{}).get("world",{})
    actual=world.get("id")
    if actual is None and world:
        from .perspective_stage import resolve
        actual=resolve(world)
    if raw.get("world") is not None and raw["world"]!=actual:
        raise error(f'{raw["shot"]} world is now {actual!r}; update the stale world reference')
    if "quote" in raw and raw["quote"] not in shot.get("narration",""):
        raise error("quote must be an exact excerpt of this shot's current narration")
    if "world" not in raw and world.get("preset")=="authored":
        raise error("name the expected authored world")
    a,b=raw["start"],raw["end"]
    fi,fo=raw.get("fade_in",.3),raw.get("fade_out",.36)
    if not all(isfinite(v) for v in (a,b,fi,fo)) or not .15<=fi<=1.4 or not .15<=fo<=1.4:
        raise error("times must be finite; fades must be between 0.15 and 1.4 s")
    if not 0<=a<b<=shot["duration"]+.0005 or shot["start"]+a>12:
        raise error("cue must start in the first 12 seconds and fit its existing shot")
    clean=unicodedata.normalize("NFC",raw["text"].strip())
    if any(ch in "<>{}\\"
           or (not ch.isprintable() and ch!="\n") for ch in clean):
        raise error("use plain display text, not markup or control characters")
    words=[" ".join(line.split()) for line in clean.split("\n")]
    if not 1<=len(words)<=2 or not all(words):
        raise error("use one or two nonempty lines")
    text="\n".join(words)
    if b-a-fi-fo<max(1.15,len(text.replace("\n"," "))/20):
        raise error("leave enough full-opacity reading time after both fades")
    path,name=face(text)
    cue=Cue(text,raw["shot"],a,b,fi,fo,raw.get("position","upper"),
            raw.get("color","blood"),raw.get("backing","none"),path,name,actual)
    plate(cue,(1080,1920))
    return cue


def read(ep,shots,cfg):
    raw=source(ep)
    if raw is None:
        return None
    if any(row.get("layout")=="title" for row in shots):
        raise ValueError("opening_title.yaml: remove explicit legacy title cards before using the overlay")
    shot=next((s for s in shots if s["id"]==raw["shot"]),None)
    if shot is None:
        raise ValueError("opening_title.yaml: referenced opening shot no longer exists")
    if (ep/"overrides"/(shot["id"]+".source.mp4")).is_file():
        raise ValueError("opening_title.yaml: place-based title review needs a rendered set, not a video override")
    return bind(raw,shot,cfg)


def for_shot(ep,shot,cfg):
    raw=source(ep)
    return bind(raw,shot,cfg) if raw and raw["shot"]==shot["id"] else None


@lru_cache(maxsize=32)
def backing(size):
    yy,xx=np.ogrid[-1:1:complex(size[1]),-1:1:complex(size[0])]
    feather=(np.maximum(0.,1-np.abs(xx)**5)**2)*(np.maximum(0.,1-np.abs(yy)**4)**2)
    gel=Image.new("RGBA",size,(24,9,9,0))
    gel.putalpha(Image.fromarray((feather*119).astype(np.uint8)))
    return gel


@lru_cache(maxsize=32)
def plate(cue,size):
    w,h=size
    d=ImageDraw.Draw(Image.new("L",(1,1)))
    fits=None
    for px in range(round(h*.088),max(9,round(h*.034))-1,-1):
        ft=_font(cue.font_path,px)
        fits=_lines(d,cue.text,ft,w*.795)
        if fits:
            break
    if not fits:
        raise ValueError("opening_title.yaml: title is too wide for the mobile safe frame; use fewer words")
    # Measure actual ink, not unreliable baseline/ascender offsets.
    boxes=[ft.getbbox(line,anchor="lt") for line in fits]
    heights=[b[3]-b[1] for b in boxes]
    gap=round(px*.16)
    bh=sum(heights)+gap*(len(fits)-1)
    bw=max(b[2]-b[0] for b in boxes)
    pxpad,pypad=round(w*.083),round(h*.065)
    x=(w-bw)//2-pxpad
    y=round(h*CENTERS[cue.position]-bh/2)-pypad
    canvas=(bw+2*pxpad,bh+2*pypad)
    layer=Image.new("RGBA",canvas)
    mask=Image.new("L",canvas)
    md=ImageDraw.Draw(mask)
    scan=pypad
    entries=[]
    for line,box,num in zip(fits,boxes,heights):
        xx=(canvas[0]-(box[2]-box[0]))//2-box[0]
        yy=scan-box[1]
        md.text((xx,yy),line,font=ft,anchor="lt",fill=255)
        entries.append((xx,yy,line))
        scan+=num+gap
    region=(x+pxpad,y+pypad,x+pxpad+bw,y+pypad+bh)
    if not (w*.09<=region[0]<region[2]<=w*.91 and h*.205<=region[1]<region[3]<=h*.746):
        raise ValueError("opening_title.yaml: title would leave the reserved safe zone")
    if cue.backing=="soft":
        layer.alpha_composite(backing(canvas))
    shade=mask.filter(ImageFilter.GaussianBlur(max(1,h*.0032)))
    halo=Image.new("RGBA",canvas,(25,6,8,0))
    halo.putalpha(shade.point(lambda value:min(212,value*2)))
    layer.alpha_composite(halo)
    draw=ImageDraw.Draw(layer)
    for xx,yy,line in entries:
        draw.text((xx,yy),line,font=ft,anchor="lt",fill=(*COLORS[cue.color],255),
                  stroke_width=max(1,round(h*.0015)),stroke_fill=(33,8,9,255))
    return layer,(x,y),region,tuple(fits)


def burn(frame,t,cue):
    alpha=cue.opacity(t)
    if alpha<=0:
        return
    layer,pos,_,_=plate(cue,frame.size)
    if alpha<1:
        frame.paste(layer,pos,layer.getchannel("A").point(lambda v:round(v*alpha)))
    else:
        frame.paste(layer,pos,layer.getchannel("A"))


def sample(cue,frame):
    layer,(x,y),box,lines=plate(cue,frame.size)
    raw=np.asarray(frame.crop(box).convert("L"),dtype=float)
    view=raw
    if cue.backing=="soft":
        cropped=frame.crop((x,y,x+layer.width,y+layer.height))
        gel=backing(layer.size)
        cropped.paste(gel,(0,0),gel.getchannel("A"))
        view=np.asarray(cropped.crop((box[0]-x,box[1]-y,box[2]-x,box[3]-y)).convert("L"),dtype=float)
    return dict(lines=list(lines),box=[round(v/frame.size[i%2],3) for i,v in enumerate(box)],
                ungraded_luma_p90=round(float(np.percentile(raw,90)),1),
                behind_luma_p90=round(float(np.percentile(view,90)),1),
                behind_luma_span=round(float(np.percentile(view,90)-np.percentile(view,10)),1))
