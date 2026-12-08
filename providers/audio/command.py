from providers.adapter import invoke
import wave


def stem(cfg, request, path):
    invoke(cfg, "audio", request, path)
    with wave.open(str(path)) as f:
        if f.getnchannels() != 1 or f.getsampwidth() != 2:
            raise ValueError("Provider must return mono PCM16 WAV")
