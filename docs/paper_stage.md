# Direct a scene from its voice track

From the repository root, with the normal local dependencies installed:

```bash
python main.py init --name last_crossing
cp templates/paper_stage/{cast.yaml,sets.yaml,direction.json} episodes/last_crossing/
python main.py plan --episode last_crossing --story templates/paper_stage/story.txt --duration 18
python main.py storyboard --episode last_crossing
python main.py preview --episode last_crossing
```

Watch `episodes/last_crossing/final/preview.mp4` with sound. `blocking.json` lists the clause, actor, pose, camera accent and **shot-local seconds** used by the renderer. The line bounds come from `cues.json` after fitting the recording or TTS; inner clause times use relative word counts, not phoneme alignment. The local verb vocabulary is English. A supplied `.source.mp4` already contains its own performance.

| Spoken beat | Stage it | Camera decision |
|---|---|---|
| “Mara walks to the landing” | Let the viewer recognize her hat and cane in profile. | Wide tracking shot, with a piling in front for parallax. |
| “then points at the sail” | Keep hand and sail separated against light paper. | Pan across the gap; the reveal needs both shapes in frame. |
| “She hears a knock, then steps back” | A listening head tilt, followed by retreat. | Come closer to read the reaction; ease back on the retreat. |
| The passenger is gone | Leave the previously occupied area visible. | Hold. Don't fill a deliberate silence with shake. |

**Make it yours.** Copy a recipe into a fresh episode. `cast.yaml` uses IDs referenced in shots; `python main.py cast --presets` lists compatible parts. Change the outline (hat, build, held prop) before changing color. `sets.yaml` dresses a named catalog set across its lighting variants. Sketch a new landmark as polygons in normalized stage coordinates (top-left is `0,0`); `ink` indexes the six project colors, dark to light. Choose `distance`, `vegetation`, `structure` or `foreground` to control parallax. These are episode-local additions to a base set. Use `fog` in `background_action` for drifting banks and `fog_density` in `project.yaml` for their opacity.

**Direct the edit.** Read `shots.json` after planning: shot numbers depend on the story and opening. Adjust `direction.json` against those IDs and re-run `plan`. Use `speaker` (cast name or ID) for dialogue and `character_actions` (ID → pose) for a deliberate held pose. For a gesture outside the vocabulary, split the source into beats in `treatment.yaml` and give each its own action and camera. Use `static` for an intentional hold, `track` for a walk, `slow_push` for attention, and `pan` to move between clues. `scale_end` is relative to the chosen framing.

Before final render, stop at the start, gesture, and end of each spoken beat: is the named object visible, does the intended person move, and does the fog leave their outline readable? If timing is off within a long recording, split it into separately recorded shots. Inspect again with subtitles off (`preview --clean`).
