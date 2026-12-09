# Distribution Testing

| Check | Result |
|---|---|
| kelir_malam style | 18 tests in `tests/test_kelir_style.py`: easing curves, flicker noise, 2-bone IK, walk continuity at 30 fps and planted feet, single-colour silhouettes, pedal-driven bike legs, 9:16 export validation, frame geometry, warm palette, lamp bloom and flicker, per-frame motion, portrait title. The smoke test initializes each template, rejects landscape projects and renders a 9:16 Kelir Malam episode. |
| Unit and component tests | 28 tests passed, covering frame budgets, JSON schemas, dialogue parsing, action/location binding, aspect ratios, camera gates, poses, pivots, subtitle pages, translations, approvals, and provider opt-in |
| Environment library | 18 sets with 8 planes each. Test corrupts a fog file and repairs it without rewriting valid sky plates |
| Initial smoke test | 8-second local production, 240 frames at 854 × 480. QC caught −16.98 LUFS; pre-normalization compression yielded −15.73 LUFS |
| Isolated CLI smoke test | 10 seconds, 120 frames. Two runs stop as expected at approval gates; after approval, render and validate pass. Resume reuses four cache-keyed clips with unchanged mtime |
| kelir demo | Kampung Senja (`episodes/kampung_senja`), 18 seconds, 6 shots, 540 frames at 1920 × 1080, 30 fps, QC passed |
| Demo | The Fourth Knock, 42 seconds, 10 shots, 1,260 frames at 1080 × 1920, 30 fps (storyboarded and ready to render via CLI) |
| Portrait HQ without music / burned subtitles | 8 seconds, 1440 × 2560, 8 fps. After audio-only gain adjustment and limiting, −15.91 LUFS and −1.75 dBTP |
| Historical pre-lock test, square low | 8 seconds, 480 × 480, 8 fps. −15.24 LUFS and −1.57 dBTP |

Measurements run on the muxed AAC stream. FFprobe checks codec, resolution, frame count, FPS, sample rate, and stream duration. FFmpeg checks loudness, true peak, extended silence, and black frames. Additional checks verify cue bounds, subtitle ordering, plane presence, character IDs, and lighting presets. Raw reports live in `smoke_result.json`, `portrait_result.json`, `square_result.json`, and each episode's `quality_report.json`.

## Findings and fixes
On early test clips, two-pass normalization without dynamic range control missed the target loudness. Pre-measurement compression was added before normalization. A music-free test variant uncovered short dialogue mixes limited by true peak. When only audio checks fail, the pipeline computes gain delta, applies an oversampled limiter, remuxes without re-encoding video, and re-measures the AAC stream. Any other technical failure halts export. Findings are recorded in `logs/last_error.log` on errors and `audio/mastering_retry.json` when audio repair runs.

## Verification scope
The tested backend is local CPU. Provider contracts were tested with local processes and mock inputs. External services, GPU acceleration, 4K output, voice-actor pronunciation review, and frame-by-frame editorial inspection are not covered. Demo raster assets use a 1080 × 608 stage composited prior to upscaling. The `high` preset raises working and export resolution; source detail remains bounded by plate resolution. For dread pacing and motion continuity review, see `docs/review.md`.

## Cross-episode story development
Four additional regression tests cover evidence-based angle selection across three premises, feedback effects on subsequent episodes, stable snapshots, custom-ordered/staged treatments, and deterministic demo replanning. A separate CLI test renders a two-beat 12-second treatment, records feedback, and replans the same text as a new episode, shifting the opening from `profile` to `wide`. Story quality still requires human reading or screening.
