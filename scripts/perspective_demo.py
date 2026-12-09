"""Make an original, no-VO Kelir demo with three cuts on the same bamboo path."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml
from core import orchestrator
from core.common import ROOT, digest, load, save


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--episode",default="ember_dari_rumpun")
    p.add_argument("--small",action="store_true",help="Blocking check only; default is native 1080×1920")
    args=p.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    parts=(96,76,76,72)
    cfg=load(ep/"project.yaml")
    cfg.update(title="Ember dari Rumpun",duration=sum(parts)/30,actor_id="DAMAR",actor_name="Damar",
               entity_id="BAYANG",infer_actor_name=False,audio_timing=False,subtitles=False,
               auto_foley=False,procedural_ambience=False,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True))
    cast=dict(characters=[dict(id="DAMAR",name="Damar",kind="human",build="adult",
              headgear="short_hair",outfit="wrap_shirt",prop="none",height=1.)])
    (ep/"cast.yaml").write_text(yaml.safe_dump(cast,sort_keys=False,allow_unicode=True))
    bamboo=dict(preset="bamboo_arch",landmarks=[dict(id="PENANDA",kind="stake",position=[.92,4.5])])
    fields=dict(preset="causeway",landmarks=[dict(id="PATOK_SAWAH",kind="stake",position=[-1.38,6.2])])
    story=("# Ember dari Rumpun\nDamar pulang membawa ember lewat rumpun bambu. "
           "Ia melewati patok kayu dan turun menuju pematang.\n")
    def shot(n,where,world,camera,marks,span,angle,scale,offset=0.):
        return dict(act=min(n,6),line="",layout="routine",duration_frames=span,
                    direction=dict(location=where,shot_type=scale,movement="static",angle=angle,
                      characters=["DAMAR"],kelir=dict(perspective=dict(world=world,camera=camera,
                      actors=[dict(id="DAMAR",path=[[0,marks[0]],[span/30,marks[1]]],motion="walk",
                                   view="auto",bucket="right",phase_m=offset,height=1.68,ease="linear")]))))
    def cam(pos,aim,eye=1.62,horizon=.485,fov=44):
        return dict(position=pos,aim=aim,eye=eye,horizon=horizon,fov=fov)
    shots=[
        shot(0,"bamboo_grove",bamboo,cam([0,.15],[.10,10]),[[.12,10.2],[.12,6.20]],parts[0],
             "depan, menghadap jalur: Damar membawa ember mendekat", "wide"),
        shot(2,"bamboo_grove",bamboo,cam([4.58,4.67],[.10,4.67],1.52,.47,50),
             [[.12,6.20],[.12,3.18]],parts[1],
             "profil dari tepian rumpun, menyilang patok", "full_body",4.),
        shot(3,"bamboo_grove",bamboo,cam([.10,8.60],[.12,-2.5]),
             [[.12,3.18],[.12,.09]],parts[2],
             "belakang, membiarkan Damar menjauh di jalur yang sama", "wide",7.02),
        shot(6,"footpath",fields,cam([.10,-.6],[.10,7],1.74,.45,46),
             [[-1.13,5.7],[1.19,5.7]],parts[3],
             "pematang terbuka: lintasan samping dan patok sawah yang baru", "wide",10.11),
    ]
    (ep/"treatment.yaml").write_text(yaml.safe_dump(dict(source_hash=digest(story),
        intent="Satu perjalanan. Sudut dipotong sesuai gerakan; properti, arah, dan ruang tetap.",beats=shots),
        sort_keys=False,allow_unicode=True),encoding="utf-8")
    orchestrator.plan(ep,story,orchestrator.settings(ep))
    (ep/"sfx").mkdir()
    for name in ("wind","footsteps","crickets"):
        shutil.copy2(ROOT/"assets/sfx"/(name+".wav"),ep/"sfx"/(name+".wav"))
    save(ep/"sfx.json",dict(
         bed=[dict(file="sfx/crickets.wav",gain=.23,loop=True,fade_in=.34,fade_out=.52)],
         cues=[dict(file="sfx/footsteps.wav",shot=f"SH00{i}",at=.25,gain=.20,pan=(.0,-.25,.0,.32)[i-1],length=1.5)
               for i in range(1,5)]))
    print(ep)


if __name__=="__main__":
    main()
