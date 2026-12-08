# Pengujian distribusi

| Pengujian | Hasil |
|---|---|
| Unit dan komponen | 23 pengujian lulus, mencakup frame budget, JSON schema, parser dialog, binding aksi/lokasi, rasio, kamera, pose, pivot, halaman subtitle, terjemahan, approval dan opt-in provider |
| Pustaka lingkungan | 18 set masing-masing mempunyai 8 plane. Uji merusak berkas fog lalu memperbaikinya tanpa menulis ulang sky yang valid |
| Smoke test awal | Produksi lokal 8 detik, 240 frame pada 854 × 480. QC menangkap level −16,98 LUFS. Kompresi sebelum normalisasi menghasilkan −15,73 LUFS |
| Smoke CLI terisolasi | 10 detik, 120 frame. Dua percobaan memang harus terhenti pada approval. Setelah approval, render dan validate lulus. Resume memakai empat klip berkunci cache tanpa perubahan mtime |
| Demo | Kentongan Keempat, 42 detik, 10 shot, 1.260 frame pada 1080 × 1920, 30 fps. Takarir bahasa Indonesia dibakar dan diekspor terpisah |
| Potret HQ tanpa musik / takarir bakar | 8 detik, 1440 × 2560, 8 fps. Sesudah koreksi gain dan limiter pada audio saja, −15,91 LUFS dan −1,75 dBTP |
| Uji historis sebelum format dikunci, persegi low | 8 detik, 480 × 480, 8 fps. −15,24 LUFS dan −1,57 dBTP |

Pengukuran dilakukan pada stream AAC hasil mux. FFprobe memeriksa codec, resolusi, frame count, FPS, sample rate dan durasi stream. FFmpeg memeriksa loudness, true peak, keheningan panjang dan bidang hitam. Pemeriksaan tambahan meliputi batas cue, urutan subtitle, keberadaan layer, identifier karakter dan preset lampu. Laporan mentah ada di smoke_result.json, portrait_result.json, square_result.json dan quality_report.json episode.

## Temuan dan perbaikan
Pada klip uji awal, normalisasi dua lintasan tanpa pengendalian rentang dinamis belum mencapai target. Ditambahkan kompresi sebelum pengukuran dan normalisasi. Varian uji tanpa musik menyingkap kasus campuran pendek yang masih dibatasi peak. Jika hanya cek audio gagal, pipeline mengukur selisih gain, menerapkan limiter oversampled, melakukan mux ulang tanpa encode ulang video dan mengukur hasil AAC sekali lagi. Kegagalan teknis lain menghentikan ekspor. Rekaman temuan tersimpan pada logs/errors.log selama penggunaan dan audio/mastering_retry.json jika perbaikan audio dijalankan.

## Lingkup verifikasi
Backend yang diuji adalah CPU lokal. Kontrak provider diuji dengan proses lokal dan masukan tiruan. Layanan eksternal, akselerasi GPU, output 4K, penilaian pengucapan oleh pengisi suara, dan pemeriksaan editorial tiap frame belum diuji. Aset raster demo menggunakan panggung 1080 × 608 dan komposit sebelum upscale. Preset high menaikkan resolusi kerja dan ekspor. Detail sumber tetap bergantung pada resolusi plate. Untuk penilaian rasa takut dan kontinuitas gerak gunakan docs/review.md.

## Pengembangan cerita lintas episode
Empat tes regresi tambahan mencakup pemilihan sudut sesuai bukti pada tiga premis, pengaruh feedback pada episode berikutnya, snapshot yang stabil, treatment dengan urutan dan staging sendiri, serta reproduksi seluruh shot demo. Uji CLI terpisah merender treatment dua beat selama 12 detik, kemudian mencatat masukan dan merencanakan ulang teks yang sama sebagai episode baru. Pembuka berubah dari profile ke wide. Pengukuran ini memverifikasi variasi keputusan dan integrasi renderer. Penilaian mutu cerita tetap memerlukan pembacaan atau penayangan.
