"""Editorial context shared by local planning, agent-authored beats and providers."""

from .common import config, digest, load, save
from . import story_editorial
from .screenplay_engine import location_intro


def opening(shots):
    return next((s for s in shots if s["layout"] not in ("title", "end")), shots[0])


def recent(ep):
    paths = sorted(
        (p for p in ep.parent.glob("*/shots.json") if p.parent != ep),
        key=lambda p: (p.stat().st_mtime_ns, p.parent.name),
        reverse=True,
    )
    result = []
    for path in paths[:12]:
        folder = path.parent
        shots = load(path)
        if not shots:
            continue
        creative = folder / "creative_brief.json"
        feedback = folder / "lessons.json"
        source = folder / "story.json"
        treatment = folder / "treatment.yaml"
        result.append(
            {
                "episode": folder.name,
                "synopsis": load(source)["synopsis"] if source.exists() else "",
                "intent": (load(treatment) or {}).get("intent", "")
                if treatment.exists()
                else "",
                "angle": load(creative)["selected"] if creative.exists() else None,
                "opening": opening(shots)["shot_type"],
                "sequence": [s["layout"] for s in shots],
                "last_line": next(
                    (
                        s["narration"] or s["dialogue"]
                        for s in reversed(shots)
                        if s["narration"] or s["dialogue"]
                    ),
                    "",
                ),
                "lessons": load(feedback) if feedback.exists() else [],
            }
        )
    return result


def brief(ep, story, cfg, refresh=False):
    path = ep / "creative_brief.json"
    angles = config("story_angles")
    lang=cfg.get("language","en")
    use_establishing=cfg.get("location_first",True)
    key = digest(story["source_hash"], cfg["seed"], angles, lang, use_establishing)
    prose = " ".join(story["beats"]).casefold()
    writer_pass=story_editorial.brief(story,lang)
    reference_lessons = [
        note for note in config("reference_lessons")
        if any(cue in prose for cue in note["cues"])
    ]
    if path.exists() and not refresh:
        old = load(path)
        if (
            old["key"] == key
            and old.get("reference_lessons", []) == reference_lessons
            and "reference_lessons" in old
        ):
            if old.get("writer_pass")!=writer_pass:
                old["writer_pass"]=writer_pass
                save(path,old)
            return old
    history = recent(ep)
    candidates = []
    for name, option in angles.items():
        hits = [word for word in option["cues"]+ (option.get("cues_id",[]) if lang=="id" else []) if word in prose]
        frame=location_intro("",name)["direction"]["shot_type"] if use_establishing else option["frame"]
        penalty = sum(
            1
            for old in history[:5]
            if old["angle"] == name or old["opening"] == frame
        )
        avoid = [
            old["episode"]
            for old in history
            if any(
                note.get("avoid_opening") == frame for note in old["lessons"]
            )
        ]
        candidates.append(
            dict(
                avoid_from=avoid,
                angle=name,
                evidence=hits,
                question=option.get("question_id",option["question"]) if lang=="id" else option["question"],
                score=2 * len(hits) - penalty,
            )
        )
    candidates.sort(
        key=lambda row: (
            not bool(row["avoid_from"]),
            row["score"],
            digest(key, row["angle"]),
        ),
        reverse=True,
    )
    result = dict(
        key=key,
        source_hash=story["source_hash"],
        selected=candidates[0]["angle"],
        candidates=candidates,
        history=history,
        reference_lessons=reference_lessons,
        writer_pass=writer_pass,
    )
    save(path, result)
    return result


def comparison(shots, history):
    sequence = [s["layout"] for s in shots]
    ending = next(
        (
            s["narration"] or s["dialogue"]
            for s in reversed(shots)
            if s["narration"] or s["dialogue"]
        ),
        "",
    )
    return {
        "matching_structure": [
            r["episode"] for r in history if sequence == r["sequence"]
        ],
        "matching_opening": [
            r["episode"] for r in history if opening(shots)["shot_type"] == r["opening"]
        ],
        "matching_last_line": [
            r["episode"]
            for r in history
            if ending and ending.casefold() == r["last_line"].casefold()
        ],
    }


def record(ep, lesson, shot_id, avoid_opening=False, *, subsystem=None, problem=None, correction=None, applied=False):
    if not lesson.strip():
        raise ValueError("Write an observation and next experiment")
    shots = load(ep / "shots.json")
    if shot_id and not any(s["id"] == shot_id for s in shots):
        raise ValueError("Shot not found: " + shot_id)
    path = ep / "lessons.json"
    entries = load(path) if path.exists() else []
    entry = dict(shot=shot_id, lesson=lesson.strip(), plan_hash=digest(shots))
    for key,val in (("subsystem",subsystem),("problem",problem),("correction",correction)):
        if val is not None:
            if not isinstance(val,str) or not val.strip():
                raise ValueError(f"Write a real {key} for the review")
            entry[key]=val.strip()
    if applied:
        if not correction:
            raise ValueError("Use --applied only with an actual --correction")
        entry["applied"]=True
    if avoid_opening:
        if shot_id and shot_id != opening(shots)["id"]:
            raise ValueError("--avoid-opening applies only to the opening shot")
        entry["avoid_opening"] = opening(shots)["shot_type"]
    if entry not in entries:
        save(path, entries + [entry])
