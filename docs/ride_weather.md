# Kendaraan dan cuaca Kelir Malam

Dua modul opsional untuk Kelir perspektif. Buka dengan ruang atau kondisi yang perlu diketahui penonton, bukan dengan efek yang dipaksakan. Kamera boleh diam atau mengikuti lintasan yang sudah ditulis. Tidak ada shake, matte, judul otomatis, atau VO yang dibuat.

## Sepeda dan motor kecil

Isi `kelir.perspective.vehicles` di treatment/direction seperti berikut:

```yaml
characters: [MIRA]
kelir:
  perspective:
    world: {preset: orchard, id: jalur_mangga}
    camera: {position: [0.88, -0.89], aim: [-0.05, 7.10], fov: 48}
    vehicles:
      - id: SEPEDA
        kind: bicycle
        rider: MIRA
        ends: [roll, roll]
        path: [[0, [-0.37, 9.50]], [1.08, [-0.27, 7.48]], [2.60, [0.10, 4.40]]]
```

- `kind: bicycle` atau `motorbike`. `rider` opsional, tetapi jika ada, harus ID manusia dalam cast shot; jangan tulis ID itu dua kali dalam `actors`. Rig sepeda lama di stage datar tetap ada.
- `path` adalah posisi **poros belakang** [x,z] dalam meter, dengan waktu lokal shot mulai dari 0. Tikungan dari path halus mengarahkan roda depan; roda belakang tetap sejajar lintasan. Mesin menghitung jarak tiap poros, sudut putar = jarak/radius. Jari-jari dan tanda kecil velg mengikuti putaran. `ends` berisi pasangan `ease` dan/atau `roll`, default keduanya ease. Isi `roll` jika kendaraan masih melaju di cut, dan letakkan key terakhir pada batas cut. Kendaraan diam butuh `heading` derajat (0 ke +z, 90 ke +x).
- Pakai ID kendaraan, resep dunia, pengendara, dan mark akhir→awal yang sama untuk cut lanjutan. Odometer roda depan/belakang dibawa otomatis saat ground mark tersambung. Jika perlu, `phase_m` dan `front_phase_m` menimpa odometer awal. Ini tidak otomatis menciptakan frame naik/turun kendaraan. Periksa apakah arah layar berubah karena sudut baru atau karena rute salah.
- `dimensions` boleh mengganti angka resep di `configs/vehicle_rigs.yaml`: `wheel_radius`, `wheelbase`, `saddle_height`, `saddle_forward`, `bar_height`, `bar_forward`, dan `bar_width`, semua dalam meter. `wheel_radius` mencakup karet ban, dari poros ke jalan, bukan hanya velg. `headlamp: false` mematikan aksen lampu kecil motor. Tidak ada merek/teks. Ganti komposisi atau dimensi, jangan membesarkan seluruh frame untuk membaca kendaraan.
- Pinggul menempati sadel, kedua pergelangan mengikuti setang, kaki sepeda menempel ke pedal berputar, kaki motor ke footrest. Sambungan dua ruas menolak jangkauan yang tak masuk akal. Ini rig kendaraan parametrik, bukan generator rig dari desain motor apa saja, model muka, suspensi/collision, permukaan miring, atau animasi mount/dismount. Bentuk tubuh, kiprah rambut dasar dan warna manusia tetap berpijak pada siluet; detail rig pakaian jalan tidak semuanya dipindahkan menjadi pose berkendara.
- Kamera depan/samping/belakang memproyeksikan rig yang sama. Jika perlu POV pengendara, potong ke posisi mata aktor diam yang memang jadi beat berikutnya; mode mata dari sadel bukan bagian pembaruan ini.

## Skala manusia, kendaraan, dan rumah

Satu bidang tanah, satu kamera, semua ukuran pakai meter. Isi `design.height_m` di `cast.yaml`, bukan lewat zoom. Jangan mengecilkan orang karena pembanding rumahnya jauh. Mulai dari angka desain, misalnya orang dewasa 1,65–1,75 m, sepeda roda luar 0,67 m, motor kecil 0,54 m, pintu rumah sekitar 2,1 m, dan tepi atap sekitar 3 m. Itu contoh blocking, bukan standard bangunan atau batas mutlak.

1. Untuk shot lebar, pilih pintu/teras yang bersebelahan dan dekat pada **kedalaman optik** yang sama dengan pengendara. Biarkan sisi kusen, tepi atap, dan garis jalan membentuk satu ruang. Jika objek bertumpuk tetapi beda jaraknya jauh, geser kamera atau patok lintasan; jangan ubah tinggi karakter atau radius roda.
2. Jalankan `python main.py review --episode NAMA`. Di `cinematic_review.json`, periksa `perspective.metric_scale`: sampel mencatat garis tinggi model, diameter ban luar, kedalaman, dan pembanding dekat/jauh bila ada. Persentase tinggi layar berguna untuk framing, bukan ukuran fisik. `metric_scale` memperingatkan dominasi subjek depan atas pintu jauh pada shot lebar, ukuran referensi yang tidak biasa, atau subjek lebar yang terlalu memenuhi frame. Close-up yang memang dimotivasi cerita tidak dipaksa menjadi wide. Tulis `kelir.perspective.scale_reason: "alasan artistik ..."` untuk skala sengaja ganjil; pengukuran tetap dicatat.
3. Resep `housing_lane` mengekspor pembanding dari panel pintu/tepi atap yang benar-benar digambar. Di dunia orisinal, beri `scale_kind: doorway` atau `scale_kind: eave` pada objek `kind: surface`: gunakan empat sudut bidang tegak, dengan dasar dan puncak mendatar. Urutan titik menghadap kamera yang dimaksud. Ukuran, posisi, dan arah ikut transformasi bila panel berada dalam modul. Tag ini **tidak** menciptakan pintu/eave atau mengganti pencahayaan. Pembanding di laporan adalah proyeksi geometri, bukan analisis kontras/occlusion final; cek render untuk memastikan kusen tidak ternyata tertutup daun/pagar.

Contoh muka pintu di dunia authored (sisi tampak dari arah z yang lebih kecil):

```yaml
- id: pintu_teras
  kind: surface
  scale_kind: doorway
  material: metal
  points: [[1.42, 0.00, 8.20], [0.52, 0.00, 8.20], [0.52, 2.10, 8.20], [1.42, 2.10, 8.20]]
```

## Cuaca, kabut, dan practical light

```yaml
kelir:
  perspective:
    world: {preset: housing_lane, id: gang_cengkeh}
    camera: {position: [0.26, -0.64], aim: [0.18, 12.65], eye: 2.18}
    weather:
      id: hujan_gang
      seed: 721
      wind: {direction: 47, strength: [[0, 0.30], [1.7, 0.85]]}
      rain: {density: 0.78}
      fog: {density: 0.63, drift: 0.86, height: 0.65}
      flash: [{at: 0.49, duration: 0.61, strength: 0.62, bolt: [0.78, 25.4]}]
      practicals:
        - id: teras
          at: [[0, [2.7, 2.18, 9.55]], [2.7, [2.4, 2.18, 10.21]]]
          kelvin: [[0, 2550], [2.7, 3090]]
          intensity: [[0, 0.37], [1.26, 0.86], [2.7, 0.70]]
          radius: 3.5
```

Angka tetap atau key waktu `[[0, nilai], …]`, meningkat dan di dalam durasi shot. Buat satu hal penting terlihat dulu: misalnya koridor pohon bergerak sebelum ban terlihat. Hindari lampu, kilat, hujan dan kabut semuanya maksimum bersamaan.

- **Angin**: `strength` 0–1, `direction` derajat. Akar pohon metrik tetap; bagian yang semakin tinggi semakin terdorong oleh angin/gust yang konsisten. Berlaku untuk modul `tree` authored dan pohon resep berlapis, bukan otomatis untuk bentuk/poligon yang tidak ditandai pohon. Bambunya pada renderer lama tidak berubah.
- **Hujan**: `density` 0–1. Tetes punya posisi dan kedalaman, miring karena angin, dan dapat tertutup depan set/tokoh. Tidak sekadar garis layar, dan bukan simulasi pantulan, basah, atau percikan. Bila perlu, tambahkan bidang jalan basah sendiri.
- **Kabut**: `density` 0–0.85, `drift` 0–2.25 m/detik, `height` 0.19–1.8 m. Lapis kabut rendah dan transparan lewat depan/belakang sesuai kedalamannya. Posisi mengikuti waktu; frame yang dicari acak tetap sama. Ulangi dunia, `weather.id` dan seed agar fase angin/kabut menyambung antar-cut. Cocokkan nilai akhir→awal bila badai yang sama berlanjut.
- **Practical**: paling banyak empat sumber. `at` posisi [x,y,z] meter berlanjut, `intensity` 0–1, `kelvin` 1900–5800, `radius` 0.6–7 m. Sumber bisa berpindah atau meredup; mewarnai bidang sekitar dan membuat halo kecil yang punya kedalaman. Ini bukan ray tracing; jangan berharap bayangan baru yang akurat. Material dasar tetap Kelir hangat. Cahaya kecil bisa diarahkan di ruangan tertutup; hujan/kabut/kilat ini jalur eksterior.
- **Kilat**: `at` detik shot, `duration` 0.34–1.04 s, `strength` 0.08–0.74. Ini satu denyut yang naik dan meluruh lunak; jarak antardenyut minimal 1.35 s setelah yang sebelumnya selesai, termasuk di cut. `bolt: [x,z]` opsional membuat jejak jauh di langit. Jika latar masih tidak terbaca, terangkan sedikit benda yang perlu dilihat, bukan membuat layar memutih. Tidak ada strobe atau suara otomatis.

## Coba bukti pendek

```bash
python scripts/ride_weather_example.py --episode sebelum_hujan_besar
python main.py plan --episode sebelum_hujan_besar --story episodes/sebelum_hujan_besar/story.md
python main.py review --episode sebelum_hujan_besar
python main.py render --episode sebelum_hujan_besar
python main.py validate --episode sebelum_hujan_besar
```

*Sebelum Hujan Besar* memakai sepeda di kebun, motor kecil di perumahan, angin pada pohon, hujan miring, kabut dekat tanah, satu kilat dan lampu teras yang berubah. `review` melaporkan metre, roda/sadel, nilai cuaca pada sampel termasuk puncak kilat. Periksa gambar dan nonton gerak pada ukuran asli. Narasi dalam demo berupa naskah; audio hanya klip ambience yang dipakai ulang, tanpa rekaman suara atau efek mesin yang disimulasikan.
