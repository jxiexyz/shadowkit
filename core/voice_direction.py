"""Offline authoring/export for one narrator performing narration and dialogue.

Stage directions live only in this sidecar and its exports. Canonical speech,
word timing, captions, and the external audio importer are not modified.
"""
from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata

from .common import load, save, validate
from .voice_audio import find, lines

DELIVERY=set("""whispers shouts scared nervous worried sorrowful sad crying softly quietly
deadpan flatly dramatically happy angry curious excited sarcastic mischievously
muttering warm warmly reassuring sympathetically relieved firm determined resigned_tone""".split())
REACTION=set("sighs exhales gasps gulps swallows clears_throat laughs chuckles sniffles inhales".split())
PACE=set("pauses hesitates stammers brief_pause slowly faster".split())
DELIVERY={tag.replace("_"," ") for tag in DELIVERY}
REACTION={tag.replace("_"," ") for tag in REACTION}
PACE={tag.replace("_"," ") for tag in PACE}
# The local catalog is an authoring vocabulary, not a provider support promise.
# Environmental audio, foley, music and camera/scene directions stay in the kit.
OUTSIDE=set("""sfx fx song music singing instrumental orchestra environmental ambience ambient
scene background noise applause claps clapping clap door doors knocking knocks knock creak
creaks creaking step steps footstep footsteps walking walk rain rainfall storm thunder wind
breeze trees camera pan zoom light lighting flash glass crash engine motor bike bicycle honk
siren sound sounds pounding tap taps tapping slides dragging reverb echo fade cut jump standing grinning moves playing dog dogs barking
bells bell ticking water gunshot explosion fire rope mechanical bang slams slamming slam""".split())
VOCAL=set("""voice delivery tone speaking speakingly speak whispered whisper whispering
whispers quietly softly breath breathy tremble trembling murmurs murmuring murmured low
slow nervous fearful fear controlled restrained worried relief relieved sad sadness
firm gentle shaky resigned hesitation conversational hushed flat dry deadpan warmth
warm weary tired sigh sighs exhale exhales gasp gasps pause pauses paced pacing
crying stammers stammer chuckles laughs laughter without pleading uneasy urgent
urgency barely soften clenched syllable syllables""".split())
TAG=re.compile(r"\[([a-zA-Z][a-zA-Z ,'-]{0,55})\]")
CONTROL=re.compile(r"[\[\]<>\x00-\x1f\x7f]")
MAX_BYTES=200_000


@dataclass(frozen=True)
class Direction:
    shot: str
    kind: str
    text: str
    tagged: str
    intent: str | None = None
    character: str | None = None
    experimental: tuple = ()

    @property
    def stem(self):
        return f"{self.shot}-{self.kind}"


def normalized(text):
    return " ".join(unicodedata.normalize("NFC",text).split())


def _tag(tag):
    cleaned=normalized(tag).lower()
    if cleaned in DELIVERY:
        return cleaned,"delivery"
    if cleaned in REACTION:
        return cleaned,"reaction"
    if cleaned in PACE:
        return cleaned,"pace"
    words=set(re.findall(r"[a-z]+",cleaned))
    if words & OUTSIDE:
        raise ValueError("non-vocal sound/camera direction belongs in the kit, not in the ElevenLabs script")
    if not words & VOCAL:
        raise ValueError("unclear audio direction; write a specific human vocal delivery")
    # Contextual descriptions may work, but do not treat them as a fixed API list
    # or let them count in the absence of a deliberate vocal description.
    kind="experimental_reaction" if words<={"brief","short","pause","pauses","breath","breathing","sigh",
                                            "sighs","gasp","gasps","exhale","exhales"} else "experimental_delivery"
    return cleaned,kind


def prepare(shot,kind,base,raw=None):
    def error(message):
        return ValueError(f"voice_direction.yaml {shot} {kind}: {message}")
    slots=[line.strip() for line in base.strip().split("\n") if line.strip()]
    if not slots or CONTROL.search(base.replace("\n","")):
        raise error("keep brackets, stage directions and markup out of the canonical shot text")
    if raw is None:
        if kind=="dialogue":
            raise error("tag each performed dialogue with an emotion or delivery style")
        return Direction(shot,kind,base,base)
    authored=raw["tagged"].strip()
    if any(not ch.isprintable() and ch!="\n" for ch in authored):
        raise error("control characters are not voice directions")
    tagged=[line.strip() for line in authored.split("\n") if line.strip()]
    if len(tagged)!=len(slots):
        raise error("match the exact number of spoken lines; put each turn on its own line")
    output=[]
    trial=[]
    marked=False
    for index,(before,after) in enumerate(zip(slots,tagged),1):
        if len(TAG.findall(after))>5:
            raise error(f"line {index} has too many performance directions; simplify the delivery")
        kinds=[]
        def token(match):
            try:
                name,tag_kind=_tag(match.group(1))
            except ValueError as exc:
                raise error(f"line {index}: {exc}") from exc
            kinds.append(tag_kind)
            if tag_kind.startswith("experimental"):
                trial.append(name)
            return " "
        plain=TAG.sub(token,after)
        if CONTROL.search(plain) or normalized(before)!=normalized(plain):
            raise error(f"line {index} changes the spoken text; only insert square-bracket directions")
        marked=marked or bool(kinds)
        if kind=="dialogue" and not {"delivery","experimental_delivery"}.intersection(kinds):
            raise error(f"line {index} needs an emotion or intentional delivery, not only a pause/reaction")
        output.append(after)
    if not marked:
        raise error("no voice directions; omit this entry for neutral narration")
    intent=raw["intent"].strip()
    if len(intent)<8 or CONTROL.search(intent):
        raise error("write a short plain-text acting intention")
    character=raw.get("character")
    if character is not None and (kind!="dialogue" or not character.strip() or CONTROL.search(character.strip())):
        raise error("character is optional metadata for performed dialogue only")
    return Direction(shot,kind,base,"\n".join(output),intent,character.strip() if character else None,
                     tuple(dict.fromkeys(trial)))


def read(ep,shots):
    source=ep/"voice_direction.yaml"
    if not source.is_file():
        return None
    if source.stat().st_size>MAX_BYTES:
        raise ValueError("voice_direction.yaml exceeds 200 KB; keep only episode direction here")
    raw=load(source)
    validate("voice_direction",raw)
    spoken={(s["id"],kind):text for s in shots for kind,text in lines(s)}
    choices={}
    for row in raw["lines"]:
        key=(row["shot"],row["kind"])
        if key not in spoken:
            raise ValueError(f"voice_direction.yaml: no current {key[1]} line in {key[0]}")
        if key in choices:
            raise ValueError(f"voice_direction.yaml: duplicate {key[0]} {key[1]} direction")
        choices[key]=row
    return [prepare(shot,kind,text,choices.get((shot,kind))) for (shot,kind),text in spoken.items()]


def write(ep,rows):
    """Only writes the separate copy/paste export, never sources or recordings."""
    folder=ep/"elevenlabs_script"
    folder.mkdir(exist_ok=True)
    # Per-recording files make copy/paste safe; explanatory notes never go into
    # TTS. Old indexed files are ignored, and the current index is authoritative.
    index=[]
    take=[]
    for row in rows:
        name=row.stem+".txt"
        (folder/name).write_text(row.tagged+"\n",encoding="utf-8")
        view=dict(id=row.stem,kind=row.kind,text_file=f"elevenlabs_script/{name}",
                  recording=f"recordings/{row.stem}.wav",clean_text=row.text,
                  recorded=find(ep,row.shot,row.kind) is not None,
                  character=row.character,intent=row.intent,experimental_tags=list(row.experimental))
        index.append(view)
        kind="dialogue played by narrator" if row.kind=="dialogue" else "narration"
        take.extend([f"## {row.stem} · {kind}","",f"Save as `{view['recording']}`."])
        if row.character:
            take.append(f"Character played: {row.character}.")
        if row.intent:
            take.append(f"Direction: {row.intent}")
        if row.experimental:
            take.append("Audition these descriptive tags: "+", ".join(row.experimental)+".")
        # Stage note and destination stay outside the copyable block.
        take.extend(["","~~~~text",row.tagged,"~~~~",""])
    header=[
        "# ElevenLabs voice performance", "",
        "Use one voice for the narrator and the quoted dialogue, unless you intend a different cast.",
        "Copy only the passage inside a block (or its matching TXT), not this header or the directions.",
        "Keep foley/music/ambience in ShadowKit. Export externally; nothing here generates audio.",
        "Save WAV or MP3 with the filenames below, then re-run plan and check the actual timing.",
        "The clean voice script, story, subtitles and shot quotes remain untagged.", "",
    ]
    doc=ep/"voice_script.elevenlabs.md"
    doc.write_text("\n".join(header+take)+"\n",encoding="utf-8")
    save(folder/"index.json",dict(rows=index,note="This index lists current takes; unlisted files are not part of this export."))
    return doc
