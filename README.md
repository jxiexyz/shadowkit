# Shadow Folklore Studio

Kit produksi Linux untuk mengubah cerita menjadi film horor teater bayang. Jalur lokal menggabungkan skenario berbasis aturan, rig kertas berengsel, delapan bidang panggung, kamera 2.5D, narasi sintetis bahasa Indonesia, efek suara, subtitle dan render MP4. Bahan demo merupakan aset prosedural orisinal. Semua tahap lokal dapat berjalan tanpa GPU, akun vendor atau biaya API.

**Tonton demo** di `episodes/kentongan_keempat/final/episode.mp4`. *Kentongan Keempat* mengikuti Ratri saat membawa lentera ke gardu desa. Folder episode berisi cerita asli, arahan shot, bible, storyboard, semua stem audio, subtitle, state dan laporan QC.

## Untuk agen penulis

Mulai dari [meja kerja agen](AGENTS.md) dan [contoh treatment](docs/story_room.md). Perintah `brief` membandingkan sudut pandang dengan episode terdahulu, `plan` memakai beat yang ditulis per cerita, dan `learn` menyimpan koreksi dari shot yang sudah ditinjau.

## Mulai dengan satu cerita

Ikuti [instalasi](docs/install.md), lalu jalankan dari root repo.

```bash
python main.py init --name kisah_baru
python main.py auto --episode kisah_baru --story cerita.txt
```

Default produksi 210 detik, potret 9:16 (1080 × 1920), 30 fps. Untuk uji pendek hemat CPU gunakan `--duration 42 --quality low` pada auto. Sumber teks menggunakan UTF-8 dan dapat diawali judul Markdown. File hasil berada pada `episodes/kisah_baru/final/episode.mp4`.

## Kerjakan per tahap

```bash
python main.py doctor
python main.py init --name ronda --template horror_short
python main.py plan --story templates/horror_short/demo.txt --duration 42
python main.py storyboard
python main.py generate-assets
python main.py animate --shot SH004
python main.py preview
python main.py render --quality standard
python main.py validate
python main.py resume
```

Untuk approval, ubah approval_mode menjadi manual setelah init. Berikan `approve script`, `approve storyboard`, dan `approve preview` sesudah meninjau hasil terkait. Preview memakai kualitas low kecuali resolution eksplisit ditentukan. Render mengganti file final setelah QC lolos. Sumber asli, rekaman dan klip berkunci cache tetap tersimpan.

| Bagian | Isi |
|---|---|
| configs, schemas | Pengaturan episode, katalog preset dan kontrak JSON |
| core, providers | Planner, generator lokal, mixer, compositor dan adapter command |
| assets, templates | Aset lintas episode dan empat templat durasi/struktur |
| prompts | Delapan brief peran untuk alur AI |
| references | Analisis contact sheet dan interval shot dengan confidence |
| episodes | Paket kerja independen tiap cerita |
| tests, scripts | Unit test, smoke test CLI serta adapter generation |

## Panduan produksi

- [Konfigurasi, penyutradaraan, format dan pemulihan](docs/workflow.md)
- [Kontrak adapter lokal dan eksternal](docs/providers.md)
- [Kompatibilitas perangkat](docs/hardware.md)
- [Analisis referensi](references/reference_analysis.md)
- [Hasil pengujian](docs/testing.md)
- [Review artistik sebelum publikasi](docs/review.md)

Gunakan `python -m core.library` untuk membangun ulang katalog aset dasar. `python scripts/smoke_test.py` menguji alur CLI dalam proyek temporer tersendiri. Aset global disediakan dalam ZIP. Cache klip intermediate dapat dibangun ulang.
