# Layar kelir 2D: mode bayang kertas

Gunakan `kelir.screen` bila referensi meminta bayang kertas di layar datar, bukan kamera yang berjalan masuk ke dunia perspektif. Ini **opsional per shot** dan tetap memakai **Kelir Malam, 9:16 native penuh**. Set perspektif lama, kendaraan, cuaca, subtitle biasa, serta judul merah opsional tidak berubah. Mode ini tidak membuat suara atau memakai gambar referensi dengan sendirinya.

Ini pilihan visual, bukan resep cerita tunggal: siluet tetap gelap, properti, rumah, tanaman dan postur dibaca lewat kontur; cahaya menyebar di bidang, bukan satu sorot 3D tajam. Kaki mengikuti satu garis panggung. Guratan kertas halus dan tetap pada layar, sedangkan properti, partikel, cahaya dan pose berubah jika diberi motif. Bagian bawah tetap memiliki gradasi penuh, bukan batang hitam; caption kecil berada sekitar 74% tinggi gambar.

## Pakai dari `treatment.yaml`

```yaml
direction:
  location: porch
  shot_type: wide
  movement: static
  characters: [RINA]
  kelir:
    screen:
      view: side
      grade: room
      floor: 0.632
      metre: 0.098
      texture: 0.75
      forms:
        - id: door
          kind: polygon
          layer: set
          ink: 0.83
          points: [[0.69, 0.426], [0.87, 0.426], [0.87, 0.632], [0.69, 0.632]]
        - id: light-line
          kind: line
          layer: fore
          ink: 0.60
          width: 0.002
          points: [[0.695, 0.426], [0.695, 0.632]]
      actors:
        - id: RINA
          pose: walk
          view: profile
          height: 1.60
          x: [[0, 0.14], [1.5, 0.38], [2.8, 0.56]]
```

- Pilih `grade: lamp|ember|daybreak|room` dari `configs/shadow_screen.yaml`. `light` menerima skalar atau keyframe waktu lokal berurutan. `texture`, `falloff` dan `dust` mengatur bahan/gelap tepi/partikel tanpa menggoyangkan gambar.
- Titik `[x,y]` adalah pecahan lebar/tinggi layar. `floor` umumnya .62–.64. `metre` ialah satu meter sebagai pecahan tinggi layar: di atas, pintu (.632−.426)/.098 ≈ 2,10 m dan Rina 1,60 m. Gunakan .081 untuk wide biasa, .064 untuk sosok lebih jauh, atau sekitar .10 untuk ruang yang lebih dekat. Jangan mengecilkan satu tokoh untuk menutupi salah ukuran set.
- Bentuk `polygon`, `line`, dan `ellipse` masuk `distance`, `set`, atau `fore`. Goresan pekat: `ink` mendekati 1; lapisan jauh/permukaan: nilai lebih ringan. Pakai `opacity`, `shift`, atau `angle` (derajat; relatif terhadap `pivot`) untuk gerak per objek. Pakai titik dan pivot konsisten untuk bagian yang harus bergerak bersama. Tidak ada foto tekstur wajib.
- Aktor manusia dari `cast.yaml`: `height` per shot atau `design.height_m`, `view: profile|front|rear`; `pose` adalah aksi rig yang sudah didukung. Perpindahan `x` menggerakkan siklus langkah. `arrange` opsional untuk beda garis kaki kecil, bukan perspektif paksa. Record satu `id` untuk tiap tokoh pada `characters`.
- `view: overhead` hanya untuk insert benda yang ditata dari atas, bukan memutar ikon manusia/camera 90°. Untuk geometri 3D semu, POV kamera, makhluk, dan kendaraan, potong ke shot lain dengan `kelir.perspective`. Mode tidak dicampur dalam shot yang sama.
- Gunakan locked shot bila aksi atau cahaya sudah memberi perubahan. `movement: pan|track` dengan keyframe `pan` opsional hanya menggeser bidang secara disengaja, tanpa roll/shake. Tidak ada parallax otomatis pada mode ini.
- Caption burn-in mengikuti timing yang sama dan dilukis secara kecil, krem tanpa kotak di 0,738 layar. Cue yang secara eksplisit ditata `top` tetap di atas. SRT/VTT/ASS tetap memakai format dan zona standar: posisi band yang tampak di demo adalah gaya burn-in, bukan aturan posisi untuk tiap pemutar eksternal.

## Logika visual: benda harus bekerja di ruangnya

Untuk jembatan samping, pakai `crossing`, bukan hanya garis/pagar di area datar. Satu ukuran dipakai untuk menggambar tepi kanal, pendekat kiri/kanan, dek, penyangga, gerak air, dan ketinggian kaki. Pagar depan benar-benar berada di depan siluet. Tidak harus menambah gambar jembatan lagi di `forms`.

```yaml
crossing:
  id: jembatan_hilir
  banks: [0.21, 0.79]
  deck: 0.527
  landing: 0.555
  waterline: 0.650
  approach: 0.19
  state: flow
  velocity: 0.49
```

- `deck`, `landing`, dan `waterline` adalah posisi y dari atas. `banks` membatasi bentang dan `approach` adalah panjang pendekatan di tiap tepi, dalam pecahan lebar. Jaga celah vertikal yang cukup dan pendekatan yang menyambung. `flow` menerima kecepatan bertanda; `still`/ `dry` harus memakai 0. Pada `dry`, garis air diganti tekstur dasar kering. Frame yang berurutan menggunakan jam episode yang sama. Pertahankan `id` untuk tempat yang sama; `review` menandai perubahan geometri/aliran yang tidak diberi `reason`.
- Untuk isyarat ke benda, `pose: point`, `view: profile` + `point_at: ID_BENTUK` memakai posisi aktual bentuk yang digambar. Pakai bentuk kecil yang benar-benar menjadi sasaran. Mode ini mengarahkan gesture; bukan sistem kontak penuh atau pemahaman isi cerita otomatis.

**Sebelum rilis, putar dan cek per shot:** (1) benda utama langsung terbaca tanpa baca caption; (2) kaki, pegangan, tali dan benda lain benar-benar menyentuh/menggantung pada sesuatu; (3) ruang punya jalur masuk dan keluar yang masuk akal, termasuk orientasi setelah cut; (4) air, lampu atau benda bergerak jika ada penyebab, dengan fase dan arah yang masuk akal; (5) aktor melihat atau menunjuk objek yang dimaksud, dan objek itu dapat dikenali pada insert. Review otomatis hanya memeriksa data yang dinyatakan, bukan menggantikan mata editor.

## Coba original demo

```sh
python scripts/shadow_screen_example.py --episode kunci_screen
python main.py plan --episode kunci_screen --story episodes/kunci_screen/story.md
python main.py review --episode kunci_screen
python main.py render --episode kunci_screen
python main.py validate --episode kunci_screen
```

`cinematic_review.json` mencatat garis tanah, tinggi relatif, mark aktor dan gerak bidang. Lihat set, kayuhan/langkah, tikungan isi frame, serta kontras caption dari preview yang sudah didekode. Bandingkan mood dan bentuk dengan referensi, **bukan** merek, video, dialog, suara, atau struktur cerita orang lain. Logo dan watermark referensi tidak disalin. Model ini merekonstruksi bahasa visual, bukan proses produksi dari pembuat referensi.
