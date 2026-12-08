The classic renderer resolves DejaVu Serif and DejaVu Sans through Pillow/FreeType on the system. Install the `fonts-dejavu-core` package on hosts that do not provide them.

The `kelir_malam` style bundles three SIL Open Font License fonts (licence texts alongside):
- `Creepster-Regular.ttf` – title-card horror display font (Font Diner, Google Fonts, OFL)
- `IMFellFrenchCanon-Regular.ttf` – classic serif, available as an alternative title font (IM Fell types, Igino Marini)
- `IMFellEnglishSC-Regular.ttf` – small-caps title-card subtitle
- `AlegreyaSans-Medium.ttf` – subtitles and watermark (Huerta Tipográfica)

If a bundled font is missing the renderer falls back to DejaVu Sans.
