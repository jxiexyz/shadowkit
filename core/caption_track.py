"""Independent, timed caption authoring for full-bleed Kelir productions."""
from functools import lru_cache
from math import isfinite
from pathlib import Path
import re
import unicodedata

from PIL import Image, ImageDraw

from .common import font, load, save

FRACTION = .024
SAFE_WIDTH = .80
BANDS = {"top": (.065,.183), "bottom": (.784,.902)}
CENTER = {"top": .124, "bottom": .843}
CLOCK = re.compile(r"(?P<h>\d{2,3}):(?P<m>[0-5]\d):(?P<s>[0-5]\d)[,.](?P<ms>\d{3})\Z")


def timecode(s):
    m=CLOCK.fullmatch(s)
    if not m:
        raise ValueError("invalid SRT clock "+s)
    g={k:int(v) for k,v in m.groupdict().items()}
    return g["h"]*3600+g["m"]*60+g["s"]+g["ms"]*.001


def srt_rows(text):
    if "\x00" in text:
        raise ValueError("SRT must be UTF-8 text")
    text=text.lstrip("\ufeff").replace("\r\n","\n").replace("\r","\n").strip()
    rows=[]
    for idx,block in enumerate(re.split(r"\n[ \t]*\n",text),1):
        lines=block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines=lines[1:]
        if len(lines)<2 or lines[0].count("-->")!=1:
            raise ValueError(f"SRT cue {idx} needs one time interval and text")
        a,b=[timecode(v.strip()) for v in lines[0].split("-->")]
        rows.append(dict(start=a,end=b,text="\n".join(lines[1:])))
    return rows


def external_path(ep, name):
    if not isinstance(name,str) or not name.lower().endswith(".srt") or Path(name).is_absolute():
        raise ValueError("subtitle source file must be an episode-relative .srt")
    root=ep.resolve()
    path=(root/name).resolve()
    if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size>500_000:
        raise ValueError("SRT must exist inside the episode and be under 500 KB")
    if path in {root/"subtitles/episode.srt"}:
        raise ValueError("use a separate SRT source, not subtitles/episode.srt output")
    return path


def read(ep, shots, cfg):
    path=ep/"subtitles.yaml"
    if not path.is_file():
        return None
    if cfg.get("style_preset")!="kelir_malam" or not cfg.get("portrait_full_bleed"):
        raise ValueError("authored captions require full-bleed Kelir Malam")
    raw=load(path)
    if not isinstance(raw,dict) or raw.keys()-{"source","file","cues","zone","overflow"}:
        raise ValueError("subtitles.yaml: unexpected fields")
    source=raw.get("source","authored")
    if raw.get("zone","auto") not in ("auto","top","bottom") or raw.get("overflow","error") not in ("error","split"):
        raise ValueError("subtitle zone must be auto/top/bottom and overflow error/split")
    if source=="srt":
        if "cues" in raw:
            raise ValueError("SRT sources cannot also define cues")
        rows=srt_rows(external_path(ep,raw.get("file")).read_text(encoding="utf-8-sig"))
    elif source=="authored" and "file" not in raw:
        rows=raw.get("cues")
    else:
        raise ValueError("subtitle source must be authored or srt")
    if not isinstance(rows,list) or not rows or len(rows)>5000:
        raise ValueError("timed captions need a non-empty cue list")
    by_id={s["id"]:s for s in shots}
    duration=sum(s["frames"] for s in shots)/cfg["fps"]
    timeline=[]
    for i,r in enumerate(rows,1):
        if not isinstance(r,dict) or r.keys()-{"shot","start","end","text","zone"}:
            raise ValueError(f"caption {i}: unexpected fields")
        if "shot" in r and (not isinstance(r["shot"],str) or r["shot"] not in by_id):
            raise ValueError(f"caption {i}: unknown shot ID")
        shot=by_id.get(r.get("shot"))
        t0,t1=r.get("start"),r.get("end")
        limit=shot["duration"] if shot else duration
        if (not all(type(t) in (int,float) and isfinite(t) for t in (t0,t1))
             or not 0<=t0<t1<=limit+.00051 or t1-t0<.12):
            raise ValueError(f"caption {i}: invalid time range")
        text=r.get("text")
        if (not isinstance(text,str) or not 0<len(text.strip())<=600
            or any(ch in "<>{}\\"
                   or unicodedata.category(ch)[0]=="C" and ch!="\n" for ch in text)):
            raise ValueError(f"caption {i}: use plain text (no markup, control codes or braces)")
        zone=r.get("zone",raw.get("zone","auto"))
        if zone not in ("auto","top","bottom"):
            raise ValueError(f"caption {i}: unknown zone")
        offset=shot["start"] if shot else 0
        a,b=round(t0+offset,3),round(min(limit,t1)+offset,3)
        if timeline and a<timeline[-1]["end"]:
            raise ValueError(f"caption {i}: overlap or nonchronological timing")
        timeline.append(dict(index=i,start=a,end=b,text=text,zone=zone))
    return dict(source=source,overflow=raw.get("overflow","error"),cues=timeline)


@lru_cache(maxsize=4096)
def _pixels(line):
    return font(round(1920*FRACTION),False).getlength(line)


def wrap(text):
    width=1080*SAFE_WIDTH-34
    words=text.split()
    if any(_pixels(w)>width for w in words):
        raise ValueError("single word too wide for the portrait caption safety zone")
    result=[]
    while words:
        n=1
        while n<len(words) and _pixels(" ".join(words[:n+1]))<=width:
            n+=1
        if n<len(words) and n>=3:
            # Preserve a comfortable Indonesian phrase break if punctuation
            # is close to the end; move a dangling conjunction/preposition.
            pause=next((j for j in range(n,n-2,-1) if words[j-1].endswith((",",".","!","?",";",":"))),None)
            if pause:
                n=pause
            elif words[n-1].casefold() in {"dan","ke","di","dari","yang","untuk","atau"}:
                n-=1
        result.append(" ".join(words[:n]))
        words=words[n:]
    return result


def _boxes(ep, shots, cfg):
    from .authored_world import read as worlds
    from .perspective_stage import Perspective
    result={}
    for s in shots:
        if not s.get("kelir",{}).get("perspective",{}).get("pov"):
            continue
        st=Perspective(s,load(ep/"characters.json"),(180,320),worlds(ep))
        report=st.pov_diagnostics(s,cfg)
        if report["kind"]:
            result[s["id"]]=[row["bounds"] for row in report["samples"] if row.get("front")]
    return result


def compile(ep, shots, cfg, authored=None):
    authored=read(ep,shots,cfg) if authored is None else authored
    if authored is None:
        return None
    boxes=_boxes(ep,shots,cfg)
    rows=[]
    warnings=[]
    for cue in authored["cues"]:
        try:
            lines=wrap(cue["text"])
        except ValueError as exc:
            raise ValueError(f'caption {cue["index"]}: {exc}') from exc
        groups=[lines[i:i+2] for i in range(0,len(lines),2)]
        if len(groups)>1 and authored["overflow"]!="split":
            raise ValueError(f'caption {cue["index"]}: exceeds two lines; split the cue, or opt into overflow: split')
        weights=[len(" ".join(g)) for g in groups]
        t0=cue["start"]
        for i,g in enumerate(groups):
            t1=cue["end"] if i==len(groups)-1 else round(cue["start"]+
                 (cue["end"]-cue["start"])*sum(weights[:i+1])/sum(weights),3)
            if t1-t0<.12:
                raise ValueError(f'caption {cue["index"]}: split page is shorter than .12 s')
            zone=cue["zone"]
            avoid=[b for s in shots if s["start"]<t1 and s["start"]+s["duration"]>t0
                   for b in boxes.get(s["id"],[])]
            def collides(name):
                lo,hi=BANDS[name]
                return any(b[0]<.9 and b[2]>.1 and b[1]<hi and b[3]>lo for b in avoid)
            if zone=="auto":
                zone="bottom" if not collides("bottom") else "top"
            burn=not collides(zone)
            if not burn:
                warnings.append(dict(cue=cue["index"],issue="subtitle band intersects diegetic evidence; kept in sidecars only"))
            elapsed=t1-t0
            if elapsed<.85 or len(" ".join(g))/elapsed>19:
                warnings.append(dict(cue=cue["index"],issue="fast reading; shorten copy or extend hold"))
            rows.append(dict(start=t0,end=t1,text="\n".join(g),zone=zone,burn=burn,index=cue["index"]))
            t0=t1
    return dict(source=authored["source"],rows=rows,warnings=warnings)


def burn(frame,now,rows):
    for row in rows:
        if not row["burn"] or not row["start"]<=now<row["end"]:
            continue
        w,h=frame.size
        ft=font(max(10,round(FRACTION*h)),False)
        lines=row["text"].splitlines()
        d=ImageDraw.Draw(frame,"RGBA")
        ys=[h*CENTER[row["zone"]]+(j-(len(lines)-1)*.5)*ft.size*1.23 for j in range(len(lines))]
        longest=max(d.textlength(line,font=ft) for line in lines)
        margin=w*.017
        d.rounded_rectangle((w/2-longest/2-margin,ys[0]-ft.size*.68,
                            w/2+longest/2+margin,ys[-1]+ft.size*.68),
                            radius=round(h*.008),fill=(17,10,8,210))
        for y,line in zip(ys,lines):
            d.text((w/2,y),line,font=ft,anchor="mm",fill=(247,236,215,255),
                   stroke_width=max(1,round(h*.00075)),stroke_fill=(16,11,8,255))
        break


def plan_file(ep, data):
    folder=ep/"subtitles"
    folder.mkdir(exist_ok=True)
    save(folder/"caption_plan.json",data)
