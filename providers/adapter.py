"""Explicit subprocess adapter with per-episode cost reservations."""

import fcntl
import json
import subprocess
from decimal import Decimal
from pathlib import Path
from core.common import load, save


def reserve(cfg):
    limit = Decimal(str(cfg["budget_limit"]))
    ceiling = Decimal(str(cfg.get("max_cost_per_call", 0)))
    if limit == 0 and ceiling == 0:
        return 0
    if not ceiling.is_finite() or not limit.is_finite() or min(limit, ceiling) <= 0:
        raise ValueError(
            "Set a positive episode budget and per-call maximum for paid adapters"
        )
    if "_budget_path" not in cfg:
        raise ValueError("Paid calls require an episode budget ledger")
    ledger = Path(cfg["_budget_path"])
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        amount = (
            Decimal(str(load(ledger)["reserved"])) if ledger.exists() else Decimal(0)
        )
        if amount + ceiling > limit:
            raise ValueError("Episode provider budget exhausted")
        save(
            ledger,
            {"reserved": str(amount + ceiling), "currency": cfg.get("currency", "USD")},
        )
    return float(ceiling)


def invoke(cfg, kind, payload, output):
    if not cfg["allow_external"]:
        raise ValueError("External provider requires explicit opt-in")
    cmd = cfg["external_command"]
    if not isinstance(cmd, list) or not cmd:
        raise ValueError("Configure external_command as argv")
    request = {
        "kind": kind,
        "payload": payload,
        "output": str(Path(output).resolve()),
        "max_cost": reserve(cfg),
        "currency": cfg.get("currency", "USD"),
    }
    subprocess.run(cmd, input=json.dumps(request), text=True, check=True, timeout=300)
    if not Path(output).is_file():
        raise ValueError("Provider did not produce requested file")
