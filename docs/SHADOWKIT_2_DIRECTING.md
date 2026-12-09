# ShadowKit 2.0 • directing a portrait episode

[Audit basis](SHADOWKIT_2_AUDIT.md). [Visual staging from narration](visual_staging.md) and [ground-space perspective](perspective_staging.md) covers location recipes, real parallax presets, offscreen entrances, and front/profile/rear silhouettes. This kit extends the Kelir Malam engine; it does not replace its art, frameworks, approved cast or old episode files. Format: native full-bleed 9:16; standard 1080×1920. Camera upright, locked or deliberately eased; avoid shake or Dutch roll. Archived projects keep their original projection unless they opt in. Use Bahasa Indonesia for content and directions if that suits the production. Do not synthesize VO. External recordings can be staged against authored cues ([narration sync](narration_sync.md)), or the fields can remain script text. Existing unlocked recording workflows are unaffected.

## Production sequence (story first)

1. Start a new episode with `init`; write the source and pick the viewer's point of view.
2. Open with the location and atmosphere: a composed wide frame, empty or with intentionally distant silhouettes. Let the viewer read the geography before revealing a foreground hero or hero prop. `init` enables `location_first` for new Kelir projects; `brief --draft` suggests an evidence-appropriate wide opening rather than forcing one template across stories. In the creative brief, pick evidence of disturbance, a motive for each cast member, and the image that should close the story. Do not use a fixed scene count.
3. Edit `treatment.yaml`: write what changes in each beat, who knows it, a visible action and, where useful, written dialogue. Set relative `weight` to leave time to read the action, not to the number of words alone.
4. Create/update `cast.yaml` and keep IDs stable; storyboard the entries/exits and landmarks before choosing lenses. No work on VO is needed.
5. In treatment direction or `direction.json`, author `kelir` and `direction_v2` selectively. Choose eyeline/framing first; map gaze, locomotion, hands, camera and set cues on their own clocks.
6. Locate cues against the action in `sfx.json`; record silence and intentional ambience spans as choices. Do not add random sounds.
7. `plan` then `storyboard`; set direction before you render, not through edits to generated `shots.json`. For manual approvals, confirm the script and board before preview.
8. Run `review`: inspect frame evidence and warnings, then `preview`. Watch at speed, with and without sound. Pause immediately before contact, at contact, and after release.
9. Targeted revision: adjust a track rather than global style/character scale. Check the angle and hand ownership across the cut. Run `learn` only for an actual reviewed observation.
10. Approve preview if manual; `render` then `validate`. Read `quality_report.json` and `production_report.md` for technical and advisory checks.

## Shot-local controls

Add the following **inside** the existing `kelir` block. Unrelated old shots do not use it. It works under `kelir_malam`, not `classic`. Validate with `plan`. Times are local seconds, ascending and within the shot. World units for x/y are unchanged from [Kelir stage](kelir_style.md). Position tracks remain on each legacy `kelir.actors` row.

```json
{
  "direction_v2": {
    "story": {
      "purpose": "Pintu bergerak sebelum sosok terlihat.",
      "emotion": "Ragu lalu takut",
      "motivation": "Dimas perlu tahu siapa yang mengetuk."
    },
    "actors": {
      "DIMAS": {
        "pose": [[0,"walk"],[1.5,"stand"]],
        "contact": true,
        "blend": 0.25,
        "head": [[0,1],[0.8,14],[2.3,4]],
        "hand_prop": "PINTU",
        "hand_weight": [[0,0],[1.5,0],[2.7,1],[3.4,1],[4,0]]
      }
    },
    "camera": {
      "x": [[0,0.56],[3,0.62]],
      "anchor_y": [[0,0.66],[2.9,0.72]],
      "zoom": [[0,0.93],[3,1.12]],
      "preset": "discovery",
      "focus": [[0,"mid"],[2.1,"actor"]]
    },
    "environment": {"fog": [[0,0.8],[3,1.15]],"lamp": [[0,1],[3.1,1],[3.5,0]]},
    "events": {"daun_pintu": 3.4},
    "edit": {"kind":"match"},
    "continuity": {"space":"teras","axis":1,"light":"magrib","props":{"PINTU":{"state":"terbuka"}}}
  }
}
```

- **Actors.** `pose` may be a name or discrete action keys; `blend` overlaps pose-change times; `lean`, `head`, `arm` and `far_arm` can move independently using existing easing. Arm pairs are upper/forearm angles; `hand` uses facing-relative x/y from the ground point (y up). `hand_prop` uses exact door-handle geometry; blend its weight, not its stage coordinates. For crouch/rise use seated and neutral poses. Author facing changes after a visual lead; a 2D sprite facing switch is not a continuous 3D turn. Timed `gesture` presets (for example `{"id":"hesitate","start":0.6,"end":1.8}`) overlay upper-body work without changing the feet. Keep a stance step reachable, stop with distinct keys, and judge foot lock at real projection, not just a still. Opt-in gait contact works at constant ground with deliberate stance/swing. Strong stepping, long held reaches and clip boundaries can still need corrections.
- **Working porch door.** Use `kelir.porch: {"portal":"PINTU"}` and one `kelir.props` entry `{"id":"PINTU","kind":"door","x":0.75,"w":0.075,"h":0.411,"open":[[0,0],[2.58,0],[3.68,1]]}`. Here `x` is the fixed right hinge, not the centre, and `open` runs from closed to fully inward. The doorway, wall, threshold, moving slab, and handle share the same projection. Bind `hand_prop` and ease `hand_weight` to zero when the actor releases the handle. Key the actor's position from the porch through the middle of the clear opening, then out of sight behind the jamb. Set `direction_v2.actors.<ACTOR>.through_door` to the **shot-local second** they pass behind the facade, while the silhouette is within the opening. The renderer then clips their silhouette at the physical jamb and shows a short recession. Keep the same doorway coordinates and open state on the next exterior shot. This is authored 2.5D blocking, not collision detection.
- **Camera.** Separate x/anchor_y/zoom tracks provide horizontal and vertical reframing and flat push/pull. Use `follow: ACTOR_ID` instead of x to follow an actor; signed `offset` lets the subject lead or trail. `focus` pulls blur among actual far/mid/actor/front compositor layers. Optional `roll` makes a true picture-plane Dutch angle with overscan (preserve headroom); this is 2.5D, not a true orbit, arbitrary perspective tilt or optical depth-of-field photography.
- **Light and set.** Animate practical-lamp gain/fog; wind controls fog travel. Set `shadow` above zero for a soft ground-plane shadow away from the nearest practical lamp, and `rain` for opt-in streaks. This is not general shadow casting over 3D geometry. Existing trees/kites/logs remain. Door props have a stable ID, `x`, `w/h`, and keyframed `open` 0–1. Props can use `layer: front` to occlude actors; default props remain behind. Cast is flat silhouette; cloth detail is off for opted-in shots.
- **Editing.** `cut` and intentional `match` are clean cuts (compose matching silhouettes or props yourself); `crossfade` blends from outgoing picture into incoming without changing duration; `fade_in/out` are controlled visual fades. `object_wipe` uses the moving boundary of an incoming prop ID and direction; stage its path across the portrait view. No Kelir curtains. Across same `continuity.space`, matching marks are checked; track axis, light, props' state/owner/hand, wardrobe and pose. Document a deliberate jump/reposition with `intentional`.
- **Sound.** Existing episode-local WAV cues can use `shot` + `event` with optional relative `at` or direct time. Keep gain/gain_db, offset/length/fades and looping beds as usual. `duck_bed` 0–1 attenuates the authored bed only around the cue, never voice. The default mix remains mono. Adding `pan` (-1 left to +1 right) or `position` (0–1) to an authored cue exports a stereo mix plus optional stereo SFX stems, without changing the centred VO input path. No spatial room simulation or new VO operations.
- **Presets.** See `configs/cinematic_presets.yaml` for stable IDs, compatible style, and parameters that the renderer actually consumes. Values are overridable per track. Keep few meaningful directives rather than enumerating labels that all play the same.
- **Review.** `review` saves `cinematic_review.json` and actual in/mid/out stills under `cinematic_review/`. Final QC includes warnings for sampled frame/scale, camera motion, continuity, sound, stance-foot drift and unreachable hands. Warnings are advisory; check cuts, gesture credibility, planted feet, prop contact, and whether the scene sells the story. `learn --shot SH003 --subsystem camera --problem "..." --correction "..." --lesson "..."`; add `--applied` only for a correction already made.

## Reproducible Indonesian demo

```sh
python scripts/cinematic_demo.py --episode pintu_uji --small
python main.py review --episode pintu_uji
python main.py preview --episode pintu_uji
python main.py validate --episode pintu_uji
```

`--small` is an internal 270×480 blocking check only. Omit it to deliver sharp native 1080×1920. The demo plays six shots over 24 seconds. It starts immediately in the empty pematang with two narration cues, no title card, then introduces Nara, Dimas crossing the door, the retreat and interior reveal. Subtitle text and `narration_cues.md` show the intended timing; demo audio is non-voice SFX only. Review the listed frames as well as the cut at speed; no facial/lip shapes, no rerender or modification of reference episode sources.
