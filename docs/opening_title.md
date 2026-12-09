# Judul horor di atas lokasi pembuka

Judul ini **opsional**. Kalau tidak ada `opening_title.yaml`, video baru tetap dibuka tanpa judul. File ini menaruh teks di atas **shot yang sudah ada**, bukan menyisipkan shot kartu hitam. Narasi eksternal, cut dan durasi timeline tidak diubah.

Mulai dari tempat yang disebut atau ditunjukkan cerita. Contoh: bentuk gang dan pintu yang kelihatan sebelum **Ketukan dari Teras**, atau lengkung bambu dan lentera kecil sebelum **Lentera di Rumpun**. Jangan pilih latar gambar horor generik. Sisakan bidang gelap/bersih untuk huruf dan pertahankan petunjuk lokasi, pintu, atau sosok penting di luar area teks. Gerak kamera, asap, dan cahaya berasal dari shot itu; judul hanya masuk dan keluar dengan fade.

## Authoring

1. Buat shot lebar/establishing di `treatment.yaml`. Bisa memakai set Kelir yang ada atau lokasi metrik dari `worlds.yaml`. Untuk judul awal, biarkan ruang terbaca dulu sekitar 0,5–1 detik. Jangan tumpuk teks di atas POV ponsel atau petunjuk utama. Kamera boleh diam atau bergerak halus.
2. Kalau memang perlu judul, buat `episodes/NAMA/opening_title.yaml`:

   ```yaml
   shot: SH001
   location: residential
   world: gang_pulasan
   quote: teras rumah ujung gang
   text: Ketukan dari Teras
   start: 0.63
   end: 3.91
   fade_in: 0.32
   fade_out: 0.43
   position: upper
   color: ember
   backing: none
   ```

   - `shot`, `location`, `text`, `start` dan `end` wajib. `world` adalah ID yang diharapkan (atau preset bila tak ada ID), wajib untuk dunia episode buatan sendiri. `quote` opsional, cocokkan potongan persis dari narasi shot untuk menjaga hubungan cerita–latar. Referensi yang berubah/tidak ditemukan ditolak; renderer tidak mencari latar pengganti.
   - Waktu lokal dalam detik, muat dalam satu shot, dengan awal cue di 12 detik pertama film. Fade 0,15–1,4 detik; sisakan sedikitnya 1,15 detik pada opacity penuh dan lebih lama untuk kalimat panjang. Hilangkan judul sebelum cut, kecuali berakhir tepat di cut.
   - Teks polos maksimal 54 karakter. Satu atau dua baris; mesin memilih ukuran aman dan membagi berdasarkan lebar. Gunakan YAML `|-` untuk pemenggalan manual dua baris. Ringkas judul yang tidak muat.
   - `position: upper|center|lower` menentukan pusat komposisi antara zona caption atas/bawah. `color: blood|ember|crimson` adalah tiga merah, bukan filter warna untuk satu frame. `backing: none` hanya bayangan halus huruf; `soft` menambah peredup transparan lokal bertepi lembut. Pindahkan posisi atau susun ulang shot dulu kalau petunjuk cerita tertutup; opsi ini bukan pengganti komposisi.
   - Font utama **Creepster** yang sudah disertakan ([SIL OFL 1.1](../assets/fonts/OFL-Creepster.txt)); fallback lokal **Alegreya Sans** ([SIL OFL 1.1](../assets/fonts/OFL-AlegreyaSans.txt)) bila font utama hilang atau tidak punya glyph. Review melaporkan fallback; glyph yang tak tersedia tidak dicetak sebagai kotak.
3. Jalankan `plan`, `review`, dan `render` seperti biasa. `cinematic_review.json` mencatat font, posisi, cue, sampel luminans di balik teks, dan bila subtitle authored aktif bersamaan. Subtitle tetap tepat waktu dan di areanya sendiri. Cek frame sebelum fade-in, saat judul penuh, dan setelah fade-out pada layar ponsel sebelum rilis. Ukuran kontras geometri adalah purwarupa QA, bukan penilaian kecocokan artistik.

```bash
python scripts/opening_title_example.py --scene teras --episode judul_teras
python main.py plan --episode judul_teras --story episodes/judul_teras/story.md
python main.py review --episode judul_teras
python main.py render --episode judul_teras
python main.py validate --episode judul_teras
```

Coba `--scene rumpun` dengan ID episode lain untuk tata letak bambu. Kedua contoh Full HD 9:16 ini berisi suara suasana saja; tidak mengarang VO. Untuk menyediakan VO sendiri, gunakan alur rekaman yang sudah ada. Cuplikan tidak mengubah pembukaan demo lain. Judul lama dengan `layout: title` tetap bekerja bila sidecar ini tidak ada. Mode baru memerlukan Kelir Malam full-bleed, tidak memakai video override sebagai latar, dan tidak melakukan occlusion otomatis huruf di balik benda.
