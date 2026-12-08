The classic renderer resolves DejaVu Serif and DejaVu Sans through Pillow/FreeType on the system. Install the `fonts-dejavu-core` package on hosts that do not provide them.

The `kelir_malam` style bundles three SIL Open Font License fonts (licence texts alongside):
- `IMFellFrenchCanon-Regular.ttf` – title serif (IM Fell types, Igino Marini)
- `IMFellEnglishSC-Regular.ttf` – small-caps byline
- `AlegreyaSans-Medium.ttf` – subtitles and watermark (Huerta Tipográfica)

If a bundled font is missing the renderer falls back to DejaVu Sans.
