"""Build an original shadow-screen short without any borrowed media."""
import argparse
from math import sin
from pathlib import Path
import random
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import yaml
from core import orchestrator
from core.common import ROOT,digest,load,save


def forms():
    def p(name,pts,ink=.8,layer="set",**fields):
        return dict(id=name,kind="polygon",points=pts,ink=ink,layer=layer,**fields)
    def l(name,pts,ink=.8,width=.003,layer="set",**fields):
        return dict(id=name,kind="line",points=pts,ink=ink,width=width,layer=layer,**fields)
    def e(name,pts,ink=.8,layer="set",**fields):
        return dict(id=name,kind="ellipse",points=pts,ink=ink,layer=layer,**fields)
    def box(name,x,y,w,h,ink=.9,layer="set",**fields):
        return p(name,[[x,y],[x+w,y],[x+w,y+h],[x,y+h]],ink,layer,**fields)
    def hill(name,y,s,ink,phase):
        xx=[-.04+(i/30)*1.08 for i in range(31)]
        yy=[y+s*(.74*sin(x*9.2+phase)+.27*sin(x*15.3+phase*.71)) for x in xx]
        return p(name,[[x,z] for x,z in zip(xx,yy)]+[[1.04,.647],[-.04,.647]],ink,"distance")
    def fringe(name,side):
        rng=random.Random(22+side)
        coeff=1 if side==0 else -1
        x0=.04 if side==0 else .96
        bunch=[]
        # Tiny bamboo leaves cross the entrance, not the entire frame.
        for i in range(4):
            x=x0+coeff*.021*i
            shift=coeff*(.19+.034*i)
            def curve(u):
                return [x+shift*u*u,.63-.63*u]
            bunch.append(l(f"{name}-stem{i}",[curve(j/16) for j in range(17)],
                         .91, .0035,"fore"))
            for j in range(3,11,2):
                q=.24+.074*j
                xx,yy=curve(q)
                for k in (-1,1):
                    dx=k*(.035+.042*rng.random())
                    dy=-.022-.016*rng.random()
                    bunch.append(p(f"{name}-{i}-{j}-{k}",[[xx,yy],[xx+dx*.40,yy+dy*.85],
                                      [xx+dx,yy+dy],[xx+dx*.46,yy+dy*.39]],.94,"fore"))
        return bunch

    bridge=[
        hill("far-hill",.451,.052,.52,.5),
        hill("near-hill",.519,.037,.70,1.5),
        p("reeds-at-west-bank",[[-.04,.544],[.025,.494],[.064,.542],[.097,.510],
                       [.111,.553],[.152,.527],[.193,.56],[.127,.586],[-.04,.583]],.80),
        p("grass-at-east-bank",[[.82,.559],[.86,.523],[.883,.55],[.916,.508],
                       [.938,.543],[.988,.489],[1.03,.543],[1.03,.58],[.85,.583]],.86),
        p("sign-post",[[.832,.547],[.846,.553],[.848,.418],[.836,.419]],.94,"fore"),
        p("sign",[[.779,.413],[.901,.407],[.896,.439],[.776,.445]],.94,"fore"),
        *fringe("bamboo",0)
    ]
    room=[
        hill("through-porch",.514,.022,.53,.4),
        box("paper-wall",-.04,.26,.748,.372,.54),
        p("eave",[[-.07,.243],[.76,.221],[.77,.311],[-.04,.324]],.94,"fore"),
        l("roof-beam",[[-.05,.323],[.76,.312]],.96,.014,"fore"),
        *[l(f"fiber{i}",[[max(0,i*.048-.40),.32+max(0,.4-i*.047)*.5],
                          [min(.70,i*.048+.52),.626-max(0,i*.048-.48)*.24]],.70,.0013) for i in range(16)],
        *[l(f"fiber-b{i}",[[min(.70,i*.055+.43),.318+max(0,i*.055-.55)*.31],
                           [max(0,i*.055-.40),.628]],.72,.0011) for i in range(16)],
        *[l(f"slit-light-{i}",[[x,.35+i*.026],[x-.003,.57+i*.011]],.12+i*.055,.0022,
             opacity=.76-i*.11) for i,x in enumerate((.24,.36,.48,.61))],
        p("yard-bank",[[.687,.632],[.751,.644],[.786,.665],[1.03,.668],[1.03,.699],[.687,.691]],.78),
        p("drain-view",[[.792,.666],[1.03,.664],[1.03,.708],[.767,.711]],.56),
        l("drain-sheen",[[.807,.682],[.884,.681],[.976,.684]],.39,.002),
        # The same tall slatted gate seen from the porch and then from above.
        p("downstream-gate",[[.862,.643],[.941,.636],[.953,.677],[.864,.681]],.92),
        *[l(f"downstream-bar{j}",[[.864,.650+j*.006],[.945,.644+j*.006]],.71,.0018) for j in range(5)],
        l("gate-pull",[[.911,.664],[.906,.595]],.91,.0032),
        e("gate-target",[[.899,.591],[.917,.601]],.37),
        p("porch-feet-line",[[-.04,.628],[.722,.628],[.726,.643],[-.04,.647]],.92,"fore"),
        p("small-bench",[[.174,.595],[.257,.597],[.256,.603],[.19,.603],[.189,.626],
                         [.171,.626],[.172,.605]],.95),
        e("lamp-halo",[[.104,.563],[.237,.641]],.08,opacity=.36),
        p("lamp-stem",[[.161,.629],[.165,.599],[.179,.599],[.183,.630]],1.),
        e("lamp-wick",[[.165,.592],[.177,.604]],.1),
        l("post-shadow",[[.07,.31],[.07,.634]],.93,.028,"fore"),
    ]
    top=[
        p("stream-bed",[[.17,-.08],[.76,-.08],[.69,.24],[.71,.57],[.83,.85],
                        [.16,.85],[.22,.52],[.24,.25]],.55),
        p("upstream-shallows",[[.24,-.08],[.68,-.08],[.66,.27],[.69,.48],[.24,.48]],.64),
        p("downstream-shallows",[[.26,.55],[.69,.54],[.77,.83],[.23,.83]],.73),
        p("west-bank",[[-.06,-.10],[.27,-.10],[.23,.07],[.28,.21],[.24,.332],
           [.24,.53],[.202,.62],[.17,.80],[-.06,.89]],.88),
        p("east-bank",[[.70,-.10],[1.08,-.10],[1.08,.89],[.82,.85],
           [.772,.71],[.72,.61],[.703,.49],[.679,.27],[.713,.12]],.92),
        l("west-water-edge",[[.266,-.006],[.228,.078],[.278,.213],[.239,.331],
                              [.238,.53],[.198,.623],[.173,.795]],.74,.005),
        l("east-water-edge",[[.698,-.005],[.710,.121],[.679,.27],
                              [.703,.49],[.722,.608],[.772,.709],[.805,.795]],.72,.005),
        *[l(f"upstream-flow-{i}",[[x,.075+i*.044],[x+.072,.104+i*.044],[x+.090,.164+i*.043]],.42+i*.025,.0022,
         shift=[[0,[0.,0.]],[3.86,[.014,.064]]]) for i,x in enumerate((.31,.45,.55,.38,.47))],
        *[l(f"downstream-flow-{i}",[[x,.567+i*.026],[x+.047,.582+i*.027],[x+.082,.615+i*.027]],.45+i*.035,.0019,
         shift=[[0,[0.,0.]],[3.86,[-.012,.058]]]) for i,x in enumerate((.31,.49,.56,.40))],
        p("gate-coping",[[.196,.430],[.74,.417],[.772,.485],[.211,.507]],.86,"fore"),
        p("timber-leaf",[[.256,.458],[.687,.446],[.714,.527],[.274,.546]],.95,"fore"),
        *[l(f"gate-leaf-slat{i}",[[.276,.465+i*.013],[.686,.450+i*.013]],.68,.0027,"fore") for i in range(6)],
        p("hinge-west",[[.218,.439],[.256,.434],[.27,.530],[.227,.533]],.94,"fore"),
        p("hinge-east",[[.685,.424],[.723,.421],[.746,.519],[.705,.522]],.95,"fore"),
        l("lever",[[.567,.49],[.545,.353],[.495,.344]],.91,.012,"fore"),
        l("cord",[[.495,.344],[.494,.390]],.97,.0034,"fore"),
        p("key-head",[[.469,.391],[.493,.380],[.516,.390],[.517,.412],[.501,.424],
                       [.476,.417],[.465,.405]],.22,"fore",
           pivot=[.494,.39],angle=[[0,-11],[1.1,16],[2.03,-9],[3.56,7]]),
        p("key-hole",[[.482,.388],[.497,.387],[.506,.399],[.497,.411],[.481,.404]],.96,"fore",
           pivot=[.494,.39],angle=[[0,-11],[1.1,16],[2.03,-9],[3.56,7]]),
        p("key-shaft",[[.486,.413],[.502,.416],[.497,.480],[.471,.485],[.471,.476],[.481,.474],
                        [.481,.467],[.471,.465],[.472,.453],[.484,.453]],.21,"fore",
           pivot=[.494,.39],angle=[[0,-11],[1.1,16],[2.03,-9],[3.56,7]])
    ]
    return bridge,room,top


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--episode",required=True)
    ap.add_argument("--small",action="store_true")
    args=ap.parse_args()
    ep=orchestrator.init(args.episode)
    bridge,room,top=forms()
    # Same cross section and world-clock stream on either side of the red cut.
    crossing=dict(id="jembatan_hilir",banks=[.21,.79],deck=.527,landing=.555,
                  waterline=.650,approach=.19,state="flow",velocity=.49)
    story="# Kunci di Pintu Air\n\nKalau aku lewat, papan jembatan itu selalu berdecit. Malam ini kosong, tapi papannya berdecit. Bu Sari nunjuk pintu air di hilir. Di tali tuasnya, kunci rumahku bergoyang.\n"
    rows=[
      ("Kalau aku lewat, papan jembatan itu selalu berdecit.","footpath","establishing",108,
       dict(grade="lamp",floor=.650,texture=.82,metre=.064,forms=bridge,crossing=crossing,
            actors=[dict(id="RINA",x=[[0,-.08],[.72,-.08],[3.58,.52]],height=1.60,pose="walk")])),
      ("Malam ini kosong, tapi papannya berdecit.","footpath","wide",96,
       dict(grade="ember",floor=.650,texture=.72,metre=.064,light=[[0,1.0],[3.2,.68]],
            forms=bridge,crossing=crossing,actors=[])),
      ("Bu Sari nunjuk pintu air di hilir.","porch","wide",125,
       dict(grade="room",floor=.632,texture=.88,metre=.103,forms=room,
            actors=[dict(id="RINA",x=[[0,.21],[.84,.31],[1.23,.34],[4.14,.34]],height=1.60,pose="walk"),
                    dict(id="IBU",x=.54,height=1.63,pose="point",point_at="gate-target")])),
      ("Di tali tuasnya, kunci rumahku bergoyang.","footpath","insert",116,
       dict(grade="ember",view="overhead",texture=.75,forms=top,actors=[])),
    ]
    ep.joinpath("story.md").write_text(story,encoding="utf-8")
    def write(name,value):
        ep.joinpath(name).write_text(yaml.safe_dump(value,sort_keys=False,allow_unicode=True),encoding="utf-8")
    cfg=load(ep/"project.yaml")
    cfg.update(title="Kunci di Pintu Air",language="id",infer_actor_name=False,actor_id="RINA",entity_id="IBU",
      duration=sum(row[3] for row in rows)/30,audio_timing=False,auto_foley=False,procedural_ambience=False,
      subtitles=True,music_intensity=0.)
    if args.small:cfg["resolution"]=[270,480]
    write("project.yaml",cfg)
    write("cast.yaml",dict(characters=[
      dict(id="RINA",name="Rina",kind="human",build="slim",headgear="ponytail",outfit="wrap_sash",prop="none",
           design=dict(height_m=1.60,proportions=dict(shoulder_width=.93,limb_width=1.24))),
      dict(id="IBU",name="Bu Sari",kind="human",build="adult",headgear="headscarf",outfit="long_robe",prop="none",
           design=dict(height_m=1.63,proportions=dict(shoulder_width=1.10,limb_width=1.21),
             parts=[dict(id="loose-sarong",anchor="hip",shape="polygon",orientation="upright",
                   points=[[-.077,.04],[.076,.048],[.111,-.375],[-.105,-.383]])]))
    ]))
    beats=[]
    for i,(line,where,shot_type,n,screen) in enumerate(rows):
        beats.append(dict(act=min(i*2,7),line=line,layout="routine",duration_frames=n,direction=dict(
          characters=[p["id"] for p in screen["actors"]],location=where,shot_type=shot_type,
          movement="static",kelir=dict(screen=screen))))
    write("treatment.yaml",dict(source_hash=digest(story),intent="Penduduk mendengar jembatan, lalu petunjuk berpindah ke pintu air.",beats=beats))
    write("subtitles.yaml",dict(cues=[dict(shot=f"SH{i+1:03}",start=.65 if i==0 else .22,
        end=n/30-.13,text=line) for i,(line,_,_,n,_) in enumerate(rows)]))
    ep.joinpath("sfx").mkdir()
    for n in ("wind","wood"):
        shutil.copyfile(ROOT/"assets"/"sfx"/(n+".wav"),ep/"sfx"/(n+".wav"))
    save(ep/"sfx.json",dict(bed=[dict(file="sfx/wind.wav",gain=.39,loop=True,fade_in=.27,fade_out=.45)],
             cues=[dict(file="sfx/wood.wav",shot="SH001",at=2.34,length=.43,gain=.25,pan=-.20),
                   dict(file="sfx/wood.wav",shot="SH002",at=1.36,length=.57,gain=.51,pan=-.04)]))
    print(ep)


if __name__=="__main__":
    main()
