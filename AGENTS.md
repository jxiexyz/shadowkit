# Shadowkit • meja kerja agen cerita

Susun blocking, storyboard, subtitle dan thumbnail untuk layar potret 9:16.

Untuk cerita baru, mulai dengan [panduan pengembangan episode](docs/story_room.md). Gunakan direktori episode baru. Perlakukan setiap cerita sebagai kesempatan memilih sudut pandang, bukti gangguan, dan gambar penutupnya sendiri.

1. Baca teks sumber, lalu jalankan `brief`. Periksa kandidat, bukti kata, dan catatan produksi sebelumnya. Catat apa yang perlu diketahui penonton dan kapan mereka boleh mengetahuinya.
2. Tulis `treatment.yaml` per episode bila mengembangkan ide. Susun beat sesedikit atau sebanyak yang diperlukan. Cantumkan aksi yang terlihat atau bunyi yang terdengar. Pertahankan fakta, urutan kesaksian dan batas fiksi yang diberikan pemilik cerita.
3. Jalankan `plan`, baca `story_comparison.json`, lalu periksa still storyboard. Bila polanya berulang tanpa alasan cerita, ubah beat, blocking atau waktu reveal dan jalankan kembali.
4. Setelah meninjau hasil, catat satu observasi nyata, ID shot dan percobaan berikutnya lewat `learn`. Jangan mengarang feedback penonton. Untuk koreksi framing pembuka yang perlu dipakai planner lokal, tambahkan `--avoid-opening`.

## Peta pekerjaan
- **Arah seni** ada di docs/art_direction.md dan configs/visual_style.yaml.
- **Keputusan episode** ada di episodes/NAMA/. treatment.yaml menyusun beat, direction.json menimpa detail shot tertentu, project.yaml mengatur produksi.
- **Mesin bersama** ada di core/, preset lintas episode di configs/, kontrak data di schemas/. Jalankan CLI dari root. Pertahankan ID aset, koordinat set, sumber cerita, rekaman dan mode approval.
- Uji perubahan mesin melalui `python -m unittest discover -s tests -v` dan `python scripts/smoke_test.py`. Provider eksternal membutuhkan konfigurasi eksplisit dan izin atas aset. Simpan kredensial di lingkungan lokal.

## Saat menerima video referensi baru

1. Jalankan `python scripts/study_reference.py video.mp4 work/nama_baru` dari root. Setiap lembar JPG mencakup 15 detik dengan sampel tiap 0,5 detik. Baca juga interval pendek di `study.json` langsung dari video. Fade, perubahan lampu dan gerak tubuh dapat menyerupai cut.
2. Tinjau awal, tengah dan akhir tiap kandidat. Gabung deteksi ganda, belah interval yang melintasi transisi, lalu catat ukuran shot, arah pandang, gerak kamera, aksi karakter, latar, serta bukti waktu. Bandingkan minimal dua penanda set untuk menilai gerak kamera. Jika samar, tulis “hampir tetap”. Simpan catatan terkurasi di references/ dengan nama baru. Contoh lengkap ada di [studi tunggul](references/yang_duduk_di_tunggul.md).
3. Tambahkan percobaan yang bisa ditransfer ke configs/reference_lessons.yaml dengan kata pemicu, waktu sumber, dan aset. Periksa rekomendasi yang cocok pada reference_lessons di creative_brief.json. Pilih yang sesuai cerita dan terapkan ke direction di treatment.yaml sebelum plan. Sesudah meninjau storyboard dan preview, gunakan learn untuk mencatat hasil pada shot episode tersebut.
