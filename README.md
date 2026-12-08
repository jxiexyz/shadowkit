# Shadow Folklore Studio

A Linux production kit for turning stories into shadow theater horror films. The local pipeline combines a rule-based screenplay planner, hinged paper rigs, eight stage planes, a 2.5D camera, your own narration audio (e.g. ElevenLabs MP3/WAV dropped into `recordings/`; the kit has no voice engine), sound effects, subtitles, and MP4 rendering. Demo materials are original procedural assets. Every local stage runs without a GPU, vendor accounts, or API costs.

**New default look: `kelir_malam`.** Episodes created with `init` now render as letterboxed 16:9 silhouette shadow theatre: warm sepia sky, hazy palms and houses, scrolling ground fog, true `#170F0A` silhouettes on 2D pivot rigs with eased 30 fps motion (walk cycles, bicycle riders, rope pulls), flickering porch-lamp bloom, vignette, grain, and clean white subtitles in the bottom bar. See [docs/kelir_style.md](docs/kelir_style.md). Render the demo with `python main.py render --episode kampung_senja`. The original portrait paper-cut look is the `classic` preset (`--style classic`, 9:16 only) and is still used by the older templates and *The Fourth Knock*.

**Explore the demo episode** in `episodes/the_fourth_knock/`. *The Fourth Knock* follows Mara as she carries a lantern to the village watchpost. The episode folder contains the original story, shot directions, character bible, storyboard, state, and render configuration (`python main.py render --episode the_fourth_knock` renders `final/episode.mp4`).

## For writer agents

[Build a new cast and set, and direct a spoken scene](docs/paper_stage.md) with the runnable ferry-landing example.

Start from the [agent workbench](AGENTS.md) and the [treatment example](docs/story_room.md). The `brief` command compares story angles against previous episodes, `plan` uses per-story authored beats, and `learn` stores corrections from reviewed shots.

## Start with one story

Follow [installation](docs/install.md), then run from the repo root.

```bash
python main.py init --name new_story
python main.py auto --episode new_story --story story.txt
```

`init` uses the `kelir_malam` template: 30 seconds, 16:9 (1920 × 1080) letterboxed, 30 fps. The global production defaults in `configs/project.yaml` (used by the other templates) remain 210 seconds, portrait 9:16 (1080 × 1920), 30 fps, `classic` style; `--aspect 9:16` also works with `kelir_malam`. For a fast, CPU-friendly short test, pass `--duration 42 --quality low` to `auto`. Text sources use UTF-8 and may begin with a Markdown title. Output files land in `episodes/new_story/final/episode.mp4`.

## Voice audio (bring your own)
Shadowkit never synthesises speech. Generate narration/dialogue in ElevenLabs, export MP3 or WAV, and save one file per line in `episodes/NAME/recordings/`, e.g. `SH002-narration.mp3`, `SH005-dialogue.mp3`. `plan` writes `voice_script.md` with every file name and its text; re-run `plan` after adding files so shot lengths follow the audio. Missing files render as silence with subtitle timing estimated from the text, and `render` lists the missing files. See [docs/voice_audio.md](docs/voice_audio.md).

## Work stage by stage

```bash
python main.py doctor
python main.py init --name night_watch --template horror_short
python main.py plan --story templates/horror_short/demo.txt --duration 42
python main.py storyboard
python main.py generate-assets
python main.py animate --shot SH004
python main.py preview
python main.py render --quality standard
python main.py validate
python main.py resume
```

For manual approvals, set `approval_mode` to `manual` after `init`. Run `approve script`, `approve storyboard`, and `approve preview` after reviewing each output. Preview uses `low` quality unless an explicit `resolution` is specified. Render replaces the final file after QC passes. Original sources, recordings, and cache-keyed clips are preserved.

| Section | Contents |
|---|---|
| configs, schemas | Episode settings, preset catalogs, and JSON contracts |
| core, providers | Planner, local generators, mixer, compositor, and command adapters |
| assets, templates | Cross-episode assets and duration/structure templates |
| prompts | Eight role briefs for AI workflows |
| references | Contact-sheet analysis and shot intervals with confidence notes |
| episodes | Independent working directories per story |
| tests, scripts | Unit tests, CLI smoke test, and generation adapters |

## Production guides

- [Voice audio: file names, timing, silent fallback](docs/voice_audio.md)
- [Style preset kelir_malam: look, `kelir` shot blocks, keys](docs/kelir_style.md)
- [Configuration, directing, formats, and recovery](docs/workflow.md)
- [Local and external adapter contracts](docs/providers.md)
- [Hardware compatibility](docs/hardware.md)
- [Reference analysis](references/reference_analysis.md)
- [Test results](docs/testing.md)
- [Artistic review before publication](docs/review.md)

Use `python -m core.library` to rebuild the base asset catalog. `python scripts/smoke_test.py` tests the CLI workflow inside an isolated temporary project. Intermediate clip caches can be rebuilt at any time.
