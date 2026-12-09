NEGATIVE = "Photorealistic face, glossy 3D, bright cartoon, anime, neon, extra limbs, unstable clothing, flicker, rapid camera, oversaturation, text, logos, watermark, modern city."


def compile_prompt(s, c, people, env, worlds=None):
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
        from .perspective_stage import authored_spec,presets,resolve
        world=metric["world"]
        name=resolve(world)
        description=(authored_spec(world,worlds)["name"] if name=="authored" else presets()[name]["description"])
        if name=="authored" or presets()[name]["kind"] in KINDS or "quote" in world:
            draft["perspective_world"]={"preset":name,"location":s["location"],
                                        "quote":world.get("quote"),"description":description}
            if name=="authored": draft["perspective_world"]["id"]=world["id"]
            draft["image"]=(f"Upright 9:16 Kelir shadow cinema. {description} "
                            f"Cast: {actors or 'none'}. {s['shot_type']}, {s['angle']}. Full-bleed, no text.")
            draft["motion"]="Use the authored metric camera keys and actor marks; stable framing, layered parallax."
            if name=="city_street":
                draft["negative"]=NEGATIVE.removesuffix(", modern city.")+"."
    if metric and metric.get("pov"):
        draft["pov"]=dict(metric["pov"])
        draft["motion"]+=" Eye/optical lens faces the physical clue. Keep diegetic words on the prop, not across the picture."
    editorial=s.get("story_editorial")
    if editorial:
        draft["story_direction"]=editorial
        images=[editorial[role]["image"] for role in ("hook","payoff")
                if editorial.get(role,{}).get("image")]
        if images:
            draft["motion"]+=" Stage this authored beat: "+"; ".join(images)
    return draft
