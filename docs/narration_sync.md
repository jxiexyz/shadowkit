# Sinkronkan narasi luar dengan gambar

Mulai dari atmosfer dan lokasi, bukan kartu judul atau close-up tokoh. Judul Markdown atau `project.yaml:title` adalah metadata; planner proyek baru tidak otomatis membuat kartu judul. Episode lama dengan `layout: title` eksplisit tetap bisa dirender. Subtitle narasi, bila aktif, adalah teks cerita, bukan kartu judul.

1. Buat/revisi naskah. Rekam di ElevenLabs atau perekam lain di luar kit.
2. Tandai bagian yang dibacakan pada waveform asli. Tentukan jenis shot, sudut, subjek, perubahan yang harus terlihat, dan beat kamera/gerak pada tiap bagian. Tidak ada transkripsi otomatis atau pemetaan makna otomatis.
3. Siapkan `treatment.yaml`. Gunakan `duration_frames` pada seluruh baris untuk mengunci panjang cut (jumlahnya harus sama dengan durasi proyek × fps). Isi `direction.narration_sync.cues` per shot yang perlu sinkron. Detik cue dan event semuanya lokal terhadap shot. Tepatnya, `in` inklusif dan `out` eksklusif untuk event. Teks semua cue berurutan harus sama dengan `line`. Setiap event harus ada dalam `direction.kelir.direction_v2.events` dan jatuh di dalam waktunya.
4. Gunakan [visual staging](visual_staging.md) untuk mengikat kutipan pada tempat, subjek, aksi, dan sudut. Isi track kamera, aktor, properti, atau lingkungan di beat yang ditandai. `events` adalah penanda; event sendiri tidak menciptakan animasi. Pakai `review` untuk memeriksa frame dan membaca peta cue, bukan menebak dari nama event.
5. Ekspor per shot ke `recordings/SH001-narration.wav` (atau MP3). **Mulai file dari detik lokal 0**, termasuk jeda asli di awal/antara cue. Panjang rekaman harus mencakup cue terakhir tanpa keluar dari durasi shot. Untuk satu rekaman panjang, bagi pada batas shot di editor sebelum ekspor. Kit memasukkan rekaman tanpa memangkas hening atau mengubah tempo. Bila shot juga punya dialog, taruh dialog di `recordings/SH001-dialogue.wav` dan pasang `dialogue_at` pada celah antar-cue; pastikan memang ada jeda pada file narasi.
6. Jalankan `plan`, `review`, lalu `preview` dan `validate`. `narration_cues.md` dan `narration_cues.json` mencatat file yang ada/belum ada, waktu film, event, dan arahan visual. Untuk proyek dengan approval manual, minta persetujuan ulang preview ketika file rekaman berubah. Tanpa file rekaman, subtitel tetap memakai timecode; suara narasi tidak dibuat. Ubah cue, track animasi, atau cut secara sengaja jika take berbeda, jangan hanya memindahkan subtitle.

Contoh potongan berikut menggunakan 96 frame pada 30 fps. Lengkapi semua `beats` dan `source_hash` seperti biasa. Lihat contoh utuh di `scripts/cinematic_demo.py`.

```yaml
- act: 0
  layout: routine
  duration_frames: 96
  line: Magrib itu, pematang sepi. Kabut merambat di sela pohon.
  direction:
    location: footpath
    shot_type: extreme_wide
    angle: pandangan jauh melintasi pematang
    movement: drift
    characters: []
    narration_sync:
      cues:
        - {in: 0, out: 1.34, text: "Magrib itu, pematang sepi.", event: pematang, visual: "Atap jauh dan pohon di pematang kosong."}
        - {in: 1.36, out: 3.13, text: "Kabut merambat di sela pohon.", event: kabut, visual: "Kabut bergerak makin rapat di antara pohon."}
    kelir:
      set: grove
      actors: []
      direction_v2:
        camera: {x: [[0, 0.46], [3.03, 0.535]], zoom: [[0, 0.78], [3.03, 0.85]]}
        environment: {fog: [[0, 0.76], [2.85, 1.27]], wind: [[0, 1.1], [2.1, 1.65]]}
        events: {pematang: 0.26, kabut: 2.07}
```

Tidak perlu memakai kontrak ini untuk episode lama. Episode tanpa `narration_sync` tetap memakai alur rekaman per baris dan estimasi waktu yang lama.
