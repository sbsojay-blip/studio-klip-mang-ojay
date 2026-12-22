# Kerangka Berpikir Struktur Tampilan — Studio Clipper Mang Ojay

Dokumen kerangka resmi tampilan Studio Klip Mang Ojay. Lisensi MIT
(lihat `LICENSE`); repo `github.com/sbsojay-blip/studio-klip-mang-ojay`
(nama repo disamakan dengan nama aplikasi atas keputusan pemilik
2026-12-22 siang; rename, akses Muse, Public, dan push masih
gerbang pemilik sampai terbukti).
Dikunci dari koreksi pemilik 2026-12-21 malam; setiap perubahan tampilan
wajib lulus kerangka ini dan tes urutan di `tes.js` sebelum redeploy.

## 1. Prinsip berpikir

1. **Satu tools, satu pintu.** Bukan aplikasi pisah-pisah, bukan menu
   bertumpuk. Semua fitur clipper adalah satu kesatuan di belakang satu alur.
2. **Menu sedikit, dalamnya padat.** Permukaan hanya menampilkan langkah
   yang sedang dikerjakan pemilik. Kepadatan (momen, motion, gaya, jadwal,
   jasa, Style DNA, transkrip, agent sendiri) hidup di dapur agent,
   bukan sebagai menu di permukaan.
3. **Agent yang bekerja, pemilik yang memutuskan.** Agent mendeteksi,
   menganalisa sorotan, dan membuat clip. Pemilik hanya: memasukkan video,
   memilih style, menekan satu tombol, menonton preview hasil, mengunduh.
4. **Preview sebelum hasil, preview sebelum unduh.** Video sumber ditonton
   dulu di aplikasi; hasil clipping diputar dulu sebelum tombol download.
5. **Tidak ambigu.** Satu tempat masuk, satu label untuk satu fungsi.
   Teks duplikat ("tempel link" berulang, "upload" terpisah, "tidak ada
   file dipilih") adalah cacat, bukan hiasan.
6. **Semua tombol berfungsi.** Tombol yang tampil wajib bisa diklik dan
   menghasilkan aksi nyata di ukuran HP. Tombol mati = hapus atau perbaiki.
7. **Jujur soal otak.** Agent bawaan lokal di perangkat (aturan + sinyal
   suara/gerak/transkrip), bukan model cloud. Agent VPS pemilik opsional
   lewat jalur privat, tanpa secret di aplikasi publik. Batas platform
   (CORS/login/DRM) dinyatakan apa adanya, tidak ditutupi janji.

## 2. Kerangka urutan permukaan (dikunci, tidak boleh ditukar)

```
┌─────────────────────────────────────────────┐
│ Judul + satu baris penjelasan + peringatan  │
│ kepemilikan (singkat, di atas sekali saja)  │
├─────────────────────────────────────────────┤
│ 1. SATU BAR MASUK                           │
│    [📎] Tempel link / insert video          │
│    → deteksi otomatis platform/jenis/ID     │
│    → centang milik sendiri / berlisensi     │
├─────────────────────────────────────────────┤
│ 2. PREVIEW VIDEO SUMBER (besar)             │
│    embed resmi link / video hasil insert    │
├─────────────────────────────────────────────┤
│ 3. SETTING STYLE CLIP + VOICE (bawah preview)│
│    chip style padat + voice Jawa medok + penerjemah │
├─────────────────────────────────────────────┤
│ 4. ANALISIS SOROTAN AGENT                   │
│    skor suara + gerak (+ transkrip)         │
│    sorotan terpilih vs bagian dilewati      │
│    beserta alasan dan skor per bagian       │
├─────────────────────────────────────────────┤
│ 5. 🍳 DAPUR AI (opsional, tertutup)         │
│    transkrip/agent/Style DNA/atur manual    │
├─────────────────────────────────────────────┤
│ 6. 🤖 AI BUAT CLIP                          │
│    satu tombol besar, paling bawah sendiri  │
│    status agent + progress analisis/render %            │
├─────────────────────────────────────────────┤
│ 7. PREVIEW HASIL CLIPPING (9:16)            │
│    putar dulu sebelum unduh                 │
├─────────────────────────────────────────────┤
│ 8. DOWNLOAD                                 │
│    nama file bisa diubah, lalu unduh        │
├─────────────────────────────────────────────┤
│ Footer MIT + tautan repo                    │
└─────────────────────────────────────────────┘
```

Aturan penempatan yang lahir dari koreksi pemilik:

- **Style di atas tombol AI, di bawah preview.** Pemilik melihat videonya
  dulu, baru menentukan style clip yang mau dibuat. Style tidak boleh
  terkubur di bawah hasil atau di dalam menu lanjutan.
- **Tombol AI Buat Clip paling bawah sendiri** di alur utama, sesudah
  analisis sorotan. Ia adalah satu-satunya tombol eksekusi utama.
- **Hasil selalu sesudah tombol AI**: preview hasil clipping tampil,
  baru pilihan download di bawahnya. Tidak ada download sebelum preview.
- **Dapur AI di atas tombol AI Buat Clip**, sesudah analisis sorotan,
  tertutup secara bawaan. Labelnya satu: "🍳 Dapur AI (opsional)".
  Daftar "1 Momen 2 Motion 3 Gaya 4 Jadwal 5 Jasa" dan label
  "Pengaturan lanjutan" tidak tampil sebagai menu permukaan.

## 3. Kerangka berpikir per zona

### Zona 1 — Satu bar masuk
- Satu bar bulat profesional: ikon 📎 insert video di kiri, kolom tempel
  link di tengah. Seret file dan tempel file dari clipboard diterima
  di bar yang sama.
- Tempel link dari platform mana saja (bukan hanya YouTube) langsung
  terdeteksi: platform, jenis (video/Shorts/Reels/klip/live/file),
  ID/akun bila terbaca, waktu mulai bila ada.
- Centang kepemilikan/lisensi tepat di bawah bar, sekali saja, dipakai
  semua tahap. Sumber berganti → centang reset.
- Dilarang: label upload terpisah, kolom link kedua, teks status file
  bawaan browser yang ambigu.

### Zona 2 — Preview video sumber
- Preview besar langsung sesudah bar: embed resmi bila platform
  mengizinkan, atau pemutar video untuk file hasil insert.
- Preview adalah bukti video benar sebelum agent bekerja; bukan hiasan.
- Link platform yang tidak bisa diekstrak browser (CORS/login/DRM)
  dinyatakan jujur di sini: preview bisa, render memakai file insert.

### Zona 3 — Setting style clip
- Chip style padat satu baris gulir: Editorial, Jalanan, Berita, Sinema,
  Gaming, Podcast, Highlight Viral, Lime Box, Hook Neon, Serif Elegan,
  Kertas Sobek, Split Podcast.
- Satu ketuk memilih, status terpilih terlihat (`aria-pressed`).
- Style adalah keputusan pemilik terakhir sebelum agent bekerja;
  karena itu posisinya di atas, bukan di dapur.
- Voice over AI padat di zona yang sama: aktifkan, semua suara TTS
  HP/browser ditampilkan terkelompok Jawa medok/Ngapak,
  Natural/Neural/Online, lalu per bahasa. Otomatis perempuan Jawa
  medok Ngapak nyaman bila ada, bukan Jawa halus kaku; bila belum ada,
  perempuan Indonesia paling natural. Mengganti pilihan langsung
  memutar contoh, dan teks contoh mengikuti bahasa suara/tujuan.
- Bahasa asal otomatis terdeteksi dari transkrip/subtitle (LanguageDetector
  browser bila ada; cadangan aksara/kata kunci lokal bahasa nasional +
  logat daerah). Pilihan asal/tujuan terkelompok sering dipakai, bahasa
  daerah Indonesia, dan semua bahasa dunia berkode browser. Baris
  "Bahasa terdeteksi (kode, keyakinan) • Bahasa tujuan • Suara TTS
  sumber/tujuan" selalu tampil di atas tombol Terjemahkan.
- Subtitle tampil di hasil, file .srt hasil, dan voice over mengikuti
  bahasa tujuan. Bahasa lain memakai Translator API browser lokal bila
  tersedia; Jawa medok adaptasi lokal Ngapak. Bila belum didukung,
  jujur teks asli, bukan pura-pura terjemahan.
- Jujur: kualitas suara tergantung paket suara HP dan browser HP
  umumnya tidak bisa menangkap speechSynthesis ke file hasil.

### Zona 4 — Analisis sorotan agent
- Agent menganalisa mana sorotan dan mana yang tidak: skor energi suara,
  skor gerak antar-frame, dan skor hook transkrip bila transkrip ada
  (gabungan transkrip 50% + suara 25% + gerak 25%).
- Jendela analisis per bagian (maks durasi/6, min 3 detik) supaya video
  pendek tetap punya banyak bagian dan skor gerak benar-benar berubah
  antara bagian diam dan bagian bergerak.
- Tampilan wajib menunjukkan: sorotan terpilih, bagian dilewati,
  skor per bagian, dan alasan ("sorotan terpilih karena gerak tertinggi").
  Analisis yang tidak terlihat = dianggap belum bisa.
- Deteksi berlaku untuk video apa pun yang bisa diputar browser.

### Zona 6 — AI Buat Clip
- Satu tombol besar 🤖 AI Buat Clip, paling bawah alur utama, sendiri.
- Status agent bekerja terlihat berurutan: Pendeteksi → Momen →
  Motion & Gaya → Jadwal & Jasa → Pembuat Clip. Lima tahap lama adalah
  dapur di belakang layar, bukan lima formulir.
- Otak: agent lokal di perangkat secara bawaan; agent VPS pemilik
  (Hermes/Ollama lewat jalur privat/Tailscale) opsional sebagai penasihat
  sorotan. Tidak ada API key/token di aplikasi publik.

### Zona 7 — Preview hasil clipping
- Hasil vertikal 9:16 tampil sebagai preview yang bisa diputar,
  berbingkai jelas, sesudah render selesai.
- Hasil lama otomatis diganti bila membuat klip baru; tidak menumpuk.

### Zona 8 — Download
- Pilihan download hanya sesudah preview hasil: nama file bisa diubah
  (bawaan kode produk `SK-xxxxxx`), lalu tombol unduh.
- Format mengikuti browser HP (MP4 bila didukung, selain itu WebM)
  dan dinyatakan jujur sebelum unduh.

### Zona 5 — Dapur AI (di atas tombol AI)
- Satu panel tertutup tepat di atas tombol AI Buat Clip: transkrip bertimestamp, transkripsi
  suara browser, agent sendiri/VPS, Style DNA + Brand, atur manual,
  saja. Lima fungsi (Momen, Motion, Gaya, Jadwal, Jasa), bonus, paket siap
  posting, dan pelengkap AutoClip tetap di kode agent tanpa formulir tampil.
- Fungsinya penting sebagai dapur, tidak penting tampil semua.
  Pemilik membuka hanya bila mau mengatur sendiri.

## 4. Kerangka keadaan (state) tampilan

| Keadaan | Yang tampil | Yang tidak boleh tampil |
|---|---|---|
| Awal kosong | Satu bar, style, tombol AI | Preview kosong, hasil, download |
| Link ditempel | Deteksi + preview embed | Klaim bisa render dari link platform |
| Video di-insert | Preview sumber + info video | Preview dobel, label upload terpisah |
| Agent menganalisa | Progress analisis % + skor suara/gerak per bagian | Skor rata tanpa perubahan |
| Agent membuat clip | Status agent + progress rendering % terlihat | Tombol AI bisa ditekan dobel |
| Hasil jadi | Preview hasil + download | Download tanpa preview |
| Gagal | Alasan jelas per penyebab | Diam, atau janji palsu |

## 5. Kerangka visual profesional

- Display menarik tapi tenang: gradasi gelap, satu aksen hijau untuk
  aksi/berhasil, kuning untuk tombol utama, preview besar sebagai fokus.
- Target sentuh HP minimal 48px, checkbox besar, label terhubung
  (`for=`), `aria-live` untuk status, fokus terlihat.
- Menu sedikit: permukaan utama maksimal tujuh zona di atas.
  Kepadatan dipindah ke dapur, bukan ditambah ke permukaan.
- Satu bahasa label: Bahasa Indonesia santai-profesional, istilah yang
  sama untuk fungsi yang sama di semua tempat.

## 6. Gerbang tes sebelum redeploy

1. `node tes.js` lulus penuh, termasuk tes urutan layout pemilik
   (bar → preview → style → sorotan → AI → hasil → download),
   teks ambigu hilang, satu tombol AI, skor gerak berubah diam→bergerak.
2. `node tes-filler.js` lulus; `python3 agent-vps/tes_agent.py` lulus.
3. Audit klik semua tombol di ukuran HP (390×844): semua berfungsi,
   unduhan hasil nyata terunduh, tidak ada galat JS.
4. Tes video nyata: video diam lalu bergerak → sorotan terpilih di
   bagian bergerak karena skor gerak tertinggi; preview hasil tampil.
5. Paket repo sinkron (`repo/` + `studio-klip-mang-ojay-repo.zip`, md5 sama),
   scan rahasia bersih, lisensi MIT utuh.
6. Redeploy satu kartu persetujuan, verifikasi live
   `studio-klip.pages.dev` byte sama persis file lokal.

## 7. Anti-pola (pernah dikoreksi pemilik, jangan diulang)

- Aplikasi/menu pisah-pisah untuk satu kesatuan fitur clipper.
- Tempel link dan insert video di dua tempat berbeda.
- Lima tahap tampil sebagai formulir/menu utama.
- Style di bawah, tombol AI di tengah, download sebelum preview hasil.
- Hasil berupa teks perintah tanpa video dan tanpa preview.
- Agent diklaim pintar padahal analisis sorotan/gerak tidak terlihat.
- Banyak menu di permukaan; yang benar sedikit tapi dalamnya padat.
- Kerja pakai kaki: ambigu, dobel, tombol mati. Kerja pakai otak:
  satu alur, agent menganalisa, hasil terlihat.
