# Full Reference Video Analysis (Narrative Shadow Theater)
For a shot-by-shot re-check of the uploaded MP4, including shot order and rig and set needs, read the [shot-by-shot notes](yang_duduk_di_tunggul.md) (Indonesian). The cut counts in the opening summary are estimates.

## Verified Technical Specs
- **Source**: Full video `ssstik.io_1796723517138.mp4` (*"The One Sitting on the Stump"*, 250.37 seconds).
- **Dimensions & FPS**: 1920×1080 (16:9 with black top/bottom letterbox bars ~2.35:1), 30 fps (7,511 frames), stereo AAC audio 44.1 kHz.
- **Cut Count & Pacing**: ~48 detected shot cuts; overall average shot duration (**ASD**) ~5.2 seconds, varying sharply by dramatic function:
  - **Teaser Montage (00:00–00:04.5)**: 0.5–0.8 s/shot (rapid hard cuts).
  - **Title & Curtain Reveal (00:04.5–00:12.5)**: 2.0–3.5 s/shot.
  - **Main Narration / VO (00:12.5–03:49)**: 3.5–6.5 s/shot (cut on VO phrases and breaths).
  - **Studio Outro / Host Reflection (03:49–04:06)**: 7–14 s/shot with gentle `slow_push`.

## 1. Full Video Structure (10 Sections)
1. **Cold Open / Teaser Montage (00:00–00:04.5)**: 6–7 rapid flash cuts with whispered series-intro VO.
2. **Series Bumper (00:04.5–00:07.0)**: Black screen, centered gold serif typography.
3. **Episode Title Card Over Curtain (00:07.0–00:10.5)**: Pleated vertical brown-orange stage curtain (soft blur), cream-gold serif title + hairline rule + small-caps submitter credit.
4. **Curtain Reveal (00:10.5–00:12.5)**: Curtain parts symmetrically left and right (smooth ease-in-out) revealing a living shadow stage (porch lamp lit, thin mist drifting).
5. **Act 1 — Setup & Routine (00:12.5–01:06.5)**: Dawn village establishing → introduction of the figure on the stump → flashback to felling the kapok tree → introduction of the caretaker stepping out a lit door and sweeping → first greeting met with silence.
6. **Act 2 — Escalation & Investigation (01:07–02:18)**: Caretaker circles the stump (only its back remains visible) → month-long repetition montage → neighbor peeking from behind a door warning not to speak to it → thick dawn fog, caretaker approaches and confronts it.
7. **Act 3 — Climax & Reveal (02:18–03:05)**: Hand reaches out, grabs, and pulls the cloth (`pull_cloth`) → wrap slips off → figure turns → *shot-reverse-shot* of a completely flat, eyeless, noseless, mouthless profile → neighbor flees indoors → caretaker collapses in shock (`sit_shock`), stump empty.
8. **Act 4 — Aftermath & Final Twist (03:05–03:49)**: Dry leaves pile over the broom → caretaker no longer sweeps → dark locked bedroom → sweeping sound outside → `low_insert` of the bottom door crack (`door_spill` + `shadow_sweep`) → broom shadow stops abruptly → eerie voice greets back → `fade_black`.
9. **Studio Host Outro (03:49–04:06)**: Silhouetted host seated at an antique radio desk with an oil lamp using `talk_gesture`, while the shrouded figure sits motionless as an Easter egg in the left background.
10. **End Card (04:06–04:10)**: Black screen with gold serif credits.

## 2. Motion Design (Puppet & Environment Animation)
- **Limited Cutout Puppetry Principle**: Character motion is slow, deliberate, and economical (never hyperactive cartoon motion).
- **Walk Cycle (`walk`)**: Alternating leg swing + opposing arm swing + subtle vertical bob (`drop`) and slight forward torso lean.
- **Rhythmic Activities (`sweep`, `talk_gesture`)**: Back-and-forth strokes synced with foley (broom sweeps) or host speech cadence (gentle hand rise-and-fall + micro-nods).
- **Specific Narrative Actions (`peek`, `pull_cloth`, `sit_shock`)**: Subtle forward lean in a doorway frame; reaching and pulling cloth with smoothstep easing; slumping low and stiffly against a wall in shock.
- **Living vs. Dead Motion Contrast**: Humans exhibit micro-breathing (`idle`) and the environment stays continuously alive (trees swaying, fog drifting, lamps flickering, dust motes floating), while supernatural entities stay **100% rigid (`motionless`)** even as strong wind passes.
- **Key Environmental Effects**: Radial oil/porch lamp glow halo, directional ground fog drift, under-door light spill (`door_spill`), and a broom shadow sweeping past before halting abruptly (`shadow_sweep`).

## 3. Camera Motion & Depth of Field
- **Dominant Static & Slow Push**: Most shots stay locked (`static`) like a traditional shadow stage, or use `slow_push` (~4–8% smoothstep zoom-in) to build tension during VO exposition.
- **Over-the-Shoulder Blur (`over_shoulder`)**: Foreground character profile silhouette at the screen edge is blurred (Gaussian blur), keeping the midground entity sharp.
- **Reverse Depth Focus (`reverse_focus`)**: The opposite—foreground entity stays sharp while the background character is blurred (01:27).
- **Frame-within-a-Frame (`doorway_frame`)**: Dark doorframe jambs on left and right narrow the field of view while a character peeks (01:35–01:48).
- **Low-Angle Detail (`low_insert`)**: Camera drops to floor level for footsteps, halted broom tips, piled dry leaves, and the gap beneath a door.

## 4. Shot Selection During Voiceover
- **Macro → Micro**: Opening VO starts `establishing`/`wide`; as soon as VO names an object or detail, it hard-cuts to `medium`, `close_up`, or `low_insert` with `slow_push`.
- **Shot-Reverse-Shot on Dialogue & Silence**: Character dialogue cuts to `profile`/`medium_close` with a **small-caps speaker label** above the subtitle. When VO notes *"there was no answer"*, the camera cuts back to a `close_up` of the totally still entity.
- **Disembodied Supernatural Voice**: In the closing twist, the entity's line appears over an object shot (`low_insert` + `door_spill`) rather than a character face.
- **Pre-Reveal Silence (`silence_before_reveal`)**: VO pauses 0.5–1.5 seconds before a reveal cut.

## 5. Implementation in Shadowkit
All findings above are implemented in Shadowkit's core engine while preserving full 9:16 production compatibility:
- **Animation**: `sit_shock`, `pull_cloth`, `peek`, `talk_gesture`, vertical walk bob, sweep stroke, and micro-idle (`core/animation_engine.py`, `configs/animation_presets.yaml`).
- **Camera & Framing**: `doorway_frame`, `low_insert`, `two_shot`, `slow_push`, `reverse_focus` (`core/camera_engine.py`, `core/render_engine.py`, `configs/camera_presets.yaml`).
- **Environmental Effects**: Radial `lamp` halo, `door_spill`, `shadow_sweep`, and continuous fog drift (`core/effects.py`, `core/render_engine.py`).
- **VO-to-View & Subtitles**: `teaser` and `host_outro` layouts, verb/object triggers in `core/shot_planner.py`, and automatic dialogue speaker labels in `core/audio_engine.py`, `core/subtitle_engine.py`, and `core/render_engine.py`.
