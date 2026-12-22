# Studio Klip Mang Ojay

Satu aplikasi gabungan alat klip yang saling melengkapi, folder sendiri, satu file `index.html`, tanpa login. Agent bawaan lokal; agent sendiri/VPS pemilik opsional lewat jalur privat.

## Satu pintu: AI Buat Clip

Alur utama satu pintu: satu bar: tempel link / ketuk 📎 insert video → preview sumber → pilih style → analisis sorotan (transkrip, atau skor suara + gerak antar-frame) → tombol AI Buat Clip paling bawah (embed resmi bila platform mengizinkan: YouTube, TikTok, Instagram, Facebook, Vimeo, Bilibili, Twitch klip, Rumble embed) → tekan **AI Buat Clip** → agent AI lokal bekerja dengan status terlihat: Agent Pendeteksi (link/file), Agent Momen (transkrip bertimestamp, atau energi suara file bila transkrip kosong), Agent Motion & Gaya, Agent Jadwal & Jasa (di belakang layar), Agent Pembuat Clip (render vertikal 9:16 **di VPS LightVela pemilik** lewat ffmpeg: latar blur/crop tengah/fit, teks, subtitle dibakar, progress bar, suara asli -14 LUFS) → **preview hasil bisa diputar dulu** → unduh. Analisis sorotan ringan lokal di perangkat; render berat di VPS pemilik lewat Cloudflare Quick Tunnel gratis (amal publik tanpa token, token pemilik opsional tanpa batas), tanpa API key di aplikasi. Permukaan utama hanya: satu bar → preview → style + voice over → analisis sorotan → **Dapur AI** tertutup → AI Buat Clip paling bawah alur utama → preview hasil → download. Transkrip, agent sendiri/VPS, Style DNA, dan atur manual ada di Dapur AI tepat di atas tombol AI Buat Clip. Fungsi momen/motion/gaya/jadwal/jasa, bonus, paket siap posting, dan pelengkap AutoClip tetap di kode agent di belakang layar — tanpa formulir tampil. HP hanya mengirim file video milik sendiri atau link satu video platform milik/berlisensi + pilihan ke VPS pemilik saat AI Buat Clip ditekan, lalu menerima preview hasil + download; HP tidak render berat. Hasil MP4 dari ffmpeg VPS. Alamat tunnel VPS terisi bawaan; bila alamat tidak valid aplikasi menolak render — tidak mengambil alih render di HP. Sesudah checkbox milik/berlisensi, link platform diambil yt-dlp resmi di VPS (tanpa login/cookie/bypass DRM; host dibatasi daftar platform), lalu ffmpeg VPS merendernya. Platform yang menolak VPS/login/DRM memberi error jujur.

Kerangka berpikir struktur tampilan yang dikunci (satu bar → preview → setting style + voice di bawah preview → analisis sorotan suara/gerak → Dapur AI tertutup → AI Buat Clip paling bawah → preview hasil → download) ada di `KERANGKA-TAMPILAN.md`.

## Lima fungsi agent (di kode, tanpa formulir tampil)

1. **Momen** (Klip Viral) — tempel transkrip bertimestamp, aplikasi memilih momen terkuat (skor hook, anti-bentrok) dan membuat perintah potong yt-dlp + ffmpeg 9:16 (Speed Clip / CapCut Style / Cinematic Pro). Bonus tahap 1: potong filler & ruang kosong per kata (pola terinspirasi video-use, MIT; implementasi orisinal Mang Ojay offline) dari transkrip kata whisper lokal/subtitle sendiri, perintah ffmpeg fade 30ms + cek batas potong, tanpa API key berbayar.
2. **Motion** (Clip Motion) — panel brief: rentang detik, voice-over, musik + ducking, aset, 12 template motion → instruksi lengkap `prompt.txt` untuk agent + perintah potong.
3. **Gaya** (Gaya Klip) — 7 gaya edit (editorial, jalanan, berita, sinema, gaming split, podcast, highlight) + platform → resep ffmpeg takarir, teks cover, caption siap salin.
4. **Jadwal** (Batch Shorts) — durasi video + target posting/hari → jumlah klip realistis, jadwal per hari, estimasi render, pilihan otak offline/manual/API.

## Deteksi link otomatis

Tempel link dari mana saja — YouTube, TikTok, Instagram, Facebook, X, Threads, SnackVideo, Vimeo, Twitch, Rumble, Bilibili, Google Drive/Dropbox/OneDrive/MEGA/MediaFire, file media langsung, situs umum, atau nama file lokal. Aplikasi langsung mengenali platform, jenis link (video/Shorts/Reels/klip/live/profil/link pendek/file), ID dan akun bila terbaca, serta waktu mulai dari parameter link; lalu mengisi otomatis tujuan posting tahap 3–4, gaya saran tahap 3, rentang tahap 2 bila ada waktu mulai, judul dari slug/nama file bila terbaca, dan brief awal tahap 2. Teks tempel yang berisi link di tengah kalimat juga dikenali.

Batas jujur: deteksi hanya membaca bentuk link di perangkat, tidak membuka/mengunduh/mengirim link ke server. Isi, durasi, dan judul asli tidak terbaca; platform bisa memblokir lewat CORS, login, akun privat, atau DRM; link pendek (TikTok/Facebook/Bilibili) tujuan akhirnya belum terbaca tanpa membuka. Unduh/potong tetap yt-dlp/ffmpeg di mesin sendiri, hanya milik sendiri/berlisensi.

## Saling melengkapi

- Sumber video dan centang kepemilikan diisi sekali di atas, dipakai semua tahap.
- Hasil analisa tahap 1 otomatis mengisi rentang tahap 2 (klip terkuat), judul tahap 3 (hook terkuat), dan jumlah klip tahap 4.
- Tombol **Paket Lengkap Sekali Jalan** menjalankan 1→2→3→4 sekaligus dan bisa disalin.

## Batas jujur

- Hanya video milik sendiri / berlisensi; checkbox kepemilikan wajib.
- Render dari file HP jalan langsung di halaman ini (canvas + MediaRecorder browser). Mengambil video dari link platform tetap lewat cara resmi platform atau yt-dlp/ffmpeg di mesin sendiri karena CORS/login/DRM.
- Skor momen bukan jaminan viral. API key sendiri bisa berbayar; utamakan manual/offline selama uang masuk US$0.

## Tes

`node tes.js` — suite aplikasi. Modul filler: `node tes-filler.js` 10/10. Regresi bug SapuBug: `node tes-regresi-bug.js` 16/16 (insert, reset bar, bekas lama, layout, progress, streaming anti-blank, HEAD/Range, render VPS). Agent VPS: `python3 agent-vps/tes_agent.py` 5/5 (Ollama tiruan lokal). Tes browser HP 390×844: 12/12 (alur utama, gabungan sorotan, preview hasil+download, kirim agent lokal, penolakan alamat berbahaya). Tes gerak nyata video diam 6 dtk lalu bergerak 6 dtk: skor gerak per bagian 0, 0, 60, 68; sorotan terpilih 00:06–00:12 karena gerak tertinggi. Tes video nyata di Chromium headless: file 1280×720 6 detik dipotong 1–4 detik menjadi hasil 540×960 ada suara, preview hasil tampil dan bisa diputar sebelum unduh.

## Deploy

Cloudflare Pages proyek `studio-klip` lewat `deploy.py` (satu kartu persetujuan). Yang terbit `index.html` saja.

## Dokumentasi

- [DOKUMENTASI-ALUR-LENGKAP.md](DOKUMENTASI-ALUR-LENGKAP.md) — alur lengkap dari pembuatan aplikasi sampai download hasil clip.
- [AGENT-BUG-STUDIO-KLIP.md](AGENT-BUG-STUDIO-KLIP.md) — **SapuBug, 1 agent AI khusus analisa & perbaikan bug Studio Klip** (keputusan pemilik 2026-12-22): jobdesk, cara panggil, peta bug riwayat pemilik, cara kerja, tes regresi `tes-regresi-bug.js`.
- [TIM-DOKUMENTASI.md](TIM-DOKUMENTASI.md) — **GitHub Copilot ditetapkan pemilik 2026-12-22 sebagai tim dokumentasi repo ini**, khusus dokumentasi biar tidak terbagi: jobdesk dan cara kerjanya.
- [.github/muse-instructions.md](.github/muse-instructions.md) — instruksi kerja Copilot di repo ini.
- [KERANGKA-TAMPILAN.md](KERANGKA-TAMPILAN.md) — kerangka berpikir struktur tampilan yang dikunci.
- [STATUS-2026-12-21.md](STATUS-2026-12-21.md) — riwayat status, tes, dan deployment per tahap.

## Lisensi MIT — repo `studio-klip-mang-ojay`

Lisensi **MIT** (lihat `LICENSE`). **Keputusan pemilik 2026-12-22 siang: repo dipublikkan sekarang dan namanya sesuai nama aplikasi, `studio-klip-mang-ojay`, agar tidak bingung; GitHub Copilot adalah tim dokumentasi repo ini.** Repo ini **Public** di `github.com/sbsojay-blip/studio-klip-mang-ojay` dan paket MIT 20 file sudah ter-push serta terverifikasi pada 2026-12-22 13:55 WIB (commit paket `45b7da6`, lisensi terdeteksi GitHub: MIT). Aplikasi live gratis di `studio-klip.pages.dev`, footer-nya menunjuk repo ini. Batas jujur: Copilot sudah ditetapkan sebagai tim dokumentasi lewat `TIM-DOKUMENTASI.md` dan `.github/muse-instructions.md`, tetapi belum terbukti sudah membaca/mengerjakan repo ini — jangan klaim Copilot sudah bekerja sebelum ada bukti itu.

Batas: tampilan/tombol di HP pemilik belum teruji visual; pelengkap AutoClip (smart reframing ikut pembicara dll.) masih teks rencana agent. Atribusi pola: lihat NOTICE.md.

Isi gabungan pembahasan clipper: Klip Viral (pilih momen + preset Speed Clip / CapCut Style / Cinematic Pro), Clip Motion (panel brief + 12 template motion + ducking musik), Gaya Klip (7 gaya edit + cover + caption), Batch Shorts (jadwal batch), dan pelengkap AutoClip (satu analisis semua platform, smart reframing mengikuti pembicara, takarir terjemahan + baris asli, paket gaya portabel, kalender terbit anti-dobel).

Bonus tahap 3 (pola Studio Maliki 2.0 @malikifsaputra, ditulis ulang offline): rencana pembicara aktif — cocokkan gerak mulut dengan suara, yang ketawa/diam tidak disorot, kamera sumber pindah → bingkai lompat saat itu juga; subtitle naik kelas — kata penting hijau, emoji secukupnya, judul pembuka 2 detik, zoom halus kata pemikat; B-roll film dari video sendiri atau Pixabay dengan kunci API gratis sendiri (simpan di mesin, jangan tempel di aplikasi/chat), zoom pelan agak gelap. Aplikasi aslinya gratis untuk konten sendiri dan dilarang dijual lagi, jadi tidak dipasang/dibundel; deteksi wajah/gerak mulut + render sungguhan jalan di mesin sendiri.

Bonus tahap 3 paket siap posting (pola perpustakaan Maliki, ditulis ulang orisinal): tiap klip dapat `klip-NN-sampul.jpg` + `klip-NN-unggahan.txt`, caption editable, geser batas ±1 detik lalu render klip itu saja, subtitle ON/OFF, rasio 9:16/4:5, suara -14 LUFS, cek klaim judul terhadap transkrip (angka karangan ditolak), video >40 menit dianalisa per bagian, cache unduhan/subtitle, pesan galat jelas per penyebab, alur konten suara topik→hook→naskah→VO WAV+SRT. Gaya baru: Lime Box, Hook Neon, Serif Elegan, Kertas Sobek, Split Podcast. Lisensi aslinya Nonkomersial Maliki Studio 1.0 (gratis usaha sendiri, dilarang dijual lagi; Klip HP GPL-3.0) — installer tidak diunduh/dibundel/dijual, ini implementasi orisinal MIT.

Panel Style DNA + Brand (pola tutorial AI video editor @fuad.makarim, ditulis ulang orisinal): 3 video referensi channel sama → guideline 16 elemen, dipisah terukur vs tebakan, brand/jam posting/starter style tersimpan di browser HP, 3 gerbang approve naskah→storyboard→video final, loudness -14 LUFS. Kit berbayar, ElevenLabs, dan penjadwal afiliasi aslinya tidak dipakai.


## Agent lebih pintar + agent VPS pemilik

- **Transkripsi suara browser** (di Dapur AI): bila browser menyediakan SpeechRecognition, video yang di-insert diputar dan didengarkan lewat mikrofon HP; hasil masuk kolom transkrip bertimestamp. Jujur: di Chrome pengenalan suara bisa diproses layanan Google — jangan untuk video rahasia. Bila tidak tersedia, aplikasi memberi pesan jelas dan jalur tempel transkrip/agent sendiri.
- **Sorotan gabungan**: agent lokal menilai transkrip (50%) + energi suara (25%) + gerak antar-frame (25%), menampilkan sorotan terpilih vs bagian dilewati beserta skor komponen dan alasan.
- **Agent sendiri/VPS LightVela-Hermes-Ollama, gratis publik tanpa token (amal)**: paket `agent-vps/` bridge loopback + Cloudflare Quick Tunnel gratis (`trycloudflare.com`, tanpa domain/port publik/secret). Filter: maks 5 render/hari/IP, satu antrean sekali jalan, file maks 100 MB, klip maks 3 menit, hasil kedaluwarsa 1 jam; sisa jatah tampil di aplikasi. Alamat tunnel terisi bawaan, berubah tiap tunnel restart. Langkah: `agent-vps/README.md`, pasang via `agent-vps/pasang-tunnel.sh` oleh HQ bot.

## Progress, voice Jawa medok, dan AI penerjemah

Sesudah tombol **AI Buat Clip** ada kotak **Proses AI** dengan dua bar dan persentase besar yang terlihat: **Analisis 0–100%** (deteksi, transkrip, energi suara per bagian, gerak antar-frame per bagian, memilih sorotan) dan **Rendering 0–100%** (terjemahan bila dipilih, lalu render clip). Persentase tidak disembunyikan sesudah selesai.

Di setting style bawah preview ada kotak padat **Voice over AI dari transkrip/subtitle**. Semua suara TTS HP/browser yang terbaca ditampilkan, terkelompok **Jawa medok / Ngapak**, **Natural / Neural / Online**, lalu per bahasa. Otomatis mengutamakan perempuan Jawa medok Ngapak yang nyaman didengar bila tersedia, bukan Jawa halus kaku; bila belum ada di HP, dipakai perempuan Indonesia paling natural. Mengganti pilihan suara langsung memutar contoh pilihan itu, dan teks contoh mengikuti bahasa suara/bahasa tujuan, bukan teks Indonesia terus. Pilihan tersimpan di HP. Mode hasil: VO + suara asli pelan (ducking), VO saja, atau suara asli saja.

Pilihan **bahasa asal subtitle** dan **bahasa tujuan voice + subtitle** padat di kotak yang sama, terkelompok sering dipakai, bahasa daerah Indonesia (Aceh, Bali, Banjar, Bugis, Gorontalo, Madura, Makassar, Minangkabau, Nias, Rejang, Sasak, Jawa, Sunda), dan semua bahasa dunia yang kodenya dikenal browser. Bahasa sumber **otomatis terdeteksi** dari transkrip/subtitle memakai LanguageDetector AI bawaan Chrome bila tersedia, dengan cadangan deteksi aksara/kata kunci lokal untuk bahasa nasional dan logat daerah. Baris di atas tombol Terjemahkan selalu menampilkan **bahasa terdeteksi + kode + keyakinan**, **bahasa tujuan**, dan apakah suara TTS sumber/tujuan terbaca di HP. Tombol **Terjemahkan subtitle & voice** menerjemahkan segmen transkrip/subtitle; saat AI Buat Clip/render, subtitle yang tampil di video, file subtitle `.srt` hasil, dan voice over mengikuti bahasa tujuan. Bahasa lain memakai Translator API bawaan Chrome di perangkat bila tersedia (gratis lokal/browser; paket bahasa bisa diunduh sekali dan memakai data/storage). Jawa medok memakai adaptasi lokal kamus/frasa Ngapak di perangkat, bukan model cloud, jadi periksa hasilnya. Bila browser/HP/pasangan bahasa belum mendukung, aplikasi jujur memakai teks asli dan tidak mengklaim sudah diterjemahkan; jalur lain tempel subtitle terjemahan sendiri atau agent VPS pemilik.

Jujur soal file hasil: preview dengar memakai mesin Text-to-speech HP/browser (`speechSynthesis`, Jawa medok natural bila tersedia di HP); VO yang masuk file hasil disintesis TTS di VPS (`espeak-ng` Indonesia/Jawa/Mandarin, ffmpeg `flite` Inggris) — robotik dibanding suara HP, dan render ditolak jujur bila mesin TTS bahasa itu belum terpasang di VPS.

## Audit tombol/menu + anti-macet

Semua tombol/menu permukaan dan Dapur AI diaudit di Chromium ukuran HP: link/file, 12 chip style, voice/bahasa/penerjemah, transkrip browser, agent sendiri (salin/kirim alamat berbahaya ditolak/pakai jawaban), Style DNA semua field, tandai/geser/preview potongan, mode/resolusi/teks/bar, render manual, batal render, AI Buat Clip, download video/subtitle. Kotak progress persentase berada tepat sesudah tombol AI Buat Clip, sebelum status agent. Analisis tidak lagi memutar seluruh video: gerak dibaca dari maksimal 56 sampel tersebar, suara file besar/batas 12 detik dilewati jujur, watchdog analisis 45 detik lanjut dari data yang ada agar tidak macet menunggu. Tombol Batalkan render tampil dekat progress saat rendering. Transkripsi browser menambahkan baris tanpa menghapus transkrip lama. Link video langsung yang belum termuat 15 detik diberi status jelas.

## Perbaikan menyeluruh 2026-12-22 (digabung)

- Voice over mode ducking/VO saja kini benar-benar masuk file hasil:
  disintesis TTS di VPS (`espeak-ng` untuk Indonesia/Jawa/Mandarin/dll,
  ffmpeg flite khusus Inggris). Bila mesin TTS bahasa itu belum terpasang
  di VPS, render ditolak dengan pesan jelas — bukan hasil diam-diam tanpa VO.
- Hasil render selalu punya stream audio AAC; stream audio terkeras yang
  dipilih, sumber bisu diberi audio senyap + peringatan jujur di UI.
- Subtitle dibakar sebagai ASS (libass): bungkus baris otomatis, font
  Noto Sans CJK untuk Mandarin/Jepang/Korea, karakter `%` aman, sampai
  200 segmen tanpa tumpang tindih.
- Keamanan: escaping HTML panel sorotan (anti-XSS), Content-Security-Policy
  di `_headers`, token pemilik opsional `Authorization: Bearer` tanpa batas,
  file hasil bertanda tangan HMAC (`fileSig`/`fileExp`).
- Render: cancel semua tahap (termasuk abort upload saat bar dikosongkan),
  polling status retry 20x + batas 20 menit + lanjutkan job sesudah reload,
  analisis suara stereo (semua kanal), style chip manual tidak ditimpa saran.
  Antrean tetap satu sekali jalan; batas amal 5/hari/IP, 100 MB, 3 menit.
- CI GitHub Actions menjalankan semua tes. Rincian: `PERBAIKAN-2026-12-22.md`.
