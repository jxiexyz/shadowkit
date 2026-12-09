"""Shot-local narration timecodes authored against an existing recording; no synthesis or transcription."""
from math import isfinite
from . import voice_audio
from .common import save

EPS = .0001


def check(shot):
    spec = shot.get("narration_sync")
    if spec is None:
        return
    def fail(message):
        raise ValueError(f"{shot['id']} narration_sync: {message}")
    if not isinstance(spec, dict) or set(spec)-{"cues", "dialogue_at"}:
        fail("use a cues list and optional dialogue_at")
    beats = spec.get("cues")
    if not isinstance(beats,list) or not beats:
        fail("cues must be a nonempty list")
    duration = shot["duration"]
    events = shot.get("kelir",{}).get("direction_v2",{}).get("events",{})
    def num(v):
        return type(v) in (int,float) and isfinite(v)
    prev = 0
    for cue in beats:
        if not isinstance(cue,dict) or set(cue)!={"in","out","text","event","visual"}:
            fail("each cue needs in/out, text, event and visual")
        a,b = cue["in"],cue["out"]
        if not (num(a) and num(b) and prev<=a<b<=duration+EPS):
            fail("cue times must be ordered, nonoverlapping and within the shot")
        if not all(isinstance(cue[k],str) and cue[k].strip() for k in ("text","event","visual")):
            fail("text, event and visual must be nonempty")
        event = events.get(cue["event"])
        if not num(event) or not a-EPS<=event<b:
            fail(f"visual event {cue['event']} must exist in direction_v2.events and land within its cue")
        prev=b
    if " ".join(" ".join(c["text"] for c in beats).split()) != " ".join(shot["narration"].split()):
        fail("cue text must match the shot's narration in order")
    if shot.get("dialogue"):
        d=spec.get("dialogue_at")
        if not num(d) or not 0<=d<duration or any(c["in"]<=d<c["out"] for c in beats):
            fail("dialogue_at must fall in a gap between narration cues")
    elif "dialogue_at" in spec:
        fail("dialogue_at needs written dialogue")


def audio_segments(ep, shot, sr):
    """Yield unretimed source placements and cue subtitles, recorded or visual-only."""
    spec=shot["narration_sync"]
    beats=spec["cues"]
    name=shot["id"]
    frames=round((shot["start"]+shot["duration"])*sr)-round(shot["start"]*sr)
    path=voice_audio.find(ep,name,"narration")
    if path is None:
        segments=[]
    else:
        voice=voice_audio.load(path,sr)
        if len(voice)<round(beats[-1]["out"]*sr)-1 or len(voice)>frames+1:
            raise ValueError(f"{path.name}: keep the recording from shot time 0 through its last cue and inside the shot; no automatic trim or speed-up")
        segments=[("narration",0,voice[:frames])]
    cues=[dict(shot=name,kind="narration",text=b["text"],
               start=shot["start"]+b["in"],end=shot["start"]+b["out"]) for b in beats]
    if shot.get("dialogue"):
        t=spec["dialogue_at"]
        end=min((b["in"] for b in beats if b["in"]>t),default=shot["duration"])
        at=round(t*sr)
        available=round(end*sr)-at
        dialogue=voice_audio.find(ep,name,"dialogue")
        if dialogue is not None:
            pcm=voice_audio.trim(voice_audio.load(dialogue,sr),sr)
            if len(pcm)>available:
                raise ValueError(f"{dialogue.name}: dialogue recording exceeds its gap before the next cue or cut")
            length=len(pcm)
            segments.append(("dialogue",at,pcm))
        else:
            length=min(available,round(voice_audio.estimate(shot["dialogue"])*sr))
        cues.append(dict(shot=name,kind="dialogue",text=shot["dialogue"],
                         start=shot["start"]+t,end=shot["start"]+(at+length)/sr))
    return segments, sorted(cues,key=lambda c:c["start"])


def sheet(ep, shots):
    rows=[]
    for s in shots:
        spec=s.get("narration_sync")
        if not spec:
            continue
        source=voice_audio.find(ep,s["id"],"narration")
        dates=s["kelir"]["direction_v2"]["events"]
        for b in spec["cues"]:
            rows.append(dict(shot=s["id"], shot_type=s["shot_type"], angle=s["angle"],
                             camera=s["movement"], recording=f"recordings/{source.name}" if source else None,
                             expected=f"recordings/{s['id']}-narration.wav",
                             local_in=b["in"],local_out=b["out"],
                             film_in=round(s["start"]+b["in"],4),film_out=round(s["start"]+b["out"],4),
                             visual_sec=round(s["start"]+dates[b["event"]],4),**{k:b[k] for k in ("text","visual","event")}))
    return rows


def write_sheet(ep, shots):
    rows=sheet(ep,shots)
    if not rows:
        return
    save(ep/"narration_cues.json",rows)
    def md(s):
        return str(s).replace("|","/").replace("\n"," ")
    lines=[
        "# Peta narasi dan gambar", "",
        "Ini timecode arahan, bukan transkripsi otomatis. File suara yang kosong berarti narasi belum direkam dan hanya subtitel yang tampil.",
        "Ekspor WAV/MP3 per shot dari waktu lokal 0 (termasuk jeda awal). Gunakan posisi kata dari rekaman asli; jangan ubah speed atau timing shot setelah lock.",
        "", "| Waktu film | Shot / kamera | Kalimat | Gambar yang harus terjadi (waktu aksi) | Rekaman |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['film_in']:.2f}–{r['film_out']:.2f} dtk | {r['shot']} / {md(r['shot_type'])}, {md(r['angle'])}, {r['camera']} | {md(r['text'])} | {md(r['visual'])} ({r['visual_sec']:.2f} dtk) | {r['recording'] or r['expected']+' (belum ada)'} |")
    (ep/"narration_cues.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
