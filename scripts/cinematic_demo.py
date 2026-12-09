"""Make the local, portable 2.0 authored episode. Does not synthesize or load VO."""
import argparse, shutil, sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.common import ROOT, digest, save, load
from core import orchestrator
import yaml


def actor(cid,x,action="idle",height=.33,**extra):
    return dict(id=cid,x=x,action=action,height=height,**extra)

def main():
    pa=argparse.ArgumentParser()
    pa.add_argument("--episode",default="yang_menjawab_dari_pintu")
    pa.add_argument("--small",action="store_true",help="Preview profile: 270x480; standard project is 1080x1920")
    args=pa.parse_args()
    ep=orchestrator.init(args.episode,"kelir_malam")
    template=ROOT/"templates/cinematic_20"
    shutil.copy2(template/"cast.yaml",ep/"cast.yaml")
    story=(template/"story.txt").read_text(encoding="utf8")
    p=ep/"project.yaml"
    cfg=load(p)
    cfg.update(title="Yang Menjawab dari Pintu",duration=24.0,actor_id="NARA",
               portrait_full_bleed=True,film_grain=.12,
               actor_name="Nara",entity_id="BAYANG",infer_actor_name=False,audio_timing=False,
               auto_foley=False,procedural_ambience=False,music_intensity=0.0,subtitles=True,subtitle_wrap=34)
    if args.small:
        cfg["resolution"]=[270,480]
    p.write_text(yaml.safe_dump(cfg,sort_keys=False),encoding="utf8")
    approach=[actor("NARA",[[1.18,.335],[2.15,.391],[4.20,.565],[4.45,.583]],
                    "walk",facing=1,ease="sine")]
    porch=[actor("NARA",.483,"stand",facing=1),
           actor("DIMAS",[[0,.558],[1.52,.651],[2.72,.651],[4.82,.802]],"walk",facing=1,ease="sine")]
    def stage(cast_marks, place, label, time="maghrib", porch=None, props=(), **direction):
        kelir=dict(time=time,actors=cast_marks,porch=porch,props=list(props),direction_v2=direction)
        if label:
            kelir["set"]=label
        return dict(location=place,characters=[a["id"] for a in cast_marks],kelir=kelir)
    def story_note(purpose,emotion,motivation,location):
        return dict(purpose=purpose,emotion=emotion,motivation=motivation,location=location)
    def cue(start, stop, text, event, visual):
        return {"in":start,"out":stop,"text":text,"event":event,"visual":visual}
    def edit(act,layout,frames,direction,cues=(),dialogue_at=None,**other):
        if cues:
            direction["narration_sync"]={"cues":list(cues)}
            if dialogue_at is not None:
                direction["narration_sync"]["dialogue_at"]=dialogue_at
        return dict(act=act,line=" ".join(c["text"] for c in cues),layout=layout,duration_frames=frames,
                    direction=direction,**other)
    door=dict(id="PINTU",kind="door",x=.750,open=[[0,0],[2.58,0],[3.68,1]],w=.075,h=.411)
    entrance={"portal":"PINTU"}
    rows=[
      edit(0,"routine",96,dict(
        stage([],"footpath",None,setup={"id":"paddy_lateral","center":.459},
          visual={"setting":"rice_dike","subject":"environment","action":"fog_drift",
                  "quote":"Kabut merambat di sela pohon."},
          story=story_note("Perkenalkan pematang dan arah kampung sebelum tokoh masuk.","lengang",
                     "Geser ke kanan dari balik pohon dekat; beri ruang pada deretan petak sawah.","Pematang"),
          environment={"fog":[[0,.76],[1.35,.88],[2.85,1.27]],"wind":[[0,1.1],[2.1,1.65]]},
          events={"pematang":.26,"kabut":2.07},
          continuity={"space":"pematang","axis":1,"light":"magrib"}),
        shot_type="extreme_wide",movement="track",angle="dari seberang petak sawah, geser pelan dari balik pohon"), cues=[
          cue(0,1.34,"Magrib itu, pematang sepi.","pematang","Geser menyamping: pohon dekat lewat lebih cepat dari petak sawah yang jauh."),
          cue(1.36,3.13,"Kabut merambat di sela pohon.","kabut","Batas antarpetak sawah tampak dari balik kabut yang bergerak.")]),
      edit(2,"routine",141,
        stage(approach,"footpath",None,setup={"id":"path_profile","center":.475},
          visual={"setting":"rice_dike","subject":"NARA","action":"walk","view":"profile",
                  "quote":"Nara menyusuri pematang."},
          story=story_note("Pindah ke sisi pematang dan biarkan Nara masuk ke gambar.","penasaran",
                     "Mulai tanpa Nara dalam bingkai; arah masuk kiri ke kanan mengikuti arah kampung.","Pematang"),
          actors={"NARA":{"entrance":{"side":"left"},"contact":True,"pose":[[0,"walk"],[2.15,"run"],[4.38,"stand"]],
                          "head":[[0,1],[1.65,5],[3.1,15],[4.3,8]],"lean":[[0,3],[2.25,12],[4.4,5]]}},
          environment={"fog":[[0,.8],[4.4,1.16]],"wind":1.3},
          events={"nara_masuk":.66,"langkah_cepat":2.15,"ketuk_luar":3.58},
          continuity={"space":"pematang","axis":1,"light":"magrib"}) |
        dict(shot_type="medium_wide",movement="track",angle="profil sejajar jalan setapak, lebih dekat ke langkah Nara"), cues=[
          cue(.04,1.75,"Nara menyusuri pematang.","nara_masuk","Potong ke sisi jalan lebih dekat; Nara berjalan masuk dari tepi kiri ke arah kampung."),
          cue(1.88,3.39,"Langkahnya makin cepat.","langkah_cepat","Nara mulai lari; kamera menjaga kaki dan arah."),
          cue(3.42,4.57,"Terdengar satu ketukan.","ketuk_luar","Ketukan terdengar saat Nara hampir tiba di teras.")]),
      edit(3,"encounter",170,
        stage(porch,"porch","village",porch=entrance,props=[door],
          story=story_note("Hadapkan dua kehendak di ambang rumah jaga.","ragu","Nara memperingatkan; Dimas menekan gagang dan melangkah masuk.","Teras"),
          actors={"NARA":{"preset":"vigilant","head":[[0,8],[1.35,16],[2.3,-7]],"gesture":{"id":"hesitate","start":.28,"end":1.75}},
                  "DIMAS":{"contact":True,"pose":[[0,"walk"],[1.51,"stand"],[2.73,"walk"],[4.82,"stand"]],
                           "lean":[[0,2],[2.64,11],[3.6,7],[4.6,3]],
                           "hand":[[0,[.03,.47]],[1.74,[.07,.53]],[4.23,[.08,.47]]],
                           "hand_prop":"PINTU","hand_weight":[[0,0],[1.72,0],[2.53,1],[3.48,1],[3.71,0]],
                           "through_door":3.72}},
          camera={"x":.610,"zoom":.96,"anchor_y":.68,"preset":"hold"},
          environment={"lamp":[[0,1],[3.86,1],[4.21,0]],"fog":.9,"shadow":.75},
          events={"tiba_teras":.62,"gagang":2.53,"pintu":2.59,"ambang":3.72},
          continuity={"space":"teras","axis":1,"light":"magrib",
                      "props":{"pintu":{"owner":"teras","state":"terbuka"}}}) |
        dict(shot_type="negative_space",movement="static",angle="dua siluet dari sisi teras menghadap kusen"), cues=[
          cue(0,1.37,"Dimas tiba di teras.","tiba_teras","Dimas mendekati dinding dan kusen; Nara di belakang."),
          cue(2.53,3.58,"Ia membuka pintu.","pintu","Daun pintu berayun ke dalam, gagang menempel di daun."),
          cue(3.60,4.77,"Lalu melangkah masuk.","ambang","Dimas melintasi bukaan, lalu terhalang kusen dan dinding.")],
        dialogue="Jangan buka dulu.",dialogue_at=1.44),
      edit(4,"reaction",131,
        stage([actor("NARA",[[0,.483],[2.60,.483],[3.05,.46],[3.78,.42]],"backstep",facing=1)],
              "porch","village",porch=entrance,
              props=[dict(door,open=1),dict(kind="tree",x=.32,height=.75,angle=4,layer="front")],
          story=story_note("Ketukan kedua membuat Nara mundur setelah Dimas memasuki rumah.","takut","Tahan reaksi, jangan pamer sosok.","Teras"),
          actors={"NARA":{"preset":"dread","contact":True,"pose":[[0,"stand"],[2.63,"backstep"],[3.79,"stand"]],
                          "head":[[0,3],[1.25,14],[2.55,8],[3.7,-5]]}},
          camera={"x":.594,"zoom":.85,"anchor_y":.66,"preset":"hold"},
          environment={"lamp":0,"fog":[[0,.9],[3.7,1.5]]},
          edit={"kind":"match"},
          continuity={"space":"teras","axis":1,"light":"magrib","props":{"pintu":{"owner":"teras","state":"terbuka"}}},
          events={"lampu_mati":.15,"ketuk_dalam":1.25,"nara_mundur":2.87}) |
        dict(shot_type="medium_wide",movement="static",angle="profil reaksi di sisi kiri kusen gelap"), cues=[
          cue(.04,1.13,"Lampunya padam.","lampu_mati","Kusen yang baru ditinggal terlihat tanpa cahaya."),
          cue(1.19,2.61,"Ketukan terdengar lagi.","ketuk_dalam","Ketukan datang dari dalam dan Nara menoleh ke pintu."),
          cue(2.69,3.92,"Nara mundur.","nara_mundur","Nara mundur di dalam bingkai yang tetap diam; pintu tetap terlihat di sisi kanan.")]),
      edit(6,"aftermath",124,
        stage([actor("DIMAS",.400,"stand",.31,facing=1),
               actor("BAYANG",.54,"motionless",.38,facing=-1)],"living_room","interior",time="night",
          actors={"DIMAS":{"head":[[0,7],[1.2,1],[3.2,-6]],"lean":4}},
          story=story_note("Ungkap sosok tanpa menjawab siapa yang mengetuk.","ngeri","Hentikan dialog supaya siluet menjadi penjawab.","Ruang jaga"),
          camera={"x":.522,"zoom":[[0,.97],[3.2,1.06]],"anchor_y":.65,"ease":"sine","preset":"hold"},
          environment={"lamp":.75,"fog":.35},edit={"kind":"crossfade","seconds":.4},
          events={"ruang_jaga":.47,"sosok_belakang":2.35}) |
        dict(shot_type="medium_wide",movement="dolly_in",angle="dari sisi masuk, menuju sosok di dalam"), cues=[
          cue(.30,1.74,"Di dalam rumah jaga,","ruang_jaga","Silang gambar ke ruang berjendela; Dimas dekat sisi masuk."),
          cue(1.81,3.92,"ada sosok membelakangi pintu.","sosok_belakang","Kamera mendekat perlahan pada sosok diam, tanpa putar atau mengubah arah.")]),
      edit(7,"aftermath",58,
        stage([actor("DIMAS",.400,"stand",.31,facing=1),
               actor("BAYANG",.54,"motionless",.38,facing=-1)],"living_room","interior",time="night",
              actors={"DIMAS":{"head":-6,"lean":4}},
              story=story_note("Akhiri dengan ruang tetap terbaca.","hening","Tahan bayangan, tanpa kartu atau frame hitam.","Ruang jaga"),
              camera={"x":.522,"zoom":1.06,"anchor_y":.65,"preset":"hold"},
              environment={"lamp":[[0,.75],[1.75,.42]],"fog":.35}) |
        dict(shot_type="medium_wide",movement="static",angle="tahan ruang tanpa menggoyang kamera")),
    ]
    (ep/"treatment.yaml").write_text(yaml.safe_dump(dict(source_hash=digest(story),
        intent="Ketukan menjadi pertanyaan visual, bukan jump scare.",beats=rows),
        allow_unicode=True,sort_keys=False),encoding="utf8")
    orchestrator.plan(ep,story,orchestrator.settings(ep))
    sfx=ep/"sfx"
    sfx.mkdir()
    for name in ("wind","wood","door","footsteps","crickets"):
        shutil.copy2(ROOT/"assets/sfx"/(name+".wav"),sfx/(name+".wav"))
    save(ep/"sfx.json",{"bed":[{"file":"sfx/crickets.wav","gain":.25,"loop":True,"fade_in":1.1,"fade_out":1.6}],
        "cues":[{"file":"sfx/wood.wav","shot":"SH002","event":"ketuk_luar","gain":.52,"length":.67,"duck_bed":.55,"pan":-.45},
                {"file":"sfx/footsteps.wav","shot":"SH003","at":.4,"gain":.28,"length":1.15},
                {"file":"sfx/door.wav","shot":"SH003","event":"pintu","gain":.55,"length":.6,"duck_bed":.5,"position":.635,"pan":.55},
                {"file":"sfx/footsteps.wav","shot":"SH003","event":"ambang","gain":.15,"length":.85,"pan":.37},
                {"file":"sfx/wood.wav","shot":"SH004","event":"ketuk_dalam","gain":.57,"length":.6,"duck_bed":.5,"position":.63},
                {"file":"sfx/wind.wav","shot":"SH005","at":0,"gain":.25,"fade_in":.12}]})
    (ep/"README.md").write_text("Contoh penyutradaraan 2.0 tanpa kartu judul. Narasi belum direkam; lihat narration_cues.md. "
          "SFX berasal dari aset ShadowKit. Jalankan review dan preview untuk menilai gestur dan ketukan.\n",encoding="utf8")
    print(ep)

if __name__=="__main__":
    main()
