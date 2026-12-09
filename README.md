# ShadowKit 2.0 · Shadow Folklore Studio

Make short folklore films on Linux, from a written story to a portrait MP4. ShadowKit combines an editable screenplay and storyboard, articulated 2D silhouettes, layered sets, a 2.5D camera, sound effects, subtitles, and recordings you provide. The local pipeline runs on CPU, with no GPU, vendor account, or paid API required.

Start with the [production foundation](docs/production_foundation.md) when inventing a new film. An episode can define new joint-attached silhouette forms in `cast.yaml`, assemble original metric sets and reusable scenery modules in `worlds.yaml`, and direct camera and acting in the treatment. None of the example characters or settings is required.

New projects default to **`kelir_malam`, native 1080 × 1920 (9:16), 30 fps**. The image fills the portrait frame without letterbox bars. The look uses warm light, atmospheric depth, and solid silhouettes. The camera stays upright: lock it or give it a deliberate, eased move. New narrated episodes open on the setting, not an automatic title card. A Markdown title names the project; it does not create an onscreen title.

## Quick start

Follow the [Linux installation guide](docs/install.md), then run these commands from the repository root. Replace the sample story path with your own UTF-8 text when ready.

```bash
python main.py doctor
python main.py init --name new_story
python main.py auto --episode new_story --story templates/horror_short/demo.txt
python main.py validate --episode new_story
```

The video is saved to `episodes/new_story/final/episode.mp4`. The default Kelir template starts at 30 seconds. For a smaller blocking check, add `--quality low` to `auto`. Both sizes are 9:16; landscape and other aspect ratios are not accepted. Use `--style classic` at initialization for the older portrait paper-cut look. Existing episode settings are not migrated automatically.

## Render the 2.0 demo

*Yang Menjawab dari Pintu* opens by tracking across rice paddies, cuts to a closer view where Nara enters from outside the frame, and uses a hinged porch door that Dimas can actually cross. Its Indonesian narration is represented by subtitled, authored cues; the supplied demo has sound effects but no recorded voices.

```bash
python scripts/cinematic_demo.py --episode pematang_demo
python main.py review --episode pematang_demo
python main.py render --episode pematang_demo
python main.py validate --episode pematang_demo
```

The demo generator creates a new episode, so use an unused name. Add `--small` to the generator for a 270 × 480 blocking preview, not for a Full HD delivery. See the [directing guide](docs/SHADOWKIT_2_DIRECTING.md) for its source files and cue timing. The legacy episodes [Hitungan Magrib](episodes/hitungan_magrib/) and [The Fourth Knock](episodes/the_fourth_knock/) remain available as references.

## Stage depth and choose the viewpoint

A shot can opt into [perspective staging](docs/perspective_staging.md). Put the camera, actor marks, and landmarks in one ground coordinate system, then cut where the action calls for it: see someone approach head-on, cross from the side, or leave with their back toward the viewer. The same flat silhouette grows or shrinks through perspective, planted feet stay on world marks during stance, and a carried bucket follows its actual hand. The original Kelir side-stage workflow remains available.

```bash
python scripts/perspective_demo.py --episode ember_demo
python main.py review --episode ember_demo
python main.py render --episode ember_demo
python main.py validate --episode ember_demo
```

The richer sets and authored worlds default to the [Kelir amber shadow look](docs/kelir_amber_look.md): low rear light, soft floor haze, and subdued material values. Location detail and camera depth stay available without turning silhouettes into brightly colored dioramas.

Build a real [interior enclosure](docs/interior_enclosure.md) for scenes set inside. Timed [portrait subtitles](docs/subtitle_authoring.md) support authored cues and external SRT; the [spirit rigs](docs/spirit_kit.md) add optional pocong hops and veil drift without coloring human silhouettes.

[Shadow screen](docs/shadow_screen.md) is an opt-in Kelir mode for flatter paper shadows: fixed side-on staging, a lit-paper grade, small silhouettes, clean caption space and hand-laid overhead inserts.

[Optional opening titles](docs/opening_title.md) place timed, portrait-safe red Creepster lettering over a real story-selected establishing shot. No new title shot is inserted.

[Metric vehicles and weather](docs/ride_weather.md) add rideable bicycles and small motorbikes with planted wheel contacts and depth-aware comparison to architecture, along with rooted tree wind, rain, flowing fog, isolated lightning, and timed practical lights. The features are optional, use the same camera, and do not change archived projects.

Use a [grounded POV or optical insert](docs/pov_inserts.md) only when a beat needs it. Eye POV takes its origin from the cast's ground marks and yaws/pitches toward a real target; phone or note copy lives on a projected object. The example includes both a phone POV and a physical paper insert, with surrounding story coverage.

For a location that needs more than a backdrop, use [environment worlds](docs/environment_worlds.md). The orchard builds rows of mixed trees, a residential lane builds houses and fenced parcels, and the city builds storefronts, sidewalks, signals, and a skyline at physical distances. Choose a recipe explicitly or tie it to an exact narration quote. These are reusable, optional Kelir perspective sets; they do not change existing episodes or generate VO.

```bash
python scripts/environment_demo.py --episode tiga_jalan_pulang
python main.py render --episode tiga_jalan_pulang
```

*Ember dari Rumpun* shows one character in front, profile, and rear views through the same bamboo tunnel, then crossing a separate rice-field causeway. The example has sound effects but no voice or title card.

## Direct the picture from the narration

Use `kelir.direction_v2` in an authored treatment to say what the audience should see and when:

- **Location and action.** `visual` ties a quote from the narration to a setting recipe, a subject, and an action. For example, a line about a rice dike should show the field and path, not default to a house. `setting: auto` picks a recipe only when the quote points to one known place; use an explicit recipe when it does not. An intentional departure can be documented with `override_reason`. The review records the resolved setting.
- **Camera and entrances.** Start wide enough to establish the place. Use a named setup such as `paddy_lateral` for a sideways move with foreground/background parallax, or keep the camera still when that serves the beat. Cut to a distinct setup when the subject changes. `entrance` lets an actor walk into the frame from either side rather than appear in the middle of an almost identical view.
- **View and timing.** Profile, front, and rear are distinct **flat silhouette views**, not a 3D orbit or a facial animation system. Explicit pose, camera, prop, and environment tracks take precedence over presets. Mark real actions in the cue timeline rather than treating every sentence as a camera move.

Use the [story edit](docs/story_editorial.md) before locking shots: give the viewer something specific to wonder about, link decisions and consequences, and earn the ending. `brief` offers a writer pass; authored hooks and payoffs are mapped to shot times in `story_editorial.md` after `plan` and surfaced in `review`. Read [visual staging](docs/visual_staging.md) for directing fields and [the story room](docs/story_room.md) for treatment authoring. The local planner offers a rule-based draft; it does not automatically understand arbitrary narration, transcribe recordings, or generate a finished script from a premise.

## Bring your own voice audio

Record in ElevenLabs or elsewhere and export MP3 or WAV. ShadowKit **does not generate voices**. Drop files into `episodes/EPISODE/recordings/`. After `plan`, check `voice_script.md` for the exact names, such as `SH001-narration.wav` or `SH003-dialogue.mp3`. For performance tags kept out of captions and timing, opt into [external voice direction](docs/voice_direction.md) via `voice_direction.yaml` and `voice-script`.

- **Standard timing:** Re-run `plan` after adding recordings if you want available audio lengths to inform the shot lengths.
- **Locked narration cues:** With [narration sync](docs/narration_sync.md), supply the recording from shot-local 0, including any initial pause, and use timed cue ranges and named visual events. Keep the recording within the locked shot. This path does not automatically trim or speed up narration. The generated `narration_cues.md` maps lines to recording names, frame events, and timecodes.

Missing recordings stay silent. Subtitles follow authored cue times where supplied, or estimated timing otherwise. The render can still include music or sound effects.

## Work stage by stage

For control over the script, shots, and reviews, use a separate episode:

```bash
python main.py init --name night_watch --template kelir_malam
python main.py brief --episode night_watch --story templates/horror_short/demo.txt --draft
# Edit episodes/night_watch/treatment.yaml before planning.
python main.py plan --episode night_watch --story templates/horror_short/demo.txt --duration 42
python main.py storyboard --episode night_watch
python main.py preview --episode night_watch
python main.py review --episode night_watch
python main.py render --episode night_watch --quality standard
python main.py validate --episode night_watch
```

Set `approval_mode: manual` in the project to require approvals for script, storyboard, and preview. After reviewing each, run `python main.py approve script --episode night_watch`, then the corresponding commands for `storyboard` and `preview`.

`review` samples framing, continuity, and staging; `validate` checks the rendered media, including dimensions, codecs, timeline sync, and the portrait frame. See `quality_report.json` and `production_report.md`. Technical checks do not tell you whether the story works; watch the cut as an audience member. Use `learn` to record specific, reviewed corrections for future episodes. The `resume` command can reuse cached shot clips.

## Guides and source map

| What you need | Where to look |
|---|---|
| Installation and offline requirements | [Installation](docs/install.md), [hardware](docs/hardware.md) |
| Story, treatment, and agent workflow | [Story room](docs/story_room.md), [agent workbench](AGENTS.md), `prompts/` |
| Directing, shot setups, and rig limits | [Directing guide](docs/SHADOWKIT_2_DIRECTING.md), [visual staging](docs/visual_staging.md), [Kelir style](docs/kelir_style.md) |
| Configuration, render, and recovery | [Workflow](docs/workflow.md), `configs/`, `schemas/` |
| Recordings and optional adapters | [Voice files](docs/voice_audio.md), [narration sync](docs/narration_sync.md), [providers](docs/providers.md) |
| Artwork, episodes, and runnable examples | `assets/`, `templates/`, `episodes/`, `scripts/` |
| Verification and scope | [Testing](docs/testing.md), [artistic review](docs/review.md), [2.0 coverage](docs/SHADOWKIT_2_COVERAGE.md), [baseline audit](docs/SHADOWKIT_2_AUDIT.md) |

Run `python -m unittest discover -s tests` for unit tests or `python scripts/smoke_test.py` for an isolated CLI, render, and approval check. Run `python -m core.library` to rebuild the base asset catalog.
