# ShadowKit 2.0: baseline audit (phase A)

**Base:** upstream main `2f15670313855bfb5c9ebdf4f65956948347dfe1`. This is an extension of the shipped pipeline, not a replacement renderer. Audited AGENTS/README, docs, configs, JSON contracts, core modules, role briefs, command providers, templates, asset manifests, reference studies, existing tests, and the two demo episode trees. Indonesian is the authored script language for the new integration episode. Per the owner's latest instruction, VO, profiles and lips are outside this upgrade.

## Runtime trace and visual baseline

`main.py` → `settings` + schema/aspect validation → `brief` → optional treatment / provider script → `shot_planner` → merge authored per-shot direction → cast/set verification → manifests → storyboard/assets/approval → existing mixer and cues → FFmpeg render through `make_stage` (`classic` or `KelirStage`) → mux → technical QC → review and `learn`. For Kelir, shot data goes through `derive_scene/scene_for`, optical transform, procedural planes, paper rig FK/IK, foreground fog, practical lamp, lens, text/encode. The old `performance.score` is used by classic, not a Kelir animation timeline.

Re-rendered and visually inspected six 270×480 portrait stills. The Fourth Knock: SH003 walks with lantern, SH004's designed cast falls outside the old camera gate, SH007 is a tight reaction; retain this baseline, do not retune it globally. Hitungan Magrib SH002/004/006 use authentic Kelir silhouette and glow, with children below roof height and a clear contrast between wide body action and a separately framed apparition. The stage already has a strong look; static shot data and hidden performers are direction/framing issues, not reasons to replace assets. Reviewed recorded QC report (Hitungan Magrib 1080×1920, 998 frames), not an independent viewing of the upstream final MP4, which is not tracked.

## 18 subsystems

| # | Runtime / working behavior | Limitation / visible failure mode | Keep unchanged; opportunity |
|---|---|---|---|
| 1. Story planning | `story_engine.analyze` preserves UTF‑8 and extracts sentences; `story_development.brief` uses keyword angles, history, reference lessons | Can't infer motives or causal beats reliably, especially Indonesian; boilerplate angles | Keep source hash and reference lesson IDs; author intent, conflict, stakes, evidence, visual objective |
| 2. Beats | `screenplay_engine` derives basic layouts and `treatment.yaml` can override order/weight | Rule-derived split and text-based pacing don't know what action needs to be seen | Retain treatment and optional author freedom; add visual note/action-clock opt-in |
| 3. Screenplay | Existing writer-provider contract, local draft, dialogue parsing, editable beats | Rubric does not ensure meaningful distinct scenes; generated draft can be repetitive | Keep provider boundary; give agents a shot-purpose and continuity contract, no provider required |
| 4. Shots | `shot_planner` creates stable IDs, integer frame budgets, camera labels | Name-only framing can crop actors; mostly uniform family/keyword grammar | Keep IDs and allocation; validate authored action timing against actual shot |
| 5. Rigs | Classic pivot sprites and Kelir articulated FK, 2-bone IK on bicycle; cast traits/props | Kelir shrouds simplify gestures; no face control, by design | Retain hierarchy, paint style and IDs; hook an optional composed pose into Kelir |
| 6. Animation | `pose_at` continuous agitation, gait, sit/kneel/pull/bike; distance-driven phase | One dominant body action; path distance is net displacement, reversals wind phase backwards, no absolute contact guarantees | Keep old behavior as fallback; opt-in composition, authored facing, distance and contact |
| 7. Camera | Flat positional pan, parallax, push, framing zooms; typed labels in planner | Vertical anchor is constant; no robust subject follow or independent focus plane; true orbit not physically available in flat set | Preserve transform; add motivated track/focus/anchor on an opt-in timeline; do not label pan as orbit |
| 8. Environment | Background/mid/foreground layers, selective authored props, drifting fog, village sets | Props/actors mostly painter-order only, procedural plate motion limited | Keep planes and set IDs; opt-in prop depth and animated atmosphere |
| 9. Light/effects | Glass-free practical lamp glow, bloom/flicker, mist, paper/grain/vignette | Lamps don't follow state, no dynamic cast shadows/weather; no cloth rig simulation | Keep optical identity; permit motivated lighting multiplier and stage interaction |
| 10. Voice | `voice_audio` imports MP3/WAV and handoff script; absent files don't synthesize | Missing files outside engine ownership | NO CHANGE, excluded by owner |
| 11. Dialogue | Plain screenplay text, speaker ID, optional external recording | Text does not automatically block Kelir gestures | Keep script/audio behavior; authors may separately author physical gestures, no dialogue engine |
| 12. Lip sync | None | Would introduce visible interior/mouth artifacts | NO CHANGE, excluded and inappropriate for solid Kelir silhouettes |
| 13. Subtitles | Existing cue wrapping, speaker styles, SRT/VTT/ASS, placement | Can't guarantee clever reveal timing; long lines can be crowded | Keep compatibility and cue path; allow normal clean preview, avoid VO-specific features |
| 14. Mixing | `audio_engine.sound_layer` inserts existing local timeline WAV and ambience; mix/FFmpeg loudness + separate stems | Few editable envelope/position controls, no spatial stereo routing guarantee | Keep audio ingestion/stems and user-supplied VO untouched; extend non-VO cue validation and envelopes only |
| 15. Composition | `KelirStage.view/to_screen/picture`: portrait picture crop, parallax, actors and foreground fog, optical effects | Typical plate and final foreground order cannot slot prop in front on demand; off-frame feature not reported | Retain compositor; support explicit actor/prop depth/occlusion and sampled framing checks |
| 16. Rendering | FFmpeg, cache keys, manual approval, two supported stage implementations, local providers | Fresh Kelir defaults landscape at base; schema still accepts it. Advanced fields in free-form `kelir` often not validated | Keep codecs/providers/output paths and old episode files; enforce portrait at production boundaries, add nested 2.0 field validation and cache dependencies |
| 17. QC | `quality_control.inspect` validates ports/frames, audio peak/LUFS, cues, missing assets/cast, black frames | No structured warnings for contact, narrative motivation, camera visibility or continuity; artistic review manual | Keep technical gates, emit supplemental categorized findings and reference frames; no claim to automatically judge emotion |
| 18. Feedback | `learn` stores lesson, framing ID and avoid-opening adjustment into story history | Can't distinguish observed problem vs correction or whether fix applied | Preserve existing record shape/CLI; add optional categories and correction, never generate feedback on behalf of reviewer |

## Roadmap and gates

A: audited and compared real material. B: independent time tracks with pose blend, walking contact and hand targets on original rig. C: independent camera tracks, visible follow and focus. D: existing non-voice sound triggers/envelopes only. E: light, wind, occlusion and explicit cross-cut continuity. F: author manifests and Indonesian demo from narrative purposes, not a fixed scene count. G: assistive sampled QC plus evidence-based feedback; approval gates remain authoritative. H: render, inspect and record technical/artistic limitations.

Hard limits carried forward: 9:16 only for new production (do not rewrite historical landscape episode manifests); Kelir has no curtains, retains solid colour actor style, and does not gain VO/lip requirements. Cinematic intent and artistic review remain human/agent work, not something a passing QC score proves.

## Acceptance notes

Representative regression frames use the original authored timing and both stage classes. The production work is opt-in on a new shot; keep comparing old shots byte-for-byte where the new API is not used. Do not treat procedural camera helpers as a general 3D motion solver, or inspect narration as part of the upgrade. The linked 2.0 guide records the implemented contract and remaining scope.
