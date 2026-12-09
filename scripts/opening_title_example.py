"""Install one optional opening-title proof using the ordinary episode workflow."""
import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml
from core import orchestrator
from core.common import ROOT,digest,load,save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",choices=("rumpun","teras"),required=True)
    p.add_argument("--episode",required=True)
    p.add_argument("--small",action="store_true")
    a=p.parse_args()
    ep=orchestrator.init(a.episode)
    if a.scene=="rumpun":
        title="Lentera di Rumpun"
        where,world,preset="bamboo_grove","rumpun_sumur","bamboo_arch"
        line="Di ujung rumpun bambu, lentera yang sudah mati menyala lagi."
        quote="di ujung rumpun bambu".capitalize()
        position,color,backing="upper","blood","soft"
        series=[
          dict(position=[[0,[.17,-.62]],[4.20,[-.19,-.62]]],aim=[0,11],eye=1.68,fov=50,horizon=.49),
          dict(position=[.33,2.65],aim=[.32,10.7],eye=1.42,fov=43,horizon=.47),
        ]
        marks=[dict(id="LENTERA",kind="lantern",position=[.82,8.9])]
        continuation="Cahayanya jatuh ke tanah, tapi tak ada orang di sekitar."
    else:
        title="Ketukan dari Teras"
        where,world,preset="residential","gang_pulasan","housing_lane"
        line="Dari teras rumah ujung gang, ada ketukan padahal pintunya tertutup."
        quote="teras rumah ujung gang"
        position,color,backing="upper","ember","none"
        series=[
          dict(position=[-3.9,4.4],aim=[1.15,7.20],eye=1.56,fov=58,horizon=.49),
          dict(position=[-.58,4.62],aim=[3.47,7.93],eye=1.64,fov=45,horizon=.49),
        ]
        marks=[]
        continuation="Lampu kecil di atas pintu baru menyala setelah ketukan ketiga."
    title_spec=dict(shot="SH001",location=where,world=world,quote=quote,text=title,
                    start=.63,end=3.91,fade_in=.32,fade_out=.43,position=position,color=color,backing=backing)
    story=f"# {title}\n\n{line} {continuation}\n"
    def write(name,v):
        (ep/name).write_text(yaml.safe_dump(v,sort_keys=False,allow_unicode=True),encoding="utf-8")
    (ep/"story.md").write_text(story,encoding="utf-8")
    write("opening_title.yaml",title_spec)
    scene=dict(preset=preset,id=world,landmarks=marks)
    durations=(126,114)
    beats=[]
    for i,(txt,cam,frames) in enumerate(zip((line,continuation),series,durations)):
        direction=dict(location=where,shot_type="establishing" if i==0 else "wide",
                       characters=[],movement="static",angle="ruang kosong sebelum aksi" if i==0 else
                       "sudut baru pada petunjuk, tanpa judul",
                       kelir=dict(perspective=dict(world=scene,camera=cam)))
        if a.scene=="teras":
            direction["kelir"]["perspective"]["weather"]=dict(practicals=[dict(
                id="teras",at=[3.18,2.49,7.93],kelvin=2550,radius=3.,
                intensity=.38 if i==0 else [[0,.38],[.57,.78],[1.38,.61]])])
        beats.append(dict(act=i*2,line=txt,layout="routine",duration_frames=frames,direction=direction))
    cfg=load(ep/"project.yaml")
    cfg.update(title=title,duration=sum(durations)/30,language="id",infer_actor_name=False,
               audio_timing=False,auto_foley=False,procedural_ambience=False,subtitles=False,music_intensity=0.)
    if a.small:
        cfg["resolution"]=[270,480]
    write("project.yaml",cfg)
    write("treatment.yaml",dict(source_hash=digest(story),beats=beats))
    (ep/"sfx").mkdir()
    asset="wind" if a.scene=="rumpun" else "leaves"
    shutil.copyfile(ROOT/"assets"/"sfx"/(asset+".wav"),ep/"sfx"/(asset+".wav"))
    save(ep/"sfx.json",dict(bed=[dict(file=f"sfx/{asset}.wav",gain=.41,loop=True,fade_in=.24,fade_out=.42)]))
    print(ep)


if __name__=="__main__":
    main()
