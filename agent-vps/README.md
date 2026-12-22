# Agent VPS Studio Klip — render ffmpeg pemilik tanpa Tailscale

Jalur utama (keputusan pemilik 2026-12-22, tanpa Tailscale):
**Cloudflare Quick Tunnel gratis** + **token pemilik pairing**.

- Quick Tunnel: gratis, tanpa domain, tanpa akun Cloudflare, tanpa port
  publik. `cloudflared` di VPS membuka koneksi keluar dan memberi alamat
  acak `https://*.trycloudflare.com`. Alamat berubah tiap tunnel restart.
- Domain pemilik di Cloudflare: tidak ada (cek 2026-12-22, zones kosong),
  jadi named tunnel beralamat tetap belum bisa; Quick Tunnel penggantinya.
- Keamanan bukan alamat acak: agent mewajibkan token pemilik untuk semua
  akses lewat tunnel (`/clip`, `/render`, status, file, cancel, health).
  Token dibuat acak di HP pemilik saat pairing, tersimpan hanya di browser
  HP itu; VPS menyimpan hash SHA-256 (`token-hash.txt`, chmod 600).
  Tidak ada secret di kode aplikasi publik/repo.
- File hasil preview/download memakai tanda tangan HMAC singkat (2 jam)
  dari status terautentikasi, jadi token pemilik tidak masuk URL.
- Agent tetap bind hanya `127.0.0.1:8791`; jangan port-forward.

## Pasang di VPS (HQ bot yang menjalankan)

1. Taruh folder ini di `/workspace/studio-klip-agent/`.
2. Jalankan `bash pasang-tunnel.sh` — memasang cloudflared resmi bila
   belum ada, membuka jendela pairing 10 menit, memasang systemd
   `studio-klip-agent` + `studio-klip-tunnel`, mencetak `TUNNEL_URL=.../clip`.
3. Laporkan TUNNEL_URL ke pemilik (alamat bukan secret; token gerbangnya).
4. Pemilik: Studio Klip → Dapur AI → Agent + Render VPS → isi TUNNEL_URL
   → ketuk **Buat & pasangkan token** (sekali, dalam 10 menit).
5. Sesudah itu AI Buat Clip render di VPS lewat tunnel. Bila tunnel
   restart dan alamat berubah, ulangi langkah 3–4 alamat saja; token di
   HP tetap sama, pairing tidak perlu diulang kecuali token direset
   (hapus `token-hash.txt` di VPS + buka pairing lagi).

Buka pairing ulang tanpa pasang ulang:
`python3 -c "import time;open('/workspace/studio-klip-agent/pairing-sampai.txt','w').write(str(time.time()+600))"`

## Batas jujur

- Quick Tunnel untuk pemakaian pribadi/testing: tanpa jaminan uptime,
  alamat berubah saat restart, maks 200 request bersamaan (cukup 1 pemilik).
- Upload tetap maks 300 MB di agent; koneksi tunnel bisa lebih lambat
  dari jalur privat. Render tetap ffmpeg VPS, HP tidak render berat.
- CORS hanya `studio-klip.pages.dev`/localhost; origin bukan gerbang
  utama (bisa dipalsukan non-browser), token pemilik gerbangnya.
- Satu render sekali jalan, sumber dihapus sesudah render, hasil
  kedaluwarsa 2 jam, bisa dibatalkan. Endpoint: `POST /pair`,
  `POST /clip`, `POST /render`, `GET /render/<id>`,
  `GET /render/<id>/file?sig=...&exp=...`, `POST /render/<id>/cancel`.

## Tes

```bash
python3 tes_agent.py
```

13/13: pairing tertutup/terbuka, tunnel tanpa token 401, token benar
diterima, file tanpa tanda tangan 401, analisis Ollama tiruan, render
ffmpeg nyata 720×1280, download attachment.
