"""Opt-in authored, deterministic tracks for the existing Kelir renderer.

Times are shot-local seconds; world x/y follow core.kelir_stage. Data here never
consults voice audio. Existing Kelir and classic shots need no migration.
"""
from functools import lru_cache
import re
from math import atan2, degrees, hypot, pi, sin
from . import easing
from .common import config

MOTIONS = {"idle", "stand", "walk", "run", "backstep", "carry", "sit", "kneel",
           "point", "reach", "fear", "pull", "freeze", "motionless", "sweep"}
CONTACT = {"walk", "run", "backstep", "carry"}
PARTS = {"head": (-45, 45), "lean": (-30, 30), "arm": (-140, 140),
         "far_arm": (-140, 140), "hand": (-2, 2), "pose": None, "facing": None}
LAYERS = ("far", "mid", "actor", "front")

@lru_cache(maxsize=1)
def presets():
    return config("cinematic_presets")

def sample(value, t, ease="smooth"):
    if isinstance(value, list) and value and isinstance(value[0], list) and len(value[0]) == 2:
        return easing.keyframes(value, t, ease)
    return value

def held(value, t):
    if isinstance(value, list):
        current = value[0][1]
        for enter, item in value:
            if enter > t:
                break
            current = item
        return current
    return value

def distance(path, t, ease):
    if not isinstance(path, list):
        return 0.0
    if not path or not isinstance(path[0], list):
        return 0.0
    pts = sorted(path)
    accum = 0.0
    previous = pts[0][1]
    for tt, v in pts[1:]:
        if tt > t:
            return accum + abs(sample(path,t,ease)-previous)
        accum += abs(v-previous)
        previous = v
    return accum

def integral(value,t,ease="smooth"):
    """Integral of weather rate from 0; avoids a phase jump when gusts subside."""
    if not isinstance(value,list):
        return value*t
    intervals=sorted({0,t}|{q[0] for q in value if 0<q[0]<t})
    return sum((b-a)*(sample(value,a,ease)+4*sample(value,(a+b)/2,ease)
                      +sample(value,b,ease))/6 for a,b in zip(intervals,intervals[1:]))


def apply_gesture(p, raw, t):
    if not raw or not raw["start"]<=t<=raw["end"]:
        return
    curve=catalog("gestures",raw["id"])
    u=(t-raw["start"])/(raw["end"]-raw["start"])
    weight=easing.smoothstep(min(u,1-u)*10)*raw.get("strength",1)
    for name,values in curve.items():
        last=values[-1][0]
        v=sample(values,u*last)
        if name in ("arm","far_arm"):
            i=0 if name=="arm" else 1
            p["arms"][i]=tuple(x+(y-x)*weight for x,y in zip(p["arms"][i],v))
        else:
            p[name]+=(v-p[name])*weight


def catalog(group, key):
    if key is None:
        return {}
    return presets()[group][key]["parameters"]

def weighted_pose(pose_map, t, phase, build, *, action, strength=1, offset=0.0,
                  grounded=False, stride=.38, distance_units=0.0, backwards=False):
    """Blend lower-body action and independently layer torso, gaze and arms."""
    from .silhouette_rig import P, pose_at, skeleton, two_bone_ik

    poses = pose_map.get("pose", action)
    current, previous, progress = held(poses,t), None, 1.0
    origin = 0.0
    if isinstance(poses,list):
        last = poses[0][1]
        for start, name in poses:
            if t < start:
                break
            previous, current, origin = last, name, start
            last = name
        fade = pose_map.get("blend", .22)
        progress = easing.smoothstep((t-origin)/fade) if fade and previous != current else 1.0

    def shaped(name, tt):
        # Upstream backstep's first branch is forward gait. Reverse contact
        # travel rather than reversing phase, so foot timing stays monotonic.
        p = pose_at(name, tt, phase, strength)
        if grounded and name in CONTACT:
            w = min(.43, stride)
            phase_cycles = distance_units / w + offset
            hip = .035 + .435 + (.014 if name=="run" else .009) * sin(2*pi*phase_cycles)**2
            targets=[]
            for k in (0,.5):
                f=(phase_cycles+k)%1
                sign=-1 if backwards else 1
                if f < .5:
                    x=sign*w*(.25-f)
                    y=.035
                else:
                    u=(f-.5)*2
                    x=sign*w*(.5*easing.smoothstep(u)-.25)
                    y=.035+(.11 if name=="run" else .065)*sin(pi*u)**2
                targets.append(two_bone_ik((0,hip),(x,y),P["thigh"],P["shin"]))
            p.update(hip_y=hip,legs=targets,feet=[0,0])
        return p

    p = shaped(current, max(0,t-origin))
    if previous and previous != current and progress < 1:
        q = shaped(previous,t)
        for k in ("lean","head"):
            p[k]=q[k]+(p[k]-q[k])*progress
        for k in ("arms","legs"):
            p[k]=[tuple(a+(b-a)*progress for a,b in zip(aa,bb)) for aa,bb in zip(q[k],p[k])]
        for qv in (q,p):
            if qv.get("hip_y") is None:
                qv["hip_y"]=skeleton(qv,build)["hip"][1]
        p["hip_y"]=q["hip_y"]+(p["hip_y"]-q["hip_y"])*progress
        p["seat"]=False

    ease=pose_map.get("ease","smooth")
    style=catalog("performance",pose_map.get("preset"))
    for k in ("lean","head"):
        if k in pose_map or k in style:
            p[k]=sample(pose_map.get(k,style.get(k)),t,ease)
    for i,k in enumerate(("arm","far_arm")):
        if k in pose_map or k in style:
            p["arms"][i]=tuple(sample(pose_map.get(k,style.get(k)),t,ease))
    apply_gesture(p,pose_map.get("gesture"),t)
    if "hand" in pose_map:
        target=sample(pose_map["hand"],t,ease)  # local from ground anchor, y up
        j=skeleton(p,build)
        p["arms"][0]=two_bone_ik(j["shoulder"],target,P["upper_arm"],P["forearm"],False)
    return p

def match_places(quote, entries):
    """Whole phrases; a specific place suppresses its shorter overlapping noun."""
    text=" ".join(quote.casefold().split())
    hits=[(start,end,sid)
          for sid,phrases in entries.items() for term in phrases
          for match in re.finditer(r"(?<!\w)"+re.escape(term.casefold())+r"(?!\w)",text)
          for start,end in [match.span()]]
    return [sid for sid in entries if any(
        key==sid and not any(other!=sid and left<=start and right>=end and
                            (left,right)!=(start,end) for left,right,other in hits)
        for start,end,key in hits)]


def setting_evidence(quote):
    return match_places(quote,{sid:item["parameters"].get("evidence",())
                               for sid,item in presets()["settings"].items()})


def visual_setting(visual):
    setting=visual.get("setting")
    if setting=="auto":
        matches=setting_evidence(visual.get("quote",""))
        if len(matches)!=1:
            raise ValueError("visual auto setting needs one unambiguous place in the quoted narration")
        return matches[0]
    return setting


def resolve_setup(direction, shot):
    """Return data-driven scene/camera defaults. Explicit shot fields win."""
    raw=direction.get("setup")
    if not raw:
        return {}, {}, {}
    values=catalog("setups",raw["id"])
    center=raw.get("center",shot.get("focus_x",.5))
    travel=raw.get("travel",values.get("travel",0))
    scene=dict(values.get("scene",{}))
    scene["props"]=[dict({k:v for k,v in p.items() if k!="offset"},x=center+p["offset"])
                    for p in values.get("foreground",[]) if raw.get("foreground", True)]
    camera=dict(values.get("camera",{}))
    camera["x"]=([[0,center-travel/2],[shot["duration"],center+travel/2]] if travel else center)
    if "follow" in direction.get("camera",{}):
        camera.pop("x")
    return scene,camera,values.get("depth",{})


def check(shot, cast_ids=None):
    """Reject malformed/unsupported fields before render, including unknown IDs."""
    scene=shot.get("kelir",{})
    spec=scene.get("direction_v2")
    porch=scene.get("porch") or {}
    portal_name=porch.get("portal") if isinstance(porch,dict) else None
    if spec is None:
        if portal_name is None:
            return
        spec={}
    prefix=shot["id"]+" kelir.direction_v2"
    def fail(msg):
        raise ValueError(prefix+": "+msg)
    duration=shot["duration"]
    def keys(raw, allowed, where):
        if not isinstance(raw,dict) or set(raw)-set(allowed):
            fail(f"unexpected fields in {where}")
    def num(v, lo, hi):
        return isinstance(v,(int,float)) and not isinstance(v,bool) and lo<=v<=hi
    def validate_value(v, kind, scope):
        if kind=="pose":
            ok=isinstance(v,str) and v in MOTIONS
        elif kind=="facing":
            ok=num(v,-1,1) and v in [-1,1]
        elif isinstance(kind[0],tuple):
            ok=isinstance(v,list) and len(v)==len(kind) and all(num(x,*b) for x,b in zip(v,kind))
        else:
            ok=num(v,*kind)
        if not ok:fail("invalid "+scope)
    def track(value, kind, scope):
        if isinstance(value,list) and value and isinstance(value[0],list):
            prev=-1
            for row in value:
                if not isinstance(row,list) or len(row)!=2 or not num(row[0],0,duration+.001) or row[0]<=prev:
                    fail("keyframe times must increase within the shot: "+scope)
                prev=row[0]
                validate_value(row[1],kind,scope)
        else:validate_value(value,kind,scope)
    def ease(raw):
        if "ease" in raw and raw["ease"] not in easing.EASES:fail("unknown ease")
    keys(spec,{"actors","camera","environment","edit","story","continuity","events","setup","visual"},"scene")
    if "setup" in spec:
        raw=spec["setup"]
        keys(raw,{"id","center","travel","foreground"},"setup")
        if "foreground" in raw and not isinstance(raw["foreground"],bool):
            fail("setup foreground must be boolean")
        if not isinstance(raw.get("id"),str) or raw["id"] not in presets()["setups"]:
            fail("unknown framing setup id")
        if ("center" in raw and not num(raw["center"],-.3,1.5)) or (
                "travel" in raw and not num(raw["travel"],-.45,.45)):
            fail("setup center/travel out of world bounds")
    bindings=spec.get("actors",{})
    if not isinstance(bindings,dict):fail("actors must be a map")
    ids={a["id"] for a in scene.get("actors",[]) if "id" in a} or set(shot["characters"])
    if cast_ids is not None and not ids<=cast_ids:fail("actor not in episode cast")
    if "visual" in spec:
        visual=spec["visual"]
        keys(visual,{"setting","subject","action","view","quote","override_reason"},"visual")
        raw_setting=visual.get("setting")
        quote=visual.get("quote","")
        if not isinstance(raw_setting,str) or (raw_setting!="auto" and raw_setting not in presets()["settings"]):
            fail("visual setting must name a known location recipe or auto")
        if not isinstance(quote,str):
            fail("visual quote must be text")
        try:
            setting=visual_setting(visual)
        except ValueError as exc:
            fail(str(exc))
        recipe=catalog("settings",setting)
        reason=visual.get("override_reason")
        if reason is not None and (not isinstance(reason,str) or not reason.strip()):
            fail("visual override_reason needs text")
        if shot["location"] not in recipe["locations"] and not reason:
            fail("visual setting contradicts shot location; select a compatible location or explain the override")
        evidence=setting_evidence(quote)
        if len(evidence)==1 and setting!=evidence[0] and not reason:
            fail("visual setting contradicts the quoted place; choose its recipe or explain the override")
        actor=visual.get("subject")
        if not isinstance(actor,str) or (actor!="environment" and actor not in ids):
            fail("visual subject must be environment or an actor in this shot")
        valid_actions=presets()["visual_environment_actions"] if actor=="environment" else MOTIONS
        action=visual.get("action")
        if not isinstance(action,str) or action not in valid_actions:
            fail("visual action must be compatible with its subject")
        if ("view" in visual and (actor=="environment" or visual["view"] not in ("front","rear","profile"))):
            fail("visual view needs an actor and front/rear/profile")
        if "quote" in visual:
            quote=visual["quote"]
            if (not isinstance(quote,str) or not quote.strip()
                or " ".join(quote.casefold().split()) not in " ".join(shot["narration"].casefold().split())):
                fail("visual quote must be copied from this shot's narration")
    if portal_name is not None:
        portals=[p for p in scene.get("props",[]) if p.get("id")==portal_name and p.get("kind")=="door"]
        if not isinstance(portal_name,str) or not portal_name or len(portals)!=1 or scene.get("set")=="interior":
            fail("porch.portal must name one exterior door prop")
        portal=portals[0]
        if not num(portal.get("x"),-.6,1.8) or not num(portal.get("w"),.025,.25) or not num(portal.get("h"),.2,.65):
            fail("porch.portal needs fixed x and human-scale w/h")
        if "ground" in portal and not num(portal["ground"],.65,1.1):
            fail("invalid porch.portal ground")
        track(portal.get("open",0),(0,1),"porch.portal open")
        ease(portal)
    for name, raw in bindings.items():
        if name not in ids:fail("unknown actor "+name)
        keys(raw,set(PARTS)|{"preset","ease","blend","contact","hand_prop","hand_weight","gesture","through_door","entrance","view"},"actor "+name)
        ease(raw)
        if "preset" in raw and raw["preset"] not in presets()["performance"]:fail("unknown acting preset")
        if "blend" in raw:validate_value(raw["blend"],(0,1.5),"blend")
        if "contact" in raw and not isinstance(raw["contact"],bool):fail("contact must be boolean")
        if "gesture" in raw:
            g=raw["gesture"]
            keys(g,{"id","start","end","strength"},"gesture")
            if g.get("id") not in presets()["gestures"]:fail("unknown gesture preset")
            if not num(g.get("start"),0,duration) or not num(g.get("end"),0,duration) or g["end"]<=g["start"]:
                fail("gesture needs an increasing interval inside the shot")
            if "strength" in g:validate_value(g["strength"],(0,1),"gesture strength")
        if raw.get("view","profile") not in ("front","rear","profile"):
            fail("actor view must be front, rear or profile")
        visual=spec.get("visual",{})
        view=raw.get("view",visual.get("view","profile") if visual.get("subject")==name else "profile")
        if view!="profile" and "hand_prop" in raw:
            fail("choose profile for a bound hand/door reach")
        if "entrance" in raw:
            entry=raw["entrance"]
            keys(entry,{"side","clearance"},"entrance")
            if entry.get("side") not in ("left","right") or not num(entry.get("clearance",.18),.12,.45):
                fail("entrance needs left/right and optional clearance from .12 to .45 of frame width")
            mark=next((a for a in scene.get("actors",[]) if a.get("id")==name),{})
            path=mark.get("x")
            if (not isinstance(path,list) or not path or not isinstance(path[0],list)
                or len(path[0])!=2 or not num(path[0][0],.10,duration)):
                fail("entrance needs a keyed actor x path whose first in-frame mark is after time zero")
            track(path,(-.6,1.8),"entrance x")
            if mark.get("enter") not in (None,0):
                fail("entrance starts offscreen; do not also hide the actor with enter")
        if "hand_prop" in raw and raw["hand_prop"] not in {p.get("id") for p in scene.get("props",[]) if p.get("kind")=="door"}:
            fail("hand_prop must name a door prop")
        if "through_door" in raw and (portal_name is None or not num(raw["through_door"],0,duration)):
            fail("through_door needs a porch.portal and crossing time in this shot")
        if "hand_weight" in raw:
            if "hand_prop" not in raw: fail("hand_weight needs hand_prop")
            track(raw["hand_weight"],(0,1),"hand_weight")
        for k in PARTS.keys() & raw.keys():
            kind=PARTS[k]
            if k in ("arm","far_arm","hand"):kind=(kind,kind)
            track(raw[k],kind or k,k)
    cam=spec.get("camera",{})
    keys(cam,{"preset","ease","x","anchor_y","zoom","follow","offset","focus","blur","roll"},"camera")
    ease(cam)
    if "preset" in cam and cam["preset"] not in presets()["camera"]:fail("unknown camera preset")
    if "follow" in cam and cam["follow"] not in ids:fail("unknown camera target")
    if "follow" in cam and "x" in cam:fail("camera follow and x are mutually exclusive")
    if "follow" in cam and any("entrance" in a for a in bindings.values()):
        fail("entrance needs an independently operated camera, not an actor follow")
    if "focus" in cam:
        if isinstance(cam["focus"],list):
            if not cam["focus"] or any(not isinstance(row,list) or len(row)!=2 or row[1] not in LAYERS for row in cam["focus"]):fail("focus needs known planes")
            track([[a,LAYERS.index(b)] for a,b in cam["focus"]],(0,3),"focus")
        elif cam["focus"] not in LAYERS:fail("unknown focus plane")
    for k,bounds in (("x",(-.6,1.8)),("zoom",(.45,2.8)),("anchor_y",(0,1)),("offset",(-.35,.35)),("blur",(0,6)),("roll",(-20,20))):
        if k in cam:track(cam[k],bounds,k)
    env=spec.get("environment",{})
    keys(env,{"fog","wind","lamp","shadow","rain"},"environment")
    for k in env:track(env[k],(0,2),k)
    edit=spec.get("edit",{})
    keys(edit,{"kind","seconds","prop","direction"},"edit")
    if edit and edit.get("kind") not in {"cut","crossfade","fade_in","fade_out","match","object_wipe"}:fail("unknown edit")
    if edit.get("kind")=="object_wipe":
        props={p.get("id") for p in scene.get("props",[]) if isinstance(p.get("id"),str)}
        if not isinstance(edit.get("prop"),str) or edit["prop"] not in props:
            fail("object_wipe needs an identified prop in the incoming shot")
        if edit.get("direction","right") not in ("left","right"):fail("object_wipe direction must be left or right")
    if "seconds" in edit:validate_value(edit["seconds"],(.03,min(duration,2.0)),"edit duration")
    story=spec.get("story",{})
    keys(story,{"purpose","emotion","motivation","location","continuity_note"},"story")
    for k,v in story.items():
        if not isinstance(v,str) or not v.strip():fail("story "+k+" needs text")
    continuity=spec.get("continuity",{})
    keys(continuity,{"space","axis","actors","props","light","intentional"},"continuity")
    for k in ("space","light"):
        if k in continuity and not isinstance(continuity[k],str):fail("continuity "+k+" needs a string")
    if "axis" in continuity:validate_value(continuity["axis"],"facing","continuity axis")
    if "intentional" in continuity and not isinstance(continuity["intentional"],str):fail("intentional needs a reason")
    for section in ("actors","props"):
        if section in continuity:
            if not isinstance(continuity[section],dict):fail(section+" continuity must be a map")
            for value in continuity[section].values():
                allowed={"look","facing","pose"} if section=="actors" else {"owner","hand","state","x"}
                keys(value,allowed,section)
                for k,v in value.items():
                    if k=="facing":validate_value(v,"facing",k)
                    elif k=="x":validate_value(v,(-.6,1.8),k)
                    elif not isinstance(v,str):fail(section+" "+k+" needs a string")
    events=spec.get("events",{})
    if not isinstance(events,dict):fail("events must be a map")
    for event,t in events.items():validate_value(t,(0,duration),"event "+event)
