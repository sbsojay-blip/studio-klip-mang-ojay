# Agent VPS Studio Klip — render ffmpeg gratis publik (amal), token pemilik opsional

Jalur utama (keputusan pemilik 2026-12-22, amal):
**Cloudflare Quick Tunnel gratis, publik tanpa token**.

- Quick Tunnel: gratis, tanpa domain, tanpa akun Cloudflare, tanpa port
  publik. `cloudflared` di VPS membuka koneksi keluar dan memberi alamat
  acak `https://*.trycloudflare.com`. Alamat berubah tiap tunnel restart;
  installer tidak me-restart tunnel yang sudah jalan agar alamat tetap.
- Publik tanpa token/API key. Token pemilik opsional satu untuk
  selamanya (header `Authorization: Bearer`, hash saja di VPS) untuk
  render tanpa batas; token tidak pernah masuk URL.
- Anti-penyalahgunaan di agent: satu render sekali jalan (job aktif lain
  ditolak 429, bukan antre menumpuk), upload maks 100 MB, video sumber
  maks 60 menit, clip maks 180 detik, maksimal 5 render/hari/IP dan
  10 analisis/jam/IP, satu analisis sekali jalan, sumber dihapus sesudah
  render, hasil kedaluwarsa 1 jam.
- Agent tetap bind hanya `127.0.0.1:8791`; jangan port-forward.
- CORS hanya `studio-klip.pages.dev`/localhost untuk browser.
- Suara: stream audio terkeras dipilih, hasil selalu AAC 48 kHz,
  sumber bisu/pelan dilaporkan di status job (`peringatan`). Voice
  over ducking/vo disintesis di VPS (`espeak-ng` Indonesia/Jawa/
  Mandarin, ffmpeg `flite` Inggris); tanpa mesin TTS bahasa itu
  render ditolak jujur. Subtitle ASS libass maks 200 segmen, font
  Noto Sans CJK SC. Pasang: `apt install espeak-ng fonts-noto-cjk`
  (installer mencoba best-effort).
- File hasil wajib tanda tangan HMAC: status job selesai memberi
  `fileSig`/`fileExp`; `GET /render/<id>/file?sig=...&exp=...`
  tanpa tanda tangan sah ditolak 403. Kunci di
  `kunci-tanda-file.txt` (chmod 600, dibuat installer sekali).

## Pasang di VPS (HQ bot yang menjalankan)

1. Taruh folder ini di `/workspace/studio-klip-agent/`.
2. Jalankan `bash pasang-tunnel.sh` — memasang cloudflared resmi bila
   belum ada, membersihkan sisa pairing/token lama, memasang systemd
   `studio-klip-agent` + `studio-klip-tunnel`, mencetak `TUNNEL_URL=.../clip`.
3. Laporkan TUNNEL_URL; alamat itu diisi sebagai alamat bawaan aplikasi.
4. Pengguna langsung: insert video atau tempel link satu video platform → centang kepemilikan → AI Buat Clip. Link diambil yt-dlp di VPS, lalu ffmpeg merender.
   Tidak ada buat/pasang token.

## Batas jujur

- Quick Tunnel tanpa jaminan uptime, alamat berubah saat tunnel restart,
  maks 200 request bersamaan; satu render sekali jalan tetap dijaga agent.
- Endpoint: `GET /health`, `GET /kuota`, `POST /clip`, `POST /render`,
  `POST /render-link`,
  `GET /render/<id>`, `GET /render/<id>/file`, `POST /render/<id>/cancel`.

## Tes

```bash
python3 tes_agent.py
```

Publik tanpa token lewat tunnel + kuota, render link yt-dlp tiruan lokal selesai+download, link tanpa kepemilikan/host internal ditolak, token pemilik Bearer,
batas clip 180 detik, analisis Ollama tiruan, render ffmpeg nyata
720×1280 terprobe audio+volume, file HMAC, sumber bisu, subtitle
ASS %/Mandarin, VO ducking masuk file, cancel sintesis VO,
download attachment.

## Token pemilik selamanya (opsional, pairing dari HP)
Publik tanpa token 5 render/hari/IP. Pemilik tidak mengambil file token
dari VPS: installer/HQ membuka jendela pairing sekali 30 menit
(`bash buka-pairing.sh` untuk membuka lagi), pemilik mengetuk tombol
**Buat token pemilik selamanya** di Dapur AI — token acak dibuat di HP,
hanya hash SHA-256 dikirim ke `POST /pair`, agent menyimpan hash di
`token-pemilik-hash.txt` (chmod 600) dan menutup jendela pairing.
Token tersimpan di browser HP pemilik, tidak pernah lewat chat/repo/
aplikasi publik, dan tidak ada file token plaintext di VPS.

## Render dari link platform

`POST /render-link` menerima JSON `{milik:true,url,opsi}` hanya sesudah
checkbox milik/berlisensi di aplikasi. Agent memeriksa metadata dengan
yt-dlp, mengunduh potongan rentang (`--download-sections`, fallback
unduh penuh terbatas bila extractor menolak section), lalu render
ffmpeg yang sama dengan upload file. Progres job: mengunduh 0–45%,
render 45–100%, preview/download file bertanda tangan HMAC.

Keamanan: host dibatasi daftar platform (anti-SSRF/proksi), tanpa
login/cookie/bypass DRM, satu antrean, unduhan maks 100 MB, sumber
maks 60 menit, klip maks 180 detik, publik 5 render/hari/IP, token
pemilik tanpa batas. Installer memasang/memperbarui yt-dlp resmi dan
mencetak `YTDLP_VERSION=...`; health/kuota melaporkan `renderLink`.
