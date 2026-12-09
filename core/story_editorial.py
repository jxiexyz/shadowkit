"""A local, advisory story edit: author-led story promises, causes and payoffs."""
import re
from collections import Counter

from .common import digest, load, save

ROLES = ("hook", "stakes", "turn", "payoff")
STOCK_OPENINGS = {
    "id": ("kamu nggak bakal percaya", "kalian tidak akan percaya",
           "semuanya berubah malam itu", "malam yang tak akan pernah ia lupakan"),
    "en": ("you won't believe", "what happened next changed everything",
           "it was a night they would never forget"),
}
QUESTIONS = {
    "id": [
        "Buka dengan tempat yang bisa dikenali dan satu detail yang tidak pada tempatnya. Apa yang bikin orang ingin tahu?",
        "Apa yang tokohnya inginkan? Apa yang bisa hilang kalau ia tidak bertindak?",
        "Sesudah tiap kejadian, apa yang berubah pada keputusan, pemahaman, atau risiko tokoh?",
        "Detail pembuka mana yang kembali dengan makna baru? Jawab pertanyaan utama sebelum cerita ditutup.",
        "Baca lantang. Pilih ucapan yang terasa wajar untuk penutur ini dan satu aksi atau bunyi yang bisa ditunjukkan.",
    ],
    "en": [
        "Start with a legible place and one detail that does not fit. What does the audience want to know?",
        "What does the character want, and what can they lose if they do nothing?",
        "After each event, what changes about the character's choice, knowledge or risk?",
        "Bring an opening detail back with a different meaning. Answer the main story question before closing.",
        "Read the script aloud. Keep the character's own voice and one actable image or sound a viewer can notice.",
    ],
}
LIMIT = (
    "Editorial prompts and literal checks only. They do not judge naturalness, originality, "
    "causality or viewer retention. Read aloud and watch the cut."
)


def norm(text):
    return " ".join(text.casefold().split())


def words(text):
    return re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", text, re.UNICODE)


def line(row):
    return " ".join(s for s in (row.get("narration", row.get("line","")), row.get("dialogue","")) if s).strip()


def note(code, message, **refs):
    return dict(code=code, message=message, **refs)


def text_notes(lines, lang):
    nonempty=[(i,t) for i,t in enumerate(lines,1) if t]
    issues=[]
    if nonempty:
        number,text=nonempty[0]
        stock=next((p for p in STOCK_OPENINGS.get(lang,()) if p in norm(text)),None)
        if stock:
            issues.append(note("stock_opening","Try a concrete sight, sound or action in place of the familiar opener.",
                               beat=number, excerpt=stock))
    duplicates=Counter()
    for i,text in nonempty:
        key=" ".join(w.casefold() for w in words(text))
        if len(key.split())>=4:
            if duplicates[key]:
                issues.append(note("repeated_line","An identical line returns. Check that it is a deliberate callback.",
                                   beat=i, excerpt=text))
            duplicates[key]+=1
        if len(words(text))>=24 and text.count(",")>=3:
            issues.append(note("comma_chain","Read this aloud; break it at a meaningful action or breath if needed.",
                               beat=i, excerpt=text))
    return issues


def brief(story, lang):
    lines=story["beats"]
    return dict(opening_lines=lines[:2], closing_line=lines[-1] if lines else "",
                writer_questions=QUESTIONS.get(lang,QUESTIONS["en"]),
                observations=text_notes(lines,lang), limit=LIMIT)


def check(editorial, rows):
    """Check the authored references, not the author's interpretation."""
    if not editorial:
        return
    def marker(which,i):
        if type(i) is not int or not 1<=i<=len(rows):
            raise ValueError(f"editorial {which}: beat {i} is outside 1..{len(rows)}")
        if rows[i-1]["layout"] in ("title","end"):
            raise ValueError(f"editorial {which}: use a story beat, not a title/end card")
        return rows[i-1]
    for role in ROLES:
        entry=editorial.get(role)
        if not entry:
            continue
        row=marker(role,entry["beat"])
        if "quote" in entry and norm(entry["quote"]) not in norm(line(row)):
            raise ValueError(f"editorial {role}: quote must appear in the spoken text of beat {entry['beat']}")
        if role in ("hook","payoff") and not any(entry.get(k,"").strip() for k in ("quote","image")):
            raise ValueError(f"editorial {role}: add a spoken quote or a concrete image/sound to stage")
    edges=set()
    for link in editorial.get("links",[]):
        a,b=link["from"],link["to"]
        marker("link from",a)
        marker("link to",b)
        if a>=b or (a,b) in edges or not link["because"].strip():
            raise ValueError("editorial links must be unique forward pairs with a reason")
        edges.add((a,b))
    if "hook" in editorial and "payoff" in editorial and editorial["hook"]["beat"]>=editorial["payoff"]["beat"]:
        raise ValueError("editorial payoff must be after the hook in viewing order")


def bind(editorial, shots, lang):
    """Map an optional authored beat arc to the playback timeline and writer report."""
    spoken=[line(s) for s in shots]
    issues=text_notes(spoken,lang)
    indexed=[i for i,s in enumerate(shots,1) if line(s) and s["layout"] not in ("title","end")]
    editorial=editorial or {}
    values={}
    links=editorial.get("links",[])
    for role in ROLES:
        entry=editorial.get(role)
        if entry:
            shot=shots[entry["beat"]-1]
            shot.setdefault("story_editorial",{})[role]={k:v for k,v in entry.items() if k!="beat"}
            values[role]={**entry,"shot":shot["id"],"start":shot["start"],"end":shot["start"]+shot["duration"]}
    for edge in links:
        incoming=shots[edge["to"]-1].setdefault("story_editorial",{}).setdefault("depends_on",[])
        incoming.append(dict(shot=shots[edge["from"]-1]["id"],because=edge["because"]))
    if "hook" in values and len(indexed)>=2 and values["hook"]["beat"]>indexed[1]:
        issues.append(note("late_hook","Check whether the first two spoken beats offer a reason to keep listening.",
                           shot=values["hook"]["shot"]))
    if "payoff" in values and sum(i>values["payoff"]["beat"] for i in indexed)>1:
        issues.append(note("after_payoff","Check later spoken beats for explanations already carried by the ending.",
                           shot=values["payoff"]["shot"]))
    if "hook" in values and "payoff" in values and links:
        reached={values["hook"]["beat"]}
        for link in sorted(links,key=lambda edge:edge["from"]):
            if link["from"] in reached:
                reached.add(link["to"])
        if values["payoff"]["beat"] not in reached:
            issues.append(note("open_chain","The declared causes do not connect the hook to its payoff.",
                               shot=values["payoff"]["shot"]))
    for i in indexed:
        s=shots[i-1]
        n=len(words(line(s)))
        if n>=12 and n/max(.1,s["duration"])>3.75:
            issues.append(note("crowded_read","Read this beat at the intended pace; consider fewer words or more time.",
                               shot=s["id"], words=n, seconds=round(s["duration"],2)))
    for item in issues:
        if "beat" in item:
            item.setdefault("shot",shots[item["beat"]-1]["id"])
    return dict(timeline_hash=digest(shots),assessments=issues,arc=values,links=links,
                opening_shot=shots[0]["id"],writer_questions=QUESTIONS.get(lang,QUESTIONS["en"]),limit=LIMIT)


def source_hashes(ep):
    return {name:digest(ep/name) for name in ("treatment.yaml","direction.json") if (ep/name).is_file()}


def write(ep, report):
    report["authored_sources"]=source_hashes(ep)
    save(ep/"story_editorial.json",report)
    def one_line(t):
        return " ".join(str(t).split()).replace("|","/")
    lines=["# Story edit", "", report["limit"], "", "## Writer pass", ""]
    lines += ["- "+q for q in report["writer_questions"]]
    if report["arc"]:
        lines += ["", "## Authored arc on the timeline", "",
                  "| Role | Shot and seconds | Direction |","|---|---|---|"]
        for role,raw in report["arc"].items():
            intent="; ".join(f"{k}: {one_line(v)}" for k,v in raw.items() if k not in ("shot","beat","start","end"))
            lines.append(f"| {role} | {raw['shot']} {raw['start']:.2f}–{raw['end']:.2f} | {intent} |")
    if report["links"]:
        lines += ["", "## Declared causes", ""]
        lines += [f"- Beat {e['from']} → {e['to']}: {one_line(e['because'])}" for e in report["links"]]
    lines += ["", "## Review notes", ""]
    lines += [f"- {r.get('shot','Story')}: {r['message']}" for r in report["assessments"]]
    if not report["assessments"]:
        lines += ["No literal flags on this pass. Still listen and watch."]
    (ep/"story_editorial.md").write_text("\n".join(lines)+"\n",encoding="utf-8")


def for_review(ep, shots):
    path=ep/"story_editorial.json"
    if not path.exists():
        return None
    report=load(path)
    if report.get("timeline_hash")!=digest(shots) or report.get("authored_sources",{})!=source_hashes(ep):
        return dict(stale=True, limit="Authored treatment or shots changed since the story edit. Run plan again before using its cue references.")
    return report
