"""Blocking in shot-local seconds. Cue bounds come from the final mixed VO;
clause boundaries inside a cue are estimates weighted by spoken word count.
"""
import re


# One readable silhouette per clause. More specific phrases win over single verbs.
GESTURES = {
    'backstep': r'step(?:s|ped)? back|back(?:s|ed)? away',
    'pull_cloth': r'pull(?:s|ed|ing)?',
    'peek': r'peek(?:s|ed|ing)?',
    'sweep': r'sweep(?:s|ing)?|swept',
    'kneel': r'kneel(?:s|ing)?|knelt',
    'sit_shock': r'slump(?:s|ed)?|collapse[ds]?',
    'turn_head': r'turn(?:s|ed)?|look(?:s|ed)? back',
    'head_tilt': r'listen(?:s|ed)?|hear[sd]?|heard|knock(?:s|ed)?',
    'reach': r'reach(?:es|ed)?|lift(?:s|ed)?',
    'point': r'point(?:s|ed)?',
    'run': r'run(?:s|ning)?|ran',
    'walk': r'walk(?:s|ed|ing)?|step(?:s|ped)?',
    'freeze': r'froze|freezes?|stop(?:s|ped)?',
}


def score(shot, cues, cast):
    if shot['layout'] in ('title', 'end'):
        return []
    humans = [p for cid in shot['characters'] for p in cast
              if p['id'] == cid and p['kind'] == 'human']
    beats = []
    for cue in cues:
        if cue['shot'] != shot['id']:
            continue
        start = max(0, cue['start'] - shot['start'])
        end = min(shot['duration'], cue['end'] - shot['start'])
        if end <= start:
            continue
        dialogue = cue.get('kind') == 'dialogue'
        text = cue['text'].removeprefix('[Guide narration] ')
        clauses = [s.strip() for s in re.split(r'[,;:.!?]+|\b(?:and then|then|but|and)\b', text,
                                               flags=re.I) if s.strip()]
        weights = [len(s.split()) for s in clauses]
        at, used = start, 0
        subject = next(iter(humans), None)
        for clause, weight in zip(clauses, weights):
            used += weight
            until = start + (end - start) * used / sum(weights)
            if dialogue:
                speaker = (shot.get('speaker') or cue.get('speaker', '')).casefold()
                subject = next((p for p in humans if speaker in (p['name'].casefold(), p['id'].casefold())),
                               None if shot.get('speaker') else next(iter(humans), None))
                action = 'talk_gesture'
            else:
                subject = next((p for p in humans if re.search(r'\b' + re.escape(p['name']) + r'\b', clause, re.I)), subject)
                action = next((a for a, pattern in GESTURES.items()
                               if re.search(r'\b(?:' + pattern + r')\b', clause, re.I)), shot['action'])
            if subject:
                action = shot.get('character_actions', {}).get(subject['id'], action)
            beats.append(dict(start=at, end=until, text=clause, actor=subject['id'] if subject else None,
                              action=action, accent='retreat' if action in ('backstep', 'sit_shock') else 'push'))
            at = until
    return beats
