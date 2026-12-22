#!/usr/bin/env python3
"""Tes nyata bridge agent VPS dengan Ollama tiruan lokal (tanpa secret)."""
import base64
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
    import tempfile as _tf
    _td_auth = _tf.mkdtemp()
    _pair_file = os.path.join(_td_auth, "pairing-sampai.txt")
    env = dict(os.environ,
               STUDIO_KLIP_AGENT_PORT="18791",
               STUDIO_KLIP_TOKEN_HASH_FILE=os.path.join(_td_auth, "token-hash.txt"),
               STUDIO_KLIP_PAIR_FILE=_pair_file,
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
        assert health["tokenTerpasang"] is False and health["pairingTerbuka"] is False, health
        # Lewat tunnel tanpa token ditolak; pairing tertutup ditolak.
        tunnel = {"Cf-Connecting-IP": "203.0.113.9", "Host": "acak.trycloudflare.com"}
        kode, _, ditolak = minta("http://127.0.0.1:18791/health", headers_tambahan=tunnel)
        assert kode == 401, (kode, ditolak)
        token_tes = "t" * 64
        kode, _, ditolak = minta("http://127.0.0.1:18791/pair", {"token": token_tes},
                                 origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 403, (kode, ditolak)
        # HQ membuka jendela pairing lokal 10 menit; HP memasangkan token.
        open(_pair_file, "w").write(str(time.time() + 600))
        kode, _, paired = minta("http://127.0.0.1:18791/pair", {"token": token_tes},
                                origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 200 and paired["ok"], (kode, paired)
        assert not os.path.exists(_pair_file)
        auth = dict(tunnel, Authorization="Bearer " + token_tes)
        kode, _, health = minta("http://127.0.0.1:18791/health", headers_tambahan=auth)
        assert kode == 200 and health["tokenTerpasang"], health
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
                         "Authorization": "Bearer " + token_tes,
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
            assert status.get("fileSig") and status.get("fileExp"), status
            # File tanpa tanda tangan lewat tunnel ditolak.
            try:
                urllib.request.urlopen(urllib.request.Request(
                    f"http://127.0.0.1:18791/render/{job['id']}/file", headers=tunnel), timeout=10)
                raise AssertionError("file tanpa sig harus 401")
            except urllib.error.HTTPError as e:
                assert e.code == 401, e.code
            urllib.request.urlretrieve(
                f"http://127.0.0.1:18791/render/{job['id']}/file?sig={status['fileSig']}&exp={status['fileExp']}", hasil)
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
                    f"http://127.0.0.1:18791/render/{job['id']}/file?sig={status['fileSig']}&exp={status['fileExp']}&unduh=1&nama=SK-tes.mp4",
                    timeout=30) as r:
                disp = r.headers.get("Content-Disposition", "")
                assert "attachment" in disp and "SK-tes.mp4" in disp, disp
                r.read()
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job['id']}/file?sig={status['fileSig']}&exp={status['fileExp']}",
                    timeout=30) as r:
                assert not r.headers.get("Content-Disposition"), r.headers
                r.read()
        print("tes agent VPS 13/13 lulus: pairing token tunnel, auth tolak/terima, file sig, health+renderVps, analisis Ollama tiruan, CORS izin, CORS tolak, tugas salah ditolak, upload render ffmpeg nyata, progress 100%, hasil 720x1280, download attachment ?unduh=1")
    finally:
        proc.terminate()
        ollama.shutdown()


if __name__ == "__main__":
    main()
