# Dari gagasan ke episode

Misalnya seorang perempuan mendengar ibunya memanggil dari dapur, padahal ia sedang menggenggam tangan ibunya. Ada dua titik dengar yang layak dicoba. Ikuti perempuan itu dan biarkan suara datang dari luar frame. Atau mulai dari tangan yang saling menggenggam, lalu dengarkan panggilan bersama penonton. Pilihan itu mengubah informasi yang sudah diketahui penonton ketika panggilan pertama terdengar.

## Mulai
```bash
python main.py init --name suara_dapur
python main.py brief --episode suara_dapur --story cerita.txt
```
Brief menimbang bukti kata dalam cerita, pilihan pembuka dari hingga 12 episode lokal yang sudah mempunyai shots.json, serta koreksi pembuka dari review sebelumnya. Angka score adalah hitungan sederhana. Kandidat dengan framing yang diminta dihindari ditempatkan sesudah kandidat lain. Brief menyimpan riwayat saat dibuat supaya replan tetap stabil. Gunakan `brief --refresh` dengan episode dan cerita yang sama untuk mengambil feedback baru.

## Tulis treatment
Tambahkan `--draft` saat menjalankan brief untuk membuat episodes/suara_dapur/treatment.yaml dengan source_hash dan beat awal yang dapat diedit. Jika menulis berkas sendiri, salin source_hash dari brief. Tulis jumlah beat, urutan, kalimat, dialog dan shot sesuai ide. Contoh cuplikan lengkap untuk dua beat:

```yaml
source_hash: "salin source_hash dari creative_brief.json"
intent: Penonton melihat ibu dan anak bersama sebelum mendengar panggilan.
beats:
  - act: 2
    layout: routine
    line: Tangan ibu masih di tanganku.
    direction:
      location: ruang_tamu
      shot_type: insert
      movement: static
  - act: 4
    layout: reaction
    line: Dari dapur terdengar suara ibu.
    dialogue: Kemari sebentar.
    direction:
      shot_type: profile
      sound: bisik
      action: look_back
```
Layout yang tersedia ialah omen, title, routine, encounter, reaction, empty, aftermath dan end. Gunakan kembali layout pada posisi mana pun. Act (0–7) memberi label babak. Untuk memberi satu beat waktu tahan lebih panjang, isi weight positif. Dua beat berbobot 3 dan 1 mendapat kira-kira tiga perempat dan seperempat durasi total, dibulatkan ke frame. Field direction mengikuti schemas/treatment.schema.json. Gerak rig dan jumlah karakter mengikuti kemampuan aset. Tambahkan aset atau plate jika detail yang diperlukan belum tersedia. Untuk cerita kesaksian, pastikan dialog tambahan mendapat dasar dari sumber.

```bash
python main.py plan --episode suara_dapur --story cerita.txt
python main.py storyboard --episode suara_dapur
python main.py learn --episode suara_dapur --shot SH001 --lesson "Pada still pertama, profil ibu menutup tangan anak. Coba insert tangan sebelum profil."
```
Tinjau story_comparison.json untuk pembuka, urutan layout, dan kalimat penutup yang sama persis. Kesamaan bisa disengaja. Periksa sendiri kemiripan makna atau twist. Data itu berada di workspace lokal. Commit lessons.json yang memang ingin dibagi ke agen lain. Flag --avoid-opening pada learn membuat planner menurunkan prioritas framing pembuka itu pada brief baru. Teks lesson diteruskan ke brief untuk dibaca agen.

Tanpa treatment, planner lokal mempertahankan kalimat sumber dan menyusun framing menurut petunjuk cerita. Untuk mengembangkan premis pendek menjadi naskah panjang, agen menulis beat baru dalam treatment. Treatment yang valid didahulukan atas draft provider dan draft lokal. Perubahan pada teks input memerlukan pemeriksaan source_hash. direction.json tetap memiliki prioritas akhir untuk shot tertentu. Demo Kentongan Keempat menyertakan treatment untuk mereproduksi struktur aslinya.

## Asal pendekatan
Pemisahan mesin dari arahan shot per cerita, kajian still, dan pencatatan koreksi terinspirasi oleh kit/example/soldier/story.js, RULEBOOK.md, dan docs/05_LESSONS_AND_FEEDBACK.md dari [ricksclips-style-kit, revisi 9bad86a](https://github.com/Xbruza/ricksclips-style-kit/tree/9bad86a). Implementasi di sini memakai rig, renderer dan tempo horor Shadowkit.
