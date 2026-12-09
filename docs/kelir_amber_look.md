# Kelir Malam: siluet gelap, bukan latar warna-warni

Arah visualnya: cahaya amber rendah dari belakang, bagian atas dan tepi tenggelam perlahan ke coklat gelap, kabut lembut dekat tanah, dan orang terbaca sebagai siluet bersih. Ruang boleh kaya, tapi tidak semua benda berhak mendapat kontras yang sama. Gunakan bentuk lokasinya: batang dan baris tanam untuk kebun, atap dan pagar untuk gang, trotoar serta massa gedung untuk kota. Jangan mengganti semuanya menjadi lorong bambu.

## Yang betul-betul berubah di renderer

- Kebun, perumahan, kota, dan `world.preset: authored` memakai `amber_shadow` secara default. Nilai material tetap berbeda, tetapi hijau, ungu, biru, atau warna cat lain tidak lagi menjadi blok jenuh yang bersaing dengan aksi. Material `light` dibatasi menjadi aksen kecil seperti kepala lampu atau jendela. Rig memakai tinta #170F0A sebelum kabut dan falloff. Ember mendapat satu aksen logam yang diredupkan.
- Cahaya belakang, lapisan udara dekat tanah, dan penurunan cahaya ke tepi dihasilkan saat merender. Tidak ada bitmap frame, grain baru, matte, crop, guncangan, atau blur yang menyamarkan masalah. Kamera, pergerakan kaki, oklusi dan geometri/ID set tidak diganti oleh look.
- Bambu dan pematang perspektif yang sudah disetujui dan stage Kelir lama tidak berganti warna hanya karena upgrade ini. Shot bambu/pematang baru boleh memilih look ini dengan menulis `look: {}`. Tidak ada migrasi episode, aset, ataupun suara.

## Arahkan per shot, secukupnya

```yaml
kelir:
  perspective:
    world: {id: tepi_sungai, preset: authored}
    camera: {position: [0, 0], aim: [0, 12]}
    look:
      backlight: 1.0
      haze: 1.04
      falloff: 0.64
      detail: 0.71
      accent: 0.82
      key: [0.4, 0.2, 17]
```

| Kontrol | Efek |
| --- | --- |
| `backlight` 0.70–1.18 | Kekuatan cahaya amber belakang |
| `haze` 0.32–1.38 | Tabir warna di kejauhan dan kabut rendah |
| `falloff` 0.34–0.80 | Peredupan lembut menuju pinggir, tidak mengubah framing |
| `detail` 0.42–1.12 | Selisih terang material, bukan jumlah benda |
| `accent` 0.62–1.06 | Terang aksen lampu dan jendela, bukan cahaya umum |
| `key: [x,y,z]` | Arah sumber amber dari satu titik dunia dalam meter, ikut proyeksi saat kamera bergerak. Tanpa key, sumbernya berupa cahaya belakang difus dekat horizon. |

Set bawaan ada di `configs/kelir_look.yaml`. Nilai warna dunia, termasuk terang `sky`, `glow`, dan `mist`, tetap jadi bahan yang bisa diarahkan dalam rentang lembut; grade ini memberi hasil akhir Kelir yang hangat dan low-key. Look ini bukan simulasi bayangan atau volumetrik 3D. Untuk produksi: coba awal/tengah/akhir shot di layar ponsel. Jika sosok melebur dengan latar, pindahkan posisi siluet/arah sumber, kurangi fokus pada properti dekat, atau beri udara terang di belakang tubuh. Jangan langsung menaikkan saturasi, menyamakan semua permukaan terang, atau membesarkan karakter. Periksa gerak pada MP4 akhir, bukan dari storyboard saja.
