"""Depth-aware physical scale review; visual blocking advice, not a camera crop."""
from dataclasses import dataclass
from math import hypot


# Broad art-direction checks, not a building code or a hard limit on fiction.
RANGES = {"doorway": (1.83, 2.65), "eave": (2.30, 5.20),
          "bicycle_tire": (.48, .78), "motorbike_tire": (.40, .74)}
CONTEXT = {"establishing", "extreme_wide", "wide", "medium_wide", "full_body", "two_shot"}


@dataclass(frozen=True)
class Reference:
    name: str
    kind: str
    floor: tuple
    top: tuple
    normal: tuple | None = None
    width: float = 0.

    @property
    def metres(self):
        return self.top[1]-self.floor[1]

    def project(self, cam):
        # Only a plausible, sufficiently frontal opening may calibrate a shot.
        x,_,z=self.floor
        if self.normal:
            dx,dz=cam.x-x,cam.z-z
            view=hypot(dx,dz)
            if view<.01 or (self.normal[0]*dx+self.normal[1]*dz)/view<.21:
                return None
        out=span(cam,self.floor,self.top)
        if out and self.width and self.normal:
            nx,nz=self.normal
            sides=[cam.project((x+a*nz*self.width*.5,self.top[1],z-a*nx*self.width*.5)) for a in (-1,1)]
            if any(s is None for s in sides) or abs(sides[0][0]-sides[1][0])<cam.w*.012:
                return None
        return out


def span(cam,base,top):
    a,b=cam.project(base),cam.project(top)
    if a is None or b is None:
        return None
    x=(a[0]+b[0])*.5/cam.w
    height=(a[1]-b[1])/cam.h
    if not .025<x<.975 or not .025<b[1]/cam.h<a[1]/cam.h<.975 or height<=.007:
        return None
    return dict(x=x,depth=(a[2]+b[2])*.5,screen_height=height)


def stamp(row):
    return {k:round(v,4) if isinstance(v,float) else v for k,v in row.items()}


def review(stage,shot,cfg):
    """Measure physical and projected spans at five actual playback times."""
    refs=getattr(stage.dressing,"scale_refs",())
    if not stage.vehicles and not refs and "scale_reason" not in stage.raw:
        return None
    reasons=set()
    rows=[]
    visible={}
    misleading={}
    grounded={}
    weird=[]
    annotated=stage.raw.get("scale_reason")
    times=sorted({round((shot["frames"]-1)*u/4)/cfg["fps"] for u in range(5)})
    clipped={}
    for t in times:
        cam=stage.camera(t)
        candidates=[]
        for ref in refs:
            mark=ref.project(cam)
            if mark:
                candidates.append((ref,mark))
                if ref.kind in RANGES and not RANGES[ref.kind][0]<=ref.metres<=RANGES[ref.kind][1]:
                    weird.append((ref.name,ref.kind,round(ref.metres,2)))
        moving=[]
        for actor,path,_,_ in stage.actors:
            if stage.people[actor["id"]].get("kind","human")!="human":
                continue
            (x,z),_=stage.position(actor,path,t)
            metres=stage.actor_screen_metres(actor)
            moving.append((actor["id"],"standing",metres,(x,0.,z),(x,metres,z),None))
        for v in stage.vehicles:
            g=v.geometry(t)
            radius=v.radius
            wheel_base=g["wheel"](0.,0.,0.)
            wheel_top=g["wheel"](0.,2*radius,0.)
            tire=span(cam,wheel_base,wheel_top)
            top=g["rider_top"]
            wheel=stamp(dict(metres=radius*2,**(tire or {})))
            if not RANGES[v.kind+"_tire"][0]<=radius*2<=RANGES[v.kind+"_tire"][1]:
                weird.append((v.raw["id"],v.kind+"_tire",round(radius*2,2)))
            moving.append((v.raw["id"],v.kind,top[1],(top[0],0.,top[2]),top,wheel))
        for name,kind,metres,base,top,wheel in moving:
            measure=span(cam,base,top)
            if not measure:
                # An intentional entrance can be off-frame. Count only a near
                # center-subject whose head/feet are cropped along frame height.
                a,b=cam.project(base),cam.project(top)
                if a and b and .15*cam.w<a[0]<.85*cam.w and (a[1]>cam.h*.975 or b[1]<cam.h*.025):
                    clipped[name]=clipped.get(name,0)+1
                continue
            visible[name]=visible.get(name,0)+1
            if measure["screen_height"]>(.30 if kind in ("bicycle","motorbike") else .49):
                clipped[name]=clipped.get(name,0)+1
            indexed=[]
            for ref,mark in candidates:
                depth_factor=max(mark["depth"],measure["depth"])/min(mark["depth"],measure["depth"])
                dx=abs(mark["x"]-measure["x"])
                # Adjacent, similarly deep references actually help viewers
                # compare. Keep far superimposed cues separately for warning.
                if dx>.67:
                    continue
                indexed.append((depth_factor,dx,ref,mark))
            shared=[pair for pair in indexed if pair[0]<=1.38]
            nearby=min(shared,key=lambda p:(0 if p[2].kind=="doorway" else 1,p[0]+p[1]),default=None)
            distant=min((p for p in indexed if p[0]>=1.62 and p[1]<.28 and
                         p[3]["depth"]>measure["depth"] and p[2].kind=="doorway" and
                         p[3]["screen_height"]<measure["screen_height"]*.89),
                         key=lambda p:p[0]+p[1],default=None)
            if nearby:
                grounded[name]=grounded.get(name,0)+1
            elif distant:
                misleading[name]=misleading.get(name,0)+1
            row=dict(t=round(t,3),id=name,kind=kind,metres=round(metres,4),**stamp(measure))
            if wheel:
                row["front_tire"]=wheel
            for key,comparison in (("same_depth_cue",nearby),("distant_cue",distant)):
                if comparison:
                    factor,_,reference,data=comparison
                    row[key]=stamp(dict(name=reference.name,kind=reference.kind,metres=reference.metres,
                                        depth_ratio=factor,**data))
            rows.append(row)
    if not annotated:
        for name,kind,metres in sorted(set(weird)):
            reasons.add(f"{name}: unusual real-world {kind} dimension ({metres:.2f} m); check authored metres")
        if shot["shot_type"] in CONTEXT:
            for name,n in misleading.items():
                if n>=2 and n>grounded.get(name,0) and n>=visible[name]*.40:
                    reasons.add(f"{name}: nearer subject dwarfs distant doors with no comparable-depth cue")
            for name,n in clipped.items():
                if n>=2:
                    reasons.add(f"{name}: large or vertically cropped subject in a wide/full-body shot")
    result=dict(samples=rows,notes=sorted(reasons),
                cue_method="Projected reference panel; confirm against final pixels for occlusion and contrast.")
    if annotated:
        result["intentional"]=annotated
    return result
