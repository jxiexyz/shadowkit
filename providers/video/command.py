from providers.adapter import invoke
from core.common import run


def clip(c, s, path):
    invoke(c, "video", s, path)
    return run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "csv=p=0",
            path,
        ]
    ).strip()
