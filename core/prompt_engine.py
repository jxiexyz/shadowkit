NEGATIVE = "Photorealistic face, glossy 3D, bright cartoon, anime, neon, extra limbs, unstable clothing, flicker, rapid camera, oversaturation, text, logos, watermark, modern city."


def compile_prompt(s, c, people, env):
    actors = ", ".join(
        p["id"] + " " + p["appearance"] for p in people if p["id"] in s["characters"]
    )
    draft = {
        "shot": s["id"],
        "image": f"Cinematic supernatural folklore, paper-cut silhouettes, {c['style']}, {c['aspect']}. Cast: {actors}. Location {s['location']}: {env['family']}, door at {env['door']}. {s['shot_type']}, {s['angle']}, {s['action']}. Warm {s['lighting']} backlight from right, ground fog, {s['foreground']}, aged paper. {s['continuity']} No text or watermark.",
        "motion": f"{s['movement']}, scale {s['scale_start']} to {s['scale_end']}, stable jointed articulation: {s['action']}; {s['background_action']}; hold silhouettes and screen direction.",
        "negative": NEGATIVE,
    }
    metric=s.get("kelir",{}).get("perspective")
    if metric:
        from .environment_world import KINDS
        from .perspective_stage import presets,resolve
        world=metric["world"]
        name=resolve(world)
        if presets()[name]["kind"] in KINDS or "quote" in world:
            draft["perspective_world"]={"preset":name,"location":s["location"],
                                        "quote":world.get("quote"),"description":presets()[name]["description"]}
            draft["image"]=(f"Upright 9:16 Kelir shadow cinema. {presets()[name]['description']} "
                            f"Cast: {actors or 'none'}. {s['shot_type']}, {s['angle']}. Full-bleed, no text.")
            draft["motion"]="Use the authored metric camera keys and actor marks; stable framing, layered parallax."
            if name=="city_street":
                draft["negative"]=NEGATIVE.removesuffix(", modern city.")+"."
    editorial=s.get("story_editorial")
    if editorial:
        draft["story_direction"]=editorial
        images=[editorial[role]["image"] for role in ("hook","payoff")
                if editorial.get(role,{}).get("image")]
        if images:
            draft["motion"]+=" Stage this authored beat: "+"; ".join(images)
    return draft
