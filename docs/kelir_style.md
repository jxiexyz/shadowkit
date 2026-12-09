# Style preset `kelir_malam`: letterboxed silhouette shadow theatre

`kelir_malam` is a render style that makes Shadowkit look like the flat 2D
silhouette shadow-theatre folk-horror clips that circulate on Indonesian social media:
a warm monochrome sepia village, hazy palms and houses, ground fog drifting from right
to left, true black-brown cut-out figures, a porch lamp that blooms and flickers,
full-bleed portrait with white subtitles inside the safe image area, and no automatic title card for new episodes.

It is the default style for a newly initialized episode. The original paper-cut
portrait renderer remains available as the explicit `classic` style; existing
episode files retain their selected style.

**New portrait gate.** `init` writes `portrait_full_bleed: true` for Kelir Malam. The renderer draws every chosen output size natively (standard: 1080×1920), extends the stage vertically rather than stretching actors or cropping the existing picture, and keeps captions inside the image. The camera stays upright; use a locked frame or a smooth intentional pan/push. No randomized grain or bloom wobble in the new gate; authored practical shadows, fog and lamp changes remain. External picture overrides must already be upright 9:16.
Archived projects without this field keep their original letterbox and camera behavior; opt in deliberately and review framing before replacing an old release.

## Quick start

```bash
python main.py init --name kampung            # kelir_malam, 9:16 (1080 × 1920 at standard quality)
# edit episodes/kampung/project.yaml: title metadata, duration, watermark
python main.py plan   --episode kampung --story story.txt
python main.py render --episode kampung       # -> episodes/kampung/final/episode.mp4
```

Render the bundled portrait demo (1080 × 1920):

```bash
python main.py render --episode hitungan_magrib
```

Select `--style kelir_malam` for an existing portrait project or `--style classic` for
the old paper-cut look. The kit exports only 9:16. Existing landscape episode files are
not rewritten: before rendering one, set `aspect: "9:16"` in its project file and
clear any landscape `resolution` or replace it with a 9:16 size.

## What the preset does (and what it turns off)

| Trait | Implementation |
|---|---|
| Frame | 9:16 native full bleed for new work; archived projects can retain their old picture gate. |
| Palette | Radial sky gradient per lighting key (`sky.dusk/night/interior/reveal/dawn`), bright lower-centre → dark edges. Silhouettes `#170F0A`. No cool colours. |
| Depth / haze | Far plane (palms, power line) and mid plane (house row with pale door slots, fences) are flat colours = sky colour × `haze.far` / `haze.mid` with a saturation boost, so distance reads as warm haze, not grey. |
| Fog | Two seamless wispy noise bands behind the actors and one thin band in front, scrolling right → left (`fog.speed`), anchored to the camera so pans feel right. |
| Characters | `core/silhouette_rig.py`: rigid parts pivoting at shoulder, elbow, hip, knee and ankle. Poses are continuous functions of time, evaluated every frame (no `pose_fps` stepping, no whole-body sprite swaps). Walk = pendulum legs with knee bend on the swing, planted feet, forward lean, counter-swinging arms; phase is driven by distance travelled so feet do not slide and eased paths slow the legs down too. Idle = slow breathing sway. Bicycle = rider legs solved by 2-bone IK onto the rotating pedals while the bike glides. Veiled sitting figure, sit, kneel, rope pull, bike push. Pure single-colour silhouettes: no outlines, rim light, eyes or internal shading (cloth patterns such as `plaid` are a very faint woven grid). |
| Glow | Only practical lights (porch lamp, extra `lamps`). Warm `#FFEBAA` bloom with a solid core, applied after the vignette, opacity flicker 70–100 % from smooth value noise plus a small radius wobble. |
| Lens | Heavy elliptical vignette, faint static paper texture, subtle animated grain. |
| Camera | Locked like a stage. Shot types map to zoom levels (`camera.zoom`). Pan-type moves become flat, eased horizontal pans; push-type moves become a gentle eased push. No shake, no 3D. |
| Editing | Dissolves and wipes become hard cuts (`hard_cuts`). Put each new subtitle line on a new shot to get the "cut on a new line" rhythm. `fade_black` works on the last shot (curtain transitions were removed). |
| Optional opening overlay | When asked for a new red horror title, [bind an episode-local cue](opening_title.md) to an existing establishing shot with story-matched scenery. No extra shot or black background. |
| Explicit legacy title | Older authored `layout: title` still draws the title on black in a bold horror face (Creepster, blood red `#B3121B`, dark red halo and shadow), a red rule with a diamond and the optional `subtitle_line` in muted-beige small caps; the title fades in with a slow scale-up, then the card fades into the next shot. No curtains. |
| Subtitles | Alegreya Sans, near-white, inside the lower safe area with a slim stroke and no box. Archived letterbox projects retain their prior caption placement. |
| Watermark | Optional `watermark` text (60 % opacity) that alternates between the top bar and the left of the picture. Empty by default. |

All numbers live in `configs/style_presets.yaml` under `kelir_malam`.

## Scripting a shot: the `kelir` block

Without extra direction, every planner shot is staged automatically (set family from
`location`, sky from `lighting`, actors from `characters` and `action`, camera from
`shot_type` and `movement`). For exact staging add a `kelir` block to the shot in
`direction.json` (or to a beat's `direction` in `treatment.yaml`). World units: `x` in
picture widths (0 = left edge of a centred wide shot, 1 = right edge), `y` in picture
heights (0 = top, 1 = bottom). Any value can be a constant or a list of
`[seconds, value]` keyframes, interpolated with the given `ease`
(`ease_in_out` default, `sine`, `smooth`, `ease_in`, `ease_out`, `linear`).

```jsonc
"SH003": {
  "characters": ["PENUNGGU", "PESEPEDA"],
  "kelir": {
    "set": "village",                 // village | grove | graveyard | interior
    "time": "dusk",                   // key of style_presets.kelir_malam.sky
    "porch": {"x": 0.72, "lamp": true},
    "stump": {"x": 0.3, "scale": 0.9},
    "palms": true, "house_scale": 1.0, "fog": 1.0,
    "lamps": [{"x": 0.2, "y": 0.5}],
    "actors": [
      {"id": "PENUNGGU", "action": "motionless", "x": 0.3, "height": 0.4, "facing": -1},
      {"id": "PESEPEDA", "action": "bike", "x": [[0, 0.98], [3.5, 0.02]], "ease": "linear", "height": 0.33}
    ],
    "props": [{"kind": "log", "x": [[0, 0.83], [4, 0.57]], "w": 0.26, "h": 0.035}],
    "camera": {"x": [[0, 0.66], [4, 0.42]], "zoom": 1.0, "anchor_y": 0.66, "ease": "ease_in_out"}
  }
}
```

Actor keys: `id` (from the cast), `action` (`walk`, `run`, `idle`, `stand`, `sit`,
`kneel`, `pull`, `bike`, `bike_push`, `point`, `fear`, `sweep`, `motionless`,
`apparition`, `disappear`, `absence`), `x`, `height` (picture heights), `facing`
(auto from the path direction), `phase` (offset a walk cycle so a group does not march in
step), `stride`, `enter`/`exit` (seconds), `rope_to` `[dx, y]`, and `look` (override cast
traits such as `headgear`). Non-human cast kinds draw as the veiled sitting figure.

Cast traits that matter to the silhouette: `build` (adult, tall, stout, slim, elder,
kid), `headgear` (skullcap = peci, headscarf, conical_hat, knotted_bun, ponytail,
long_hair, folded_turban, short_hair, bald), `outfit` (wrap_sash = sarong, long_robe,
cloak, wrap_shirt, trousers_jacket), `prop` (cane, broom, lantern, none) and `pattern`.

## Project keys

| Key | Meaning |
|---|---|
| `style_preset` | `kelir_malam` or `classic` |
| `aspect` | `9:16` only |
| `subtitle_line` | Small-caps subtitle under the title rule (default empty). `byline` is still read as a deprecated alias. |
| `title_font` | Title font path (default preset: `assets/fonts/Creepster-Regular.ttf`). Also `title_color`, `subtitle_line_font`, `subtitle_line_color`. |
| `watermark` | Handle shown at 60 % opacity, e.g. `@yourchannel` |
| `subtitle_wrap` | Characters per subtitle line (72 for the wide bar) |
| `language` | Label only (`id`, `en`...); the kit has no voice engine |
| `audio_timing` | `true` (default): shot lengths follow the audio files in `recordings/`; `false` keeps `duration` |
| `fog_density`, `film_grain` | Scale the preset fog and grain |

## Voice: drop in your ElevenLabs audio

Shadowkit does not generate voices. Make each line in ElevenLabs, export MP3 or WAV, and
save it in the episode's `recordings/` folder, named by shot id:

```
episodes/kampung/recordings/SH002-narration.mp3
episodes/kampung/recordings/SH004-narration.wav
episodes/kampung/recordings/SH005-dialogue.mp3     # spoken dialogue (adds a speaker label)
```

`python main.py plan` writes `episodes/NAME/voice_script.md` with the exact file name and text
for every line. Full details and the silent fallback are in [voice_audio.md](voice_audio.md).

## Known differences from hand-animated reference clips

- Characters are procedural rigs, so silhouettes are simpler than hand-drawn cut-outs
  (no individually designed costumes); add new shapes in `core/silhouette_rig.py`.
- Props: `log` and `tree` exist (`{"kind":"tree","x":0,"height":0.85,"angle":[[0,0],[1.2,0],[3.4,89]]}`
  falls clockwise toward +x with ease-in; `angle_ease` changes the curve). Other one-off props
  must be added as new kinds in `KelirStage.props`.
- The kit has no voice engine. Export narration from ElevenLabs and put it in `recordings/` (see below); without files the clip is silent and subtitles use estimated timing.
