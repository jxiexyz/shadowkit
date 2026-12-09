# Kamera dari depan, samping, dan belakang

Jika mata tokoh atau detail bukti yang mendorong sebuah beat, baca [POV/insert fisik](pov_inserts.md). Tidak perlu memaksakan POV pada scene lain.


Pada set berlapis dan dunia buatan, [look Kelir amber](kelir_amber_look.md) mengikat palet pada cahaya rendah dan siluet; skala dan geometri tetap independen.


Untuk membuat tokoh dan ruang yang bukan preset, pakai [fondasi produksi episode](production_foundation.md).

Pilih sudut karena tindakan: tatap orang yang datang dan apa yang dibawanya; lihat dari samping ketika ia melintasi patok; potong ke belakang ketika ia meninggalkan tempat. Kamera tidak bergoyang atau miring. Pergantian dibuat lewat blocking dan cut, bukan membalik bentuk karakter seenaknya.

`kelir.perspective` adalah mode opt-in pada satu shot **Kelir Malam full-bleed**. Tidak perlu mengubah episode, set, atau rig lama untuk menggunakannya. Pemain, garis jalan, bambu, dan landmark diproyeksikan dari ruang yang sama. Pemain tetap siluet 2D; ini 2.5D, bukan renderer karakter 3D.

## Coba demo

```bash
python scripts/perspective_demo.py --episode ember_demo
python main.py review --episode ember_demo
python main.py render --episode ember_demo
python main.py validate --episode ember_demo
```

*Ember dari Rumpun* memakai satu pemeran dengan ember kanan, tiga sudut di lorong bambu, lalu pindah ke pematang sawah. Ukuran gambar bawaan native 1080 × 1920. Pakai `--small` pada generator hanya untuk uji blocking. Demo memakai efek suara dari kit, tanpa judul, subtitle, atau rekaman suara.

## Satu shot dalam treatment

```yaml
- act: 2
  layout: routine
  line: Ia berjalan mendekat membawa ember.
  direction:
    location: bamboo_grove
    shot_type: wide
    movement: static
    angle: depan, kamera menunggu di ujung jalur
    characters: [DAMAR]
    kelir:
      perspective:
        world: &jalur
          id: rumpun_dekat_sawah
          preset: bamboo_arch
          landmarks:
            - {id: patok, kind: stake, position: [0.92, 4.5]}
        camera:
          position: [0, 0.15]
          aim: [0.10, 10.0]
          eye: 1.62
          horizon: 0.485
          fov: 44
        actors:
          - id: DAMAR
            path: [[0, [0.12, 10.20]], [3.2, [0.12, 6.20]]]
            motion: walk
            ease: linear
            height: 1.68
            view: auto
            bucket: right
```

- Posisi dan arah-kamera (`position`, `aim`), posisi landmark, serta titik `path` memakai **[x,z] dalam meter**. Tanah rata di y=0. `eye` juga dalam meter; `fov` adalah bidang pandang horizontal dalam derajat. `horizon` adalah fraksi tinggi gambar. Kamera dapat dikunci, atau diberi keyframe lokal untuk posisi dan arah; tidak ada roll.
- Ulangi `world: *jalur` pada sudut berikutnya supaya patok tidak berpindah. Di cut kanan atau belakang, ganti posisi kamera dan `aim`, bukan koordinat dunia. Gunakan mark terakhir sebagai mark awal shot berikutnya. Review menandai lompatan mark, perubahan landmark, dan perpindahan tangan pada lokasi yang sama. Untuk lompatan yang sengaja dibuat, isi `cut_reason`.
- `heading` opsional dalam derajat: 0 menuju +Z, 90 menuju +X, 180 menuju −Z. Tanpa `heading`, arah diambil dari lintasan; pemain diam perlu arah eksplisit. `view: auto` memilih front/profile/rear dari posisi nyata kamera vs arah pemain pada satu waktu referensi, lalu menahannya selama shot. `view_at` menggeser waktu referensi; atau tulis `view: front|profile|rear` bila sutradara punya alasan. Geometri tanah tetap nyata meski bentuk siluet dipilih secara eksplisit. Untuk perubahan depan menjadi belakang, potong ke sudut baru; tidak ada morph otomatis.
- `motion: stand|walk|run` menggerakkan fase kaki berdasarkan jarak, bukan sekadar jumlah frame. Kaki yang menapak memegang mark di dunia sampai fase ayun; kamera dan jarak membuat langkah memendek dalam proyeksi depan/belakang. Bawa `phase_m` ke shot berikutnya (tambahkan meter yang sudah ditempuh) agar irama kaki nyambung. `bucket: left|right` berarti tangan anatomis, bukan sisi layar.
- Set awal: `bamboo_arch` untuk lorong bambu, `causeway` untuk pematang; parameter ada di `configs/perspective_sets.yaml`. Untuk kebun buah, perumahan, dan kota, pakai [resep latar berlapis](environment_worlds.md), termasuk pilihan dari kutipan narasi. Landmark memakai `stake` atau `lantern`. `review` mencatat view yang sebenarnya, posisi pijakan dan tinggi siluet dalam bingkai, dan kedalaman sampel.

Mode ini belum menyimulasikan permukaan bertingkat, tumbukan, bayangan 3D, atau muka. Aksesori terikat yang didukung di sini adalah **ember**. Pintu dengan IK gagang tetap ditangani oleh Kelir staging lama. Uji shot sungguhan: jaga jarak dari kamera, gunakan patok/garis tanah untuk orientasi, dan pilih cut yang meneruskan tindakan.
