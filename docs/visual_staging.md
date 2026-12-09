# Dari kalimat ke gambar: lokasi, aksi, dan sudut

Mulai dari apa yang narator benar-benar katakan. Pisahkan tempat, subjek, kata kerja, dan kapan sesuatu harus terbaca. Jangan memotret rumah hanya karena ceritanya tentang rumah jika kalimat saat itu masih menjelaskan pematang. Pilih setup kamera setelah ruang dan blocking jelas.

1. **Tempat dan bukti.** Isi `direction_v2.visual` dengan `setting`, `subject`, `action`, dan `quote` dari narasi shot itu. `setting: auto` hanya memilih jika kutipan menyebut tepat satu tempat yang dikenali dalam katalog. Jika tidak pasti, tidak menebak: tentukan resep dan jelaskan kontras yang disengaja dengan `override_reason`. Lokasi di shot tetap harus cocok dengan resep. `review` menunjukkan setting yang dipilih, set aktual, dan override.
2. **Aksi dan pandangan.** `subject: environment` menerima `reveal_place`, `fog_drift`, atau `wind_stirs`; resep cuaca aktif kecuali diganti track sendiri. Subjek tokoh memakai ID cast dan pose yang kompatibel (misalnya `walk`, `reach`, `fear`, atau `stand`). Jika blocking atau track pose ditulis, arahan eksplisit menang. `view: profile | front | rear` menentukan proyeksi rig manusia yang benar-benar digambar; `direction_v2.actors.<ID>.view` dapat menggantinya. Profil memperlihatkan lintasan dan jangkauan tangan; depan membaca bahu dan gestur; belakang membantu menyembunyikan reaksi atau menunjukkan arah pandang. Ini tiga pose siluet datar, bukan orbit 3D atau generator detail muka. Jangkauan tangan yang menempel ke gagang memakai profil.
3. **Dua framing yang berbeda.** `setup` memilih pandangan + data lensa dan set. `paddy_lateral` adalah pandangan jauh melintasi sawah dengan pepohonan dekat dan far/mid parallax yang berbeda. `path_profile` mendekat ke jalan dan memprioritaskan langkah. Keduanya bisa diulang dengan `center` dan `travel` sendiri. `travel: 0` mengunci kamera; tidak semua pembuka harus bergerak. `foreground: false` memakai setup tanpa elemen latar-dekat bawaannya. Track kamera eksplisit dan set literal dapat mengganti preset.
4. **Jangan tempel tokoh.** Saat cut ke kamera baru, beri tokoh jalan untuk masuk atau terungkap oleh objek yang memang ada. `entrance: {side: left}` (atau `right`) menghitung mark awal di luar gate. Isi path `x` mulai dari **waktu pertama tokoh harus jelas berada dalam bingkai**, bukan detik nol; sistem menambah mark sebelum itu. Kamera harus independen, bukan `follow` atas tokoh yang baru masuk. Jangan isi `enter` untuk menyembunyikan tokoh. `clearance` opsional adalah jarak awal di luar gate sebagai pecahan lebar gambar (default 0,18). Review menandai tokoh baru yang muncul sudah di tengah bingkai pada setup hampir sama; gunakan alasan continuity bila kejutan itu disengaja.
5. **Cocokkan timing.** Hubungkan `narration_sync` dengan event aktual dan track seperti biasa. Jika satu kalimat mengandung dua kejadian, gunakan dua cue atau potong ke shot lain jika framing perlu berubah; tag visual shot bukan transkripsi otomatis. Lihat gambar dengan subtitle dan tanpa subtitle, kecocokan sisi gerak dan landmark, kemudian periksa playback.

For an approach or departure that needs real depth, use [perspective staging](perspective_staging.md) instead of resizing a flat actor. Same-world camera cuts preserve ground marks, landmarks, and the hand that carries a bucket. For orchard, residential, or city geography, use the [metric environment recipes](environment_worlds.md). Their own `world.preset: auto` accepts an exact same-shot quote and distinguishes `kebun bambu` from a fruit orchard; physical blocking and angle remain authored.

## Potongan treatment: tepi bambu, bukan demo pematang

```yaml
act: 3
layout: encounter
line: Lila berhenti di tepi rumpun bambu.
direction:
  location: bamboo_grove
  shot_type: medium_wide
  movement: static
  characters: [LILA]
  kelir:
    actors: [{id: LILA, x: 0.50}]
    direction_v2:
      setup: {id: path_profile, center: 0.50, travel: 0}
      visual:
        setting: auto
        quote: "di tepi rumpun bambu"
        subject: LILA
        action: stand
        view: rear
```

Katalog ada di `configs/cinematic_presets.yaml`: periksa `settings` dan `setups` untuk arti setiap ID, lokasi yang kompatibel, bukti frasa opsional dan parameter yang dipakai renderer. Tambah resep yang cocok ketika scene baru belum ada. Contoh lain: `rice_dike` benar-benar menggambar air, benih, pemisah petak dan bidang pematang, tanpa rumah generik; `night_room` memilih ruang, bukan sawah. Jalur lama tanpa `visual` atau `setup` tetap berjalan.
