# Perbaikan Menyeluruh Studio Klip Mang Ojay — 2026-12-22

Perbaikan dari audit bug (termasuk "hasil render tidak ada suara")
**sudah digabung** ke versi tunnel amal yang sedang berjalan
(2026-12-22 sore). Deploy dan push dilakukan pada sesi pembaruan alamat tunnel
sesudah merge terverifikasi tes. Sesudah
deploy, agent VPS perlu direstart lewat installer tunnel yang sama
(`agent-vps/pasang-tunnel.sh`); installer memasang `espeak-ng` +
`fonts-noto-cjk` secara best-effort dan membuat kunci tanda tangan
file hasil sekali (chmod 600).

Yang dipertahankan dari versi berjalan (tidak regresi): Cloudflare
Quick Tunnel bawaan terisi di aplikasi, render amal publik tanpa
token maks 5/hari/IP + sisa jatah tampil (`GET /kuota`), token
pemilik opsional `Authorization: Bearer` tanpa batas (hash saja di
VPS), file hasil bertanda tangan HMAC (`fileSig`/`fileExp`, tanpa
tanda tangan sah ditolak 403), satu antrean sekali jalan, file maks
100 MB, klip maks 3 menit, tombol AI Buat Clip error tertangkap dan
ditampilkan, alamat lama non-tunnel tidak menimpa tunnel bawaan.

Yang ditolak dari paket perbaikan karena bertabrakan dengan
keputusan pemilik: teks/placeholder jalur privat lama, token agent
`X-Studio-Token` dan token di query URL, panel salin/kirim jawaban
agent, antrean default 3, dan batas longgar 300 MB / klip 10 menit /
hasil 2 jam.

## Suara / voice over
- Pilihan "VO + suara asli pelan" dan "VO saja" kini dikirim ke agent
  (`suaraMode`, `segmenVo`, `bahasaVo`) dan VO disintesis di VPS lalu
  dicampur ke file: `espeak-ng` untuk Indonesia/Jawa (suara id)/
  Mandarin/dll, ffmpeg `flite` khusus Inggris. Bila mesin TTS bahasa
  itu tidak ada di VPS, render ditolak dengan pesan jelas.
  Pasang sekali di VPS: `apt install espeak-ng fonts-noto-cjk`.
- Hasil render selalu punya stream audio AAC 48 kHz. Stream audio
  sumber terkeras dipilih (volumedetect per stream), bukan asal
  stream pertama. Sumber tanpa audio diberi audio senyap dan UI
  menampilkan peringatan; sumber senyap/sangat pelan juga dilaporkan.
- Input ffmpeg disusun benar: semua input dulu, baru opsi output
  (jalur sumber bisu/`anullsrc` teruji render nyata).
- Analisis energi suara di HP membaca semua kanal (stereo), bukan
  kanal kiri saja.

## Subtitle
- Dibakar sebagai ASS lewat libass: bungkus baris otomatis, font
  Noto Sans CJK SC (Mandarin/Jepang/Korea tampil), karakter `%` aman,
  judul + subtitle tidak saling menimpa.
- Maksimum 200 segmen; akhir segmen mengikuti awal segmen berikut,
  tidak lagi dipaksa 3 detik bertumpang tindih. Transkrip tanpa
  timestamp dipecah per kalimat dan disebar sepanjang klip.

## Render / antrean / cancel
- Cancel dihormati di semua tahap (antre, ffprobe, sintesis VO,
  render); status tidak bisa ditimpa balik jadi rendering, dan
  cancel tidak menimpa job yang sudah selesai.
- Mengosongkan bar meng-abort upload dan mengirim cancel ke VPS.
- Polling status: retry kegagalan jaringan sesaat (20x), batas total
  20 menit, ID job disimpan di HP dan pemantauan dilanjutkan
  sesudah halaman dimuat ulang; hasil lama disembunyikan saat render
  baru mulai dan keberhasilan dinilai dari nilai balik render.
- Antrean tetap **satu sekali jalan** (job aktif lain ditolak 429),
  sesuai aturan amal; bukan antrean 3.

## Keamanan
- Panel sorotan meng-escape HTML dari transkrip/jawaban agent
  (anti-XSS); `_headers` memasang Content-Security-Policy,
  X-Content-Type-Options, dan Referrer-Policy.
- Token pemilik tetap opsional lewat header `Authorization: Bearer`
  (tanpa batas kuota); token tidak pernah masuk URL. File hasil
  memakai tanda tangan HMAC `sig`+`exp` berumur hasil (1 jam).
  Header CORS ganda dihapus.
- Unit systemd: `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem`,
  panduan `User=` khusus; service tunnel tetap jalan seperti semula.

## Lainnya
- Pilihan style chip pemilik tidak lagi ditimpa saran deteksi link.
- Sampel gerak yang seek-nya timeout tidak lagi membaca frame lama.
- CI GitHub Actions (`.github/workflows/tes.yml`) menjalankan semua
  tes pada push/PR.

## Tes yang dijalankan (merge)
- `node tes.js`, `node tes-filler.js`, `node tes-regresi-bug.js`.
- `python3 agent-vps/tes_agent.py` — Ollama tiruan + ffmpeg nyata:
  kuota amal + token Bearer, hasil render diprobe stream audio +
  volume, file tanpa/palsu tanda tangan HMAC ditolak 403, sumber
  bisu, subtitle `%`/Mandarin/panjang, VO ducking masuk file, VO
  tanpa mesin TTS ditolak jujur, cancel saat sintesis VO.
- Hasil persis dicatat di `STATUS-2026-12-21.md` bagian merge.

## Batas jujur
- Kualitas suara TTS VPS (espeak-ng/flite) robotik dibanding suara
  natural HP; suara Jawa medok natural tetap hanya untuk preview
  dengar di HP. Untuk VO natural masuk file perlu mesin TTS neural
  di VPS (mis. Piper dengan model Indonesia) — arsitekturnya sudah
  siap, tinggal ganti perintah sintesis di `_sintesis_vo`.
- Tampilan di HP pemilik tetap perlu dibuka sekali untuk bukti visual.
- Merge ini belum di-deploy/push dari sesi merge; sesudah dipasang,
  agent VPS perlu direstart dan `espeak-ng` + `fonts-noto-cjk`
  terpasang di VPS (installer mencoba memasangnya best-effort).

## Render dari link platform (2026-12-22 sore)

Pemilik menegaskan render dari link harus bisa. Alur baru: tempel link
satu video platform → preview → centang milik/berlisensi → AI Buat
Clip → `POST /render-link` lewat Cloudflare tunnel → yt-dlp resmi di
VPS LightVela mengunduh potongan rentang → ffmpeg VPS render 9:16 →
preview hasil → download. Tanpa checkbox ditolak; profil/playlist
ditolak; host di luar daftar platform ditolak anti-SSRF; tanpa
login/cookie/bypass DRM. Filter amal 5 render/hari/IP dan token
pemilik tanpa batas tetap berlaku untuk file maupun link.
