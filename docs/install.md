# Instalasi Linux
Gunakan Python 3.10+ dengan venv, FFmpeg dan FFprobe pada PATH, encoder libx264 dan AAC, filter loudnorm dan acompressor, serta font DejaVu Serif dan Sans. Pada Ubuntu nama paket distribusinya ffmpeg, fonts-dejavu-core dan python3-venv. Pasang prasyarat sesuai prosedur administrator jika belum tersedia. Kit tidak mengubah konfigurasi sistem.
```bash
cd shadow-folklore-studio
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python main.py doctor
python -m unittest discover -s tests -v
```
Linux x86-64 memakai wheel eSpeak NG lokal. Sistem lain dapat menggunakan executable espeak-ng dengan suara id. Tanpa keduanya, mesin membuat jeda dengan teks berlabel [Narasi panduan]. Untuk suara natural, masukkan rekaman PCM16 mono di recordings/. FFmpeg berasal dari sistem pengguna. Tes lingkungan aktual ada di hardware.md dan testing.md. Setelah dependensi terpasang, produksi lokal dapat berlangsung offline.
