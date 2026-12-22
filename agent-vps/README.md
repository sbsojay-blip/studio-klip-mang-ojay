# Agent VPS Studio Klip — render ffmpeg gratis publik tanpa Tailscale, tanpa token

Jalur utama (keputusan pemilik 2026-12-22, tanpa Tailscale, amal):
**Cloudflare Quick Tunnel gratis, publik tanpa token**.

- Quick Tunnel: gratis, tanpa domain, tanpa akun Cloudflare, tanpa port
  publik. `cloudflared` di VPS membuka koneksi keluar dan memberi alamat
  acak `https://*.trycloudflare.com`. Alamat berubah tiap tunnel restart;
  installer tidak me-restart tunnel yang sudah jalan agar alamat tetap.
- Tanpa token/API key/secret sama sekali. Siapa pun bisa render gratis.
- Anti-penyalahgunaan di agent: satu render sekali jalan (job aktif lain
  ditolak 429, bukan antre menumpuk), upload maks 100 MB, video sumber
  maks 60 menit, clip maks 180 detik, maksimal 5 render/hari/IP dan
  10 analisis/jam/IP, satu analisis sekali jalan, sumber dihapus sesudah
  render, hasil kedaluwarsa 1 jam.
- Agent tetap bind hanya `127.0.0.1:8791`; jangan port-forward.
- CORS hanya `studio-klip.pages.dev`/localhost untuk browser.

## Pasang di VPS (HQ bot yang menjalankan)

1. Taruh folder ini di `/workspace/studio-klip-agent/`.
2. Jalankan `bash pasang-tunnel.sh` — memasang cloudflared resmi bila
   belum ada, membersihkan sisa pairing/token lama, memasang systemd
   `studio-klip-agent` + `studio-klip-tunnel`, mencetak `TUNNEL_URL=.../clip`.
3. Laporkan TUNNEL_URL; alamat itu diisi sebagai alamat bawaan aplikasi.
4. Pengguna langsung: insert video → centang kepemilikan → AI Buat Clip.
   Tidak ada buat/pasang token.

## Batas jujur

- Quick Tunnel tanpa jaminan uptime, alamat berubah saat tunnel restart,
  maks 200 request bersamaan; satu render sekali jalan tetap dijaga agent.
- Endpoint: `GET /health`, `GET /kuota`, `POST /clip`, `POST /render`,
  `GET /render/<id>`, `GET /render/<id>/file`, `POST /render/<id>/cancel`.

## Tes

```bash
python3 tes_agent.py
```

Publik tanpa token lewat tunnel, batas clip 180 detik, analisis Ollama
tiruan, render ffmpeg nyata 720×1280, download attachment.

## Token pemilik selamanya (opsional)
Publik tanpa token 5 render/hari/IP. Installer membuat token pemilik sekali
di `token-pemilik.txt` (chmod 600) bila belum ada dan tidak pernah
menggantinya; agent hanya membaca hash di `token-pemilik-hash.txt`.
Pemilik melihat token sendiri di VPS, menempel sekali di Dapur AI aplikasi
(tersimpan di HP itu) untuk render tanpa batas. Token tidak dicetak installer,
tidak lewat chat/repo/aplikasi publik.
