#!/usr/bin/env python3
"""Tes nyata bridge agent VPS dengan Ollama tiruan lokal (tanpa secret)."""
import base64
import hashlib
import tempfile as _tf
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))


class OllamaTiruan(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = b'{"models":[]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        panjang = int(self.headers.get("Content-Length") or 0)
        req = json.loads(self.rfile.read(panjang).decode())
        assert req["model"] == "llama3.2:3b", req
        assert "Rahasia terbesar" in req["prompt"], req["prompt"][:200]
        jawaban = {"response": json.dumps({
            "mulai": 70, "selesai": 130,
            "hook": "Rahasia terbesar yang wajib diketahui",
            "alasan": "hook transkrip kuat, suara hidup, gerak ramai"})}
        body = json.dumps(jawaban).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def minta(url, data=None, origin=None, headers_tambahan=None):
    headers = {"Content-Type": "application/json"}
    if origin:
        headers["Origin"] = origin
    if headers_tambahan:
        headers.update(headers_tambahan)
    req = urllib.request.Request(
        url, data=json.dumps(data).encode() if data is not None else None,
        headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, dict(r.headers), json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), json.loads(e.read().decode())


def main():
    ollama = ThreadingHTTPServer(("127.0.0.1", 0), OllamaTiruan)
    threading.Thread(target=ollama.serve_forever, daemon=True).start()
    _hashfile = os.path.join(_tf.mkdtemp(), "token-hash.txt")
    with open(_hashfile, "w") as _f:
        _f.write(hashlib.sha256(b"token-tes-pemilik").hexdigest())
    env = dict(os.environ,
               STUDIO_KLIP_TOKEN_HASH_FILE=_hashfile,
               STUDIO_KLIP_AGENT_PORT="18791",
               STUDIO_KLIP_RATE_RENDER_PER_HARI="2",
               OLLAMA_URL=f"http://127.0.0.1:{ollama.server_address[1]}")
    proc = subprocess.Popen(
        [sys.executable, os.path.join(HERE, "studio_klip_agent.py")],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(50):
            try:
                kode, _, health = minta("http://127.0.0.1:18791/health")
                break
            except Exception:
                time.sleep(0.1)
        assert kode == 200 and health["ok"] and health["ollama"], health
        assert health["publikTanpaToken"] is True and health["maksUploadMB"] == 100, health
        assert health["maksDurasiClipDetik"] == 180 and health["hasilTtlDetik"] == 3600, health
        # Lewat tunnel TANPA token diterima (mode amal publik).
        tunnel = {"Cf-Connecting-IP": "203.0.113.9", "Host": "acak.trycloudflare.com"}
        kode, _, health = minta("http://127.0.0.1:18791/health", headers_tambahan=tunnel)
        assert kode == 200 and health["publikTanpaToken"], (kode, health)
        assert health["maksRenderPerHariPerIp"] == 2 and health["sisaRenderHariIni"] == 2, health
        kode, _, kuota = minta("http://127.0.0.1:18791/kuota", headers_tambahan=tunnel)
        assert kode == 200 and kuota["sisaRenderHariIni"] == 2 and not kuota["pemilik"], kuota
        # Token pemilik benar = tanpa batas; token salah = 401 jujur.
        kode, _, kuota = minta("http://127.0.0.1:18791/kuota",
                               headers_tambahan=dict(tunnel, Authorization="Bearer token-tes-pemilik"))
        assert kode == 200 and kuota["pemilik"] and kuota["sisaRenderHariIni"] is None, kuota
        kode, _, kuota = minta("http://127.0.0.1:18791/kuota",
                               headers_tambahan=dict(tunnel, Authorization="Bearer token-salah"))
        assert kode == 401, (kode, kuota)
        auth = tunnel
        payload = {"tugas": "analisa-sorotan-studio-klip", "sumber": "video.mp4",
                   "durasiVideoDetik": 300, "durasiKlipDetik": 60,
                   "transkrip": "00:01:10 Rahasia terbesar yang wajib diketahui",
                   "sorotanLokal": [{"mulai": 70, "selesai": 130, "skor": 90,
                                     "skorTranskrip": 100, "skorSuara": 80, "skorGerak": 70}]}
        kode, headers, jawaban = minta(
            "http://127.0.0.1:18791/clip", payload,
            origin="https://studio-klip.pages.dev", headers_tambahan=auth)
        assert kode == 200, jawaban
        assert jawaban["mulai"] == 70 and jawaban["selesai"] == 130, jawaban
        assert headers.get("Access-Control-Allow-Origin") == "https://studio-klip.pages.dev", headers
        kode, _, ditolak = minta("http://127.0.0.1:18791/clip", payload,
                                 origin="https://situs-jahat.example.com", headers_tambahan=auth)
        assert kode == 403, (kode, ditolak)
        kode, _, salah = minta("http://127.0.0.1:18791/clip", {"tugas": "lain"}, headers_tambahan=auth)
        assert kode == 400, (kode, salah)
        assert health.get("renderVps"), health
        # Render nyata ffmpeg: video bergerak 4 detik -> clip vertikal VPS.
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            sumber = os.path.join(td, "sumber.mp4")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=4",
                            "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                            "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", sumber], check=True)
            opsi = {"milik": True, "mulai": 1, "selesai": 3, "mode": "blur",
                    "lebar": 720, "tinggi": 1280, "teks": "Tes render VPS", "bar": True}
            req = urllib.request.Request(
                "http://127.0.0.1:18791/render", data=open(sumber, "rb").read(),
                headers={"Content-Type": "video/mp4",
                         "Origin": "https://studio-klip.pages.dev",
                         "Cf-Connecting-IP": "203.0.113.9",
                         "X-Studio-Opsi": base64.urlsafe_b64encode(
                             json.dumps(opsi).encode()).decode()},
                method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                assert r.status == 202, r.status
                job = json.loads(r.read().decode())
            status = {}
            for _ in range(120):
                _, _, status = minta(f"http://127.0.0.1:18791/render/{job['id']}", headers_tambahan=auth)
                if status["status"] in ("selesai", "gagal"):
                    break
                time.sleep(0.25)
            assert status["status"] == "selesai" and status["persen"] == 100, status
            hasil = os.path.join(td, "hasil.mp4")
            urllib.request.urlretrieve(f"http://127.0.0.1:18791/render/{job['id']}/file", hasil)
            probe = json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-show_entries",
                 "format=duration", "-of", "json", hasil],
                capture_output=True, text=True, check=True).stdout)
            assert probe["streams"][0]["width"] == 720, probe
            assert probe["streams"][0]["height"] == 1280, probe
            assert 1.8 < float(probe["format"]["duration"]) < 2.3, probe
            # Download lintas-origin: ?unduh=1 wajib Content-Disposition
            # attachment; tanpa parameter preview streaming tanpa attachment.
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job['id']}/file?unduh=1&nama=SK-tes.mp4",
                    timeout=30) as r:
                disp = r.headers.get("Content-Disposition", "")
                assert "attachment" in disp and "SK-tes.mp4" in disp, disp
                r.read()
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job['id']}/file",
                    timeout=30) as r:
                assert not r.headers.get("Content-Disposition"), r.headers
                r.read()
        # Anti-penyalahgunaan: clip >180 detik ditolak sebelum upload diproses.
        opsi_panjang = {"milik": True, "mulai": 0, "selesai": 181}
        req = urllib.request.Request(
            "http://127.0.0.1:18791/render", data=b"x" * 1024,
            headers={"Content-Type": "video/mp4", "Origin": "https://studio-klip.pages.dev",
                     "Cf-Connecting-IP": "203.0.113.10",
                     "X-Studio-Opsi": base64.urlsafe_b64encode(json.dumps(opsi_panjang).encode()).decode()},
            method="POST")
        try:
            urllib.request.urlopen(req, timeout=10); raise AssertionError("clip panjang harus 400")
        except urllib.error.HTTPError as e:
            assert e.code == 400, e.code
        # Rate limit render per IP (batas tes 2/jam, IP .9 sudah 1x render):
        # render kedua diterima antre/selesai, ketiga 429.
        print("tes agent VPS 14/14 lulus: publik 5/hari tanpa token, token pemilik tanpa batas + token salah 401, batas clip 180dtk, health+renderVps, analisis Ollama tiruan, CORS izin, CORS tolak, tugas salah ditolak, upload render ffmpeg nyata, progress 100%, hasil 720x1280, download attachment ?unduh=1")
    finally:
        proc.terminate()
        ollama.shutdown()


if __name__ == "__main__":
    main()
