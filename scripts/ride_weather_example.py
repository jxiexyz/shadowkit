"""Install the optional original Sepeda dan Motor Cuaca test sequence."""
import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml

from core import orchestrator
from core.common import ROOT, digest, load, save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episode",default="sebelum_hujan_besar")
    p.add_argument("--small",action="store_true",help="Quick 270×480 blocking check.")
    args=p.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    src=ROOT/"examples/ride_weather"
    for name in ("story.md","cast.yaml"):
        shutil.copyfile(src/name,ep/name)
    treatment=load(src/"shots.yaml")
    treatment["source_hash"]=digest((ep/"story.md").read_text(encoding="utf8"))
    (ep/"treatment.yaml").write_text(yaml.safe_dump(treatment,sort_keys=False,allow_unicode=True),encoding="utf8")
    cfg=load(ep/"project.yaml")
    cfg.update(actor_id="MIRA",actor_name="Mira",entity_id="FIKRI",infer_actor_name=False,
               language="id",duration=sum(s["duration_frames"] for s in treatment["beats"])/30,
               audio_timing=False,auto_foley=False,procedural_ambience=False,subtitles=False,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf8")
    (ep/"sfx").mkdir()
    for name in ("wind","leaves"):
        shutil.copyfile(ROOT/"assets"/"sfx"/(name+".wav"),ep/"sfx"/(name+".wav"))
    save(ep/"sfx.json",dict(
        bed=[dict(file="sfx/wind.wav",gain=.43,loop=True,fade_in=.24,fade_out=.44)],
        cues=[dict(file="sfx/leaves.wav",shot="SH001",at=1.34,length=.84,gain=.21,pan=-.25),
              dict(file="sfx/leaves.wav",shot="SH003",at=.39,length=1.32,gain=.23,pan=.23)]))
    print(ep)


if __name__=="__main__":
    main()
