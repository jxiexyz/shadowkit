# Ruangan tertutup untuk kamera Kelir

Atap, tiang dan panel pintu saja belum membuat ruangan. Jika posisi kamera memang di dalam, deklarasikan `setting: interior` dan `enclosure` pada satu dunia di `worlds.yaml`. Dunia memakai dinding, lantai, dan plafon yang bertemu di koordinat yang sama. Langit/cahaya halaman hanya terlihat lewat bukaan yang benar-benar ditulis. Tidak ada cutaway otomatis.

```yaml
worlds:
  ruang_jaga:
    name: Ruang jaga tertutup
    setting: interior
    enclosure:
      bounds: [[-2.8, -1.8], [2.8, 12.4]]
      height: 3.1
      wall: wall
      floor: path
      ceiling: roof
      frame: wood
      openings:
        - {id: halaman, side: far, kind: door, center: -0.36, width: 1.05, height: 2.18}
        - {id: jendela, side: right, kind: window, center: 6.01, width: 1.29, sill: 1.34, height: 0.78}
    objects:
      - {id: meja, kind: box, at: [0, 6], size: [0.9, 1.02, 0.56], material: wood}
```

- Batas [x,z] adalah dalam meter. `near/far` adalah dinding z min/maks (pusat bukaan memakai **x**); `left/right` adalah dinding x min/maks (pusat bukaan memakai **z**). Pintu dimulai di y=0. Jendela memiliki `sill` di atas lantai. Bukaan yang bertabrakan atau menyentuh sudut/plafon ditolak. Jika tidak menulis bukaan, ruang tertutup penuh.
- Taruh dekor, prop dan jalur aktor di dalam bounds. Lensa dan mata POV harus setidaknya 0.13 m di dalam dinding dan plafon; jalur yang keluar ditolak di plan atau saat kamera bergerak. Jangan mewarisi base outdoor untuk ruang tertutup. Untuk shot luar, gunakan dunia luar terpisah, bukan menghapus sisi ruang otomatis.
- Ini shell metrik untuk pengambilan gambar **dari dalam**, bukan simulasi pelacakan cahaya, dinding luar atau portal antar-ruang. Bagian dalam dan bukaan dirender dengan look amber yang sama. Jalur lama dan dunia luar tanpa enclosure tidak berubah.
- `review` menyebut bukaan yang memang ada dan mengukur bagian gate yang mendapat jalur ke luar dari proyeksi bukaan tiap sampel. Jika ingin membuktikan posisi kamera, render sudut depan, sisi, POV, dan insert. Rekreasi [Pesan dari Pos](pov_inserts.md) memakai ruang ini; lampu/jendela memberi cahaya lokal dan meja, ponsel, kertas tetap memiliki posisi yang sama.
