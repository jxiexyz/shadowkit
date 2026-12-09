"""Install the optional original Pesan dari Pos source into a new episode."""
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
    p.add_argument("--episode",default="pesan_dari_pos")
    p.add_argument("--small",action="store_true",help="Draft at 270×480 only.")
    args=p.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    src=ROOT/"examples/pov"
    for name in ("story.md","cast.yaml","worlds.yaml"):
        shutil.copyfile(src/name,ep/name)
    treatment=load(src/"shots.yaml")
    treatment["source_hash"]=digest((ep/"story.md").read_text(encoding="utf8"))
    (ep/"treatment.yaml").write_text(yaml.safe_dump(treatment,sort_keys=False,allow_unicode=True),encoding="utf8")
    cfg=load(ep/"project.yaml")
    cfg.update(actor_id="WIRA",actor_name="Wira",entity_id="BAYANG",infer_actor_name=False,
               language="id",duration=sum(s["duration_frames"] for s in treatment["beats"])/30,
               audio_timing=False,auto_foley=False,procedural_ambience=False,subtitles=False,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf8")
    (ep/"sfx").mkdir()
    for name in ("wind","footsteps"):
        shutil.copyfile(ROOT/"assets/sfx"/(name+".wav"),ep/"sfx"/(name+".wav"))
    save(ep/"sfx.json",dict(bed=[dict(file="sfx/wind.wav",gain=.39,loop=True,fade_in=.23,fade_out=.4)],
       cues=[dict(file="sfx/footsteps.wav",shot=shot,at=.16,gain=.25,length=1.57,pan=pan)
             for shot,pan in (("SH002",-.13),("SH004",.19))]))
    print(ep)


if __name__=="__main__":
    main()
