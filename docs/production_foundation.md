# Fondasi produksi ShadowKit: buat film baru, bukan variasi demo

Jika mata tokoh atau detail bukti yang mendorong sebuah beat, baca [POV/insert fisik](pov_inserts.md). Tidak perlu memaksakan POV pada scene lain.


Pada set berlapis dan dunia buatan, [look Kelir amber](kelir_amber_look.md) mengikat palet pada cahaya rendah dan siluet; skala dan geometri tetap independen.


ShadowKit menyediakan cara **membangun** tokoh, ruang, dan shot. Yang dibawa ke episode berikutnya adalah engine, metode, dan modul yang masih tepat, bukan alur, cast, komposisi atau suasana demo yang dipaksakan. Pekerjaan baru dimulai dari naskah dan kebutuhan visualnya.

## Mulai dari episode kosong

```bash
python main.py init --name film_baru
python main.py brief --episode film_baru --story episodes/film_baru/story.md --draft
# Buat cast.yaml dan worlds.yaml jika dibutuhkan; susun treatment.yaml hasil brief.
python main.py design --episode film_baru
python main.py plan --episode film_baru --story episodes/film_baru/story.md
python main.py storyboard --episode film_baru
python main.py review --episode film_baru
python main.py preview --episode film_baru
python main.py render --episode film_baru
python main.py validate --episode film_baru
```

Tulis `story.md` sebelum menjalankan `brief`. Jalankan ulang `plan` setelah menyunting cast/treatment; `design` membaca cast sumber, tetapi render memakai manifest cast hasil plan. `--draft` buat treatment sekali dan mengikatnya ke hash teks sumber; jangan jalankan lagi di atas treatment yang sedang disunting. Jika sumber berubah, review perubahan cerita dan buat ulang pengikatan dari sumber baru. Ikuti approval project bila mode manual menyala. Gunakan native 9:16 untuk hasil akhir; preview cepat tidak dimaksudkan untuk menilai ketajaman akhir.

| Bagian | Input episode | Apa yang dibangun dan diperiksa |
| --- | --- | --- |
| Cerita | `story.md`, `treatment.yaml` | Tujuan tokoh, sebab-akibat, pertanyaan awal, giliran, dan hasil yang bisa ditunjukkan. [Story room](story_room.md), [editorial](story_editorial.md). |
| Tokoh | `cast.yaml` | Rig Kelir, proporsi, kontur dan tempelan yang mengikuti sendi. `design` merender tiga pandangan, diam dan jalan, sebelum shot diproduksi. |
| Ruang | `worlds.yaml` | Ruang metrik baru: permukaan, benda, material, modul, kabut dan oklusi. Atau pakai [resep latar](environment_worlds.md) bila memang sesuai. |
| Kamera dan aksi | `treatment.yaml` / `direction.json` | Tanda pijak dan arah pandang, timing per aksi, sudut berdasarkan informasi yang perlu terlihat, bukan angle default yang selalu sama. [Perspektif](perspective_staging.md) dan [directing](SHADOWKIT_2_DIRECTING.md). |
| Cahaya | material `sky`, `glow`, `mist` di `worlds.yaml`; `lamp` pada set; jalur datar: arah cahaya/effect track | Pilih kontras yang memisahkan siluet dari benda, bukan sekadar gelap. Kabut metrik menjauhkan warna. Lampu metrik adalah geometri + kolam cahaya sederhana, bukan simulasi bayangan. |
| Suara dan narasi | `sfx.json`, `recordings/`, `narration_sync` | Efek/ambience berbasis cue; rekaman luar opsional. Tandai frasa dan peristiwa yang benar-benar bertemu di cut. Tidak ada TTS dan tidak perlu judul. [Sinkronisasi](narration_sync.md), [audio luar](voice_audio.md). |
| Review | `design_review/`, `storyboard/`, `cinematic_review/`, laporan produksi | Lihat silhouette sheet, shot tengah, batas cut, posisi kaki/tangan, ruang dan visibility. Jalankan QC, lalu lihat playback. Simpan pengamatan nyata via `learn`, bukan skor penonton karangan. |

## Tokoh: bentuk yang perlu terbaca

Mulai dari usia/ukuran, cara bergerak, dan satu bentuk khas yang relevan. Jika celemek penting, buat ujung celemek terbaca ketika tokoh bergerak. Jika sebuah benda dibawa, tempelkan bentuknya pada tangan anatomis yang benar; jangan menebak sisi layar.

```yaml
characters:
  - id: NISA
    name: Nisa
    kind: human
    build: slim
    headgear: bald
    outfit: wrap_shirt
    prop: none
    design:
      height_m: 1.63
      proportions: {shoulder_width: 0.9, limb_width: 0.96, leg_length: 1.10}
      parts:
        - id: topi_samping
          anchor: head
          views: [profile]
          shape: polygon
          points: [[-0.08, 0.013], [-0.07, 0.066], [0.04, 0.096],
                   [0.069, 0.033], [0.145, 0.016], [0.13, 0]]
        - id: senter
          anchor: right_hand
          orientation: upright
          shape: ellipse
          center: [0.015, -0.072]
          radius: [0.026, 0.086]
```

- `design` memakai **rig manusia di Kelir perspektif**. Pakai `headgear: bald` bila membangun penutup kepala sendiri dan `prop: none` bila bentuk tangan ditulis sendiri. Tokoh lama tanpa `design` tetap bekerja.
- `height_m` adalah skala tubuh nominal di dunia. `actor.height` di shot dapat menggantinya. Hiasan kepala bisa melewati tinggi tubuh. `proportions` meliputi `head_width`, `shoulder_width`, `hip_width`, `limb_width`, `leg_length`, dan `arm_length`. Angkanya pengali, 1 netral; perubahan panjang kaki mengimbangi panjang torso agar tinggi nominal tidak ikut melonjak.
- Semua angka bentuk relatif terhadap tinggi tubuh, sebagai offset dari jangkar: [x,y], y naik. Profil menghadap +x lalu dapat dicerminkan. Jangkar valid `head`, `shoulder`, `hip`, `left_hand`, `right_hand`. `views` membatasi bentuk pada pandangan yang cocok (default semua). `layer: under | over` mengatur urutan dalam satu siluet. `orientation: joint | upright` mengikuti gerak sambungan gambar atau membiarkan gantungan tetap tegak. Warna tubuh tetap satu warna; bentuk yang bertumpuk di dalam torso memang menyatu.
- Jalankan `design` setelah edit. Periksa in/out siluet, pegangannya, garis tanah, dan apakah karakter tetap bisa dibedakan pada ukuran yang tampil di film. `design_review` juga menyimpan daftar dunia/benda. Ini bukan render frame produksi dan tidak menggantikan storyboard. Kontrak angka: [character_design.schema.json](../schemas/character_design.schema.json).

## Lingkungan: susun satu lokasi yang bisa dipotret dari beberapa sudut

Pikirkan arah jalur, petunjuk cerita, skala pintu, bagian dekat yang bisa menjadi penghalang, dan satu ciri tempat jauh. Di `worlds.yaml`, definisikan dunia dan modul yang masuk akal dipakai berulang. Tinggi y=0 adalah tanah; koordinat x,z dalam meter. Tidak perlu menambah file Python, katalog lokasi global atau ID demo untuk membuat lokasi baru.

```yaml
modules:
  tiang_tambat:
    - {id: badan, kind: box, at: [0, 0], size: [0.18, 1.2, 0.18], material: timber}
    - {id: tali, kind: box, at: [0, 0], size: [0.20, 0.07, 0.2], base_y: 0.76, material: rope}
worlds:
  tepi_sungai:
    name: Dermaga sungai sebelum air naik
    palette: urban_blue_hour
    fog_distance: 32
    materials: {timber: [87, 69, 65], rope: [137, 115, 78]}
    objects:
      - id: dek
        kind: surface
        material: timber
        layer: ground
        points: [[-1, 0, -3], [1, 0, -3], [1, 0, 15], [-1, 0, 15]]
      - {id: tambat_a, kind: module, name: tiang_tambat, at: [-1, 3]}
      - {id: tambat_b, kind: module, name: tiang_tambat, at: [1, 7], yaw: 16, scale: 1.1}
      - {id: lampu_ujung, kind: lamp, at: [-1.2, 9], height: 2.8}
```

- `box`: `at: [x,z]` di tengah denah, `size: [lebar,tinggi,kedalaman]`, opsional `base_y` dan `tone`. `surface`: poligon satu bidang berurutan, titik [x,y,z], `layer: ground` untuk lapisan tipis pada tanah. Tulis lapisan dasar dulu, kemudian detail di atasnya (contoh air, papan, sambungan). Permukaan standar `depth` bisa menghalangi tokoh jika dekat. Gunakan beberapa box/bidang untuk membuat rangka, dek, ambang, bilah atau bentuk baru.
- `tree` berisi `height` dan `form: round | column | banana`. `lamp` berisi `height`; `fence` berisi `length` sepanjang +z. Semua memakai `at`. Bungkus ke `module` untuk putar/ubah ukuran dengan `yaw` (derajat; +z ke +x) dan `scale` seragam. Modul tidak bisa saling memanggil. ID benda unik dalam dunia atau dalam modul. Satu instance terlihat sebagai `instance/bagian` di review.
- Material bawaan: `sky`, `glow`, `mist`, `soil`, `path`, `trim`, `leaf`, `wood`, `wall`, `roof`, `metal`, `glass`, `light`. Gunakan RGB 0–255 untuk menambah/ganti warna, `tone` untuk variasi yang bukan material baru. `palette` pilih `orchard_dusk`, `neighborhood_dusk` atau `urban_blue_hour`; `seed` mengulangi variasi deterministik. Opsional `base: orchard | housing_lane | city_street` menambah geometri awal; jangan pilih base bila tidak termasuk tempat dalam cerita.
- Pakai `location: authored` dan `world: {preset: authored, id: tepi_sungai}` di shot. Kutipan opsional harus persis dari narasi shot itu dan tidak otomatis mengganti dunia buatanmu. Ulangi ID dunia yang sama pada sudut berikutnya. Bentuk, posisi objek, dan warna bahan tetap. [Kontrak worlds.yaml](../schemas/authored_worlds.schema.json).

## Satu aksi, dua sudut dengan alasan

Dalam `kelir.perspective.actors`, `path` mengatur tanda tanah, `motion: stand | walk | run` menentukan gait, `view: auto | front | profile | rear` memilih cara membaca karakter. `acting` melapisi tubuh atas tanpa mengganti lintasan. Isi `preset`, `head`, `lean`, `arm`, `far_arm`, `ease` atau satu `gesture` bertanda waktu. Angka sudut boleh konstan atau key shot-lokal; lengan berisi pasangan [lengan-atas, lengan-bawah]. Preset dan gesture yang bisa dipakai ada di `configs/cinematic_presets.yaml`.

```yaml
kelir:
  perspective:
    world: {preset: authored, id: tepi_sungai}
    camera: {position: [-1.5, 2], aim: [0, 7], fov: 54, eye: 1.62}
    actors:
      - id: NISA
        motion: stand
        path: [[0, [0, 6.9]]]
        heading: 180
        acting:
          preset: vigilant
          head: [[0, -8], [0.75, 15]]
          gesture: {id: hesitate, start: 0.35, end: 1.4, strength: 0.75}
```

Buka dengan cukup tempat terlihat. Jika pindah ke tokoh, ganti sudut/lensa/komposisi dengan tujuan yang bisa disebutkan. Periksa postur dan posisi benda di tangan di tiga pandangan. Jika peristiwa butuh IK gagang pintu atau interaksi yang hanya tersedia pada stage datar, gunakan stage itu dengan cast stoknya daripada menulis field yang tidak dimuat perspektif. Perspektif tidak membuat model muka, bayangan sinar, simulasi air/tabrakan, alias bahan transparan, atau IK benda dunia baru. Permukaan air contoh dibuat dari bidang dan refleksi bergaya, bukan simulasi. Material/dressing dasar pada dunia buatan bersifat tetap; gerak yang tersedia dalam mode ini datang dari kamera/cast. Gunakan tracks Kelir datar untuk cuaca/aksi set yang didukung di sana.

## Contoh yang bisa dilewati

`examples/foundation/greenhouse` berisi ruang kerja panjang, rak modular, topi dan celemek Nisa. `examples/foundation/dock` berisi air terbuka, papan, rakit dan siluet Bayu yang pendek dan lebar. Empat sumber di masing-masing folder adalah seluruh desain episode; keduanya memakai engine yang sama tanpa alias episode khusus. Untuk reproduksi:

```bash
python scripts/foundation_example.py greenhouse --episode uji_bibit
python main.py plan --episode uji_bibit --story episodes/uji_bibit/story.md
python main.py render --episode uji_bibit
# Ulangi dengan: dock --episode uji_dermaga
```

Pengaruh arsitektur, bukan aset atau tampilan: [Ricks Clips, pipeline cast/world/shot review](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a505a5b34f11a7725319e6dc9b6263fb6d/docs/04_PIPELINE.md), [pemisahan ekspor shot dari pembangunan set](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a505a5b34f11a7725319e6dc9b6263fb6d/blender/README.md), dan [studi kedalaman/detail set](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a505a5b34f11a7725319e6dc9b6263fb6d/docs/08_SET_QUALITY_CELYXI_STUDY.md). Tidak ada kode, aset, proporsi gaya, contoh cerita, atau langkah pembuatan suara repo referensi yang disalin.
