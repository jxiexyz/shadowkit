"""Episode-owned silhouette contours attached to the live Kelir puppet."""
from math import atan2, cos, isfinite, pi, radians, sin

from PIL import Image, ImageDraw

from .common import font, validate

VIEWS = ("front", "profile", "rear")


def validate_design(design):
    validate("character_design", design)
    seen = set()
    for part in design.get("parts", []):
        name = part["id"]
        if name in seen:
            raise ValueError(f"duplicate silhouette part: {name}")
        seen.add(name)
        pts = part.get("points", [part.get("center", [0, 0]), part.get("radius", [1, 1])])
        if any(not isfinite(c) for p in pts for c in p):
            raise ValueError(f"non-finite silhouette part: {name}")
        if part["shape"] == "polygon":
            area = sum(x*v-u*y for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]))
            if abs(area) < .0001:
                raise ValueError(f"collapsed silhouette polygon: {name}")
        elif any(abs(c)+r > .65 for c,r in zip(part["center"],part["radius"])):
            raise ValueError(f"ellipse leaves the silhouette work area: {name}")
    if any(not isfinite(n) for n in [*design.get("proportions",{}).values(),design.get("height_m",1.)]):
        raise ValueError("non-finite silhouette proportion")


def parts(pen, person, view, layer, anchors):
    for p in person.get("design",{}).get("parts",[]):
        if view not in p.get("views",VIEWS) or p.get("layer","over") != layer:
            continue
        (ax,ay), rot = anchors[p["anchor"]]
        if p.get("orientation","joint")=="upright":
            rot=0
        cc,ss=cos(rot),sin(rot)
        points=p.get("points")
        if points is None:
            x,y=p["center"]
            u,v=p["radius"]
            points=[(x+u*cos(i*pi/18),y+v*sin(i*pi/18)) for i in range(36)]
        pen.poly([(ax+x*cc+y*ss,ay-x*ss+y*cc) for x,y in points])


def profile_anchors(j, hand_index):
    out={k:(j[k],radians(j["head_angle"] if k=="head" else j["lean"]))
         for k in ("head","shoulder","hip")}
    for side in ("left","right"):
        elbow,wrist=j["arms"][hand_index("profile",side)]
        out[side+"_hand"]=(wrist,atan2(wrist[0]-elbow[0],elbow[1]-wrist[1]))
    return out


def sheet(folder, people):
    """Neutral and stepped poses use exactly the render rig, not classic thumbnails."""
    from .silhouette_rig import figure_image
    folder.mkdir(parents=True,exist_ok=True)
    for person in people:
        page=Image.new("RGB",(810,565),"#271b17")
        draw=ImageDraw.Draw(page)
        draw.text((22,15),f'{person["name"]} / {person["id"]}',font=font(24,False),fill="#f0d9aa")
        subtitle=(f'{person["design"].get("height_m", 1.66):.2f} m • authored Kelir silhouette'
                  if person.get("design") else "Kelir stock silhouette")
        draw.text((22,46),subtitle,font=font(14,False),fill="#dfb786")
        for i,view in enumerate(VIEWS):
            for row,(action,t) in enumerate((("stand",0),("walk",.48))):
                x,y=24+i*264,81+row*233
                box=Image.new("RGB",(234,212),"#c8965f")
                b=ImageDraw.Draw(box)
                b.line((12,180,222,180),fill="#946334")
                im,(ox,oy)=figure_image(person,action,t,143,extra={"view":view,"no_pattern":True})
                box.paste(im,(round(117-ox),round(180-oy)),im)
                page.paste(box,(x,y))
                draw.text((x+10,y+185),f"{view} / {action}",font=font(14,False),fill="#2b211b")
        page.save(folder/f"{person['id']}.jpg",quality=95)
