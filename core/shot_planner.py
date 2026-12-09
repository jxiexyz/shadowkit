from .common import config, validate
from .screenplay_engine import ACTS


def plan(rows, cfg):
    fps = cfg["fps"]
    total = round(cfg["duration"] * fps)
    weights = [
        (
            0.35
            if r["layout"] == "teaser"
            else 0.48
            if r["layout"] == "omen"
            else 0.65
            if r["layout"] == "title"
            else 0.42
            if r["layout"] == "end"
            else max(1, len((r["line"] + " " + r.get("dialogue", "")).split()) / 6)
        )
        for r in rows
    ]
    weights = [r.get("weight", default) for r, default in zip(rows, weights)]
    if total < len(rows):
        raise ValueError("Duration is too short for the number of beats")
    frames = []
    fixed = [r.get("duration_frames") for r in rows]
    if any(n is not None for n in fixed):
        if any(type(n) is not int or n<1 for n in fixed) or sum(fixed)!=total:
            raise ValueError("duration_frames is required on every beat and must sum to duration × fps")
        for n in fixed:
            frames.append((frames[-1] if frames else 0)+n)
    else:
        acc = 0
        for w in weights:
            acc += w
            frames.append(len(frames) + 1 + round(acc / sum(weights) * (total - len(rows))))
    shots = []
    scenes = {}
    camera = config("camera_presets")
    place = "village_road"
    for i, (r, end) in enumerate(zip(rows, frames)):
        start = frames[i - 1] if i else 0
        layout = r["layout"]
        framing, move, x, action, sfx = {
            "teaser": ("medium_close", "slow_push", 0.52, "motionless", "whisper"),
            "omen": ("insert", "dolly_in", 0.78, "motionless", "slit_drum"),
            "title": ("wide", "static", 0.5, "stand", "cloth"),
            "routine": ("establishing", "track", 0.49, "walk", "footsteps"),
            "encounter": ("negative_space", "parallax", 0.55, "freeze", "wind"),
            "reaction": ("close_up", "dolly_in", 0.39, "look_back", "breath"),
            "empty": ("reveal", "dolly_in", 0.73, "absence", "knock"),
            "aftermath": ("medium_wide", "drift", 0.46, "fear", "wood"),
            "host_outro": ("medium", "slow_push", 0.5, "talk_gesture", "lamp"),
            "end": ("wide", "static", 0.5, "stand", "decay"),
        }[layout]
        line = r["line"].lower()
        location_hint = r.get("staging_text", line).lower()
        place = next(
            (
                p
                for k, p in [
                    ("empty house", "empty_house"),
                    ("crossroads", "crossroads"),
                    ("village road", "village_road"),
                    ("tree stump", "tree_stump"),
                    ("stump", "tree_stump"),
                    ("living room", "living_room"),
                    ("window", "window"),
                    ("bamboo", "bamboo_grove"),
                    ("kitchen", "kitchen"),
                    ("bedroom", "bedroom"),
                    ("graveyard", "graveyard"),
                    ("garden", "garden"),
                    ("porch", "porch"),
                    ("hallway", "hallway"),
                ]
                if k in location_hint
            ),
            place,
        )
        motivates_actor = False
        for verb, motion in [
            ("sweep", "sweep"),
            ("swept", "sweep"),
            ("peek", "peek"),
            ("pull", "pull_cloth"),
            ("slump", "sit_shock"),
            ("collaps", "sit_shock"),
            ("run", "run"),
            ("ran", "run"),
            ("kneel", "kneel"),
            ("knelt", "kneel"),
            ("sit", "sit"),
            ("sat", "sit"),
            ("point", "point"),
            ("open the door", "open_door"),
            ("opens the door", "open_door"),
            ("opened the door", "open_door"),
            ("close the door", "close_door"),
            ("closes the door", "close_door"),
            ("closed the door", "close_door"),
            ("step back", "backstep"),
            ("steps back", "backstep"),
            ("stepped back", "backstep"),
            ("backstep", "backstep"),
            ("turn", "turn_head"),
            ("look back", "turn_head"),
        ]:
            if verb in line:
                action = motion
                motivates_actor = True
                break
        if cfg.get("language")=="id":
            for term,loc in (("pematang","footpath"),("teras","porch"),("lorong","hallway"),
                             ("kebun","garden"),("makam","graveyard"),("dapur","kitchen"),
                             ("kamar tidur","bedroom"),("rumah kosong","empty_house")):
                if term in location_hint:
                    place=loc
                    break
            for term,act in (("melangkah mundur","backstep"),("mundur","backstep"),
                             ("berlari","run"),("berjalan","walk"),("menoleh","turn_head"),
                             ("menyapu","sweep"),("berlutut","kneel"),("duduk","sit"),
                             ("meraih","reach"),("menunjuk","point"),("mengintip","peek"),
                             ("membuka pintu","open_door"),("menutup pintu","close_door")):
                if term in line:
                    action=act
                    motivates_actor = True
                    break
        extra_bg = ""
        if action == "peek":
            framing, move = "doorway_frame", "static"
        elif action == "pull_cloth":
            framing, move = "two_shot", "slow_push"
        elif action == "sit_shock":
            framing, move = "medium_wide", "static"
        if any(k in line for k in ("door crack", "under the door", "doorway gap")):
            framing, move = "low_insert", "slow_push"
            extra_bg = " door_spill shadow_sweep"
        direction = r.get("direction", {})
        place = direction.get("location", place)
        move = direction.get("movement", move)
        world=direction.get("kelir",{}).get("perspective",{}).get("world",{})
        authored_id=world.get("id") if world.get("preset")=="authored" else None
        sid = f"SC{r['act'] + 1:02}_{place}"+(f"_{authored_id}" if authored_id else "")
        scenes[sid] = {"id": sid, "act": ACTS[r["act"]], "location": place}
        shot = dict(
            id=f"SH{i + 1:03}",
            scene_id=sid,
            frames=end - start,
            start=start / fps,
            duration=(end - start) / fps,
            location=place,
            shot_type=framing,
            movement=move,
            angle="eye-level side profile",
            scale_start=1,
            scale_end=1 + camera["movement"][move]["zoom"],
            action=action,
            background_action="fog dust lamp tree_sway"
            + (" door" if action in ("open_door", "close_door") else "")
            + extra_bg,
            foreground="foliage cluster and wooden posts",
            lighting="reveal"
            if layout == "empty"
            else "night"
            if layout in ("aftermath", "host_outro")
            else "dusk",
            emotion=ACTS[r["act"]],
            suspense=[5, 1, 2, 4, 7, 9, 6, 4][r["act"]],
            sound=sfx,
            transition="fade_black" if layout == "end" else "hard_cut",
            continuity="Warm glow from the right. Headband and sash stay consistent. House on the right of the path.",
            narration=r["line"],
            dialogue=r.get("dialogue", ""),
            characters=[]
            if layout in ("title", "end")
            else [cfg["entity_id"]]
            if layout in ("omen", "teaser")
            else [cfg["actor_id"], cfg["entity_id"]]
            if layout in ("encounter", "host_outro")
            else [cfg["actor_id"]],
            focus_x=x,
            layout=layout,
        )
        shot.update(direction)
        if r.get("location_intro") and motivates_actor:
            # Keep the establishing location, with the named physical action seen at a distance.
            shot.update(characters=[cfg["actor_id"]], action=action, distant_cast=True)
        validate("shot", shot)
        shots.append(shot)
    return shots, list(scenes.values())
