"""Episode-local world pieces compiled into the Kelir metric depth renderer."""
from dataclasses import replace
from functools import lru_cache
from math import cos, hypot, isfinite, radians, sin
from random import Random

from . import environment_world as ew
from .common import config, load, validate
from .room_shell import Room

FIELDS={
    "box":({"at","size","material"},{"base_y","tone"}),
    "surface":({"points","material"},{"layer","tone","scale_kind"}),
    "tree":({"at","height","form"},set()),
    "lamp":({"at","height"},set()),
    "fence":({"at","length"},set()),
    "module":({"name","at"},{"yaw","scale"}),
}


def read(ep):
    file=ep/"worlds.yaml"
    if not file.is_file():
        return {}
    # Cache across frames/shot QC, but any edit invalidates the source contract.
    st=file.stat()
    return _read(file,st.st_mtime_ns,st.st_size)


@lru_cache(maxsize=12)
def _read(file,_mtime,_size):
    return check(load(file))


def _finite(obj):
    if isinstance(obj,dict):
        return all(_finite(v) for v in obj.values())
    if isinstance(obj,list):
        return all(_finite(v) for v in obj)
    return not isinstance(obj,float) or isfinite(obj)


def area(pts):
    # Newell's normal is reliable for a plate in any orientation.
    pairs=list(zip(pts,pts[1:]+pts[:1]))
    return tuple(sum((a[i]-b[i])*(a[j]+b[j]) for a,b in pairs) for i,j in ((1,2),(2,0),(0,1)))


def scale_reference(node,scope):
    pts=node["points"]
    normal=area(pts)
    side=hypot(normal[0],normal[2])
    ordered=sorted(pts,key=lambda p:p[1])
    if (len(pts)!=4 or side<.01 or abs(normal[1])>.016*side
        or ordered[1][1]-ordered[0][1]>.016 or ordered[3][1]-ordered[2][1]>.016):
        raise ValueError(f"{scope}/{node['id']}: scale_kind needs a vertical four-corner panel, with a horizontal sill and top")
    center=lambda a,b:tuple((x+y)/2 for x,y in zip(a,b))
    width=hypot(ordered[0][0]-ordered[1][0],ordered[0][2]-ordered[1][2])
    return ew.Reference(node["id"],node["scale_kind"],center(*ordered[:2]),center(*ordered[2:]),
                        (normal[0]/side,normal[2]/side),width)


def _items(nodes,scope):
    ids=set()
    for node in nodes:
        name=node["id"]
        if name in ids:
            raise ValueError(f"{scope}: duplicate object ID {name}")
        ids.add(name)
        need,optional=FIELDS[node["kind"]]
        fields=node.keys()-{"id","kind"}
        if not need<=fields or fields-need-optional:
            raise ValueError(f"{scope}/{name}: {node['kind']} needs {sorted(need)} and accepts {sorted(optional)}")
        if node["kind"]=="surface":
            pts=node["points"]
            v=area(pts)
            strength=sum(a*a for a in v)**.5
            if strength<.0001:
                raise ValueError(f"{scope}/{name}: collapsed surface")
            if any(abs(sum(a*(x-y) for a,x,y in zip(v,p,pts[0])))/strength>.016 for p in pts[1:]):
                raise ValueError(f"{scope}/{name}: surface must be coplanar")
            if node.get("layer")=="ground" and any(abs(p[1])>.075 for p in pts):
                raise ValueError(f"{scope}/{name}: only y≈0 surfaces can use the ground layer")
            if "scale_kind" in node:
                scale_reference(node,scope)
        if node["kind"]=="box" and node.get("base_y",0)+node["size"][1]>28:
            raise ValueError(f"{scope}/{name}: box height exceeds world bounds")
    return nodes


def check(data):
    validate("authored_worlds",data)
    if not _finite(data):
        raise ValueError("worlds.yaml contains non-finite coordinates")
    mods=data.get("modules",{})
    for k,nodes in mods.items():
        _items(nodes,"module "+k)
        if any(n["kind"]=="module" for n in nodes):
            raise ValueError("scenery modules cannot nest; compose them in a world")
    base_sets=config("perspective_sets")
    for key,world in data["worlds"].items():
        nodes=_items(world["objects"],"world "+key)
        palette=world.get("palette","orchard_dusk")
        if palette not in ew.PALETTES:
            raise ValueError(f"{key}: unknown palette {palette}")
        base=world.get("base")
        if base and (base not in base_sets or base_sets[base]["kind"] not in ew.KINDS):
            raise ValueError(f"{key}: base must use a composed environment recipe")
        materials=set(ew.PALETTES[palette])|world.get("materials",{}).keys()
        if world.get("setting")=="interior" and "enclosure" not in world:
            raise ValueError(f"{key}: interior requires enclosure (walls, floor and ceiling)")
        if "enclosure" in world:
            if base or world.get("setting")=="exterior":
                raise ValueError(f"{key}: an enclosure is interior and does not inherit an outdoor base")
            Room(world["enclosure"],materials)
        total=0
        for n in nodes:
            group=[n]
            if n["kind"]=="module":
                if n["name"] not in mods:
                    raise ValueError(f"{key}/{n['id']}: unknown module {n['name']}")
                group=mods[n["name"]]
            total+=len(group)
            for obj in group:
                if "material" in obj and obj["material"] not in materials:
                    raise ValueError(f"{key}/{n['id']}: unknown material {obj['material']}")
        if total>650:
            raise ValueError(f"{key}: maximum 650 expanded scenery pieces")
    return data


class AuthoredWorld(ew.World):
    def __init__(self,world,modules):
        palette=world.get("palette","orchard_dusk")
        self.palette={**ew.PALETTES[palette],**world.get("materials",{})}
        self.spec={"fog_distance":world.get("fog_distance",27)}
        self.kind="authored"
        self.haze=1.
        self.rng=Random(world.get("seed",0))
        self.ground_images={}
        self.features={}
        self.faces=[]
        self.wind_roots={}
        self.scale_refs=[]
        self.built=[]
        if "base" in world:
            base=ew.World(config("perspective_sets")[world["base"]],{"seed":world.get("seed",0),"palette":palette})
            self.faces.extend(base.faces)
            self.wind_roots.update(base.wind_roots)
            self.scale_refs.extend(base.scale_refs)
            self.features.update(base.features)
        self.authored_start=len(self.faces)
        self.room=Room(world["enclosure"],self.palette) if "enclosure" in world else None

        for node in world["objects"]:
            if node["kind"]!="module":
                self.make(node)
                self.built.append(node["id"])
                continue
            start=len(self.faces)
            first_ref=len(self.scale_refs)
            for member in modules[node["name"]]:
                self.make(member)
                self.built.append(node["id"]+"/"+member["id"])
            self.move_faces(start,node,first_ref)
            self.mark("module_instances")
        if self.room:
            if any(not self.room.point_inside(*p) for face in self.faces for p in face.points):
                raise ValueError("authored scenery extends outside its closed enclosure")
            self.features["enclosure_walls"]=4
            self.features["intentional_openings"]=len(self.room.openings)

    def shell_marks(self,cam,look,weather=None):
        result=[]
        if not self.room:
            return result
        for points,material,tone in self.room.faces:
            xy=cam.polygon(points)
            if len(xy)<3:
                continue
            depth=sum(cam.local(p)[2] for p in points)/len(points)
            floor=all(p[1]==0 for p in points)
            c=look.material(ew.tint(self.palette[material],tone),depth,material,floor,
                            fog_distance=self.spec["fog_distance"])
            if weather and (weather.lights or weather.flash):
                c=weather.tint(c,tuple(sum(axis)/len(points) for axis in zip(*points)))
            result.append((-1,depth,xy,c))
        return result


    def make(self,n):
        kind=n["kind"]
        material=n.get("material")
        tone=n.get("tone",1.)
        if kind=="surface":
            layer=0 if n.get("layer")=="ground" else 1
            self.face(n["points"],material,tone,layer)
            if "scale_kind" in n:
                self.scale_refs.append(scale_reference(n,"authored world"))
        else:
            x,z=n["at"]
            if kind=="box":
                w,h,d=n["size"]
                y=n.get("base_y",0.)
                self.box(x-w/2,z-d/2,w,d,y,y+h,material,tone)
            elif kind=="tree":
                self.tree(x,z,n["height"],n["form"])
            elif kind=="lamp":
                self.lamp(x,z,1,n["height"])
            elif kind=="fence":
                self.fence(x,z,n["length"],.05)
        self.mark(kind+"_pieces")

    def move_faces(self,start,n,first_ref):
        angle=radians(n.get("yaw",0.))
        c,s=cos(angle),sin(angle)
        k=n.get("scale",1.)
        a,b=n["at"]
        def point(p):
            x,y,z=p
            return a+k*(x*c+z*s), k*y, b+k*(z*c-x*s)
        for i in range(first_ref,len(self.scale_refs)):
            ref=self.scale_refs[i]
            x,z=ref.normal
            self.scale_refs[i]=replace(ref,name=n["id"]+"/"+ref.name,floor=point(ref.floor),top=point(ref.top),
                                       normal=(x*c+z*s,z*c-x*s),width=ref.width*k)
        for i in range(start,len(self.faces)):
            f=self.faces[i]
            if i in self.wind_roots:
                x,z,h=self.wind_roots[i]
                rx,_,rz=point((x,0.,z))
                self.wind_roots[i]=(rx,rz,h*k)
            normal=f.normal
            if normal:
                x,z=normal
                normal=(x*c+z*s,z*c-x*s)
            self.faces[i]=replace(f,points=tuple(point(p) for p in f.points),
                                   normal=normal,sort_at=point(f.sort_at) if f.sort_at else None,
                                   bias=f.bias*k)
