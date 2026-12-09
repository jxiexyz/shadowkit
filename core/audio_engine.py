import sys
import wave
import numpy as np
from .common import config, save, run, load, digest, ROOT
from . import narration_sync, voice_audio

TRACKS = [
    "narration",
    "dialogue",
    "ambience",
    "foley",
    "environment",
    "horror",
    "music",
]


def wav(path, x, sr):
    with wave.open(str(path), "wb") as f:
        channels=x.shape[1] if np.ndim(x)==2 else 1
        f.setparams((channels, 2, sr, 0, "NONE", "NONE"))
        f.writeframes(np.int16(np.clip(x, -0.999, 0.999) * 32767).tobytes())


def readwav(path, sr):
    with wave.open(str(path)) as f:
        if f.getnchannels() != 1 or f.getsampwidth() != 2:
            raise ValueError("Use mono PCM16 WAV")
        y = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float) / 32768
        return resample(y, f.getframerate(), sr)


def resample(x, old, new):
    return (
        np.interp(
            np.arange(round(len(x) * new / old)) * old / new, np.arange(len(x)), x
        )
        if len(x)
        else x
    )


def effect(name, t, rng):
    noise = rng.normal(0, 1, len(t))
    slow = np.interp(
        t,
        np.arange(0, t[-1] + 0.11, 0.1),
        rng.normal(size=len(np.arange(0, t[-1] + 0.11, 0.1))),
    )
    if name in ("knock", "slit_drum", "wood", "door"):
        return (
            0.65
            * np.exp(-t * 6)
            * (np.sin(2 * np.pi * 187 * t) + 0.35 * np.sin(2 * np.pi * 432 * t))
            * np.minimum(1, t * 140)
        )
    if name == "footsteps":
        return (
            0.30
            * np.exp(-t * 13)
            * (np.sin(2 * np.pi * (85 * t - 12 * t * t)) + 0.22 * noise)
        )
    if name == "crickets":
        return (
            0.12
            * np.sin(2 * np.pi * 3120 * t)
            * np.maximum(0, np.sin(t * 9)) ** 8
            * (0.4 + 0.6 * np.sin(t * 131) ** 2)
        )
    if name in ("drone", "eerie"):
        return 0.13 * (np.sin(2 * np.pi * 55 * t) + 0.55 * np.sin(2 * np.pi * 56.3 * t))
    rate = {
        "broom": 8,
        "cloth": 4,
        "leaves": 14,
        "lamp": 17,
        "breath": 1.5,
        "whisper": 2.7,
        "wind": 0.7,
    }.get(name, 3)
    return (
        0.12
        * (0.34 * noise + slow)
        * (0.5 - 0.45 * np.cos(t * rate))
        * np.minimum(1, t * 9)
        * np.minimum(1, (t[-1] - t) * 6)
    )


def sound_time(item, shots):
    if not item.get("shot"):
        if "event" in item:
            raise ValueError("named SFX event requires a shot")
        return item.get("time", item.get("start", 0.0))
    shot = shots[item["shot"]]
    instant = item.get("at", 0.0)
    if "event" in item:
        events=shot.get("kelir",{}).get("direction_v2",{}).get("events",{})
        instant += events[item["event"]]
    return shot["start"]+instant


def sound_pan(item):
    """Linear stereo balance for explicitly authored non-voice sources."""
    pan=item.get("pan")
    if pan is None:
        pos=item.get("position",.5)
        if not isinstance(pos,(float,int)) or not 0<=pos<=1:
            raise ValueError("sound position must be 0–1")
        pan=2*pos-1
    if not isinstance(pan,(float,int)) or not -1<=pan<=1:
        raise ValueError("sound pan must be -1–1")
    return np.asarray([1-max(pan,0),1+min(pan,0)])


def sound_diagnostics(ep, shots):
    """Inspect authored non-voice cues without changing stems or VO loading."""
    from .cinematic_review import finding
    from pathlib import Path
    index={s["id"]:s for s in shots}
    spec=load(ep/"sfx.json")
    total=shots[-1]["start"]+shots[-1]["duration"] if shots else 0
    result=[]
    for group in ("bed","cues"):
        for item in spec.get(group,[]):
            name=item.get("file","")
            try:
                t=sound_time(item,index)
                sound_pan(item)
                if not 0<=t<total:
                    raise ValueError("outside film")
                if not name or Path(name).is_absolute() or not (ep/name).resolve().is_relative_to(ep.resolve()):
                    raise ValueError("file must stay inside episode")
                if not (ep/name).is_file():
                    raise ValueError("asset missing")
                if any(item.get(k,0)<0 for k in ("offset","fade_in","fade_out","gain")):
                    raise ValueError("negative envelope/gain")
                if item.get("duck_bed",0) < 0 or item.get("duck_bed",0) > 1:
                    raise ValueError("duck_bed must be 0–1")
            except (KeyError,TypeError,ValueError) as exc:
                result.append(finding(item.get("shot"),"sound",f"{name}: {exc}",
                                      "Check the episode-local WAV, shot/event name and mix values."))
    return result


def sound_layer(ep, shots, sr, *, stereo=False):
    """Episode-level sound design from ``sfx.json`` (optional): ``(bed, cues)`` timeline arrays.

    Unlike the per-shot procedural layers these run across cuts without dips, so an azan,
    a bed of insects or a door slam can sit exactly on a word. Schema::

        {"bed":  [{"file": "sfx/night.wav", "gain": 0.4, "loop": true,
                   "start": 0, "end": null, "fade_in": 1.0, "fade_out": 1.5}],
         "cues": [{"file": "sfx/azan.wav", "shot": "SH003", "at": 0.4,   # or "time": 12.3
                   "gain": 0.2, "offset": 0, "length": null, "fade_in": 0.05, "fade_out": 0.3}]}

    Paths are relative to the episode. Missing files are skipped with a warning.
    Returns None when the episode has no ``sfx.json``.
    """
    spec_path = ep / "sfx.json"
    if not spec_path.is_file():
        return None
    spec = load(spec_path)
    total = round((shots[-1]["start"] + shots[-1]["duration"]) * sr) if shots else 0
    starts = {s["id"]: s for s in shots}
    duck = np.ones(total)
    shape=(total,2) if stereo else total
    layers = {name:np.zeros(shape,dtype=np.float32 if stereo else np.float64) for name in ("bed","cues")}

    def place(item, out, loop=False):
        f = ep / item["file"]
        if not f.resolve().is_relative_to(ep.resolve()):
            raise ValueError("SFX must be inside the episode")
        if not f.is_file():
            print(f"warning: sfx file {f} not found; skipped", file=sys.stderr)
            return
        x = voice_audio.load(f, sr)[round(item.get("offset", 0) * sr):]
        if item.get("length"):
            x = x[: round(item["length"] * sr)]
        at = sound_time(item,starts)
        a = max(0, round(at * sr))
        b = total if item.get("end") is None else min(total, round(item["end"] * sr))
        if loop and len(x):
            x = np.tile(x, int(np.ceil((b - a) / len(x))) + 1)
        x = x[: max(0, b - a)].copy()
        if not len(x):
            return
        k = np.ones(len(x))
        fi = min(len(x), round(item.get("fade_in", 0.02) * sr))
        fo = min(len(x), round(item.get("fade_out", 0.05) * sr))
        if fi:
            k[:fi] *= np.linspace(0, 1, fi)
        if fo:
            k[len(x) - fo :] *= np.linspace(1, 0, fo)
        gain = item.get("gain", 1.0) if "gain_db" not in item else 10 ** (item["gain_db"] / 20)
        signal=x*k*gain
        if stereo:
            signal=signal[:,None]*sound_pan(item)
        out[a : a + len(x)] += signal
        if item.get("duck_bed"):
            ratio=item["duck_bed"]
            if not 0<=ratio<=1:
                raise ValueError("duck_bed must be 0–1")
            duck[a:a+len(x)] = np.minimum(duck[a:a+len(x)],1-ratio*k)

    for item in spec.get("bed", []):
        place(item, layers["bed"], loop=item.get("loop", True))
    for item in spec.get("cues", []):
        place(item, layers["cues"])
    return layers["bed"]*(duck[:,None] if stereo else duck), layers["cues"]


def produce(ep, shots, cfg):
    folder = ep / "audio"
    folder.mkdir(exist_ok=True)
    a = config("audio_presets")
    sr = a["working_rate"]
    cues = []
    for s in shots:
        narration_sync.check(s)
    fingerprint = digest(
        shots,
        cfg,
        a,
        *sorted((ep / "overrides").glob("*.environment.wav")),
        ROOT / "core/audio_engine.py",
        ROOT / "core/voice_audio.py",
        ROOT / "core/narration_sync.py",
        *[p for p in sorted((ep / "recordings").glob("*")) if p.is_file()],
        *[p for p in [ep / "sfx.json"] if p.is_file()],
        *[p for p in sorted((ep / "sfx").glob("*")) if p.is_file()],
    )
    key = folder / "key.json"
    if (
        key.exists()
        and load(key) == fingerprint
        and all((folder / (n + ".wav")).exists() for n in TRACKS + ["mix"])
        and (ep / "cues.json").exists()
    ):
        return load(ep / "cues.json")
    sfx_spec=load(ep/"sfx.json") if (ep/"sfx.json").is_file() else {}
    stereo=any(("pan" in item or "position" in item)
               for group in ("bed","cues") for item in sfx_spec.get(group,[]))
    designed = sound_layer(ep, shots, sr, stereo=stereo)
    if stereo:
        wav(folder/"sfx_bed_stereo.wav",designed[0],sr)
        wav(folder/"sfx_cues_stereo.wav",designed[1],sr)
    procedural = cfg.get("procedural_ambience", True)
    # Designed cues replace the automatic per-shot foley hits unless asked for explicitly.
    auto_foley = cfg.get("auto_foley", designed is None)
    handles = {}
    try:
        for name in TRACKS + ["mix_raw"]:
            handles[name] = wave.open(str(folder / (name + ".wav")), "wb")
            handles[name].setparams((2 if stereo and name=="mix_raw" else 1, 2, sr, 0, "NONE", "NONE"))
        for idx, s in enumerate(shots):
            rng = np.random.default_rng(cfg["seed"] + idx)
            start = round(s["start"] * sr)
            n = round((s["start"] + s["duration"]) * sr) - start
            t = np.arange(n) / sr
            tracks = {k: np.zeros(n) for k in TRACKS}
            fade = np.minimum(1, t * 4) * np.minimum(1, (t[-1] - t) * 4)
            tracks["ambience"] = (
                effect("wind", t, rng) * 0.18 + effect("crickets", t, rng) * 0.12
            ) * fade * (1.0 if procedural else 0.0)
            if designed is not None:
                bed,fx=(source[start:start+n] for source in designed)
                tracks["ambience"] += bed.mean(axis=1) if stereo else bed
                tracks["foley"] += fx.mean(axis=1) if stereo else fx
            tracks["music"] = (
                effect("drone", t + s["start"], rng) * cfg["music_intensity"] * fade
            )
            bridge = min(n, round(sr * 0.45))
            if idx + 1 < len(shots) and shots[idx + 1]["transition"] == "audio_j_cut":
                tracks["ambience"][-bridge:] += effect(
                    shots[idx + 1]["sound"], np.arange(bridge) / sr, rng
                ) * np.linspace(0, 0.30, bridge)
            if idx and s["transition"] == "audio_l_cut":
                tracks["ambience"][:bridge] += effect(
                    shots[idx - 1]["sound"], np.arange(bridge) / sr, rng
                ) * np.linspace(0.30, 0, bridge)
            tracks["environment"] = effect("lamp", t, rng) * 0.045 * fade * (1.0 if procedural else 0.0)
            override = ep / "overrides" / (s["id"] + ".environment.wav")
            if override.is_file():
                supplied = readwav(override, sr)
                tracks["environment"][:] = 0
                count = min(n, len(supplied))
                tracks["environment"][:count] = supplied[:count] * 0.45 * fade[:count]
            if s["layout"] in ("encounter", "reaction", "empty"):
                tracks["horror"] = (
                    effect("eerie", t, rng) * 0.43 * cfg["horror_intensity"] * fade
                )
            offsets = (
                np.arange(0.55, s["duration"] - 0.1, 0.96)
                if s["action"] == "walk"
                else [0.18]
            )
            if "three times" in s["narration"].lower():
                offsets = [s["duration"] * k for k in (0.40, 0.56, 0.72)]
            if "fourth" in s["narration"].lower():
                offsets = [s["duration"] * 0.83]
            for off in offsets if auto_foley else []:
                at = int(off * sr)
                m = min(sr, n - at)
                if m > 1:
                    tracks["foley"][at : at + m] += (
                        effect(
                            "slit_drum"
                            if any(
                                k in s["narration"].lower()
                                for k in ("knock", "three times", "watch drum", "slit drum")
                            )
                            else s["sound"],
                            np.arange(m) / sr,
                            rng,
                        )
                        * 0.45
                    )
            items = [(k, s[k]) for k in ["narration", "dialogue"] if s[k]]
            pos = 0.15
            silence = (
                min(a["silence_before_reveal"], s["duration"] * 0.17)
                if idx + 1 < len(shots) and shots[idx + 1]["layout"] == "empty"
                else 0
            )
            if s.get("narration_sync"):
                # A locked shot is edited against its source waveform, not estimated per sentence.
                silence=0
                segments, spoken=narration_sync.audio_segments(ep,s,sr)
                for k,at,pcm in segments:
                    tracks[k][at:at+len(pcm)]=pcm*.83
                for cue in spoken:
                    lo=round((cue["start"]-s["start"])*sr)
                    hi=round((cue["end"]-s["start"])*sr)
                    tracks["music"][lo:hi]*=a["music_duck"]
                    if cue["kind"]=="dialogue":
                        cue["speaker"]=s.get("speaker") or cfg["actor_name"]
                    cues.append(cue)
            else:
                for k, line in items:
                    limit = (
                        (s["duration"] - 0.22 - silence)
                        * len(line)
                        / sum(len(v) for _, v in items)
                    )
                    rec = voice_audio.find(ep, s["id"], k)
                    if rec:
                        voice = voice_audio.trim(voice_audio.load(rec, sr), sr)
                        if len(voice) > limit * sr:
                            # keep pitch: speed the file up a little, otherwise cut with a fade
                            tempo = min(1.3, len(voice) / (limit * sr))
                            voice = voice_audio.trim(voice_audio.load(rec, sr, tempo), sr)
                            if len(voice) > limit * sr:
                                voice = voice[: int(limit * sr)]
                                fade_n = min(len(voice), int(0.08 * sr))
                                voice[-fade_n:] *= np.linspace(1, 0, fade_n)
                                print(f"warning: {rec.name} is longer than shot {s['id']}; re-run `plan` to follow audio length", file=sys.stderr)
                    else:
                        # No audio supplied: silent narration, subtitle timing estimated from the text.
                        voice = np.zeros(max(1, round(min(limit, voice_audio.estimate(line)) * sr)))
                    at = round(pos * sr)
                    voice = voice[: n - at]
                    end = at + len(voice)
                    tracks[k][at:end] = voice * 0.83
                    tracks["music"][at:end] *= a["music_duck"]
                    cue = dict(
                        shot=s["id"],
                        start=(start + at) / sr,
                        end=(start + end) / sr,
                        text=line,
                        kind=k,
                    )
                    if k == "dialogue":
                        cue["speaker"] = s.get("speaker") or cfg["actor_name"]
                    cues.append(cue)
                    pos = end / sr + 0.025
            total = np.zeros(n)
            for k, v in tracks.items():
                if silence:
                    stop = n - round(silence * sr)
                    v[stop:] = 0
                    win = min(stop, round(0.06 * sr))
                    v[stop - win : stop] *= np.linspace(1, 0, win)
                handles[k].writeframesraw(
                    np.int16(np.clip(v, -0.99, 0.99) * 32767).tobytes()
                )
                total += v
            if stereo:
                # Preserve the existing centred narration, dialogue and automatic stems;
                # add only the difference between authored L/R and their mono fold-down.
                fx_lr=bed+fx
                delta=fx_lr-fx_lr.mean(axis=1,keepdims=True)
                if silence:
                    delta[stop:]=0
                    delta[stop-win:stop]*=np.linspace(1,0,win)[:,None]
                total=total[:,None]+delta
            handles["mix_raw"].writeframesraw(
                np.int16(np.clip(total, -0.99, 0.99) * 32767).tobytes()
            )
    finally:
        for f in handles.values():
            f.close()
    narration_sync.write_sheet(ep, shots)
    absent = voice_audio.missing(ep, shots)
    if absent:
        print(
            f"warning: {len(absent)} spoken line(s) have no audio in {ep / 'recordings'} and render as silence "
            "with authored or estimated subtitle timing. Expected files (MP3 or WAV):",
            file=sys.stderr,
        )
        for stem_, kind, text in absent:
            print(f"  recordings/{stem_}.mp3   \"{text[:60]}\"", file=sys.stderr)
    import json, re, subprocess

    target = f"acompressor=threshold=0.065:ratio=4:attack=3:release=75:makeup=1.8,loudnorm=I={a['lufs']}:TP={a['true_peak']}:LRA=9"
    raw = folder / "mix_raw.wav"
    scan = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(raw),
            "-af",
            target + ":print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stats = json.loads(re.findall(r"\{[^{}]+\}", scan.stderr)[-1])
    measure = "".join(
        ":" + dest + "=" + stats[src]
        for dest, src in [
            ("measured_I", "input_i"),
            ("measured_TP", "input_tp"),
            ("measured_LRA", "input_lra"),
            ("measured_thresh", "input_thresh"),
            ("offset", "target_offset"),
        ]
    )
    args = ["ffmpeg", "-loglevel", "error", "-y", "-i", raw]
    # Complete silence has no LUFS measurement; preserve it instead of sending
    # invalid infinite values to the loudness filter or manufacturing sound.
    if np.isfinite(float(stats["input_i"])):
        args += ["-af", target + measure + ":linear=true"]
    run(args + ["-ar", a["sample_rate"], folder / "mix.wav"])
    raw.unlink()
    save(ep / "cues.json", cues)
    save(key, fingerprint)
    return cues
