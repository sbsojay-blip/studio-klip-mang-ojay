# Dokumentasi Alur Lengkap — Studio Klip Mang Ojay

Dokumen ini mencatat perjalanan Studio Klip Mang Ojay dari awal pembuatan
aplikasi sampai pengguna mengunduh hasil clip. Isinya adalah alur yang
benar-benar dibangun dan dites, termasuk batas jujurnya. Lisensi: **MIT**
(lihat `LICENSE`). Atribusi pola yang menginspirasi: lihat `NOTICE.md`.
Kerangka tampilan yang dikunci: lihat `KERANGKA-TAMPILAN.md`.
Riwayat status per tahap: lihat `STATUS-2026-12-21.md`.

Alamat aplikasi: ketik `studio-klip.pages.dev` di browser HP.

---

## 1. Awal pembuatan: dari banyak alat clipper jadi satu tools

Studio Klip lahir dari pembahasan beberapa video/alat clipper pada
2026-12-21. Setiap video dilihat dulu (frame, teks layar, transkrip),
baru dianalisis; yang berbayar dilewati, yang duplikat ditutup, ilmu
barunya dibuat versi gratis Mang Ojay:

1. **KlipKat/KepKat Klipper** (berbayar, tanpa refund) → ilmu barunya
   jadi **Klip Viral**: tempel transkrip bertimestamp, agent memilih
   momen terkuat anti-bentrok, preset Speed Clip / CapCut Style /
   Cinematic Pro (pola preset dari AI Clipper Axiamasi yang berbayar
   kredit).
2. **Clip Motion** (@galihry.id, otaknya Claude Code berbayar) →
   panel brief: rentang detik, voice-over, musik + ducking, aset,
   12 template motion, instruksi lengkap untuk agent.
3. **AutoClip** (`zhouxiaoka/autoclip`, MIT, repo terbukti dari frame
   @arul.cg + panduan PDF + video @maarb_p dan @fajarmandorai) →
   **Gaya Klip**: 7 gaya edit, takarir Indonesia, cover, caption,
   ekspor per platform. Pelengkap AutoClip: satu analisis dipakai
   semua platform, smart reframing mengikuti pembicara, takarir
   terjemahan + baris asli, paket gaya portabel, kalender terbit
   anti-dobel.
4. **Batch Shorts** → satu video panjang jadi banyak klip terjadwal:
   jumlah klip realistis, jadwal per hari, estimasi render.
5. **6 Tools AI Gratis di GitHub** (@tan.rap): satu-satunya ilmu baru
   adalah **Video-Use** (MIT) → modul potong filler per batas kata,
   fade audio 30ms anti-pop, cek batas potong. MoneyPrinterTurbo,
   OmniVoice+LatentSync (bobot non-komersial/GPU berat),
   RobustVideoMatting (GPL-3.0, tidak boleh dibundel ke MIT), dan
   Wan2.2 (GPU besar) dilewati/diparkir dengan alasan lisensi dan
   duplikasi.
6. **5 repo gratis** (@aishift.id) → **Tahap Jasa & Cek Lisensi**:
   yang dijual adalah jasanya, gerbang lisensi per repo (mis. Remotion
   perusahaan >3 orang wajib bayar).
7. **Studio Maliki + perpustakaan malikisaputra.biz.id**
   (Nonkomersial, dilarang dijual lagi — installer tidak diunduh) →
   pola ditulis ulang orisinal: pembicara aktif (gerak mulut–suara),
   subtitle naik kelas (kata penting hijau, emoji, judul pembuka),
   B-roll, paket siap posting per klip, cek klaim judul, -14 LUFS.
8. **AI Video Editor + Style DNA** (@fuad.makarim, TikTok + tutorial
   YouTube ditonton penuh; kit berbayar dilewati) → Style DNA
   16 elemen dari 3 video referensi, guideline angka (tempo kata/detik,
   hard cut, warna makna/aksi), brand tersimpan, 3 gerbang approve.

Keputusan pemilik yang mengunci bentuk akhirnya:

- **Bukan pisah-pisah**: semua fitur clipper jadi **satu aplikasi open
  source saling melengkapi**, satu deploy.
- **Menu sedikit, dalamnya padat**: lima tahap (Momen, Motion, Gaya,
  Jadwal, Jasa) bukan formulir terpisah — agent yang bekerja di
  belakang layar.
- **Hasilnya harus ada video + preview**, bukan hanya rencana/perintah.
- **Tempel link dan insert video satu tempat saja**, profesional,
  tidak ambigu, tidak dobel.
- **Semua tombol harus berfungsi semua** dan dites klik di ukuran HP.
- **Agent AI menganalisa mana sorotan dan mana yang tidak**, deteksi
  suara + gerak, untuk video apa pun.
- **Layout dikunci**: satu bar masuk → preview video → setting style
  clip di bawah preview → analisis sorotan → Dapur AI tertutup di atas
  tombol → **AI Buat Clip paling bawah sendiri** → preview hasil
  clipping → download.
- **Render jangan di HP** (kasihan HP-nya): rendering berat di VPS
  pemilik; Cloudflare Pages hanya hosting halaman, bukan VPS.
- **Voice over suara Jawa medok** yang nyaman didengar, bukan robot;
  pilihan suara banyak; voice + subtitle bisa diterjemahkan mengikuti
  bahasa pilihan; bahasa sumber terdeteksi otomatis (daerah maupun
  nasional, semua bahasa dunia yang didukung browser).
- **Proses analisis dan rendering ada progress + persentase** terlihat,
  tidak macet "menunggu".

## 2. Arsitektur

```text
HP pengguna (browser)
  studio-klip.pages.dev  (Cloudflare Pages, hosting statis 1 file)
  index.html             (seluruh aplikasi: UI + agent lokal)
    ├─ deteksi link/file, preview embed resmi / preview file
    ├─ analisis sorotan ringan: transkrip + energi suara + gerak frame
    ├─ voice over + penerjemah (mesin suara/Translator browser HP)
    └─ kirim file milik + pilihan ke VPS pemilik (jalur privat)
              │
              ▼  Tailscale Serve (privat, bukan port publik)
VPS pemilik (LightVela)
  agent-vps/studio_klip_agent.py  (bridge Python, bind 127.0.0.1:8791)
    ├─ otak analisis: Ollama lokal llama3.2:3b (opsional)
    └─ rendering berat: ffmpeg → MP4 vertikal 9:16
              │
              ▼
HP menerima preview hasil → putar dulu → download
```

Prinsip keamanan:

- Aplikasi publik **tidak meminta dan tidak menyimpan API key/token**;
  alamat agent hanya tersimpan di browser HP pengguna.
- Alamat agent harus HTTPS jalur privat pemilik (Tailscale Serve) atau
  HTTP khusus localhost untuk tes; token/password di alamat ditolak,
  HTTP publik ditolak. Jangan Tailscale Funnel/port-forward.
- Hanya video **milik sendiri / berlisensi**; centang kepemilikan wajib.
- Link platform tidak diekstrak browser (CORS/login/DRM); preview
  memakai embed resmi bila platform mengizinkan, render memakai file
  yang di-insert pengguna.
- Tidak ada secret di repo ini; `deploy.py` (skrip deploy Cloudflare
  pemilik) tidak ikut repo.

## 3. Isi repo

| File | Isi |
| --- | --- |
| `index.html` | Aplikasi lengkap satu file (UI + agent lokal + voice + penerjemah) |
| `README.md` | Ringkasan fitur, batas jujur, cara tes dan deploy |
| `DOKUMENTASI-ALUR-LENGKAP.md` | Dokumen ini: pembuatan → download hasil |
| `KERANGKA-TAMPILAN.md` | Kerangka berpikir struktur tampilan yang dikunci |
| `TIM-DOKUMENTASI.md` | GitHub Copilot sebagai tim dokumentasi repo: jobdesk dan cara kerjanya |
| `.github/muse-instructions.md` | Instruksi kerja Copilot di repo ini |
| `STATUS-2026-12-21.md` | Riwayat status, tes, dan deployment per tahap |
| `LICENSE` | Lisensi MIT |
| `NOTICE.md` | Atribusi pola yang menginspirasi |
| `_headers` | Anti-cache Cloudflare Pages agar versi baru langsung terbaca |
| `fitur-potong-filler.js` | Modul potong filler per kata |
| `tes.js` | Suite tes aplikasi (`node tes.js`) |
| `tes-filler.js` | Tes modul filler (`node tes-filler.js`) |
| `agent-vps/` | Bridge agent + render VPS pemilik (Python, systemd, tes) |

## 4. Alur pengguna lengkap: dari buka aplikasi sampai download

### Langkah 1 — Masukkan video (satu bar)

Di paling atas ada **satu bar bulat**: tombol 📎 di kiri untuk insert
video sendiri dari galeri/file HP, kolom di tengah untuk tempel link.
Seret file video ke bar atau tempel file dari clipboard juga diterima.

- **Tempel link dari mana saja**: YouTube (termasuk `youtu.be`/Shorts),
  TikTok (termasuk link pendek `vt`/`vm`), Instagram, Facebook
  (termasuk `fb.watch`), X, Threads, SnackVideo, Vimeo, Twitch,
  Rumble, Bilibili (termasuk `b23.tv`), Google Drive, Dropbox,
  OneDrive, MEGA, MediaFire, file media langsung, situs umum, dan
  nama file lokal. Teks yang berisi link di tengah kalimat juga
  dikenali, linknya diekstrak otomatis.
- Agent Pendeteksi langsung menampilkan **platform, jenis link**
  (video panjang/Shorts/Reels/klip/live/VOD/profil/kanal/link
  pendek/file), **ID dan akun** bila terbaca, dan **waktu mulai** dari
  parameter link (mis. `t=1m30s`). Profil/kanal/playlist/foto/Story/
  dokumen ditolak jujur sebagai bukan satu video.
- **Insert video sendiri**: ketuk 📎 (label native, andal di browser
  HP/WebView), pilih file (mp4/mov/m4v/webm/mkv/3gp/avi). Preview
  langsung tampil, durasi/ukuran terbaca, halaman bergeser ke preview.
  Memilih file yang sama lagi tetap jalan.
- Centang **"Video ini milik saya / saya berlisensi memotongnya"**
  wajib sebelum agent bekerja. Mengganti sumber mereset centang.
- **Menghapus tulisan di bar** mengosongkan semuanya: preview, hasil,
  sorotan, status/progres agent, transkrip turunan, centang — mulai
  dari awal, hasil lama tidak muncul lagi.

### Langkah 2 — Preview video sumber

- File yang di-insert tampil sebagai preview besar yang bisa diputar.
- Link platform tampil sebagai **embed resmi** bila platform
  mengizinkan (YouTube, TikTok, Instagram, Facebook, Vimeo, Bilibili,
  Twitch klip, Rumble embed). Link pendek/profil jujur tanpa embed.
- Batas jujur ditampilkan: deteksi hanya membaca bentuk link di
  perangkat; isi/durasi/judul asli tidak terbaca dari link; platform
  bisa memblokir lewat CORS/login/akun privat/DRM.

### Langkah 3 — Setting style clip (di bawah preview)

- **Pilih style**: chip gaya (12 gaya motion + gaya edit editorial,
  jalanan, berita, sinema, gaming split, podcast, highlight viral,
  preset Speed Clip/CapCut Style/Cinematic Pro, dll.) padat di bawah
  preview, bukan di bawah-bawah halaman.
- **Voice over AI dari transkrip/subtitle** (kotak padat di setting
  yang sama):
  - Aktifkan voice over, pilih suara dari **semua suara TTS HP/browser
    yang terbaca**, terkelompok Jawa medok/Ngapak, Natural/Neural/
    Online, lalu per bahasa. Otomatis mengutamakan perempuan **Jawa
    medok Ngapak** yang nyaman didengar bila tersedia; bila belum ada
    di HP, dipakai perempuan Indonesia paling natural.
  - Mengganti pilihan suara **langsung memutar contoh** suara itu;
    teks contoh mengikuti bahasa suara/bahasa tujuan.
  - Mode hasil: VO + suara asli pelan (ducking), VO saja, atau suara
    asli saja.
- **AI penerjemah voice + subtitle**:
  - Bahasa sumber **terdeteksi otomatis** dari transkrip/subtitle
    (LanguageDetector AI Chrome bila tersedia, cadangan deteksi
    aksara/kata kunci lokal untuk bahasa nasional dan logat daerah).
    Tampilan menunjukkan bahasa terdeteksi + kode + keyakinan, bahasa
    tujuan, dan ketersediaan suara TTS sumber/tujuan.
  - Pilih bahasa tujuan (205 opsi: sering dipakai, bahasa daerah
    Indonesia, semua bahasa dunia berkode browser), ketuk
    **Terjemahkan subtitle & voice**. Subtitle di video hasil, file
    `.srt` hasil, dan voice over mengikuti bahasa tujuan. Jawa medok
    memakai adaptasi lokal kamus/frasa Ngapak; bahasa lain memakai
    Translator API Chrome di perangkat bila tersedia. Bila belum
    didukung, aplikasi jujur memakai teks asli.

### Langkah 4 — Analisis sorotan oleh agent

Panel analisis menampilkan **mana sorotan dan mana yang dilewati**,
beserta skor dan alasannya:

- Skor gabungan: **transkrip 50% + energi suara 25% + gerak
  antar-frame 25%** (bagian yang tidak ada datanya dinyatakan jujur).
- Tanpa transkrip, agent menilai energi suara + gerak antar-frame
  video apa pun yang bisa diputar browser: gerak dibaca dari maksimal
  56 sampel frame tersebar (diff grayscale antar-frame), suara dari
  WebAudio dengan batas aman agar tidak macet.
- Sorotan terpilih vs bagian dilewati ditampilkan dengan skor
  komponen dan alasan, mis. "sorotan terpilih karena gerak tertinggi".
  Clip terbaik dipilih otomatis; rentang bisa digeser manual di
  Dapur AI.
- Transkrip bisa ditempel (termasuk SRT/VTT), atau dibuat lewat
  **transkripsi suara browser** di Dapur AI bila SpeechRecognition
  tersedia (video diputar, mikrofon HP mendengarkan; di Chrome bisa
  diproses layanan Google — jangan untuk video rahasia).

### Langkah 5 — Dapur AI (tertutup, di atas tombol AI Buat Clip)

Menu sedikit di permukaan; kepadatan ada di dalam **🍳 Dapur AI**
yang tertutup tepat di atas tombol AI Buat Clip:

- Transkrip opsional + transkripsi suara browser.
- **Agent + Render VPS pemilik**: alamat Tailscale Serve agent VPS
  (wajib untuk render berat di VPS), salin tugas ke agent pemilik,
  pakai jawaban JSON agent.
- **Style DNA + Brand**: 3 video referensi, guideline 16 elemen +
  angka (tempo kata/detik, hard cut, warna makna/aksi), brand/jam
  posting tersimpan di HP, 3 gerbang approve.
- Atur manual: rentang potong, mode vertikal (blur/crop/fit),
  resolusi, teks hasil, progress bar hasil.
- Fungsi momen/motion/gaya/jadwal/jasa, potong filler, paket siap
  posting, dan pelengkap AutoClip tetap hidup di kode agent di
  belakang layar — tanpa formulir tampil di permukaan.

### Langkah 6 — Tekan AI Buat Clip (paling bawah alur utama)

Satu tombol besar **🤖 AI Buat Clip** paling bawah sendiri. Sesudahnya
kotak **Proses AI** menampilkan dua bar persentase besar yang bergerak
dan tidak hilang sesudah selesai:

1. **🔎 Analisis 0–100%** — deteksi, transkrip, energi suara per
   bagian, gerak antar-frame per bagian, memilih sorotan, style.
   Ada watchdog 45 detik: bila batas tercapai, agent lanjut memilih
   sorotan dari data yang ada, tidak macet "menunggu".
2. **🎬 Rendering 0–100%** — terjemahan bila dipilih, lalu render.
   Tombol **Batalkan render** tampil dekat progress.

Status tiap agent terlihat spesifik (Pendeteksi, Momen, Motion &
Gaya, Jadwal & Jasa di belakang layar, Pembuat Clip), bukan
"menunggu" berulang.

**Rendering berat dikerjakan di VPS pemilik, bukan di HP**: HP
mengirim file video milik sendiri + pilihan style/rentang/subtitle ke
bridge `agent-vps/` lewat Tailscale Serve privat; ffmpeg di VPS
merender MP4 vertikal 9:16 (latar blur/crop/fit, teks hook, progress
bar, subtitle dibakar bila ada, suara asli dinormalkan -14 LUFS),
sumber dihapus sesudah render, hasil kedaluwarsa otomatis. Syaratnya:
bridge terpasang di VPS, login Tailscale VPS + HP satu tailnet, alamat
Serve diisi di Dapur AI. Cloudflare Pages tidak bisa render video
berat — ia hanya hosting halaman aplikasi.

Voice over dibacakan terjadwal mengikuti timestamp segmen saat
preview/render. Jujur: browser HP umumnya tidak bisa menangkap suara
`speechSynthesis` ke file hasil; VO terdengar saat preview/render dan
file berisi suara asli dipelankan/dimatikan sesuai mode, dan info
hasil menyatakannya apa adanya.

### Langkah 7 — Preview hasil clipping

Hasil clip tampil sebagai **preview yang bisa diputar dulu** sebelum
unduh: vertikal 9:16, teks hook, progress bar, subtitle bahasa tujuan
bila dipilih. Bila hasilnya belum pas, ganti style/rentang lalu tekan
AI Buat Clip lagi; hasil baru menggantikan hasil lama.

### Langkah 8 — Download hasil clip

- Nama file hasil bawaan berkode produk **`SK-xxxxxx`** dan **bisa
  diubah** sebelum download.
- Ketuk **Download** — file MP4 hasil render VPS terunduh ke HP.
- File subtitle **`.srt`** hasil (bahasa tujuan bila diterjemahkan)
  bisa diunduh terpisah.
- Sesudah download, pengguna bisa menghapus tulisan di bar untuk
  mulai dari awal (semua preview/hasil/status ter-reset), atau
  memasukkan video berikutnya.

## 5. Menjalankan dan men-deploy sendiri

Aplikasi ini satu file statis, lisensi MIT, gratis:

1. Repo tujuan bernama **`studio-klip-mang-ojay`**, sama dengan nama
   aplikasi (keputusan pemilik 2026-12-22 siang untuk rename dari
   `studio-klip` dan publikasi; lisensi MIT ada di paket). Sampai
   rename, akses Muse, Public, dan push terbukti, jangan klaim
   tautan repo sudah hidup. Sesudah akses tersedia: unggah `index.html` ke hosting statis apa pun
   (Cloudflare Pages, GitHub Pages, dll.). Sertakan `_headers` bila
   memakai Cloudflare Pages agar versi baru tidak tertahan cache.
2. Untuk render berat di VPS sendiri: ikuti `agent-vps/README.md`
   (jalankan bridge bind `127.0.0.1:8791`, `tailscale serve` privat,
   isi alamat Serve di Dapur AI aplikasi). Jangan buka port VPS ke
   publik, jangan taruh token di aplikasi.
3. Tes lokal:
   - `node tes.js` — suite aplikasi.
   - `node tes-filler.js` — modul potong filler.
   - `python3 agent-vps/tes_agent.py` — bridge agent + render VPS
     dengan Ollama tiruan lokal dan ffmpeg nyata.

## 6. Bukti tes terakhir yang tercatat

- Suite aplikasi **225/225 lulus**, tes-filler **10/10**, agent VPS
  **5/5** (lihat `STATUS-2026-12-21.md` untuk riwayat per tahap;
  angka suite bertambah seiring fitur).
- Audit klik semua tombol/menu ukuran HP 390×844: tidak ada tombol
  mati, tidak ada galat JS, download hasil benar-benar terunduh.
- Deteksi gerak nyata: video diam 6 detik lalu bergerak 6 detik →
  skor gerak per bagian 0, 0, 60, 68; sorotan terpilih 00:06–00:12
  karena gerak tertinggi.
- MP4 nyata 120 detik: analisis bergerak 8% → 100% dalam 5,2 detik,
  tidak macet; rendering bisa dibatalkan.
- Insert video sendiri, hapus bar me-reset semua, anti-cache versi
  bersih — terverifikasi di browser ukuran HP dengan file MP4 nyata.

Yang tetap perlu bukti di HP pemilik: tampilan/tombol visual, suara
TTS Jawa medok (tergantung paket suara HP), Translator/LanguageDetector
(tergantung Chrome/HP), transkripsi mikrofon, dan sambungan agent +
render VPS lewat Tailscale pemilik.

## 7. Batas jujur

- Skor sorotan bukan jaminan viral.
- Agent bawaan lokal berbasis aturan + analisis sinyal (transkrip,
  energi suara, gerak frame), bukan LLM cloud; otak LLM opsional
  adalah agent VPS pemilik (Ollama lokal) lewat jalur privat.
- Link platform tidak bisa diekstrak browser (CORS/login/DRM);
  render memakai file milik/berlisensi yang di-insert.
- Kualitas voice over tergantung paket suara HP; suara Jawa medok
  asli hanya ada bila paket TTS HP menyediakannya.
- Penerjemah tergantung dukungan Chrome/HP dan pasangan bahasa;
  Jawa medok adaptasi lokal, periksa hasilnya.
- Hanya video milik sendiri/berlisensi. Jangan memotong video orang
  lain tanpa izin.
