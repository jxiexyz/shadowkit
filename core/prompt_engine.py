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
    editorial=s.get("story_editorial")
    if editorial:
        draft["story_direction"]=editorial
        images=[editorial[role]["image"] for role in ("hook","payoff")
                if editorial.get(role,{}).get("image")]
        if images:
            draft["motion"]+=" Stage this authored beat: "+"; ".join(images)
    return draft
