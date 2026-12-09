# Shadowkit • story agent workbench

Compose blocking, storyboards, subtitles, and thumbnails. New episodes default to the `kelir_malam` style preset (native, full-bleed 9:16 silhouette shadow theatre, see `docs/kelir_style.md`); the `classic` preset keeps the 9:16 portrait paper-cut screen.

For a working cast + layered set + VO blocking recipe, start with [the paper stage kit](docs/paper_stage.md).

On new films, first orient the viewer: show an atmospheric place or wide geography, with no actor or only intentional distant silhouettes. Do not open on a close-up or a hero object. A distant ghost is fine if the composition still reads as a place. Preserve authored old episodes; treat opening-review warnings as advice, not a gate.

For 2.0 authored story direction, use [the shared shot-clock guide](docs/SHADOWKIT_2_DIRECTING.md). Preserve the existing external VO path; do not treat it as a production step for the demo.

For a new story, start with the [episode development guide](docs/story_room.md). Use a new episode directory. Treat every story as an opportunity to choose its own point of view, evidence of disturbance, and closing image.

1. Read the source text, then run `brief`. Inspect candidates, keyword evidence, and previous production notes. Note what the audience needs to know and when they should learn it.
2. Author `treatment.yaml` per episode when developing an idea. Add as few or as many beats as needed. Specify visible actions or audible sounds. Preserve the facts, testimony order, and fiction boundaries given by the story owner.
3. Run `plan`, read `story_comparison.json`, and inspect storyboard stills. If patterns repeat without a story reason, adjust beats, blocking, or reveal timing and re-run.
4. After reviewing results, record one real observation, shot ID, and next experiment via `learn`. Never fabricate audience feedback. To lower priority for an opening framing in future local plans, add `--avoid-opening`.

## Voice
The kit has no TTS/voice engine. Voice comes from user-supplied files in `episodes/NAME/recordings/` (`SHxxx-narration.mp3|wav`, `SHxxx-dialogue.mp3|wav`, see `docs/voice_audio.md`; `plan` writes `voice_script.md`). Do not add speech synthesis. Honor [external VO direction](docs/voice_direction.md): clean spoken source, tag each performed dialogue intentionally in the separate sidecar, leave neutral narration untagged, and keep SFX in the kit. Start new episodes with a narrated location/atmosphere picture; never add an automatic title card. Read `docs/visual_staging.md`: ground the set and action in quoted narration, and don't introduce an actor by popping into an unchanged gate. For external narration tied to actions, read `docs/narration_sync.md`: mark real phrases, stage each visual beat, and review actual frames. Missing audio remains silent; no simulated VO.

Preserve the approved [Kelir amber shadow look](docs/kelir_amber_look.md): low warm source behind small dark silhouettes, soft floor haze, useful negative space, subdued materials. Extra scenery supports action and location; it is not a reason to brighten/color the whole frame.

When the setting must be unmistakable, use [environment worlds](docs/environment_worlds.md). Pick an appropriate world recipe from exact narration evidence (orchard, bamboo and paddy are different places). Stage foreground, midground and distance from the same world marks. Reuse the named world across cuts, but choose the camera after deciding which physical detail and action need to be visible.

Start original productions from the [production foundation](docs/production_foundation.md). Before reusing a demo, ask whether the story needs different cast contours, silhouettes at a different scale, an original world, or new blocking. Use episode-owned `cast.yaml` and `worlds.yaml` for those changes, then check `design`, storyboard, and playback.

When a beat depends on what someone sees, use [grounded POV or an optical insert](docs/pov_inserts.md). Show the eyeline/space first, use a prop or world landmark that actually exists, and decide what changes after the information appears. POV is never mandatory.

For a scene described as indoors, use [interior enclosure](docs/interior_enclosure.md): joined walls, floor, ceiling and authored door/window apertures only. If using [subtitle authoring](docs/subtitle_authoring.md), protect diegetic text. [Spirit rigs](docs/spirit_kit.md) are optional; color is specific to spirits, not humans.

Use [the shadow-screen mode](docs/shadow_screen.md) when the chosen reference calls for flat paper silhouettes and locked side-on composition. Match the visual principles with new scenery and blocking; keep the standard perspective mode for shots needing depth, POV or vehicles.

Use [optional opening titles](docs/opening_title.md) only when requested. Keep the opening plate rooted in the story's setting, then fade the red lettering over clean negative space instead of making a black title card.

Use [metric vehicles and weather](docs/ride_weather.md) only where the story needs them. Anchor the rider's hands and feet, and preserve the approved amber style. Before shrinking a subject, review its metre scale against an adjacent doorway/eave at a comparable camera depth. Weather should not move the camera.

## Workspace map
- **Art direction** lives in `docs/art_direction.md` and `configs/visual_style.yaml` (classic) and in `docs/kelir_style.md` and `configs/style_presets.yaml` (kelir_malam). Stage kelir shots with a `kelir` block in `direction.json`.
- **Episode decisions** live in `episodes/NAME/`. `treatment.yaml` structures beats, `direction.json` overrides specific shot details, and `project.yaml` configures production.
- **Shared engine** lives in `core/`, cross-episode presets in `configs/`, and data contracts in `schemas/`. Run the CLI from the repo root. Preserve asset IDs, set coordinates, source stories, recordings, and approval modes.
- Test engine changes with `python -m unittest discover -s tests -v` and `python scripts/smoke_test.py`. External providers require explicit configuration and asset permissions. Keep credentials in the local environment.

## When you receive a new reference video

1. Run `python scripts/study_reference.py video.mp4 work/new_name` from the repo root. Each JPG sheet covers 15 seconds, sampled every 0.5 s. Also read the short intervals in `study.json` directly against the video: fades, lighting changes and body movement can look like cuts.
2. Review the start, middle and end of each candidate. Merge duplicate detections, split intervals that cross a transition, and note shot size, viewing direction, camera movement, character action, setting and time evidence. Compare at least two set landmarks to judge camera movement; if unclear, write "almost static". Save the curated notes under a new name in `references/`. A full example is the [stump study](references/yang_duduk_di_tunggul.md), written in Indonesian.
3. Add transferable experiments to `configs/reference_lessons.yaml` with trigger words, source time and required assets. Check the matching recommendations under `reference_lessons` in `creative_brief.json`. Pick those that fit the story and apply them to the direction in `treatment.yaml` before `plan`. After reviewing the storyboard and preview, use `learn` to record the result for that episode shot.
