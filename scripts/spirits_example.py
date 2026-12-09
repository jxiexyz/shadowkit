"""Install an original, subtitle-authored Kelir apparition story into a new episode."""
import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml

from core import orchestrator
from core.common import ROOT, digest, load, save


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode",default="tiga_ketukan_ambang")
    parser.add_argument("--small",action="store_true",help="Use 270×480 for drafts only.")
    args=parser.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    src=ROOT/"examples/spirits"
    for name in ("story.md","cast.yaml","worlds.yaml","subtitles.yaml"):
        shutil.copyfile(src/name,ep/name)
    treatment=load(src/"shots.yaml")
    treatment["source_hash"]=digest((ep/"story.md").read_text(encoding="utf8"))
    (ep/"treatment.yaml").write_text(yaml.safe_dump(treatment,sort_keys=False,allow_unicode=True),encoding="utf8")
    cfg=load(ep/"project.yaml")
    cfg.update(actor_id="ARIF",actor_name="Arif",entity_id="IKAT",infer_actor_name=False,
               language="id",duration=sum(s["duration_frames"] for s in treatment["beats"])/30,
               audio_timing=False,auto_foley=False,procedural_ambience=False,subtitles=True,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf8")
    (ep/"sfx").mkdir()
    for name in ("wind","wood","footsteps"):
        shutil.copyfile(ROOT/"assets/sfx"/(name+".wav"),ep/"sfx"/(name+".wav"))
    save(ep/"sfx.json",dict(
        bed=[dict(file="sfx/wind.wav",gain=.38,loop=True,fade_in=.21,fade_out=.37)],
        cues=[dict(file="sfx/wood.wav",shot="SH002",at=1.21,gain=.32,length=.31,pan=.33),
              *[dict(file="sfx/wood.wav",shot="SH003",at=t,gain=.18+t*.05,length=.16,pan=.11)
                for t in (.71,1.64,2.55)],
              *[dict(file="sfx/wood.wav",shot="SH004",at=t,gain=.24,length=.17,pan=-.14)
                for t in (.81,1.62)]]))
    print(ep)


if __name__=="__main__":
    main()
