# Agent VPS Studio Klip — otak analisis + render ffmpeg pemilik

Jembatan agar Studio Klip publik bisa memakai otak agent VPS pemilik
(LightVela/Hermes memakai Ollama lokal `llama3.2:3b`) dan **rendering
ffmpeg di VPS, bukan di HP**, **tanpa token/API key di aplikasi publik
dan tanpa membuka port VPS ke publik**. HP hanya upload file video milik
sendiri + pilihan, lalu menerima preview hasil MP4 + download.

## Cara aman (jalur privat pemilik)

1. Di VPS, taruh folder ini di `/workspace/studio-klip-agent/`.
2. Jalankan bridge (bind hanya `127.0.0.1:8791`):

   ```bash
   cd /workspace/studio-klip-agent
   python3 studio_klip_agent.py
   ```

   Atau pasang `studio-klip-agent.service` sebagai systemd service.
3. Cek lokal di VPS: `curl http://127.0.0.1:8791/health`
   harus membalas `{"ok": true, ..., "ollama": true, "renderVps": true, ...}`.
   Bila `renderVps: false`, pasang ffmpeg di VPS dulu.
   Bila `ollama: false`, jalankan Ollama dulu; bila model belum ada,
   `ollama pull llama3.2:3b` (gratis, sekali unduh).
4. **Gerbang pemilik:** login Tailscale di VPS sebagai node `hermes-wb`
   (hanya pemilik yang bisa), HP pemilik juga masuk tailnet yang sama.
5. Terbitkan hanya ke tailnet pemilik dengan Tailscale **Serve**
   (bukan Funnel, bukan port-forward):

   ```bash
   tailscale serve --bg http://127.0.0.1:8791
   tailscale serve status
   ```

6. Di Studio Klip → Dapur AI → **Agent + Render VPS pemilik**, isi alamat
   hasil Serve, mis. `https://hermes-wb.<nama-tailnet>.ts.net/clip`.
   Alamat tersimpan hanya di browser HP pemilik. Sesudah itu AI Buat Clip
   meng-upload file milik ke VPS, progress upload+render tampil persen,
   hasil MP4 balik untuk preview lalu download. HP tidak render berat.

## Batas keamanan

- Script mengunci bind `127.0.0.1`; satu-satunya jalan masuk dari HP adalah
  Tailscale Serve milik pemilik (ACL tailnet = gerbangnya, bukan token).
- **Jangan** `tailscale funnel`, jangan port-forward, jangan taruh
  token/API key/password di alamat atau di aplikasi publik.
- Analisis hanya JSON ≤64 KB dari origin `studio-klip.pages.dev`
  (atau localhost untuk tes). Render menerima file video milik pemilik
  (maks 300 MB, bisa diubah `STUDIO_KLIP_MAX_UPLOAD_MB`) hanya saat
  AI Buat Clip/render ditekan dan kepemilikan dicentang.
- Render ffmpeg tanpa shell (argumen tetap, teks lewat textfile), satu
  render sekali jalan, sumber dihapus sesudah render, hasil MP4
  kedaluwarsa 2 jam (`STUDIO_KLIP_HASIL_TTL_DETIK`), bisa dibatalkan.
- Endpoint: `POST /clip` analisis, `POST /render` upload+antre,
  `GET /render/<id>` status/persen, `GET /render/<id>/file` hasil
  (Range untuk preview), `POST /render/<id>/cancel` batal.
- Hermes tetap operatornya: Hermes/HQ bot yang memasang, menjalankan, dan
  memantau bridge ini di VPS; bridge memakai Ollama yang sama sebagai otak.

## Tes

```bash
python3 tes_agent.py
```

Tes memakai Ollama tiruan lokal + ffmpeg nyata: health/renderVps, analisis,
CORS izin/tolak, tugas salah ditolak, upload video bergerak, progress
100%, hasil MP4 720×1280 terverifikasi ffprobe.
