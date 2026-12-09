# Naskah akting narator untuk ElevenLabs

ShadowKit **tidak membuat suara, menghubungi ElevenLabs, atau mengubah rekaman** lewat fitur ini. Buat take di luar kit. File performa hanya untuk salin-tempel; teks di cerita, subtitle, cue gerak, dan pencocokan frasa tetap bersih.

## Tulis untuk telinga dulu

Tulis bahasa Indonesia yang wajar untuk si penutur. Baca tanpa tag. Kalau kalimat tidak enak diucapkan atau emosinya belum jelas, perbaiki naskahnya dulu. Pikirkan apa yang narator atau tokoh sedang coba sembunyikan, sadari, atau tahan. Dialog yang tenang bisa lebih ngeri daripada teriakan.

- **Narasi biasa:** biarkan tanpa tag. Pakai tag di momen tertentu, misalnya saat penyadaran, perubahan volume, atau jeda yang punya arti.
- **Dialog yang dimainkan narator:** arahkan setiap giliran dengan satu pilihan suara yang jelas. Perankan dengan suara narator yang sama, kecuali memang mau mengganti cast di luar kit. Contoh: `[quietly] Jangan buka dulu. [pauses] Dengerin.` Di bawah tekanan yang berbeda, `[nervous] [whispers] Pak... itu siapa?` Suara peniru yang terlalu datar bisa cukup dengan `[deadpan]`.
- Letakkan tag dekat kata yang diarahkan. Satu tag yang tepat biasanya cukup; tumpuk dua hanya kalau saling mendukung. Jangan menaruh tangisan, tarikan napas, atau jeda panjang di setiap kalimat.
- **Efek lokasi tetap di kit** (`sfx.json`, editor, atau jalur sound design). `[door creaks]`, `[clapping]`, `[thunder]`, dan tag musik bukan arahan akting. `[gulps]` hanya untuk reaksi tubuh si penutur bila memang diperlukan.
- Gunakan tanda baca lebih dulu untuk ritme wajar. Jangan memasukkan HTML/SSML break, nama tokoh untuk dibacakan, catatan editor, atau instruksi latar ke teks tempel.

### Contoh arah, bukan jaminan model

[Panduan resmi ElevenLabs](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) dan [halaman audio tags v3/v4](https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4) menjelaskan tag dalam kurung siku pada Eleven v3 dan v4. Responsnya bergantung pada suara/model/konteks. ShadowKit memeriksa naskah, bukan menilai hasil suara.

| Kebutuhan | Coba seperlunya |
|---|---|
| Reaksi tubuh penutur | `[sighs]`, `[exhales]`, `[gasps]`, `[gulps]`, `[swallows]`, `[clears throat]`, `[laughs]` |
| Emosi | `[scared]`, `[nervous]`, `[worried]`, `[sorrowful]`, `[sad]`, `[crying]` |
| Cara ucap | `[whispers]`, `[softly]`, `[quietly]`, `[deadpan]`, `[flatly]`, `[dramatically]`, `[resigned tone]` |
| Tempo/keraguan | `[pauses]`, `[hesitates]`, `[stammers]` |

Sebagian adalah contoh yang didokumentasikan, sebagian kosakata uji. Frasa deskriptif singkat yang jelas membahas suara juga bisa dicoba, misalnya `[quietly, with controlled fear]`. Kit menandainya untuk diaudisi. Ganti atau buang tag bila dibaca literal, nadanya meleset, reaksinya terlalu dibuat-buat, atau take jadi terlalu panjang. Tidak ada janji setiap tag bisa mengontrol durasi atau diterima persis sama.

## Pakai dari episode

1. Tetap tulis ucapan bersih di `treatment.yaml`: `line` untuk narasi; `dialogue` untuk ucapan yang diperankan. Jangan taruh tag ElevenLabs di naskah kanonik yang akan jadi subtitle.
2. Setelah punya ID shot, buat `episodes/NAMA/voice_direction.yaml`:

   ```yaml
   lines:
     - shot: SH002
       kind: dialogue
       character: Bapak
       intent: Menahan volume supaya suara dari balik pintu masih bisa didengar.
       tagged: "[quietly] Jangan buka dulu. [pauses] Dengerin."
   ```

   `tagged` harus berisi kata, tanda baca, dan jumlah baris yang sama setelah tag dilepas. `character` dan `intent` hanya catatan, tidak masuk ke TXT. Jika opt-in aktif, setiap `dialogue` yang ada perlu entri; kalau satu field berisi beberapa giliran di baris terpisah, arahkan tiap baris. Narasi netral boleh tidak punya entri. Jika memang ada kutipan yang mau diperankan, jadikan dialog, bukan dibiarkan sebagai narasi netral. Jumlah file rekaman tetap satu narasi dan satu dialog per shot, bukan jalur multi-speaker baru.

3. `plan` memvalidasi dan menyiapkan ekspor. Untuk memperbarui arahan tanpa mengubah shot:

   ```bash
   python main.py voice-script --episode NAMA
   ```

   Salin isi blok di `voice_script.elevenlabs.md` atau isi file yang tercantum di `elevenlabs_script/index.json`. Periksa dulu ID dan teks. `voice_script.md` tetap bersih dan bisa dipakai untuk rekaman manual.
4. Buat, dengarkan dan ekspor take sendiri. Simpan misalnya di `recordings/SH002-dialogue.wav`. Dengarkan napas, artikulasi, dan keseimbangan dengan ambience. Rencanakan ulang setelah file masuk; cek durasi hasilnya, terutama bila shot memakai `narration_sync` atau durasi yang dipatok. Tag bukan timecode. Lihat [impor rekaman](voice_audio.md) dan [sinkronisasi](narration_sync.md).

## Contoh tanpa biaya/VO

```bash
python scripts/voice_direction_example.py --episode suara_bapak_dari_dalam
python main.py plan --episode suara_bapak_dari_dalam --story episodes/suara_bapak_dari_dalam/story.md
python main.py voice-script --episode suara_bapak_dari_dalam
```

*Suara Bapak dari Dalam* mendemonstrasikan narasi netral, peringatan pelan, bisik gugup, perintah terkendali, peniruan yang terlalu tenang, dan jeda saat penutup. Contoh ini membuktikan penulisan dan ekspor lokal; belum ada take ElevenLabs yang dibuat atau didengar.
