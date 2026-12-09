"""Copy original data-only example files into a new episode, then use ordinary CLI."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml

from core import orchestrator
from core.common import ROOT, digest, load, save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("example",choices=["greenhouse","dock"])
    p.add_argument("--episode",required=True)
    p.add_argument("--small",action="store_true",help="Use 270×480 only for visual blocking reviews.")
    args=p.parse_args()
    source=ROOT/"examples/foundation"/args.example
    episode=orchestrator.init(args.episode,"kelir_malam")
    for name in ("cast.yaml","worlds.yaml","story.md"):
        shutil.copyfile(source/name,episode/name)
    story=(episode/"story.md").read_text(encoding="utf8")
    treatment=load(source/"shots.yaml")
    treatment["source_hash"]=digest(story)
    (episode/"treatment.yaml").write_text(yaml.safe_dump(treatment,sort_keys=False,allow_unicode=True),encoding="utf8")
    cfg=load(episode/"project.yaml")
    cast=load(episode/"cast.yaml")["characters"][0]
    cfg.update(actor_id=cast["id"],actor_name=cast["name"],entity_id="BAYANG",infer_actor_name=False,
               language="id",duration=sum(r["duration_frames"] for r in treatment["beats"])/30,
               audio_timing=False,auto_foley=False,procedural_ambience=False,subtitles=False,music_intensity=0.)
    if args.small:
        cfg["resolution"]=[270,480]
    (episode/"project.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False,allow_unicode=True),encoding="utf8")
    (episode/"sfx").mkdir()
    for name in ("wind","footsteps", "leaves"):
        shutil.copyfile(ROOT/"assets"/"sfx"/(name+".wav"),episode/"sfx"/(name+".wav"))
    save(episode/"sfx.json",dict(
        bed=[dict(file="sfx/wind.wav",gain=.46,loop=True,fade_in=.18,fade_out=.27)],
        cues=[dict(file="sfx/footsteps.wav",shot="SH002",at=.19,gain=.26,length=1.39,pan=.1),
              dict(file="sfx/leaves.wav",shot="SH004",at=.30,gain=.10,length=1.21,pan=-.2)]
              if args.example=="greenhouse" else
              [dict(file="sfx/footsteps.wav",shot="SH002",at=.23,gain=.33,length=1.40,pan=-.16)]))
    print(episode)


if __name__=="__main__":
    main()
