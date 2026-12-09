"""Install the optional offline VO-writing example without calling ElevenLabs."""
import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml
from core import orchestrator
from core.common import ROOT,digest,load


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episode",default="suara_bapak_dari_dalam")
    p.add_argument("--small",action="store_true",help="270×480 visual scratch check only")
    a=p.parse_args()
    ep=orchestrator.init(a.episode)
    src=ROOT/"examples/external_voice"
    for file in ("story.md","voice_direction.yaml"):
        shutil.copyfile(src/file,ep/file)
    story=(ep/"story.md").read_text(encoding="utf-8")
    treatment=dict(source_hash=digest(story),**load(src/"beats.yaml"))
    (ep/"treatment.yaml").write_text(yaml.safe_dump(treatment,sort_keys=False,allow_unicode=True),encoding="utf-8")
    project=load(ep/"project.yaml")
    project.update(title="Suara Bapak dari Dalam",language="id",infer_actor_name=False,
                   duration=sum(row["duration_frames"] for row in treatment["beats"])/project["fps"],
                   audio_timing=False,music_intensity=0.,subtitles=True)
    if a.small:
        project["resolution"]=[270,480]
    (ep/"project.yaml").write_text(yaml.safe_dump(project,sort_keys=False,allow_unicode=True),encoding="utf-8")
    print(ep)


if __name__=="__main__":
    main()
