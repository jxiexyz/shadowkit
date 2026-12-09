"""Render-check the same kit workflow in three original Indonesian locations."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml

from core import orchestrator
from core.common import ROOT, digest, load, save


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode",default="tiga_jalan_pulang")
    parser.add_argument("--small",action="store_true",help="Draft at 270 × 480; default is native 1080 × 1920.")
    args=parser.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    span=55
    secs=span/30
    cfg=load(ep/"project.yaml")
    cfg.update(title="Tiga Jalan Pulang",language="id",duration=6*secs,actor_id="LARAS",
               actor_name="Laras",entity_id="BAYANG",infer_actor_name=False,subtitles=False,
               audio_timing=False,auto_foley=False,procedural_ambience=False,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf8")
    (ep/"cast.yaml").write_text(yaml.safe_dump(dict(characters=[dict(
        id="LARAS",name="Laras",kind="human",height=1.,build="adult",
        headgear="short_hair",outfit="trousers_jacket",prop="none")])),encoding="utf8")

    def camera(pos,aim,*,eye=1.67,fov=49,horizon=.47):
        return dict(position=pos,aim=aim,eye=eye,fov=fov,horizon=horizon)

    def shot(act, location, name, quote, line, cam, angle, *, path=None, lantern=None, seed=None):
        world=dict(id=name,preset="auto",quote=quote)
        if lantern:
            world["landmarks"]=[dict(id="PATOK",kind="lantern",position=lantern)]
        if seed is not None:
            world["seed"]=seed
        actors=[dict(id="LARAS",path=[[0,path[0]],[secs,path[1]]],motion="walk",
                     ease="linear",view="auto",height=1.61)] if path else []
        return dict(act=act,line=line,layout="routine",duration_frames=span,
                    direction=dict(location=location,shot_type="wide" if actors else "establishing",
                    movement="static",angle=angle,characters=["LARAS"] if actors else [],
                    kelir=dict(perspective=dict(world=world,camera=cam,actors=actors))))

    beats=[
        shot(0,"garden","kebun_buah","kebun buah","Jalan pintas itu dimulai di kebun buah.",
             camera([[0,[.47,-.50]],[secs,[-.58,-.50]]], [0.03,10.3],fov=52),
             "jalur tanah dan rumpun rapat, kamera bergeser pelan",lantern=[1.0,9.0]),
        shot(1,"garden","kebun_buah","kebun itu","Di kebun itu, Laras mengikuti patok kecil di tepi jalan.",
             camera([1.11,2.7],[-.08,10.2],fov=49,horizon=.45),
             "serong rendah sepanjang baris pohon",path=[[-.21,10.0],[.05,7.05]],lantern=[1.0,9.0]),
        shot(2,"residential","gang_sawo","gang perumahan","Begitu keluar, ia sampai di gang perumahan.",
             camera([[0,[-1.11,-.71]],[secs,[.67,-.71]]],[-.83,14],eye=3.55,fov=61,horizon=.41),
             "atap, pagar dan lampu gang mendahului tokoh"),
        shot(3,"residential","gang_sawo","perumahan","Di perumahan itu, ia menyusuri pagar yang berujung di lampu.",
             camera([1.22,3.05],[-.21,11.55],eye=1.59,fov=57,horizon=.45),
             "kamera lebih rendah, melihat sejajar pagar",path=[[-1.05,7.4],[.45,9.35]]),
        shot(4,"city","jalan_besar","Jalan kota","Jalan kota di depannya masih menyala.",
             camera([[0,[-.42,-.35]],[secs,[.67,-.35]]], [0.0,15.8],eye=2.12,fov=59,horizon=.50),
             "trotoar dan zebra cross mengarah ke deretan toko"),
        shot(5,"city","jalan_besar","tengah kota","Di tengah kota, Laras menyeberang di bawah lampu.",
             camera([2.11,2.25],[-.65,8.75],eye=1.77,fov=57,horizon=.48),
             "profil di zebra cross, lampu tetap di posisi sebelumnya",path=[[-1.65,6.81],[1.14,6.81]]),
    ]
    story="# Tiga Jalan Pulang\n"+"\n".join(beat["line"] for beat in beats)+"\n"
    (ep/"treatment.yaml").write_text(yaml.safe_dump(dict(source_hash=digest(story),
        intent="Uji tiga lokasi dan dua pandangan per lokasi; cahaya dan geometri bertahan antar-cut.",
        beats=beats),sort_keys=False,allow_unicode=True),encoding="utf8")
    orchestrator.plan(ep,story,orchestrator.settings(ep))
    # Use source effects only (no speech or generated VO). Begin each walking
    # cue on first visible contact and keep the wind bed across location cuts.
    (ep/"sfx").mkdir()
    for name in ("wind","crickets","footsteps"):
        shutil.copy2(ROOT/"assets"/"sfx"/(name+".wav"),ep/"sfx"/(name+".wav"))
    save(ep/"sfx.json",dict(
        bed=[dict(file="sfx/wind.wav",gain=.35,loop=True,fade_in=.23,fade_out=.37)],
        cues=[dict(file="sfx/crickets.wav",shot="SH001",at=0.,gain=.28,length=1.65),
              *[dict(file="sfx/footsteps.wav",shot=f"SH{n:03}",at=.18,gain=.20,length=1.39,pan=pan)
                for n,pan in ((2,0.),(4,-.24),(6,.22))]]))
    print(ep)


if __name__=="__main__":
    main()
