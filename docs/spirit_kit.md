# Arwah Kelir Malam

Dua bentuk opt-in yang benar-benar diproses kamera dan depth Kelir: **pocong** punya simpul kepala, ikatan kafan dan satu tubuh bawah terbungkus (bukan lari manusia). **Veil spirit** punya tudung dan ujung kain robek tanpa kaki menapak. Rancang kemunculan sesuai cerita: terdengar benturan dulu, melintas di balik pagar, atau berhenti dekat ambang. Manusia tetap siluet gelap biasa.

```yaml
characters:
  - id: IKAT
    name: Yang Terikat
    kind: pocong
    prop: none
    spirit: {height_m: 1.67, garment: "#B5AA8D", accent: "#807C69", opacity: 0.94}
  - id: KABUT
    name: Kain di Seberang
    kind: veil_spirit
    prop: none
    spirit: {height_m: 1.51, garment: "#8E9C95", opacity: 0.75}
```

`garment` adalah warna opsional, hanya untuk arwah ini. Tanpa warna, kain tetap tinta #170F0A. `accent` membutuhkan `garment`. Warna sangat terang diredam. `height_m` 1–2.24 m, `opacity` dasar 0.38–1. Gunakan dengan cast/shot Kelir perspektif. `view: auto|front|profile|rear` tetap bekerja.

Pada `kelir.perspective.actors`, misalnya:

```yaml
- id: IKAT
  motion: hop
  path: [[0, [0.45, 9.43]], [2.8, [0.31, 7.67]]]
  spirit_motion: {stride: 0.58, lift: 0.23}
```

- Pocong `hop`: kaki terikat tetap diam saat antisipasi, posisi maju hanya saat mengudara, lalu alas menapak dan kain mengempis sedikit saat mendarat. Ujung key path mendarat. `stride` 0.34–0.86 m adalah target panjang lompatan; `lift` 0.11–0.33 m adalah tinggi puncak. Per lompatan perlu 0.38–1.48 detik.
- Veil spirit `drift`: melayang di atas path, `hover` 0.11–0.65 m; ujung kain berayun. Untuk keduanya, `stand` tetap sah. Gerak tangan dan bucket rig manusia tidak dipakai.
- `spirit_motion.visibility`: 0–1 atau keyframe `[[0, 0], [1, 0.9]]` untuk muncul perlahan. Hasil terbaik saat lingkungan memberi penutup fisik. Periksa siluet di beberapa sudut dan letakkan SFX pada pendaratan, bukan secara acak. `review` mencatat lift/contact hasil sampel. Tidak ada simulasi kain atau tumbukan penuh.

```bash
python scripts/spirits_example.py --episode tiga_ketukan_ambang
python main.py plan --episode tiga_ketukan_ambang --story episodes/tiga_ketukan_ambang/story.md
python main.py captions --episode tiga_ketukan_ambang
python main.py render --episode tiga_ketukan_ambang
python main.py validate --episode tiga_ketukan_ambang
```

Contoh *Tiga Ketukan di Ambang* memakai dua arwah, penjaga manusia, ambang dan pagar, plus [subtitle authored](subtitle_authoring.md). Tidak ada judul layar atau mesin VO.
