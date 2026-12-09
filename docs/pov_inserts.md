# POV dan insert: tunjukkan informasi, bukan selingi film dengan close-up

Tidak ada POV wajib. Pakai saat sudut pandang tokoh membuat penonton memahami informasi yang sebelumnya tidak terlihat. Beri tempat dan garis pandang lebih dulu, potong tepat saat informasi dibutuhkan, lalu kembali ke reaksi/ruang atau tahan ketidakpastian jika itu pilihan yang sengaja dibuat. Jangan membuka dengan layar ponsel jika yang perlu dipahami dulu adalah lokasi.

- **POV mata**: penonton membaca ponsel bersama tokoh, mengintip ke balik kusen, atau melihat cahaya jauh dari posisinya. Kamera benar-benar mendarat di koordinat mata tokoh sepanjang lintasan; aktor pemilik mata tidak dipasang di depan lensanya. Arah yaw dan pitch dihitung menuju sasaran tiga dimensi.
- **Insert optik**: waktu, label kunci, tiket atau secarik catatan membutuhkan waktu baca atau sudut yang tidak mungkin ditempati mata tokoh. Kamera boleh ditempatkan sendiri; ini **bukan** POV tokohnya. Selipkan di antara coverage atau reaksi, bukan dibingkai sebagai judul baru.
- **POV tanpa tulisan**: pilih `target: [x,y,z]` untuk arah celah pintu, bekas yang basah, lampu di ujung jalur, bayangan di balik pagar atau sosok di seberang. Tempatkan celah/benda dengan geometri nyata agar foreground benar-benar menghalangi bagian pemandangan yang seharusnya tertutup. Untuk tarikan suspense, sering kali objek samar yang betul-betul ada lebih kuat daripada kartu teks.

## Ponsel di meja (potongan treatment)

```yaml
direction:
  location: authored
  shot_type: point_of_view
  movement: static
  characters: [WIRA]
  kelir:
    perspective:
      world:
        id: pos_jaga
        preset: authored
        evidence:
          - id: ponsel
            kind: phone
            at: [-0.28, 1.19, 6.266]
            size: [0.095, 0.191]
            heading: 180
            pitch: 37
            display:
              time: "00.07"
              title: Pesan baru
              body: Lihat gantungan kunci.
      camera: {fov: 17.8, horizon: 0.425}
      pov:
        viewer: WIRA
        target: ponsel
        intent: Pesan memberi alasan untuk meninggalkan meja.
      actors:
        - {id: WIRA, motion: stand, heading: 0, path: [[0, [-0.28, 5.75]]]}
```

- Ini menambah opsi pada **Kelir perspektif**, tidak mengubah episode lama. Ajukan ID `world.id` yang memang didefinisikan di `worlds.yaml` jika memakai `authored`, atau pakai resep metrik lain. Gunakan identitas dan lokasi benda yang sama pada shot konteks, insert, dan reaksi. YAML anchor seperti di contoh utuh memudahkan pengulangan. Ganti isi ponsel jika ceritanya berubah, tetapi jangan pindahkan benda tanpa alasan.
- `world.evidence` adalah daftar prop fisik. `at`: titik tengah [x,y,z] meter, `size`: lebar/tinggi dalam meter, `heading`: arah muka (+z = 0, -z = 180), `pitch`: kemiringan muka ke atas dalam derajat. Penghalang fisik yang lebih dekat bisa menutupi layar. Sisi belakang tidak menampilkan tulisan. Buat meja/tiang/dudukan nyata untuk prop di ruang; tidak ada simulasi genggaman atau telepon yang otomatis mengikuti tangan. Tulis waktu ponsel sebagai string dengan dua digit jam dan menit. Notifikasi opsional; isi `title` dan `body` bersama-sama jika ada pesan.
- Gunakan `kind: note` untuk label/kertas nyata dengan `display: {title: …, body: …}`; tidak memakai field waktu. Tulisan dari episode, bukan logo/UI aplikasi sungguhan. Teks dilipat berdasarkan lebar dan ditolak jika terlalu padat. Jaga kata-kata sewajarnya, bukan paragraf. Jika ada subtitle, jangan letakkan prop di zona bawah.
- Untuk mata tokoh, `pov.viewer` adalah ID cast di shot dan butuh `actors.path`. Tinggi mata default sekitar 94% tinggi tubuh; ubah dengan `pov.eye` jika orang membungkuk atau duduk. Untuk **insert** gunakan `shot_type: insert`, `pov.mode: insert`, `pov.eye_point: [x,y,z]` dan tanpa `viewer`. Kedua mode perlu satu alasan di `intent`. Subjek lewat `target` ID evidence atau titik dunia. Kamera POV hanya menerima `fov` horizontal dan `horizon` sebagai letak target vertikal dalam frame (mis. 0.425 agar ponsel berada di atas subtitle); sumber mata dan arah tidak bisa ditimpa dengan `position/aim`. Tidak ada shake/roll.
- `review` melaporkan posisi mata, prop/muka yang terbaca, batas proyeksi, dan perkiraan lama baca. Peringatan konteks, ukuran, ruang subtitle dan durasi adalah saran; bukan analisis perhatian penonton ataupun jaminan bebas oklusi. Lihat gambar terdekode, ukur kontras dan urutan petunjuk; tidak wajib memakai POV bila coverage lain lebih jelas.

## Pemeriksaan cepat

```bash
python scripts/pov_example.py --episode pesan_pos
python main.py plan --episode pesan_pos --story episodes/pesan_pos/story.md
python main.py review --episode pesan_pos
python main.py render --episode pesan_pos
python main.py validate --episode pesan_pos
```

*Pesan dari Pos* mengawali dengan ruang jaga tertutup, menampilkan Wira mendekati meja, membuka informasi melalui POV ponsel, kembali ke gerak ke pintu, lalu memperlihatkan label sebagai insert. Cut terakhir membawa penonton kembali ke reaksi dan ruang. Demo memakai efek ambience/langkah, tanpa judul dan tanpa rekaman VO. Untuk narasi asli lihat [sinkronisasi eksternal](narration_sync.md).

Jika kamera berada di dalam, buat [ruang tertutup](interior_enclosure.md) terlebih dulu; bukaan sah hanya pintu/jendela yang dirancang.
