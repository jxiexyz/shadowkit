from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
import yaml
import jsonschema
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf8"))


def config(name):
    return load(ROOT / "configs" / (name + ".yaml"))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf8"
    ) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(f.name, path)


def digest(*items):
    h = hashlib.sha256()
    for item in items:
        b = (
            item.read_bytes()
            if isinstance(item, Path)
            else json.dumps(item, sort_keys=True, default=str).encode()
        )
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def validate(kind, obj):
    jsonschema.validate(obj, load(ROOT / "schemas" / (kind + ".schema.json")))


def run(cmd):
    return subprocess.run(
        list(map(str, cmd)), capture_output=True, text=True, check=True
    ).stdout


def font(size, serif=True):
    name = "DejaVuSerif" if serif else "DejaVuSans"
    return ImageFont.truetype(name + ".ttf", max(8, round(size)))
