"""Assistive directing QC. Warnings complement, never replace, artistic review."""
from itertools import pairwise
from math import hypot
from . import cinematic
from .common import load, save

def finding(shot, category, description, correction, severity="warning"):
    return dict(shot=shot,category=category,description=description,
                severity=severity,suggested_correction=correction)

def continuity(shots):
    rows=[]
    for before,now in pairwise(shots):
        a=before.get("kelir",{}).get("direction_v2",{}).get("continuity",{})
        b=now.get("kelir",{}).get("direction_v2",{}).get("continuity",{})
        if not a.get("space") or a.get("space")!=b.get("space") or b.get("intentional"):
            continue
        pairs=[("camera axis",a.get("axis"),b.get("axis")),("light/time",a.get("light"),b.get("light"))]
        for sect, fields in (("actors",("look","facing","pose")),("props",("owner","hand","state","x"))):
            old,new=a.get(sect,{}),b.get(sect,{})
            pairs.extend((f"{name} {k}",old[name].get(k),new[name].get(k))
                         for name in old.keys()&new.keys() for k in fields)
            if sect=="props":
                pairs.extend((f"{name} disappears",True,False) for name in old.keys()-new.keys())
        for key,v,w in pairs:
            if v is not None and w is not None and v!=w:
                rows.append(finding(now["id"],"continuity",f"{key}: {v} → {w} after {before['id']}",
                                    "Carry the previous state or explain the intentional change."))
        def actors(shot):
            return {r["id"]:r for r in shot.get("kelir",{}).get("actors",[]) if "id" in r}
        old,new=actors(before),actors(now)
        for name in old.keys()&new.keys():
            x=cinematic.sample(old[name].get("x",.4),before["duration"])
            y=cinematic.sample(new[name].get("x",.4),0)
            threshold=.095
            if abs(x-y)>threshold:
                rows.append(finding(now["id"],"continuity",f"{name} jumps {abs(x-y):.2f} stage widths at cut",
                                    "Carry the end x into the next shot, or declare the cut intentional."))
    return rows

def motion_checks(stage, shot, fps):
    from .silhouette_rig import skeleton, P
    findings=[]
    sample_count=0
    for a in stage.scene.get("actors",[]):
        name=a["id"]
        if name not in stage.direction.get("actors",{}):
            continue
        person=dict(stage.by_id[name],**a.get("look",{}))
        if person.get("kind")!="human" or a.get("action") in ("bike","cycle","ride","bike_push"):
            continue
        path=a.get("x",.4)
        body=a.get("height",.34)*person.get("height",1.)
        facing=a.get("facing",1)
        if isinstance(path,list) and "facing" not in a:
            facing=1 if path[-1][1]>=path[0][1] else -1
        last=None
        errors=set()
        step=max(1,round(fps/12))
        for i in range(0,shot["frames"],step):
            t=i/fps
            if t<a.get("enter",0) or t>a.get("exit",shot["duration"]):
                continue
            x=cinematic.sample(path,t,a.get("ease","ease_in_out"))
            pose,stats=stage.authored_pose(a,person,t,body,x,facing)
            skeleton_now=skeleton(pose,person.get("build","adult"))
            sample_count+=1
            if stats["desired_hand"] and stats["hand_weight"]>=.98:
                wrist=skeleton_now["arms"][0][1]
                tgt=stats["desired_hand"]
                if hypot(wrist[0]-tgt[0],wrist[1]-tgt[1])>.05:
                    errors.add("reach")
            cw,ch=stage.rect[2:]
            scale=stats["world_body"]*stage.unit_height*stage.xs/cw
            feet=[(x+ankle[0]*scale*stats["facing"],ankle[1]) for _,ankle in skeleton_now["legs"]]
            if (last and stats["contact"] and stats["advancing"] and last[0]["advancing"]
                    and stats["action"] in cinematic.CONTACT and last[0]["action"]==stats["action"]
                    and last[0]["facing"]==stats["facing"]):
                for j,(curr,prev) in enumerate(zip(feet,last[1])):
                    phase=(stats["stance_phase"]+.5*j)%1
                    prev_phase=(last[0]["stance_phase"]+.5*j)%1
                    if .025<prev_phase<phase<.475 and abs(curr[1]-P["ankle"])<.014 and abs(prev[1]-P["ankle"])<.014:
                        if abs(curr[0]-prev[0])>.008:
                            errors.add("slip")
            last=(stats,feet)
        if "reach" in errors:
            findings.append(finding(shot["id"],"contact",name+" reaches outside sampled arm length",
                "Move the actor closer, lower the handle, or shorten the held gesture."))
        if "slip" in errors:
            findings.append(finding(shot["id"],"animation",name+" has detectable stance-foot drift",
                "Check the stride/turn and blend at the affected world marks."))
    return findings,sample_count


def opening_findings(ep,shots,cfg):
    """Advisory check on the first narrative picture, not on title/end cards."""
    if (cfg.get("style_preset")!="kelir_malam" or
        not (cfg.get("location_first") or any(
            s.get("kelir",{}).get("direction_v2") for s in shots))):
        return []
    first=next((s for s in shots if s["layout"] not in ("title","end")),None)
    if first is None:
        return []
    from .kelir_stage import KelirStage, GROUND_Y
    st=KelirStage(ep,first,cfg,(180,320))
    if st.perspective is not None:
        return []
    problems=[]
    if first["shot_type"] in ("medium_close","close_up","extreme_close","insert","low_insert","over_shoulder"):
        problems.append("first narrative picture is framed as a close-up or insert")
    near=set()
    times=(0,first["duration"]*.25,first["duration"]*.55)
    if st.screen is not None:
        for t in times:
            for mark in st.screen.raw.get("actors",[]):
                if mark.get("enter",0)<=t<mark.get("exit",first["duration"]):
                    x,_,h=st.screen.actor_mark(mark,t)
                    if h>.22 and 0<x<1:
                        near.add(mark["id"])
        if near:
            problems.append("foreground-size performer(s): "+", ".join(sorted(near)))
        return [finding(first["id"],"opening",p,
                  "Orient through an empty or distant shadow-screen composition before tight inserts.") for p in problems]
    for t in times:
        cx,cy,cw,ch=st.rect
        _,zoom,_=st.camera(t)
        for mark in st.scene.get("actors",[]):
            if mark.get("action")=="absence" or t<(mark.get("enter") or 0):
                continue
            if mark.get("exit") is not None and t>mark["exit"]:
                continue
            name=mark["id"]
            person=st.by_id.get(name,{})
            from .silhouette_rig import BUILDS
            scale=BUILDS.get(person.get("build"),BUILDS["adult"])["height"]
            h=mark.get("height",.34)*person.get("height",1)*scale*zoom
            x=cinematic.sample(mark.get("x",.4),t,mark.get("ease","ease_in_out"))
            sx,sy=st.rolled(t,*st.to_screen(t,x,mark.get("ground",GROUND_Y)))
            if h*st.unit_height/ch>.22 and -cw*.05<sx<cw*1.05 and 0<sy<ch*1.1:
                near.add(name)
    if near:
        problems.append("foreground-size performer(s): "+", ".join(sorted(near)))
    return [finding(first["id"],"opening",p,
        "Show the place or atmosphere first; keep intentional actors or objects distant, then cut closer.") for p in problems]


def opening_cut_findings(ep,shots,cfg):
    """Flag near-identical gates where an immediately visible foreground actor appears."""
    if cfg.get("style_preset")!="kelir_malam":
        return []
    first_two=[s for s in shots if s["layout"] not in ("title","end")][:2]
    if len(first_two)!=2:
        return []
    before,after=first_two
    da=before.get("kelir",{}).get("direction_v2",{})
    db=after.get("kelir",{}).get("direction_v2",{})
    if (not (da and db) or before["location"]!=after["location"]
        or db.get("continuity",{}).get("intentional")):
        return []
    from .kelir_stage import KelirStage, GROUND_Y
    a=KelirStage(ep,before,cfg,(180,320))
    b=KelirStage(ep,after,cfg,(180,320))
    t=max(0,before["duration"]-1/cfg["fps"])
    al,au,ar,ab=a.view(t)
    bl,bu,br,bb=b.view(0)
    if (a.scene.get("set")!=b.scene.get("set") or abs((ar-al)/(br-bl)-1)>.18
        or abs((al+ar)-(bl+br))>.34*(br-bl)
        or abs((au+ab)-(bu+bb))>.16*(bb-bu)):
        return []
    previous={p["id"] for p in a.scene["actors"] if p.get("action")!="absence"}
    _,zoom,_=b.camera(0)
    for p in b.scene["actors"]:
        if p["id"] in previous or p.get("action")=="absence" or p.get("enter",0)>0:
            continue
        x=cinematic.sample(p.get("x",.4),0,p.get("ease","ease_in_out"))
        body=p.get("height",.34)*zoom*b.unit_height/b.rect[3]
        floor=p.get("ground",GROUND_Y)
        if bl+.04*(br-bl)<x<br-.04*(br-bl) and bu<floor<bb and body>.15:
            return [finding(after["id"],"opening_cut",f"{p['id']} appears already in frame on a nearly unchanged setup",
                "Let them enter from a frame edge or change camera distance/angle and preserve screen direction; explain intentional reveals.")]
    return []


def pov_findings(shots,index,pov,cfg):
    shot=shots[index]
    notes=[]
    def warn(message,suggestion):
        notes.append(finding(shot["id"],"pov",message,suggestion))
    def context(other):
        if pov["viewer"] not in other["characters"]:
            return False
        prior=other.get("kelir",{}).get("perspective",{})
        current=shot["kelir"]["perspective"]
        if prior.get("pov",{}).get("viewer")==pov["viewer"]:
            return False
        a,b=prior.get("world",{}),current["world"]
        if a.get("id") and b.get("id"):
            return a["id"]==b["id"]
        return other["location"]==shot["location"]
    if pov["viewer"]:
        if index==0 or not context(shots[index-1]):
            warn("Eye POV begins without an adjacent shot establishing its viewer",
                 "Show who is looking and establish their gaze, unless hiding the viewer is intentional.")
        if index==len(shots)-1 or not context(shots[index+1]):
            warn("Eye POV has no adjacent viewer reaction or return to space",
                 "Consider a reaction or a geography cut when useful; do not add a cut just to satisfy a rule.")
    if pov["kind"]:
        safe=lambda b: (.055<=b[0] and .085<=b[1] and b[2]<=.945
                        and b[3]<=(.79 if cfg.get("subtitles") else .91)
                        and b[2]-b[0]>=(.31 if pov["kind"]=="phone" else .34))
        if any(not f.get("front") or not safe(f["bounds"]) for f in pov["samples"]):
            warn("Evidence face is too small, back-facing, or outside the safe frame at a sample",
                 "Aim from the readable side, adjust the lens or mount, and leave a separate subtitle zone.")
        if shot["duration"]+.001<pov["minimum_hold"]:
            warn("Evidence may not stay up long enough to read",
                 f"Try at least {pov['minimum_hold']:.2f} s, shorten the copy, or hold the frame.")
    return notes


def opening_title_review(ep,shots,cfg):
    from . import opening_title as op
    from .caption_track import read as read_captions
    from .render_engine import make_stage
    cue=op.read(ep,shots,cfg)
    if cue is None:
        return None,[]
    s=next(row for row in shots if row["id"]==cue.shot)
    stage=make_stage(ep,s,cfg,(360,640))
    findings=[]
    rubric=[]
    for t in cue.samples():
        row=op.sample(cue,stage.frame(t,title_overlay=False))
        rubric.append(dict(t=round(t,3),**row))
    if any(q["behind_luma_p90"]>94 or q["behind_luma_span"]>54 for q in rubric):
        findings.append(finding(s["id"],"opening_title","Busy or bright pixels under the title at full opacity",
           "Recompose the real opening so lettering has negative space and does not cover the story subject."))
    if cue.font_name!="Creepster":
        findings.append(finding(s["id"],"opening_title",
            "Bundled fallback font used; Creepster did not cover this text or was unavailable",
            "Use a short Creepster-supported title if the horror face is required.","note"))
    capt=read_captions(ep,shots,cfg) if cfg.get("subtitles",True) else None
    clips=(capt or {}).get("cues",[])
    overlaps=[r["index"] for r in clips if r["start"]<s["start"]+cue.end and
              r["end"]>s["start"]+cue.start]
    if overlaps:
        findings.append(finding(s["id"],"opening_title","Title and authored captions briefly compete for attention",
            "Watch both at speed. Bands are separate; if there is too much to read together, shift the title cue, not the recorded narration.","note"))
    if s["start"]+cue.start<.35:
        findings.append(finding(s["id"],"opening_title","Title starts before the place can establish itself",
            "Give the audience a short unobstructed view of the location before lettering comes in.","note"))
    return dict(shot=s["id"],location=s["location"],world=cue.world,text=cue.text,
                start=cue.start,end=cue.end,fade=[cue.fade_in,cue.fade_out],
                position=cue.position,color=cue.color,backing=cue.backing,font=cue.font_name,
                simultaneous_caption_cues=overlaps,samples=rubric,
                limit="Samples measure background contrast only, not cultural or story relevance."),findings


def analyze(ep, shots, cfg, save_frames=False):
    from .kelir_stage import GROUND_Y
    from .render_engine import make_stage
    issues=continuity(shots)+opening_findings(ep,shots,cfg)+opening_cut_findings(ep,shots,cfg)
    title,title_notes=opening_title_review(ep,shots,cfg)
    issues.extend(title_notes)
    from .perspective_stage import continuity as metric_continuity
    from .screen_crossing import cut_issue
    for previous,current in zip(shots,shots[1:]):
        if issue:=cut_issue(previous,current):
            issues.append(finding(current["id"],"screen_geography",issue,
                          "Keep bridge deck, channel, landings and flow consistent, or give an intentional reason."))
        issues.extend(finding(current["id"],"perspective_continuity",message,
                      "Carry over the world mark and hand or explain the cut explicitly.")
                      for message in metric_continuity(previous,current))
    report=[]
    for index,s in enumerate(shots):
        k=s.get("kelir",{}).get("direction_v2")
        if k is None and not any(n in s.get("kelir",{}) for n in ("perspective","screen")):
            continue
        stage=make_stage(ep,s,cfg,(180,320))
        if stage.screen is not None:
            summary=stage.screen.summary()
            report.append(dict(shot=s["id"],screen=summary))
            if save_frames:
                folder=ep/"cinematic_review"
                folder.mkdir(exist_ok=True)
                for name,sample in zip(("in","mid","out"),summary["samples"]):
                    stage.frame(sample["t"]).save(folder/f'{s["id"]}-{name}.jpg',quality=88)
            continue
        if stage.perspective is not None:
            summary=stage.perspective.summary(s,cfg)
            report.append(dict(shot=s["id"],perspective=summary))
            for note in summary.get("metric_scale",{}).get("notes",[]):
                issues.append(finding(s["id"],"metric_scale",note,
                    "Keep credible metres. Compare a door or eave beside the subject at matching depth; move the camera/marks or document intended exaggeration in scale_reason."))
            pov=summary.get("pov")
            if pov:
                issues.extend(pov_findings(shots,index,pov,cfg))
            riders={v.get("rider") for v in summary.get("vehicles",[])}
            if not summary["samples"] and set(s["characters"])-{(pov or {}).get("viewer")}-riders:
                issues.append(finding(s["id"],"perspective","No cast in front of the camera on sampled frames",
                                      "Check eye line, ground marks and near-plane distance."))
            if save_frames:
                folder=ep/"cinematic_review"
                folder.mkdir(exist_ok=True)
                for name,t in (("in",0),("mid",s["duration"]*.5),("out",max(0,s["duration"]-1/cfg["fps"]))):
                    stage.frame(t).save(folder/f'{s["id"]}-{name}.jpg',quality=88)
            continue
        track_length=s["duration"]
        positions=[]
        times=[0.,track_length*.25,track_length*.5,track_length*.75,max(0.,track_length-1/cfg["fps"])]
        off=set()
        too_big=set()
        for t in times:
            x,zoom,ay=stage.camera(t)
            cx,cy,cw,ch=stage.rect
            positions.append((round(t,3),round(x,3),round(ay,3),round(zoom,3)))
            for a in stage.scene.get("actors",[]):
                if t<a.get("enter",0) or t>a.get("exit",track_length) or a.get("action")=="absence":
                    continue
                actor=a["id"]
                ax=cinematic.sample(a.get("x",.4),t,a.get("ease","ease_in_out"))
                sx,sy=stage.rolled(t,*stage.to_screen(t,ax,a.get("ground",GROUND_Y)))
                size=a.get("height",.34)*stage.by_id[actor].get("height",1)*stage.unit_height*zoom
                if s["shot_type"] in ("wide","full_body","establishing","medium_wide","two_shot"):
                    margin=max(4,.16*size)
                    entry=k.get("actors",{}).get(actor,{}).get("entrance")
                    entering=bool(entry and t<a["x"][1][0])
                    if (sx<margin or sx>cw-margin or sy>ch+3 or sy-size<0) and not entering:
                        off.add(actor)
                    if size/ch>.8:too_big.add(actor)
        for actor in sorted(off):
            issues.append(finding(s["id"],"framing",actor+" approaches or leaves portrait safe area",
                                 "Review first/middle/last render; adjust actor marks or camera track, not cast scale by default."))
        for actor in sorted(too_big):
            issues.append(finding(s["id"],"scale",actor+" fills more than 80% of the wide picture",
                                 "Compare with the floor and nearby architecture; use a tighter shot label if intentional."))
        if should_warn_speed(positions):
            issues.append(finding(s["id"],"camera", "Abrupt sampled camera displacement or zoom",
                                 "Ease changes with a longer keyframe span; check at real speed."))
        if not k.get("story",{}).get("purpose"):
            issues.append(finding(s["id"],"story","No visual purpose authored",
                                 "Write what changes for the viewer during this shot.", "note"))
        motion,samples=motion_checks(stage,s,cfg["fps"])
        issues.extend(motion)
        row=dict(shot=s["id"],camera_samples=positions,motion_samples=samples,events=k.get("events",{}),
                 purpose=k.get("story",{}).get("purpose"))
        if "setup" in k:
            row["setup"]=k["setup"]["id"]
            row["depth_parallax"]=stage.depth_planes
        if "visual" in k:
            visual=k["visual"]
            row["visual"]={**visual,"resolved_setting":cinematic.visual_setting(visual),"effective_set":stage.scene.get("set"),
                           "effective_actor_view":k.get("actors",{}).get(visual["subject"],{}).get("view",visual.get("view","profile"))
                           if visual["subject"]!="environment" else None}
            expected=cinematic.catalog("settings",cinematic.visual_setting(visual))["scene"]
            overridden=[key for key,value in expected.items() if stage.scene.get(key)!=value]
            if overridden and not visual.get("override_reason"):
                issues.append(finding(s["id"],"visual_setting","Setting overridden: "+", ".join(overridden),
                                      "Review the narrated place or note why the visual departure is intentional.","note"))
            if s["narration"] and not visual.get("quote"):
                issues.append(finding(s["id"],"visual_basis","Narrated shot has no quoted evidence for visual intent",
                                      "Quote a phrase that motivates the place or action.","note"))
        report.append(row)
        if save_frames:
            folder=ep/"cinematic_review"
            folder.mkdir(exist_ok=True)
            for suffix,i in (("in",0),("mid",2),("out",4)):
                stage.frame(times[i]).save(folder/f'{s["id"]}-{suffix}.jpg',quality=88)
    sfx=ep/"sfx.json"
    if sfx.is_file():
        from .audio_engine import sound_diagnostics
        issues.extend(sound_diagnostics(ep,shots))
    from .narration_sync import sheet
    data=dict(shots=report,findings=issues,limit="Samples flag candidates; confirm acting, continuity and tension by watching at speed.")
    if title:
        data["opening_title"]=title
    cues=sheet(ep,shots)
    if cues:
        data["narration_cues"]=cues
    from .story_editorial import for_review
    story_pass=for_review(ep,shots)
    if story_pass is not None:
        data["story_edit"]=story_pass
    return data

def should_warn_speed(samples):
    for a,b in pairwise(samples):
        dt=b[0]-a[0]
        if dt>0 and (hypot(b[1]-a[1],b[2]-a[2])/dt>.55 or abs(b[3]-a[3])/dt>1.25):
            return True
    return False

def write(ep, shots, cfg):
    data=analyze(ep,shots,cfg,True)
    save(ep/"cinematic_review.json",data)
    return data
