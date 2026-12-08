import re

ACTS = [
    "Bayang pertama",
    "Judul",
    "Rutinitas",
    "Gangguan",
    "Mendekat",
    "Penyingkapan",
    "Sesudahnya",
    "Penutup",
]


def screenplay(story, cfg):
    beats = story["beats"]
    if cfg.get("template") == "cinematic_intro":
        return [
            {"act": 0, "line": beats[0], "layout": "omen"},
            {"act": 1, "line": "", "layout": "title"},
        ]
    if cfg.get("template") == "cinematic_outro":
        return [
            {"act": 6, "line": beats[-1], "layout": "aftermath"},
            {"act": 7, "line": "", "layout": "end"},
        ]
    if len(beats) == 1:
        beats = [
            beats[0],
            "Menjelang gelap, bunyi dari jalan itu terhenti.",
            "Ada seseorang di ujung jalan.",
            "Saat ia menoleh lagi, tempat itu kosong.",
            "Di belakangnya, bunyi itu terdengar lagi.",
        ]
    rows = [
        {"act": 0, "line": "", "layout": "omen"},
        {"act": 1, "line": "", "layout": "title"},
    ]
    for i, line in enumerate(beats):
        phase = i / max(1, len(beats) - 1)
        act = (
            2
            if phase < 0.2
            else 3
            if phase < 0.4
            else 4
            if phase < 0.62
            else 5
            if phase < 0.80
            else 6
        )
        dialogue = re.search('[“"]([^”"]+)[”"]', line)
        rows.append(
            {
                "act": act,
                "line": line
                if not dialogue
                else line.replace(dialogue.group(0), "").strip(),
                "dialogue": dialogue.group(1) if dialogue else "",
                "layout": {
                    2: "routine",
                    3: "encounter",
                    4: "reaction",
                    5: "empty",
                    6: "aftermath",
                }[act],
            }
        )
    return rows + [{"act": 7, "line": "", "layout": "end"}]
