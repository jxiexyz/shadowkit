import re
from .common import digest


def analyze(text, cfg):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Cerita kosong")
    heading = lines.pop(0).lstrip("# ") if lines[0].startswith("#") else ""
    prose = " ".join(lines)
    if not prose:
        raise ValueError("Tambahkan cerita setelah judul")
    sentences = re.split(r"(?<=[.!?])\s+|\s*\|\s*", prose)
    # Short clauses permit recording individual cues and reusing source wording.
    beats = []
    for sentence in sentences:
        words = sentence.split()
        while words:
            beats.append(" ".join(words[:15]))
            words = words[15:]
    if not beats:
        raise ValueError("Cerita memerlukan isi naratif")
    actor = re.search(
        r"\b([A-Z][a-z]{2,})\s+(?:membawa|menyapu|berjalan|membuka|duduk|berlari|mendengar|melihat|menunggu|berhenti)\b",
        prose,
    )
    return {
        "protagonist": actor.group(1) if actor else cfg["actor_name"],
        "title": cfg["title"] or heading or " ".join(beats[0].split()[:6]).strip("."),
        "synopsis": prose if len(prose) < 350 else sentences[0] + " … " + sentences[-1],
        "beats": beats,
        "source_hash": digest(text),
    }
