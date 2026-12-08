import os
from pathlib import Path


def read_limit(path):
    try:
        return int(Path(path).read_text().strip())
    except (ValueError, OSError):
        return None


def workers(cfg):
    pages = os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    limit = read_limit("/sys/fs/cgroup/memory.max")
    used = read_limit("/sys/fs/cgroup/memory.current") or 0
    available = min(pages, limit - used) if limit else pages
    estimate = {"low": 180, "standard": 320, "high": 620}[cfg["quality"]] * 1024**2
    return max(
        1,
        min(
            cfg["concurrency"],
            (available - 128 * 1024**2) // estimate,
            os.cpu_count() or 1,
        ),
    )
