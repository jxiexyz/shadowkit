"""Opt-in Kelir paranormal forms; wrapped hops and free veil drift are not human gait."""
from math import cos, floor, isfinite, pi, sin
import re

from PIL import Image, ImageColor, ImageDraw

from . import easing

KINDS={"pocong","veil_spirit"}
MOVES={"pocong":{"stand","hop"},"veil_spirit":{"stand","drift"}}
INK="#170F0A"


def num(v,lo,hi):
    return type(v) in (int,float) and isfinite(v) and lo<=v<=hi


def check_design(kind,raw):
    if kind not in KINDS or not isinstance(raw,dict) or raw.keys()-{"height_m","garment","accent","opacity"}:
        raise ValueError("spirit design is only for pocong/veil_spirit and needs known fields")
    for name in ("garment","accent"):
        if name in raw and (not isinstance(raw[name],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",raw[name])):
            raise ValueError(f"spirit {name} must be #RRGGBB")
    if "accent" in raw and "garment" not in raw:
        raise ValueError("spirit accent requires an explicit garment color")
    if not num(raw.get("height_m",1.68),1.,2.24) or not num(raw.get("opacity",1.),.38,1.):
        raise ValueError("spirit height_m or opacity out of bounds")
    return raw


def check_actor(actor,person,span,path):
    kind=person.get("kind")
    action=actor.get("motion","stand")
    if kind not in KINDS:
        if action in {"hop","drift"} or "spirit_motion" in actor:
            raise ValueError("hop, drift and spirit_motion require an authored paranormal cast member")
        return
    if action not in MOVES[kind]:
        raise ValueError(f"{kind} needs "+"/".join(sorted(MOVES[kind]))+", not human gait")
    if actor.get("bucket") or actor.get("acting"):
        raise ValueError("paranormal rigs do not use the human bucket or acting track")
    opts=actor.get("spirit_motion",{})
    if not isinstance(opts,dict) or opts.keys()-{"stride","lift","hover","visibility"}:
        raise ValueError("unknown spirit_motion fields")
    for key,allowed,lo,hi in (("stride","hop",.34,.86),("lift","hop",.11,.33),("hover","drift",.11,.65)):
        if key in opts and (action!=allowed or not num(opts[key],lo,hi)):
            raise ValueError(f"spirit_motion.{key} needs {allowed} and lies outside its range")
    if "visibility" in opts:
        v=opts["visibility"]
        if isinstance(v,list):
            if (not v or any(not isinstance(k,list) or len(k)!=2 or not num(k[0],0,span+.001)
                            or not num(k[1],0,1) for k in v)
                    or v[0][0]!=0 or any(a[0]>=b[0] for a,b in zip(v,v[1:]))):
                raise ValueError("ghost visibility uses increasing [seconds, opacity] keys starting at zero")
        elif not num(v,0,1):
            raise ValueError("ghost visibility must be between 0 and 1")
    if action=="hop":
        if path.total<.08:
            raise ValueError("a hop needs ground distance")
        for j in range(len(path.times)-1):
            d=path.s[j+1]-path.s[j]
            if d<.01:
                continue
            n=max(1,round(d/opts.get("stride",.58)))
            secs=(path.times[j+1]-path.times[j])/n
            if not .38<=secs<=1.48:
                raise ValueError("pocong hop cadence must be .38–1.48 s per hop; adjust distance or move timing")


def hop(path,t,step,lift):
    """Plant the shroud between short ballistic hops. Each key starts and ends grounded."""
    if t<=path.times[0] or t>=path.times[-1]:
        return (path.s[0] if t<=path.times[0] else path.s[-1]),0.,1.,0.
    j=next(i for i,v in enumerate(path.times[1:]) if t<v)
    a,b=path.s[j:j+2]
    n=max(1,round((b-a)/step))
    if b-a<.01:
        return a,0.,1.,0.
    u=n*(t-path.times[j])/(path.times[j+1]-path.times[j])
    done=floor(u); f=u-done
    compress=max(0.,1-abs(f-.19)/.15)
    landing=max(0.,1-abs(f-.805)/.075)
    air=max(0.,min(1.,(f-.24)/.51))
    d=a+(b-a)*(done+air)/n
    y=lift*4*air*(1-air)
    squash=1-.072*compress-.105*landing+.018*sin(pi*air)
    lean=.030*compress+.044*sin(pi*air)-.028*landing
    return d,y,squash,lean


def state(actor,path,t):
    raw=actor.get("spirit_motion",{})
    from .cinematic import sample
    opacity=sample(raw.get("visibility",1.),t,"smooth")
    action=actor.get("motion","stand")
    if action=="hop":
        d,y,squash,lean=hop(path,t,raw.get("stride",.58),raw.get("lift",.20))
    elif action=="drift":
        d=path.distance(t)
        y=raw.get("hover",.24)+.047*sin(t*3.7+.3)
        squash,lean=1.,.025*sin(t*2.4)
    else:
        d=path.distance(t)
        y,squash,lean=0.,1.,0.
    return dict(d=d,y=y,squash=squash,lean=lean,opacity=opacity)


def _mix(a,b,amount):
    return tuple(round(x+(y-x)*amount) for x,y in zip(a,b))


def sprite(person, pixels, view, facing, t, state):
    """Textured folds remain cloth, and only authored spirits can have hue."""
    kind=person["kind"]
    spec=person.get("spirit",{})
    # Clamp extremely bright pigment so a costume can't turn into a panel of light.
    c=ImageColor.getrgb(spec.get("garment",INK))
    soft=min(1.,184/max(1.,max(c)))
    base=tuple(round(v*soft) for v in c)
    dark=(24,16,12)
    colored="garment" in spec
    shade=_mix(base,dark,.31) if colored else base
    rim=_mix(base,ImageColor.getrgb(spec.get("accent",spec.get("garment",INK))),.72) if colored else base
    rim=tuple(min(v,194) for v in rim)
    scale=max(16,pixels*3)
    w,h=round(scale*.96)+8,round(scale*1.19)+8
    ox,oy=w/2,h-6-scale*.073
    raw=Image.new("RGBA",(w,h))
    d=ImageDraw.Draw(raw)
    spread=.73 if view=="profile" else 1.
    rear=view=="rear"
    lean=state.get("lean",0.)
    crush=state.get("squash",1.)
    def pt(x,y):
        return ox+(x*spread+lean*y)*scale*facing,oy-y*scale*crush
    def shape(pts,col=base):
        d.polygon([pt(x,y) for x,y in pts],fill=col+(255,))
    def ellipse(x,y,rx,ry,col=base):
        a=pt(x-rx,y+ry); b=pt(x+rx,y-ry)
        d.ellipse((min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),fill=col+(255,))
    if kind=="pocong":
        # One wrapped lower body and a bound cuff; no visible split knees/feet.
        shape([(-.053,.77),(-.139,.65),(-.123,.46),(-.098,.27),(-.065,.097),
               (-.043,.046),(-.056,.009),(.050,.009),(.046,.050),(.069,.104),
               (.099,.26),(.112,.47),(.137,.63),(.058,.765)])
        ellipse(.011 if view=="profile" else 0,.844,.078,.109)
        shape([(-.040,.926),(-.044,.957),(0,.986),(.041,.957),(.041,.926)])
        # Top knot and folded tied ends make the form read even without color.
        flutter=sin(t*6.2)*.012+lean*.65
        shape([(-.022,.957),(-.090,.991+flutter),(-.132,1.007+flutter),(-.097,.954),(-.024,.940)])
        shape([(.014,.953),(.075,1.020-flutter),(.107,.989-flutter),(.068,.948),(.024,.931)])
        shape([(-.073,.764),(-.082,.747),(.083,.734),(.082,.759)],shade)
        shape([(-.059,.092),(-.058,.074),(.056,.063),(.062,.082)],shade)
        if colored:
            shape([(-.098,.633),(-.125,.594),(-.076,.177),(-.044,.096),(-.061,.392)],shade)
            shape([(.048,.697),(.126,.612),(.078,.542),(.063,.200),(.037,.303)],rim)
            if not rear:
                ellipse(.036 if view=="profile" else 0,.837,.044,.057,_mix(base,dark,.74))
            else:
                shape([(-.019,.925),(.024,.916),(.015,.771),(-.006,.748)],shade)
    else:
        wind=sin(t*2.4)*.044
        ellipse(-.012 if rear else 0,.875,.087,.113)
        shape([(-.07,.911),(-.178,.72),(-.151,.55),(-.236+wind,.196),(-.251+wind,.033),
               (-.160+wind,.164),(-.135+wind,.069),(-.082+wind,.111),(-.033+wind,.012),
               (.021+wind,.136),(.104+wind,.042),(.132+wind,.151),(.198+wind,.094),
               (.177+wind,.38),(.162,.68),(.083,.90)])
        if colored:
            shape([(-.053,.887),(-.145,.708),(-.111,.560),(-.195+wind,.22),
                   (-.226+wind,.077),(-.113+wind,.27),(-.063,.65)],shade)
            shape([(.028,.943),(.085,.881),(.137,.683),(.124,.536),(.101,.757)],rim)
            if not rear:
                ellipse(.020 if view=="profile" else 0,.858,.038,.057,_mix(base,dark,.72))
    opacity=spec.get("opacity",1.)*state.get("opacity",1.)
    if opacity<.9999:
        raw.putalpha(raw.getchannel("A").point(lambda x:round(x*opacity)))
    size=(max(1,w//3),max(1,h//3))
    if colored:
        result=raw.resize(size,Image.Resampling.LANCZOS)
    else:
        result=Image.new("RGBA",size,base+(255,))
        result.putalpha(raw.getchannel("A").resize(size,Image.Resampling.LANCZOS))
    return result,(ox/3,oy/3)
