# Analisis Referensi Video Penuh (Teater Bayang Naratif)
Untuk pemeriksaan ulang pada MP4 unggahan, termasuk urutan shot serta kebutuhan rig dan set, baca [catatan per shot](yang_duduk_di_tunggul.md). Angka cut di ringkasan awal adalah estimasi.

## Spesifikasi Teknis Terverifikasi
- **Sumber**: Video penuh `ssstik.io_1796723517138.mp4` (*"Yang Duduk di Tunggul"*, 250,37 detik).
- **Dimensi & FPS**: 1920×1080 (16:9 dengan pita letterbox hitam atas/bawah ~2.35:1), 30 fps (7.511 frame), audio stereo AAC 44,1 kHz.
- **Jumlah Cut & Ritme**: ~48 pergantian shot terdeteksi; rata-rata durasi shot (**ASD**) ~5,2 detik keseluruhan, dengan variasi tajam per fungsi dramatis:
  - **Teaser Montage (00:00–00:04.5)**: 0,5–0,8 detik/shot (hard cut cepat).
  - **Title & Curtain Reveal (00:04.5–00:12.5)**: 2,0–3,5 detik/shot.
  - **Narasi Utama / VO (00:12.5–03:49)**: 3,5–6,5 detik/shot (dipotong mengikuti frasa & napas VO).
  - **Studio Outro / Refleksi Penyiar (03:49–04:06)**: 7–14 detik/shot dengan `slow_push` lembut.

## 1. Struktur Lengkap Video (10 Bagian)
1. **Cold Open / Teaser Montage (00:00–00:04.5)**: 6–7 potongan cepat (*flash cuts*) dengan VO bisikan pengantar seri.
2. **Series Bumper (00:04.5–00:07.0)**: Layar hitam, tipografi serif emas rata tengah.
3. **Episode Title Card di Atas Tirai (00:07.0–00:10.5)**: Tirai panggung cokelat-oranye vertikal berlipat (soft blur), judul serif krem-emas + garis tipis + kredit pengirim kapital kecil.
4. **Curtain Reveal (00:10.5–00:12.5)**: Tirai terbelah simetris kiri-kanan (smooth ease-in-out) membuka panggung kelir yang sudah hidup (lampu teras menyala, kabut tipis bergeser).
5. **Act 1 — Setup & Rutinitas (00:12.5–01:06.5)**: Establishing desa subuh → pengenalan sosok di tunggul → kilas balik penebangan pohon randu → pengenalan Pak Sukir keluar pintu bercahaya & menyapu rutin → sapaan pertama tanpa jawaban.
6. **Act 2 — Eskalasi & Investigasi (01:07–02:18)**: Pak Sukir memutari tunggul (tetap terlihat punggung) → montase pengulangan sebulan → Bu Parmi mengintip dari balik pintu & melarang menyapa → subuh berkabut tebal, Pak Sukir mendekat & menegur.
7. **Act 3 — Klimaks & Penyingkapan (02:18–03:05)**: Tangan menjulur mencengkeram & menarik sarung (`pull_cloth`) → sarung lepas → sosok menoleh → *shot-reverse-shot* profil wajah rata total tanpa mata/hidung/mulut → Bu Parmi berlari keluar → Pak Sukir terduduk syok (`sit_shock`), tunggul kosong.
8. **Act 4 — Akibat & Final Twist (03:05–03:49)**: Daun kering menumpuk menutupi sapu → Pak Sukir tidak lagi menyapu → kamar gelap terkunci → suara sapu di luar → `low_insert` celah bawah pintu (`door_spill` + `shadow_sweep`) → bayangan sapu berhenti → sapaan balik suara gaib (*"Monggo, Pak."*) → `fade_black`.
9. **Studio Host Outro (03:49–04:06)**: Penyiar siluet duduk di meja radio antik & lampu teplok dengan `talk_gesture`, sementara sosok bersarung duduk diam sebagai *easter egg* di latar kiri.
10. **End Card (04:06–04:10)**: Layar hitam dengan kredit serif emas.

## 2. Cara Gerak (Animasi Puppet & Lingkungan)
- **Prinsip Cutout Puppetry Terbatas**: Gerak karakter lambat, terukur, dan hemat (bukan kartun hiperaktif).
- **Siklus Jalan (`walk`)**: Ayunan kaki bergantian + ayunan lengan berlawanan + bobbing vertikal halus (`drop`) dan condong tubuh tipis.
- **Aktivitas Ritmis (`sweep`, `talk_gesture`)**: Gerakan bolak-balik sinkron dengan foley (*srek-srek* sapu) atau ritme bicara penyiar (tangan naik-turun lembut + anggukan mikro).
- **Aksi Naratif Spesifik (`peek`, `pull_cloth`, `sit_shock`)**: Mengintip condong tipis di bingkai pintu; menjulur & menarik kain dengan kurva *smoothstep*; terduduk rendah bersandar kaku saat syok.
- **Kontras Hidup vs Mati (Horror Motion Contrast)**: Manusia memiliki pernapasan mikro (`idle`) dan lingkungan terus bergerak (pohon melambai, kabut bergeser, lampu berkedip, debu melayang), sedangkan entitas gaib tetap **100% kaku (`motionless`)** bahkan ketika angin kencang lewat.
- **Efek Lingkungan Kunci**: Halo pendar radial lampu minyak/teras, kabut tanah bergeser searah, sorot cahaya bawah pintu (`door_spill`), dan bayangan sapu melintas lalu mendadak berhenti (`shadow_sweep`).

## 3. Cara Kamera Gerak & Kedalaman Bidang
- **Statis & Slow Push Dominan**: Mayoritas shot terkunci (`static`) seperti panggung wayang kelir, atau memakai `slow_push` (zoom-in ~4–8% dengan *smoothstep*) untuk membangun ketegangan saat VO menjelaskan misteri.
- **Over-the-Shoulder Blur (`over_shoulder`)**: Siluet profil karakter foreground di tepi layar diburamkan (*Gaussian blur*), menjaga entitas di midground tajam.
- **Reverse Depth Focus (`reverse_focus`)**: Kebalikannya — sosok di foreground tajam sementara karakter di belakang diburamkan (01:27).
- **Frame-within-a-Frame (`doorway_frame`)**: Bingkai gelap kusen pintu kiri-kanan mempersempit ruang pandang saat karakter mengintip (01:35–01:48).
- **Low-Angle Detail (`low_insert`)**: Kamera turun ke garis lantai untuk kaki melangkah, ujung sapu berhenti, tumpukan daun kering, dan celah bawah pintu.

## 4. Pengambilan View Saat VO Berbicara
- **Macro → Micro**: VO pembuka lokasi dimulai dengan `establishing`/`wide`; begitu VO menyebut objek atau detail spesifik, langsung *hard cut* ke `medium`, `close_up`, atau `low_insert` dengan `slow_push`.
- **Shot-Reverse-Shot pada Dialog & Hening**: Dialog karakter selalu memotong ke `profile`/`medium_close` dengan **label nama pembicara huruf kapital kecil** di atas subtitle (`PAK SUKIR`, `BU PARMI`). Ketika VO menyebut *"tidak ada jawaban"*, kamera memotong balik ke `close_up` entitas yang diam total.
- **Suara Gaib Tanpa Wajah**: Pada klimaks penutup, dialog entitas ditampilkan di atas shot objek pintu (`low_insert` + `door_spill`), bukan wajah karakter.
- **Jeda Hening (`silence_before_reveal`)**: VO memberi jeda 0,5–1,5 detik sebelum cut penyingkapan.

## 5. Implementasi ke Shadowkit
Seluruh temuan di atas telah diimplementasikan ke mesin inti Shadowkit dengan tetap menjaga kompatibilitas penuh produksi 9:16 dan episode demo yang ada:
- **Animasi**: `sit_shock`, `pull_cloth`, `peek`, `talk_gesture`, vertical walk bob, sweep stroke, dan micro-idle (`core/animation_engine.py`, `configs/animation_presets.yaml`).
- **Kamera & Framing**: `doorway_frame`, `low_insert`, `two_shot`, `slow_push`, `reverse_focus` (`core/camera_engine.py`, `core/render_engine.py`, `configs/camera_presets.yaml`).
- **Efek Lingkungan**: Halo pendar radial `lamp`, `door_spill`, `shadow_sweep`, dan drift kabut kontinu (`core/effects.py`, `core/render_engine.py`).
- **VO-to-View & Subtitle**: Layout `teaser` dan `host_outro`, pemicu kata kerja/objek di `core/shot_planner.py`, serta label pembicara dialog otomatis di `core/audio_engine.py`, `core/subtitle_engine.py`, dan `core/render_engine.py`.
