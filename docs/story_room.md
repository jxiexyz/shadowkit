# From Idea to Episode

Suppose a woman hears her mother calling from the kitchen while she is already holding her mother's hand. There are two listening perspectives worth trying. Follow the woman and let the voice arrive from off-screen. Or open on their clasped hands, then hear the call together with the audience. That choice changes what the audience knows when the first call is heard.

## Getting started
```bash
python main.py init --name kitchen_voice
python main.py brief --episode kitchen_voice --story story.txt
```
`brief` weighs keyword evidence in the story, opening choices from up to 12 local episodes that already have `shots.json`, and opening feedback from prior reviews. The score is a simple tally. Candidates whose opening framing is marked to avoid are ranked after other candidates. `brief` saves its history when created so replanning stays deterministic. Use `brief --refresh` with the same episode and story to pull in newer feedback.

## Edit the story before animating

Open the writer questions in `creative_brief.json` after `brief`. If useful, author a hook, stakes, turn, payoff, and the cause linking beats in `treatment.yaml`. After `plan`, read `story_editorial.md` and run `review` to see each annotated beat against the shot timeline. See the [story edit guide](story_editorial.md) for the exact fields, two original examples, and what the checks can and cannot tell you.

## Writing a treatment
Pass `--draft` when running `brief` to create `episodes/kitchen_voice/treatment.yaml` with `source_hash` and editable starter beats. If authoring the file manually, copy `source_hash` from the brief. Write any beat count, order, narration lines, dialogue, and shot directions needed for your idea. Example snippet for two beats:

```yaml
source_hash: "copy source_hash from creative_brief.json"
intent: The audience sees mother and daughter together before hearing the call.
beats:
  - act: 2
    layout: routine
    line: Mother's hand is still in mine.
    direction:
      location: living_room
      shot_type: insert
      movement: static
  - act: 4
    layout: reaction
    line: From the kitchen comes Mother's voice.
    dialogue: Come here a moment.
    direction:
      shot_type: profile
      sound: whisper
      action: look_back
```
Open on a narrated view of the place, not a card or a close-up. Use `omen`, `routine`, `encounter`, `reaction`, `empty`, and `aftermath`; old explicitly authored `title`/ `end` layouts still play. Use [narration sync](narration_sync.md) for externally recorded timing. `act` (0–7) labels the story phase. To give a beat a longer hold, set a positive `weight`. Two beats weighted 3 and 1 receive roughly three-quarters and one-quarter of total duration, rounded to whole frames. The `direction` fields follow `schemas/treatment.schema.json`. Rig motion and character counts follow asset capabilities. Add assets or plates if a required detail is not yet available. For testimony-based stories, keep added dialogue grounded in the source.

```bash
python main.py plan --episode kitchen_voice --story story.txt
python main.py storyboard --episode kitchen_voice
python main.py learn --episode kitchen_voice --shot SH001 --lesson "In the first still, the mother's profile blocks the child's hand. Try a hand insert before the profile."
```
Check `story_comparison.json` for identical openings, layout sequences, or closing lines. Similarity may be intentional. Check independently for thematic or twist overlap. That data stays in the local workspace. Commit `lessons.json` entries you want shared with other agents. The `--avoid-opening` flag on `learn` tells the planner to deprioritize that opening framing in new briefs. Lesson text is passed into `brief` for agents to read.

Without a treatment, the local planner preserves source sentences and infers framing from story cues. To expand a short premise into a full script, agents write new beats in `treatment.yaml`. A valid treatment takes precedence over provider drafts and local drafts. Changes to the input text require checking `source_hash`. `direction.json` still retains final override priority per shot. The *The Fourth Knock* demo includes a treatment to reproduce its authored structure.

## Origin of the approach
Separating the engine from per-story shot direction, still reviews, and recorded lessons was inspired by `kit/example/soldier/story.js`, `RULEBOOK.md`, and `docs/05_LESSONS_AND_FEEDBACK.md` from [ricksclips-style-kit, revision 9bad86a](https://github.com/Xbruza/ricksclips-style-kit/tree/9bad86a). This implementation uses Shadowkit's rig, renderer, and horror pacing.
