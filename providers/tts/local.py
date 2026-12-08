"""Offline eSpeak NG synthesis. Single synchronous callback per utterance."""

import ctypes as ct
import shutil
import subprocess
import tempfile
from pathlib import Path
import wave
import numpy as np
from functools import lru_cache


@lru_cache
def engine():
    import espeakng_loader as loader

    lib = ct.CDLL(loader.get_library_path())
    rate = lib.espeak_Initialize(2, 0, loader.get_data_path().encode(), 0)
    if rate <= 0:
        raise RuntimeError("eSpeak NG data initialization failed")
    return lib, rate


def speak(line, voice, speed, pitch):
    binary = shutil.which("espeak-ng") or shutil.which("espeak")
    if binary:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "voice.wav"
            subprocess.run(
                [
                    binary,
                    "-v",
                    voice,
                    "-s",
                    str(speed),
                    "-p",
                    str(pitch),
                    "-w",
                    str(out),
                    "--",
                    line,
                ],
                check=True,
            )
            with wave.open(str(out)) as f:
                return np.frombuffer(
                    f.readframes(f.getnframes()), "<i2"
                ) / 32768, f.getframerate()
    lib, rate = engine()
    if lib.espeak_SetVoiceByName(voice.encode()) != 0:
        raise ValueError("Voice unavailable: " + voice)
    lib.espeak_SetParameter(1, speed, 0)
    lib.espeak_SetParameter(3, pitch, 0)
    chunks = []

    @ct.CFUNCTYPE(ct.c_int, ct.POINTER(ct.c_short), ct.c_int, ct.c_void_p)
    def receive(buf, n, events):
        if buf and n:
            chunks.append(ct.string_at(buf, n * 2))
        return 0

    lib.espeak_SetSynthCallback(receive)
    data = line.encode() + b"\0"
    result = lib.espeak_Synth(data, len(data), 0, 1, 0, 1, None, None)
    if result or not chunks:
        raise RuntimeError("Speech synthesis failed")
    return np.frombuffer(b"".join(chunks), "<i2").astype(float) / 32768, rate
