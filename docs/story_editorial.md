# Story edit: dari hook sampai payoff

Tulis untuk orang yang belum pernah membaca premisnya. **Beri konteks dan satu tanda yang mengganjal**, bukan janji “kamu tidak akan percaya”. Kelir tetap boleh membuka dengan pematang kosong, suara katak yang tiba-tiba putus, atau lampu yang belum dinyalakan tapi sudah memantul di air. Ketegangan datang dari apa yang berubah, bukan dari kamera yang digoyang.

1. **`brief --draft`** memberi pertanyaan kerja di `creative_brief.json → writer_pass`, dengan potongan naskah sendiri dan flag literal. Jangan perlakukan pertanyaan itu sebagai narasi. Tulis ulang sendiri di treatment: tempat yang bisa dikenali, tokoh dengan alasan bertindak, dan satu perkara yang patut ditunggu jawabannya.
2. **Tautkan akibat.** Bila satu beat bisa dihapus tanpa mengubah keputusan atau pemahaman siapa pun, periksa lagi gunanya. `editorial.links` mencatat hubungan yang memang dimaksudkan penulis. Ini hubungan ke depan dalam urutan penonton melihat cerita; waktu dunia ceritanya masih boleh maju-mundur.
3. **Tutup lingkaran.** Beri jawaban atau perubahan yang terasa lahir dari kejadian sebelumnya. Jika cocok, kembalikan suara atau benda pembuka dengan makna baru. Ambiguitas yang disengaja boleh; jangan menutupi ketiadaan payoff dengan twist acak, pesan moral mendadak, atau logika yang cuma muncul di subtitle.
4. **Baca lantang.** Pikirkan cara tokoh ini ngobrol, bukan pembaca berita. Pecah kalimat yang sulit diucapkan pada tindakan atau jeda yang masuk akal. Pakai kata sehari-hari dan detail yang bisa dilihat atau didengar. Pilih variasi panjang kalimat; jangan sisipkan logat buatan atau mengejar jumlah kata per detik.
5. **`plan` lalu `review`.** Buka `story_editorial.md` untuk melihat beat, shot, detik, dan catatan revisi; JSON yang sama tersedia di `story_editorial.json` dan pada keluaran `review`. Arahan yang ditulis penulis juga masuk ke `shots.json` dan `prompts.json`. Cocokkan dengan rekaman luar bila sudah tersedia dan tonton hasilnya. Tidak ada transkripsi, rewrite otomatis, pengukuran retensi, atau VO buatan.

Flag seperti pembuka generik, kalimat bertumpuk, bacaan yang kemungkinan terlalu padat untuk durasi shot, atau rantai hook–payoff yang putus adalah alat baca, bukan penilaian mutu. Jangan mengubah jeda yang sengaja ditahan semata-mata demi menghilangkan sebuah flag.

## Kontrak opsional dalam `treatment.yaml`

Nomor dimulai dari **1**, mengikuti urutan `beats` (termasuk beat tanpa suara). Kutipan harus ada pada teks yang benar-benar diucapkan di beat itu. Alternatifnya, tulis `image` yang bisa diperagakan sebagai gambar atau bunyi. Isian `question` dan `answers` adalah catatan kerja, bukan kalimat yang ditambahkan ke VO. Tahap `stakes` dan `turn` boleh dilewati atau diatur sesuai cerita.

```yaml
editorial:
  hook:
    beat: 1
    quote: Talinya basah, padahal tanah kering.
    question: Apa yang membasahi tali saat tanah masih kering?
    image: Tali basah meninggalkan garis air di jari Rini.
  stakes:
    beat: 2
    want: Sampai ke rumah Ibu sebelum hujan.
    risk: Gabah rusak kalau ikut basah.
  turn:
    beat: 3
    changes: Rini mengenali sandal yang jatuh dari karung.
  payoff:
    beat: 4
    quote: Air dari sandal masih menetes.
    answers: Air datang dari dalam karung, bukan dari hujan.
    callback: Kini tali kering, sementara sandal tetap basah.
    image: Air menetes dari jahitan biru.
  links:
    - {from: 1, to: 2, because: Rini mengikat ulang tali karena merasakan basahnya.}
    - {from: 2, to: 3, because: Dari jahitan karung merembes air sehingga Rini membuka karung.}
    - {from: 3, to: 4, because: Rini mengeluarkan sandal dan melihat dari mana air datang.}
```

Lihat dua contoh asli dalam [fixture story edit](../tests/fixtures/story_editorial_cases.yaml): horor ganjil di pematang, dan misteri kecil di pos ronda yang berakhir akrab. Penanda editorial mengarahkan penulis dan reviewer; untuk benar-benar menggambar aksi, lanjutkan ke [visual staging](visual_staging.md). Untuk menyamakan beat dengan ucapan, gunakan [narration sync](narration_sync.md).

## Referensi yang diadaptasi

[Ricks Clips: Script Writing](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a/docs/02_SCRIPT_WRITING.md) dan [Hook Writing](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a/docs/03_HOOK_WRITING.md) menginspirasi pembuka yang cepat terbaca, peristiwa yang bisa divisualkan, dan penutup yang menggemakan pembuka. [Lessons and Feedback](https://github.com/Xbruza/ricksclips-style-kit/blob/9bad86a/docs/05_LESSONS_AND_FEEDBACK.md) mendukung baca lantang dan revisi berulang. Contoh dan implementasi ShadowKit di sini baru; tidak menyalin naskah, aset, durasi, gaya kamera, atau tolok ukur performa dari referensi.
