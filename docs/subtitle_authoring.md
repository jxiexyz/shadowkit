# Subtitle portrait: waktunya bisa diatur tanpa VO

Tanpa `subtitles.yaml`, jalur subtitle lama tetap menggunakan cue audio. Untuk subtitle produksi, tulis `subtitles.yaml` di folder episode. Track ini tidak membuat audio, tidak menggeser rekaman, dan tidak mengganti cue gerak atau SFX. Opsi ini memakai Kelir full-bleed.

```yaml
source: authored
zone: auto
overflow: error
cues:
  - {shot: SH003, start: 0.16, end: 2.64, text: Kain kafan bertali meloncat dari balik ambang.}
  - {shot: SH004, start: 0.24, end: 2.07, text: Ketukannya makin dekat.}
```

Waktu cue dengan `shot` dihitung dari awal shot; tanpa `shot` dihitung dari awal episode. Untuk memasukkan transkripsi/rekaman luar, ganti isinya menjadi:

```yaml
source: srt
file: recordings/teks-final.srt
zone: auto
overflow: error
```

SRT harus teks polos UTF-8 di dalam folder episode, bukan keluaran. Wording dipertahankan; hanya baris yang dibungkus menurut lebar. Cue harus berurutan, tidak tumpang tindih, dan berada di dalam durasi. Default menolak teks yang tak muat dua baris. `overflow: split` mengizinkan halaman tambahan di dalam selang waktu yang sama; periksa pindah halamannya. Cue yang sulit dibaca cepat dilaporkan.

Subtitle memakai paling banyak dua baris dengan lebar aman di portrait, warna terang dan dasar gelap yang mengikuti teks. `zone: auto` memilih bawah, atau atas jika menutupi ponsel/catatan pada POV yang disampel. Untuk menentukan sendiri, isi `top` atau `bottom` (juga boleh di setiap cue authored). Jika zonanya masih menutupi petunjuk, cue itu tetap di sidecar tetapi tidak dipanggang; peringatan dicatat di `caption_plan.json`. Tonton ulang untuk memeriksa gambar dan jeda sebenarnya.

```bash
python main.py captions --episode NAMA
python main.py render --episode NAMA
python main.py render --episode NAMA --clean
```

Jalankan sesudah `plan`. `captions` hanya membuat SRT/VTT/ASS dan `caption_plan.json`, bukan video/suara. SRT bebas posisi, VTT/ASS menyimpan zona. **Salin video burn-in sebelum memakai `--clean`**; nama keluaran default sama. Versi clean tetap membuat sidecar. Untuk narasi sungguhan, masukkan [rekaman eksternal](voice_audio.md).
