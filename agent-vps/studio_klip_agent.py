#!/usr/bin/env python3
"""Agent analisis sorotan Studio Klip untuk VPS pemilik.

Keamanan mode amal publik (keputusan pemilik 2026-12-22):
- Hanya bind 127.0.0.1 (tidak pernah port publik dari script ini).
- Publik render gratis tanpa token (amal, 5/hari/IP) lewat Cloudflare
  Quick Tunnel. Token pemilik OPSIONAL satu untuk selamanya: dibuat di
  VPS, hanya hash SHA-256 disimpan di VPS, token tidak ada di kode/repo/
  aplikasi publik/chat; header token benar = render tanpa batas kuota.
- Anti-penyalahgunaan: satu render sekali jalan (job aktif lain ditolak
  429, bukan antre menumpuk), batas upload, batas durasi sumber/clip,
  rate limit per IP untuk render dan analisis, hasil kedaluwarsa
  otomatis, sumber dihapus sesudah render.
- Analisis hanya JSON kecil. Render menerima file video milik pemilik yang
  dikirim eksplisit dari aplikasi, dirender ffmpeg di VPS (tanpa shell),
  sumber dihapus sesudah render, hasil kedaluwarsa otomatis.
- Otak: Ollama lokal VPS (mis. model yang dipakai Hermes), gratis.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"  # sengaja dikunci loopback
PORT = int(os.environ.get("STUDIO_KLIP_AGENT_PORT", "8791"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("STUDIO_KLIP_MODEL", "llama3.2:3b")
MAX_BODY = 64 * 1024
MAX_UPLOAD = int(os.environ.get("STUDIO_KLIP_MAX_UPLOAD_MB", "100")) * 1024 * 1024
MAX_DURASI_SUMBER = int(os.environ.get("STUDIO_KLIP_MAX_DURASI_SUMBER_DETIK", "3600"))
MAX_DURASI_CLIP = int(os.environ.get("STUDIO_KLIP_MAX_DURASI_CLIP_DETIK", "180"))
RATE_RENDER_PER_HARI = int(os.environ.get("STUDIO_KLIP_RATE_RENDER_PER_HARI", "5"))
RATE_CLIP_PER_JAM = int(os.environ.get("STUDIO_KLIP_RATE_CLIP_PER_JAM", "10"))
TOKEN_HASH_FILE = os.environ.get("STUDIO_KLIP_TOKEN_HASH_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "token-pemilik-hash.txt"))
RENDER_DIR = os.environ.get("STUDIO_KLIP_RENDER_DIR", os.path.join(tempfile.gettempdir(), "studio-klip-render"))
HASIL_TTL = int(os.environ.get("STUDIO_KLIP_HASIL_TTL_DETIK", "3600"))
JOBS = {}
JOBS_LOCK = threading.Lock()
RENDER_SEMAPHORE = threading.BoundedSemaphore(1)
ORIGIN_IZIN = {"https://studio-klip.pages.dev"}
RATE = {}
RATE_LOCK = threading.Lock()
ANALISIS_SEMAPHORE = threading.BoundedSemaphore(1)



def origin_diizinkan(origin):
    if not origin:
        return None
    if origin in ORIGIN_IZIN:
        return origin
    if re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$", origin):
        return origin
    return None


def panggil_ollama(payload):
    prompt = (
        "Kamu agent analisis sorotan video Studio Klip Mang Ojay. "
        "Pilih SATU rentang clip terbaik dari data JSON berikut. "
        "Pertimbangkan hook transkrip, skor suara, dan skor gerak. "
        "Jangan mengarang isi di luar data. "
        "Balas HANYA JSON valid: "
        '{"mulai":detik,"selesai":detik,"hook":"kalimat hook","alasan":"alasan singkat sebut transkrip/suara/gerak"}\n\n'
        + json.dumps(payload, ensure_ascii=False)
    )
    body = json.dumps({
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2},
    }).encode()
    req = urllib.request.Request(
        OLLAMA_URL + "/api/generate", data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as resp:
        hasil = json.loads(resp.read().decode())
    teks = str(hasil.get("response", "")).strip()
    awal, akhir = teks.find("{"), teks.rfind("}")
    if awal < 0 or akhir <= awal:
        raise ValueError("model tidak membalas JSON")
    return json.loads(teks[awal:akhir + 1])


def validasi_jawaban(data, payload):
    k = data
    if isinstance(data.get("klip"), list) and data["klip"]:
        k = data["klip"][0]
    mulai = float(k["mulai"])
    selesai = float(k["selesai"])
    if mulai < 0 or not selesai > mulai or selesai - mulai > MAX_DURASI_CLIP:
        raise ValueError("rentang clip dari model tidak valid")
    durasi = payload.get("durasiVideoDetik")
    if durasi and selesai > float(durasi) + 1:
        raise ValueError("rentang clip melewati durasi video")
    return {
        "mulai": round(mulai, 1),
        "selesai": round(selesai, 1),
        "hook": str(k.get("hook") or k.get("judul") or "")[:160],
        "alasan": str(k.get("alasan") or "dipilih agent VPS/Ollama pemilik")[:300],
        "model": MODEL,
    }


def _job_bersih_kedaluwarsa():
    kini = time.time()
    with JOBS_LOCK:
        lama = [k for k, j in JOBS.items() if kini - j.get("dibuat", kini) > HASIL_TTL]
        for k in lama:
            j = JOBS.pop(k)
            for f in (j.get("sumber"), j.get("hasil"), j.get("teksfile")):
                if f:
                    try: os.unlink(f)
                    except OSError: pass


def _job_update(job_id, **kw):
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(kw)


def _ffprobe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-show_entries", "stream=codec_type,width,height", "-of", "json", path],
        capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise ValueError("file bukan video yang bisa dibaca ffmpeg")
    data = json.loads(out.stdout or "{}")
    streams = data.get("streams") or []
    if not any(x.get("codec_type") == "video" for x in streams):
        raise ValueError("file tidak punya aliran video")
    return float((data.get("format") or {}).get("duration") or 0), any(
        x.get("codec_type") == "audio" for x in streams)


def _filter_render(opsi, teksfile, subfiles=None):
    lebar = int(opsi.get("lebar") or 720); tinggi = int(opsi.get("tinggi") or 1280)
    if (lebar, tinggi) not in ((540, 960), (720, 1280), (1080, 1920)):
        lebar, tinggi = 720, 1280
    mode = opsi.get("mode") if opsi.get("mode") in ("blur", "crop", "fit") else "blur"
    if mode == "crop":
        rantai = f"[0:v]scale={lebar}:{tinggi}:force_original_aspect_ratio=increase,crop={lebar}:{tinggi}[v0]"
    elif mode == "fit":
        rantai = f"[0:v]scale={lebar}:{tinggi}:force_original_aspect_ratio=decrease,pad={lebar}:{tinggi}:(ow-iw)/2:(oh-ih)/2:black[v0]"
    else:
        rantai = (f"[0:v]split=2[a][b];"
                  f"[a]scale={lebar}:{tinggi}:force_original_aspect_ratio=increase,crop={lebar}:{tinggi},gblur=sigma=24[bg];"
                  f"[b]scale={lebar}:{tinggi}:force_original_aspect_ratio=decrease[fg];"
                  f"[bg][fg]overlay=(W-w)/2:(H-h)/2[v0]")
    durasi = max(0.1, float(opsi["selesai"]) - float(opsi["mulai"]))
    langkah = []
    if teksfile:
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font_arg = f":fontfile={font}" if os.path.exists(font) else ""
        langkah.append(
            f"drawtext=textfile={teksfile}{font_arg}:fontsize={max(28, lebar//16)}:"
            f"fontcolor=yellow:borderw=3:bordercolor=black:x=(w-text_w)/2:y=h-text_h-{max(48, tinggi//18)}")
    for sub in (subfiles or [])[:40]:
        font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        font_arg = f":fontfile={font}" if os.path.exists(font) else ""
        langkah.append(
            f"drawtext=textfile={sub['file']}{font_arg}:fontsize={max(26, lebar//18)}:"
            f"fontcolor=white:borderw=3:bordercolor=black:x=(w-text_w)/2:y=h-text_h-{max(90, tinggi//9)}:"
            f"enable='between(t,{sub['mulai']:.3f},{sub['selesai']:.3f})'")
    if opsi.get("bar", True):
        langkah.append(f"drawbox=x=0:y=ih-10:w='iw*min(1\\,t/{durasi:.3f})':h=10:color=yellow@0.95:t=fill")
    if langkah:
        rantai += ";[v0]" + ",".join(langkah) + "[v]"
    else:
        rantai += ";[v0]null[v]"
    return rantai


def _render_job(job_id, sumber, opsi):
    hasil = os.path.join(RENDER_DIR, job_id + "-hasil.mp4")
    teksfile = None
    subfiles = []
    proc = None
    try:
        with RENDER_SEMAPHORE:
            with JOBS_LOCK:
                if JOBS.get(job_id, {}).get("status") == "dibatalkan":
                    return
            _job_update(job_id, status="rendering", persen=1, detail="ffmpeg VPS mulai merender")
            durasi_total, ada_audio = _ffprobe(sumber)
            if durasi_total > MAX_DURASI_SUMBER:
                raise ValueError(f"video sumber terlalu panjang (maks {MAX_DURASI_SUMBER//60} menit)")
            mulai = max(0.0, float(opsi.get("mulai") or 0))
            selesai = float(opsi.get("selesai") or min(durasi_total, mulai + 30))
            if durasi_total:
                selesai = min(selesai, durasi_total)
            if selesai <= mulai or selesai - mulai > MAX_DURASI_CLIP:
                raise ValueError(f"rentang render tidak valid (maks {MAX_DURASI_CLIP} detik)")
            opsi["mulai"], opsi["selesai"] = mulai, selesai
            teks = str(opsi.get("teks") or "").strip()[:160]
            if teks:
                teksfile = os.path.join(RENDER_DIR, job_id + "-teks.txt")
                with open(teksfile, "w", encoding="utf-8") as f:
                    f.write(teks)
            for i, seg in enumerate((opsi.get("segmenSubtitle") or [])[:40]):
                try:
                    sm = max(0.0, float(seg.get("mulai") or 0))
                    ss = min(selesai - mulai, float(seg.get("selesai") or sm + 2))
                    st = str(seg.get("teks") or "").strip()[:160]
                except Exception:
                    continue
                if st and ss > sm:
                    sf = os.path.join(RENDER_DIR, f"{job_id}-sub{i}.txt")
                    with open(sf, "w", encoding="utf-8") as f:
                        f.write(st)
                    subfiles.append({"file": sf, "mulai": sm, "selesai": ss})
            cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y",
                   "-ss", f"{mulai:.3f}", "-i", sumber, "-t", f"{selesai-mulai:.3f}",
                   "-filter_complex", _filter_render(opsi, teksfile, subfiles),
                   "-map", "[v]"]
            if ada_audio:
                cmd += ["-map", "0:a:0", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2"]
            else:
                cmd += ["-f", "lavfi", "-t", f"{selesai-mulai:.3f}",
                        "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                        "-map", "1:a:0", "-c:a", "aac", "-b:a", "64k"]
            cmd += ["-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
                    "-preset", "veryfast", "-crf", "21", "-g", "60", "-keyint_min", "60",
                    "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", hasil]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, text=True)
            _job_update(job_id, proc=proc, hasil=hasil, teksfile=teksfile)
            ekor = []
            for baris in proc.stderr:
                ekor.append(baris.strip())
                m = re.search(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", baris)
                if m:
                    t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                    persen = min(99, max(1, round(t / (selesai - mulai) * 100)))
                    _job_update(job_id, persen=persen,
                                detail=f"ffmpeg VPS merender {persen}%")
            kode = proc.wait()
            with JOBS_LOCK:
                dibatalkan = JOBS.get(job_id, {}).get("status") == "dibatalkan"
            if dibatalkan:
                return
            if kode != 0 or not os.path.exists(hasil) or os.path.getsize(hasil) == 0:
                raise RuntimeError("ffmpeg gagal: " + " | ".join(ekor[-3:])[:300])
            _job_update(job_id, status="selesai", persen=100,
                        detail="render VPS selesai, preview hasil siap",
                        ukuran=os.path.getsize(hasil))
    except Exception as e:
        _job_update(job_id, status="gagal", detail=str(e)[:300])
    finally:
        for f in [sumber, teksfile] + [x["file"] for x in subfiles]:
            if f:
                try: os.unlink(f)
                except OSError: pass
        _job_update(job_id, proc=None, sumber=None, teksfile=None)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # jangan log isi payload
        pass

    def ip_klien(self):
        return (self.headers.get("Cf-Connecting-IP") or
                (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip() or
                self.client_address[0])

    def rate_ok(self, jenis, batas, jendela=3600):
        """True bila IP ini masih di bawah batas dalam jendela detik itu."""
        kunci = (jenis, self.ip_klien()); kini = time.time()
        with RATE_LOCK:
            daftar = [t for t in RATE.get(kunci, []) if kini - t < jendela]
            if len(daftar) >= batas:
                RATE[kunci] = daftar; return False
            daftar.append(kini); RATE[kunci] = daftar; return True

    def pemilik(self):
        """True bila header token cocok hash pemilik di VPS. Token salah
        yang dikirim eksplisit -> 'salah' agar pemilik tahu typo, bukan
        diam-diam kena kuota publik. Tanpa header -> False (publik)."""
        auth = self.headers.get("Authorization", "")
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else (self.headers.get("X-Studio-Token", "") or "").strip()
        if not token:
            return False
        if not self.rate_ok("token-salah", 30, 3600):
            return "salah"
        try:
            with open(TOKEN_HASH_FILE) as f:
                tersimpan = f.read().strip().lower()
        except OSError:
            return "salah"
        cocok = bool(tersimpan) and hmac.compare_digest(
            hashlib.sha256(token.encode()).hexdigest(), tersimpan)
        return True if cocok else "salah"

    def sisa_render_hari_ini(self):
        kunci = ("render", self.ip_klien()); kini = time.time()
        with RATE_LOCK:
            daftar = [t for t in RATE.get(kunci, []) if kini - t < 86400]
            RATE[kunci] = daftar
            return max(0, RATE_RENDER_PER_HARI - len(daftar))

    def kirim_json(self, kode, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(kode)
        origin = origin_diizinkan(self.headers.get("Origin", ""))
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        origin = origin_diizinkan(self.headers.get("Origin", ""))
        if not origin:
            self.kirim_json(403, {"error": "origin tidak diizinkan"})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Studio-Opsi, X-Studio-Nama, Authorization, X-Studio-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        jalur = self.path.split("?")[0].rstrip("/")
        if jalur in ("", "/health"):
            ollama_ok = False
            try:
                with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=3) as r:
                    ollama_ok = r.status == 200
            except Exception:
                ollama_ok = False
            pemilik = self.pemilik()
            if pemilik == "salah":
                self.kirim_json(401, {"error": "token pemilik tidak cocok"}); return
            self.kirim_json(200, {"ok": True, "layanan": "studio-klip-agent",
                                  "ollama": ollama_ok, "model": MODEL,
                                  "renderVps": bool(shutil.which("ffmpeg")),
                                  "maksUploadMB": MAX_UPLOAD // 1048576,
                                  "publikTanpaToken": True,
                                  "pemilik": bool(pemilik),
                                  "maksRenderPerHariPerIp": RATE_RENDER_PER_HARI,
                                  "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini(),
                                  "maksDurasiClipDetik": MAX_DURASI_CLIP,
                                  "maksDurasiSumberDetik": MAX_DURASI_SUMBER,
                                  "hasilTtlDetik": HASIL_TTL})
        elif jalur == "/kuota":
            pemilik = self.pemilik()
            if pemilik == "salah":
                self.kirim_json(401, {"error": "token pemilik tidak cocok — periksa token di Dapur AI"}); return
            self.kirim_json(200, {"ok": True, "pemilik": bool(pemilik),
                                  "maksRenderPerHariPerIp": RATE_RENDER_PER_HARI,
                                  "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini(),
                                  "maksUploadMB": MAX_UPLOAD // 1048576,
                                  "maksDurasiClipDetik": MAX_DURASI_CLIP})
        elif self.path.startswith("/render/"):
            self.tangani_render_get()
        else:
            self.kirim_json(404, {"error": "tidak ditemukan"})


    def tangani_render_get(self):
        _job_bersih_kedaluwarsa()
        bagian = [x for x in self.path.split("?")[0].split("/") if x]
        if len(bagian) not in (2, 3) or bagian[0] != "render":
            self.kirim_json(404, {"error": "job render tidak ditemukan"}); return
        job_id = bagian[1]
        if not re.fullmatch(r"[0-9a-f]{32}", job_id):
            self.kirim_json(404, {"error": "job render tidak ditemukan"}); return
        with JOBS_LOCK:
            job = dict(JOBS.get(job_id) or {})
        if not job:
            self.kirim_json(404, {"error": "job render tidak ditemukan/kedaluwarsa"}); return
        if len(bagian) == 2:
            balasan = {"id": job_id, "status": job.get("status"),
                       "persen": job.get("persen", 0),
                       "detail": job.get("detail", ""),
                       "ukuran": job.get("ukuran")}
            self.kirim_json(200, balasan); return
        if bagian[2] != "file" or job.get("status") != "selesai" or not job.get("hasil") or not os.path.exists(job["hasil"]):
            self.kirim_json(404, {"error": "hasil render belum siap"}); return
        path = job["hasil"]; ukuran = os.path.getsize(path)
        awal, akhir = 0, ukuran - 1
        m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
        status = 200
        if m and (m.group(1) or m.group(2)):
            if not m.group(1):  # suffix range: N byte terakhir
                awal = max(0, ukuran - int(m.group(2)))
            else:
                awal = int(m.group(1))
                if m.group(2): akhir = min(int(m.group(2)), ukuran - 1)
            if awal > akhir or awal >= ukuran:
                self.send_response(416); self.send_header("Content-Range", f"bytes */{ukuran}")
                self.end_headers(); return
            status = 206
        self.send_response(status)
        origin = origin_diizinkan(self.headers.get("Origin", ""))
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin); self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "video/mp4")
        # ?unduh=1 -> paksa unduh (tombol download lintas-origin dari
        # studio-klip.pages.dev ke VPS/Tailscale; atribut download HTML
        # diabaikan browser untuk lintas-origin sehingga tanpa header ini
        # klik download hanya menavigasi/memutar video, bukan mengunduh).
        kueri = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if kueri.get("unduh", [""])[0] == "1":
            nama = re.sub(r"[^A-Za-z0-9._-]", "_", kueri.get("nama", ["SK-hasil.mp4"])[0])[:80] or "SK-hasil.mp4"
            if not nama.lower().endswith(".mp4"):
                nama += ".mp4"
            self.send_header("Content-Disposition", f'attachment; filename="{nama}"')
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Expose-Headers", "Content-Range, Content-Length, Accept-Ranges")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(akhir - awal + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {awal}-{akhir}/{ukuran}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(path, "rb") as f:
            f.seek(awal); sisa = akhir - awal + 1
            while sisa > 0:
                potong = f.read(min(262144, sisa))
                if not potong: break
                self.wfile.write(potong); sisa -= len(potong)

    def tangani_render_post(self):
        if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
            self.kirim_json(403, {"error": "origin tidak diizinkan"}); return
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.kirim_json(503, {"error": "ffmpeg belum terpasang di VPS"}); return
        try:
            panjang = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            panjang = 0
        if panjang <= 0 or panjang > MAX_UPLOAD:
            self.kirim_json(413, {"error": f"file kosong atau lebih dari {MAX_UPLOAD//1048576} MB"}); return
        try:
            opsi = json.loads(base64.urlsafe_b64decode(
                self.headers.get("X-Studio-Opsi", "") + "==").decode())
            assert isinstance(opsi, dict) and opsi.get("milik") is True
            float(opsi.get("mulai") or 0); float(opsi.get("selesai") or 0)
        except Exception:
            self.kirim_json(400, {"error": "opsi render tidak valid / kepemilikan belum dicentang"}); return
        try:
            if float(opsi.get("selesai") or 0) - float(opsi.get("mulai") or 0) > MAX_DURASI_CLIP:
                self.kirim_json(400, {"error": f"clip maks {MAX_DURASI_CLIP} detik"}); return
        except (TypeError, ValueError):
            self.kirim_json(400, {"error": "rentang render tidak valid"}); return
        _job_bersih_kedaluwarsa()
        with JOBS_LOCK:
            sibuk = any(j.get("status") in ("antre", "rendering") for j in JOBS.values())
        pemilik = self.pemilik()
        if pemilik == "salah":
            self.kirim_json(401, {"error": "token pemilik tidak cocok — periksa token di Dapur AI, atau kosongkan untuk render publik 5/hari"}); return
        if sibuk:
            self.kirim_json(429, {"error": "satu antrean render sedang jalan, coba lagi sebentar lagi", "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini()}); return
        if not pemilik and not self.rate_ok("render", RATE_RENDER_PER_HARI, 86400):
            self.kirim_json(429, {"error": f"jatah {RATE_RENDER_PER_HARI} render hari ini untuk alamat IP ini sudah habis, coba lagi besok",
                                  "sisaRenderHariIni": 0}); return
        os.makedirs(RENDER_DIR, exist_ok=True)
        job_id = uuid.uuid4().hex
        sumber = os.path.join(RENDER_DIR, job_id + "-sumber.video")
        sisa = panjang
        try:
            with open(sumber, "wb") as f:
                while sisa > 0:
                    potong = self.rfile.read(min(262144, sisa))
                    if not potong: raise IOError("upload terputus")
                    f.write(potong); sisa -= len(potong)
        except Exception as e:
            try: os.unlink(sumber)
            except OSError: pass
            self.kirim_json(400, {"error": "upload gagal: " + str(e)[:160]}); return
        with JOBS_LOCK:
            JOBS[job_id] = {"status": "antre", "persen": 0, "dibuat": time.time(),
                            "detail": "file diterima VPS, antre render ffmpeg",
                            "sumber": sumber}
        threading.Thread(target=_render_job, args=(job_id, sumber, opsi), daemon=True).start()
        self.kirim_json(202, {"id": job_id, "status": "antre", "persen": 0, "pemilik": bool(pemilik),
                              "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini(),
                              "detail": "file diterima VPS, antre render ffmpeg"})

    def do_POST(self):
        if self.path.rstrip("/") == "/render":
            self.tangani_render_post(); return
        m = re.fullmatch(r"/render/([0-9a-f]{32})/cancel", self.path.rstrip("/"))
        if m:
            if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
                self.kirim_json(403, {"error": "origin tidak diizinkan"}); return
            with JOBS_LOCK:
                job = JOBS.get(m.group(1))
                proc = job.get("proc") if job else None
                if job: job.update(status="dibatalkan", detail="render dibatalkan pemilik")
            if proc:
                try: proc.terminate()
                except Exception: pass
            self.kirim_json(200, {"ok": True, "status": "dibatalkan"}); return
        if self.path.rstrip("/") != "/clip":
            self.kirim_json(404, {"error": "pakai POST /clip"})
            return
        if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
            self.kirim_json(403, {"error": "origin tidak diizinkan"})
            return
        try:
            panjang = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            panjang = 0
        if panjang <= 0 or panjang > MAX_BODY:
            self.kirim_json(413, {"error": "payload kosong atau lebih dari 64 KB"})
            return
        try:
            payload = json.loads(self.rfile.read(panjang).decode())
        except Exception:
            self.kirim_json(400, {"error": "payload bukan JSON valid"})
            return
        if not isinstance(payload, dict) or payload.get("tugas") != "analisa-sorotan-studio-klip":
            self.kirim_json(400, {"error": "tugas tidak dikenali"})
            return
        pemilik = self.pemilik()
        if pemilik == "salah":
            self.kirim_json(401, {"error": "token pemilik tidak cocok — periksa token di Dapur AI"}); return
        if not pemilik and not self.rate_ok("clip", RATE_CLIP_PER_JAM):
            self.kirim_json(429, {"error": f"batas {RATE_CLIP_PER_JAM} analisis per jam per IP, coba lagi nanti"}); return
        if not ANALISIS_SEMAPHORE.acquire(blocking=False):
            self.kirim_json(429, {"error": "analisis lain sedang jalan, coba lagi sebentar lagi"}); return
        # Batasi yang diteruskan ke model; abaikan field lain dari pengirim.
        bersih = {k: payload.get(k) for k in (
            "sumber", "platform", "jenis", "durasiVideoDetik", "durasiKlipDetik",
            "style", "fokus", "transkrip", "sorotanLokal", "dilewatiLokal")}
        bersih["transkrip"] = str(bersih.get("transkrip") or "")[:20000]
        try:
            jawaban = validasi_jawaban(panggil_ollama(bersih), bersih)
        except urllib.error.URLError:
            self.kirim_json(502, {"error": "Ollama VPS tidak terjangkau di " + OLLAMA_URL +
                                   ". Pastikan Ollama jalan dan model " + MODEL + " sudah ada."})
            return
        except Exception as e:
            self.kirim_json(502, {"error": "agent VPS gagal menganalisis: " + str(e)[:200]})
            return
        finally:
            ANALISIS_SEMAPHORE.release()
        self.kirim_json(200, jawaban)


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"studio-klip-agent jalan di http://{HOST}:{PORT} (loopback saja), model {MODEL}")
    server.serve_forever()
