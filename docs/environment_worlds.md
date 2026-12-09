# Latar yang terbaca sebagai tempat

Pada set berlapis dan dunia buatan, [look Kelir amber](kelir_amber_look.md) mengikat palet pada cahaya rendah dan siluet; skala dan geometri tetap independen.


Untuk membuat tokoh dan ruang yang bukan preset, pakai [fondasi produksi episode](production_foundation.md).

Gambar kebun perlu jalur tanah, barisan tanam, pohon dengan bentuk berbeda, tanaman bawah, dan lapisan pepohonan di kejauhan. Gang perumahan memakai kavling, banyak rumah dengan atap berbeda, pagar, jalan masuk, pohon halaman, dan lampu gang. Jalan kota butuh skala berbeda: pertokoan, gedung bertingkat yang mundur ke kejauhan, trotoar dan kerb, tiang, zebra cross, dan lampu lalu lintas.

Ketiganya memakai [kamera perspektif Kelir Malam](perspective_staging.md). Objek punya posisi dan ukuran dalam meter. Tanah, pagar, batang, dan gedung tidak dipindahkan ketika lensa pindah. Pohon dekat melintas lebih cepat daripada barisan belakang; pagar dan elemen depan bisa menutup tokoh. Warna material makin mendekati kabut pada jarak lebih jauh. Tanpa frame hitam, roll, judul otomatis, atau pembuatan suara.

| Yang disebut | `location` | `world.preset` | Bukti paling jelas di gambar |
| --- | --- | --- | --- |
| kebun / kebun buah | `garden` | `orchard` | jalan tanah, parit, baris pohon bulat/ramping/pisang, semak |
| kebun bambu / rumpun bambu | `bamboo_grove` | `bamboo_arch` | lorong batang bambu, bukan kebun buah |
| sawah / pematang | `footpath` | `causeway` | petak sawah di sisi pematang |
| perumahan / permukiman | `residential` | `housing_lane` | atap pelana/limas/miring/datar, pagar, akses rumah, lampu dan tanaman |
| jalan kota / pusat kota | `city` | `city_street` | trotoar, pertokoan, massa gedung berlainan tinggi, zebra cross dan sinyal |

## Pakai pada episode sendiri

```yaml
- act: 0
  layout: routine
  line: Dari ujung gang perumahan itu, terlihat cahaya di sela-sela rumah.
  direction:
    location: residential
    shot_type: establishing
    movement: static
    angle: jauh, membingkai atap dan pagar sebelum orang masuk
    characters: []
    kelir:
      perspective:
        world:
          id: gang_blok_c
          preset: auto
          quote: "gang perumahan"
          seed: 194
          density: 1.1
          haze: 1.05
          palette: neighborhood_dusk
        camera:
          position: [0.5, -1.8]
          aim: [0, 13]
          eye: 2.4
          horizon: 0.43
          fov: 58
        actors: []
```

- `preset: auto` menggunakan potongan **persis** dari narasi shot itu; tidak menebak dari seluruh cerita. Frasa lebih spesifik menang atas kata yang tercakup (mis. `kebun bambu` bukan `kebun`), tetapi dua tempat terpisah di satu kutipan tetap ambigu. Pilih kutipan lebih tepat atau tentukan preset sendiri. Kalau lokasi atau bukti memang sengaja berlawanan, isi `override_reason` dan jelaskan maksudnya. Jangan sebut gedung lalu pasang rumah desa generik.
- `residential` dan `city` adalah ID tambahan yang butuh shot Kelir perspektif yang ditulis. `garden`, `bamboo_grove`, `footpath`, ID lama dan episode lama tidak dialihkan otomatis ke resep ini. Kamera dan tindakannya tetap keputusan sutradara; `world.preset` hanya menentukan ruang, bukan menyimpulkan aksi atau sudut dari kalimat.
- Gunakan nama `world.id`, resep, dan pilihan dekor yang sama saat memotong ke kamera lain dalam ruang sama. `seed` membuat varian yang tetap antar-frame dan antar-shot. `density` (0.60–1.40) mengubah jarak antar pohon/kavling dan jumlah tanaman bawah; batas ukuran kavling tetap menjaga ruang antarrumah. `haze` (0.55–1.70) mengubah kekuatan jatuhnya warna terhadap jarak. `palette`: `orchard_dusk`, `neighborhood_dusk`, `urban_blue_hour`; kontrol ini berlaku untuk tiga resep baru.
- Untuk blocking, mulai dari jalan tengah (`x=0`), pagar/kerb di tepi, dan landmark di koordinat tetap. Ukur `path_half_width` dari resep. Saat tokoh menampakkan diri, pilih komposisi yang berbeda, pertahankan landmark dan arah perjalanan, dan lihat setengah akhir shot untuk memastikan kaki/siluet tidak tenggelam di balik objek. Buat gerak pelan dengan key pada `position` / `aim` bila perlu parallax, atau tahan kamera. `movement: static` pada contoh bukan pengunci kamera perspektif; yang dimuat renderer adalah key metrik.
- `review` melaporkan preset aktual, kutipan, kontrol efektif, jumlah fitur yang dibangun, tinggi siluet dan posisi di frame; jumlah fitur bukan jumlah yang terlihat dari satu sudut. Cek frame awal/tengah/akhir, posisi tokoh, dan tempat mana yang langsung terbaca. Review mengingatkan bila dekor atau landmark pada nama dunia yang sama berubah antar-cut.

## Tambahkan variasi lokasi

`configs/perspective_sets.yaml` mengatur lebar jalan, kedalaman kabut, rentang stasiun, palet, dan bukti kata. Untuk kebun, salin resep `orchard` dengan ID unik lalu atur jumlah baris, jarak tanam, dan campuran pohon `round`, `column`, `banana` serta tinggi tiap jenis. Untuk perumahan/kota, atur jarak, muka, kedalaman, setback, tinggi bangunan, dan campuran atap `gable`, `hip`, `shed`, `flat`. Jika ada kata yang sama pada dua resep, pilih ID eksplisit atau gunakan frasa yang lebih spesifik. Lokasi dengan bentuk baru (contoh pelabuhan) perlu generator geometri baru, bukan sekadar kata kunci atau mengganti palet.

Ini 2.5D bergaya siluet, bukan pemeta dunia nyata, simulasi cuaca, atau mesin tabrakan. Sorting kedalaman adalah aproksimasi per bidang; jaga kamera di jalur dan jangan letakkan aktor di dalam dinding/pohon. Lampu memberi aksen material dan kolam cahaya sederhana, bukan ray tracing.

```bash
python scripts/environment_demo.py --episode tiga_jalan_pulang
python main.py review --episode tiga_jalan_pulang
python main.py render --episode tiga_jalan_pulang
python main.py validate --episode tiga_jalan_pulang
```

*Tiga Jalan Pulang* memakai dua pandangan per lokasi, dengan establishing sebelum pemeran dan efek latar tanpa VO. Narasinya tetap tulisan. Hasil bawaan native 1080 × 1920; `--small` hanya untuk draf.
