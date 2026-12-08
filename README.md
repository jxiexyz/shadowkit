# Shadow Folklore Studio

A Linux production kit for turning stories into shadow theater horror films. The local pipeline combines a rule-based screenplay planner, hinged paper rigs, eight stage planes, a 2.5D camera, synthetic English narration, sound effects, subtitles, and MP4 rendering. Demo materials are original procedural assets. Every local stage runs without a GPU, vendor accounts, or API costs.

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

Production defaults are 210 seconds, portrait 9:16 (1080 × 1920), 30 fps. For a fast, CPU-friendly short test, pass `--duration 42 --quality low` to `auto`. Text sources use UTF-8 and may begin with a Markdown title. Output files land in `episodes/new_story/final/episode.mp4`.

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

- [Configuration, directing, formats, and recovery](docs/workflow.md)
- [Local and external adapter contracts](docs/providers.md)
- [Hardware compatibility](docs/hardware.md)
- [Reference analysis](references/reference_analysis.md)
- [Test results](docs/testing.md)
- [Artistic review before publication](docs/review.md)

Use `python -m core.library` to rebuild the base asset catalog. `python scripts/smoke_test.py` tests the CLI workflow inside an isolated temporary project. Intermediate clip caches can be rebuilt at any time.
