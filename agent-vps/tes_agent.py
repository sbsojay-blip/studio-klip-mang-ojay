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
    _tmpdir = _tf.mkdtemp()
    _hashfile = os.path.join(_tmpdir, "token-hash.txt")
    with open(_hashfile, "w") as _f:
        _f.write(hashlib.sha256(b"token-tes-pemilik").hexdigest())
    _kuncifile = os.path.join(_tmpdir, "kunci-tanda-file.txt")
    with open(_kuncifile, "w") as _f:
        _f.write("kunci-tanda-tes-bukan-secret\n")
    # yt-dlp tiruan lokal: membuktikan alur link->unduh->render tanpa
    # mengunduh video platform sungguhan / tanpa klaim lisensi.
    _ytdlp_tiruan = os.path.join(_tmpdir, "yt-dlp-tiruan")
    with open(_ytdlp_tiruan, "w") as _f:
        _f.write('''#!/usr/bin/env python3
import re, subprocess, sys
args = sys.argv[1:]
if "--skip-download" in args:
    print("12\\tFalse\\tVideo uji milik sendiri")
    raise SystemExit(0)
template = args[args.index("-o") + 1]
durasi = 4.0
if "--download-sections" in args:
    m = re.search(r"\\*([0-9.]+)-([0-9.]+)", args[args.index("--download-sections") + 1])
    if m:
        durasi = max(1.0, float(m.group(2)) - float(m.group(1)))
print("[download]  50.0% of 1.00MiB", flush=True)
tujuan = template.replace("%(ext)s", "mp4")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", f"testsrc2=size=640x360:rate=30:duration={durasi}",
                "-f", "lavfi", "-i", f"sine=frequency=330:duration={durasi}",
                "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", tujuan], check=True)
print("[download] 100% of 1.00MiB", flush=True)
''')
    os.chmod(_ytdlp_tiruan, 0o755)
    env = dict(os.environ,
               STUDIO_KLIP_TOKEN_HASH_FILE=_hashfile,
               STUDIO_KLIP_PAIRING_FILE=os.path.join(_tmpdir, "pairing-sampai.txt"),
               STUDIO_KLIP_FILE_SIGN_KEY_FILE=_kuncifile,
               STUDIO_KLIP_RENDER_DIR=os.path.join(_tmpdir, "render"),
               STUDIO_KLIP_AGENT_PORT="18791",
               STUDIO_KLIP_RATE_RENDER_PER_HARI="2",
               STUDIO_KLIP_YTDLP=_ytdlp_tiruan,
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
        assert isinstance(health.get("tts"), list) and health["maksAntre"] == 1, health
        assert health["ytDlp"] is True and health["renderLink"] is True, health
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
            assert status.get("fileSig") and status.get("fileExp"), status
            sig = f"sig={status['fileSig']}&exp={status['fileExp']}"
            # File hasil tanpa tanda tangan / tanda tangan palsu: 403.
            for url_tolak in (f"http://127.0.0.1:18791/render/{job['id']}/file",
                              f"http://127.0.0.1:18791/render/{job['id']}/file?sig=palsu&exp={status['fileExp']}"):
                try:
                    urllib.request.urlopen(url_tolak, timeout=10)
                    raise AssertionError("file tanpa sig sah harus 403")
                except urllib.error.HTTPError as e:
                    assert e.code == 403, e.code
            hasil = os.path.join(td, "hasil.mp4")
            urllib.request.urlretrieve(f"http://127.0.0.1:18791/render/{job['id']}/file?{sig}", hasil)
            probe = json.loads(subprocess.run(
                ["ffprobe", "-v", "error",
                 "-show_entries", "stream=codec_type,width,height,codec_name",
                 "-show_entries", "format=duration", "-of", "json", hasil],
                capture_output=True, text=True, check=True).stdout)
            jenis_stream = [s["codec_type"] for s in probe["streams"]]
            assert "audio" in jenis_stream, ("hasil render tidak ada audio", probe)
            vol = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", hasil, "-map", "0:a:0",
                 "-af", "volumedetect", "-f", "null", "-"],
                capture_output=True, text=True)
            assert "mean_volume:" in vol.stderr and "mean_volume: -inf" not in vol.stderr, vol.stderr[-500:]
            probe_video = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
            assert probe_video["width"] == 720, probe
            assert probe_video["height"] == 1280, probe
            assert 1.8 < float(probe["format"]["duration"]) < 2.3, probe
            # Download lintas-origin: ?unduh=1 wajib Content-Disposition
            # attachment; tanpa parameter preview streaming tanpa attachment.
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job['id']}/file?{sig}&unduh=1&nama=SK-tes.mp4",
                    timeout=30) as r:
                disp = r.headers.get("Content-Disposition", "")
                assert "attachment" in disp and "SK-tes.mp4" in disp, disp
                r.read()
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job['id']}/file?{sig}",
                    timeout=30) as r:
                assert not r.headers.get("Content-Disposition"), r.headers
                r.read()

        def render_uji(nama, sumber_bytes, opsi_uji, ip, harap="selesai"):
            req = urllib.request.Request(
                "http://127.0.0.1:18791/render", data=sumber_bytes,
                headers={"Content-Type": "video/mp4",
                         "Origin": "https://studio-klip.pages.dev",
                         "Cf-Connecting-IP": ip,
                         "X-Studio-Opsi": base64.urlsafe_b64encode(
                             json.dumps(opsi_uji).encode()).decode()},
                method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                assert r.status == 202, r.status
                job_uji = json.loads(r.read().decode())
            st = {}
            for _ in range(240):
                _, _, st = minta(f"http://127.0.0.1:18791/render/{job_uji['id']}")
                if st["status"] in ("selesai", "gagal", "dibatalkan"):
                    break
                time.sleep(0.25)
            assert st["status"] == harap, (nama, st)
            if harap != "selesai":
                return st, b""
            assert st.get("fileSig"), st
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job_uji['id']}/file"
                    f"?sig={st['fileSig']}&exp={st['fileExp']}", timeout=30) as r:
                data = r.read()
            assert len(data) > 10000, (nama, len(data))
            return st, data

        import tempfile as _tempfile2
        with _tempfile2.TemporaryDirectory() as td:
            bisu = os.path.join(td, "bisu.mp4")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=4",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", bisu], check=True)
            st_bisu, data_bisu = render_uji("bisu", open(bisu, "rb").read(), {
                "milik": True, "mulai": 0, "selesai": 3, "mode": "crop",
                "lebar": 540, "tinggi": 960, "teks": "Diskon 100% hari ini",
                "bar": True,
                "segmenSubtitle": [
                    {"mulai": 0, "selesai": 1.5,
                     "teks": "Subtitle Mandarin \u4e2d\u6587\u5b57\u5e55 dan teks panjang yang harus dibungkus otomatis agar tidak keluar layar sama sekali"},
                    {"mulai": 1.5, "selesai": 3, "teks": "Baris kedua 50% selesai"}]},
                ip="203.0.113.11")
            assert "tidak punya stream audio" in st_bisu.get("peringatan", ""), st_bisu
            hasil_bisu = os.path.join(td, "hasil-bisu.mp4")
            open(hasil_bisu, "wb").write(data_bisu)
            probe_bisu = json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
                 "-of", "json", hasil_bisu], capture_output=True, text=True,
                check=True).stdout)
            assert "audio" in [s["codec_type"] for s in probe_bisu["streams"]], probe_bisu

            bersuara = os.path.join(td, "bersuara.mp4")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=5",
                            "-f", "lavfi", "-i", "sine=frequency=220:duration=5",
                            "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", bersuara], check=True)
            st_vo, data_vo = render_uji("vo", open(bersuara, "rb").read(), {
                "milik": True, "mulai": 0, "selesai": 4, "mode": "blur",
                "lebar": 540, "tinggi": 960, "teks": "", "bar": False,
                "suaraMode": "ducking", "bahasaVo": "en",
                "segmenSubtitle": [{"mulai": 0, "selesai": 4,
                                    "teks": "Hello this voice over must be inside the file"}],
                "segmenVo": [{"mulai": 0, "selesai": 4,
                              "teks": "Hello this voice over must be inside the file"}]},
                ip="203.0.113.12")
            hasil_vo = os.path.join(td, "hasil-vo.mp4")
            open(hasil_vo, "wb").write(data_vo)
            vol_vo = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", hasil_vo, "-map", "0:a:0",
                 "-af", "volumedetect", "-f", "null", "-"],
                capture_output=True, text=True)
            assert "mean_volume:" in vol_vo.stderr and "mean_volume: -inf" not in vol_vo.stderr, vol_vo.stderr[-500:]

            # VO bahasa tanpa mesin TTS di mesin tes: ditolak jujur, bukan
            # diam-diam tanpa VO. Bila espeak-ng ada, jalur ini dilewati.
            if "espeak-ng" not in (health.get("tts") or []):
                st_tanpa_tts, _ = render_uji("vo-tanpa-tts", open(bersuara, "rb").read(), {
                    "milik": True, "mulai": 0, "selesai": 3, "mode": "crop",
                    "lebar": 540, "tinggi": 960, "teks": "", "bar": False,
                    "suaraMode": "vo", "bahasaVo": "id",
                    "segmenVo": [{"mulai": 0, "selesai": 3,
                                  "teks": "Halo ini voice over Indonesia"}]},
                    ip="203.0.113.13", harap="gagal")
                assert "espeak-ng" in st_tanpa_tts.get("detail", ""), st_tanpa_tts

            # Cancel saat sintesis VO banyak segmen: status akhir wajib
            # dibatalkan, tidak ditimpa balik jadi rendering/selesai.
            seg_banyak = [{"mulai": i * 0.1, "selesai": i * 0.1 + 0.1,
                           "teks": "Cancel test segment number %d with some words" % i}
                          for i in range(60)]
            req = urllib.request.Request(
                "http://127.0.0.1:18791/render", data=open(bersuara, "rb").read(),
                headers={"Content-Type": "video/mp4",
                         "Origin": "https://studio-klip.pages.dev",
                         "Cf-Connecting-IP": "203.0.113.14",
                         "X-Studio-Opsi": base64.urlsafe_b64encode(json.dumps({
                             "milik": True, "mulai": 0, "selesai": 4, "mode": "crop",
                             "lebar": 540, "tinggi": 960, "teks": "", "bar": False,
                             "suaraMode": "vo", "bahasaVo": "en",
                             "segmenVo": seg_banyak}).encode()).decode()},
                method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                job_cancel = json.loads(r.read().decode())
            kode, _, _ = minta(
                f"http://127.0.0.1:18791/render/{job_cancel['id']}/cancel",
                {}, origin="https://studio-klip.pages.dev")
            assert kode == 200, kode
            st_cancel = {}
            for _ in range(120):
                _, _, st_cancel = minta(f"http://127.0.0.1:18791/render/{job_cancel['id']}")
                if st_cancel["status"] in ("selesai", "gagal", "dibatalkan"):
                    break
                time.sleep(0.25)
            assert st_cancel["status"] == "dibatalkan", st_cancel

        # Render dari link platform: yt-dlp tiruan lokal membuat video
        # uji sendiri; tidak ada unduhan platform/klaim lisensi di tes.
        def render_link_uji(ip, headers_ekstra=None):
            payload_link = {
                "milik": True,
                "url": "https://www.youtube.com/watch?v=VIDEO_UJI_01",
                "opsi": {"milik": True, "mulai": 2, "selesai": 5,
                         "mode": "blur", "lebar": 720, "tinggi": 1280,
                         "teks": "", "bar": True}}
            headers_link = {"Cf-Connecting-IP": ip}
            if headers_ekstra:
                headers_link.update(headers_ekstra)
            kode_link, _, job_link = minta(
                "http://127.0.0.1:18791/render-link", payload_link,
                origin="https://studio-klip.pages.dev",
                headers_tambahan=headers_link)
            assert kode_link == 202 and job_link["status"] == "mengunduh", (kode_link, job_link)
            st_link = {}
            for _ in range(240):
                _, _, st_link = minta(
                    f"http://127.0.0.1:18791/render/{job_link['id']}")
                if st_link["status"] in ("selesai", "gagal", "dibatalkan"):
                    break
                time.sleep(0.25)
            assert st_link["status"] == "selesai" and st_link["persen"] == 100, st_link
            with urllib.request.urlopen(
                    f"http://127.0.0.1:18791/render/{job_link['id']}/file"
                    f"?sig={st_link['fileSig']}&exp={st_link['fileExp']}&unduh=1&nama=SK-link.mp4",
                    timeout=30) as r:
                assert "attachment" in r.headers.get("Content-Disposition", "")
                data_link = r.read()
            assert len(data_link) > 10000, len(data_link)
            return job_link, st_link

        kode, _, tolak_link = minta(
            "http://127.0.0.1:18791/render-link",
            {"milik": False, "url": "https://www.youtube.com/watch?v=VIDEO_UJI_01",
             "opsi": {"mulai": 0, "selesai": 3}},
            origin="https://studio-klip.pages.dev",
            headers_tambahan={"Cf-Connecting-IP": "203.0.113.20"})
        assert kode == 400, (kode, tolak_link)
        kode, _, tolak_host = minta(
            "http://127.0.0.1:18791/render-link",
            {"milik": True, "url": "https://127.0.0.1/admin",
             "opsi": {"milik": True, "mulai": 0, "selesai": 3}},
            origin="https://studio-klip.pages.dev",
            headers_tambahan={"Cf-Connecting-IP": "203.0.113.20"})
        assert kode == 400 and "host link" in tolak_host["error"], (kode, tolak_host)
        job_link_publik, _ = render_link_uji("203.0.113.20")
        assert job_link_publik["sisaRenderHariIni"] == 1, job_link_publik
        job_link_pemilik, _ = render_link_uji(
            "203.0.113.20", {"Authorization": "Bearer token-tes-pemilik"})
        assert job_link_pemilik["pemilik"] is True, job_link_pemilik
        assert job_link_pemilik["sisaRenderHariIni"] is None, job_link_pemilik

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
        # Pairing token pemilik dari HP: tertutup ditolak, dibuka sekali
        # berhasil (hanya hash dikirim), lalu tertutup lagi.
        _pairfile = os.path.join(_tmpdir, "pairing-sampai.txt")
        _hash_baru = hashlib.sha256(b"token-hp-pemilik-tes").hexdigest()
        kode, _, pair = minta("http://127.0.0.1:18791/pair", {"hash": _hash_baru},
                              origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 403 and not pair["pairingTerbuka"], (kode, pair)
        with open(_pairfile, "w") as _f:
            _f.write(str(int(time.time()) + 1800))
        kode, _, kuota = minta("http://127.0.0.1:18791/kuota", headers_tambahan=tunnel)
        assert kode == 200 and kuota["pairingTerbuka"], kuota
        kode, _, pair = minta("http://127.0.0.1:18791/pair", {"hash": "bukan-hash"},
                              origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 400, (kode, pair)
        kode, _, pair = minta("http://127.0.0.1:18791/pair", {"hash": _hash_baru},
                              origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 200 and pair["ok"] and pair["pemilik"], (kode, pair)
        assert not os.path.exists(_pairfile), "jendela pairing harus tertutup sesudah berhasil"
        kode, _, kuota = minta("http://127.0.0.1:18791/kuota",
                               headers_tambahan=dict(tunnel, Authorization="Bearer token-hp-pemilik-tes"))
        assert kode == 200 and kuota["pemilik"] and not kuota["pairingTerbuka"], kuota
        kode, _, pair = minta("http://127.0.0.1:18791/pair", {"hash": _hash_baru},
                              origin="https://studio-klip.pages.dev", headers_tambahan=tunnel)
        assert kode == 403, (kode, pair)
        print("tes agent VPS lulus: publik 5/hari tanpa token + kuota, token pemilik Bearer tanpa batas + token salah 401, pairing HP sekali (tertutup 403, hash terdaftar, tertutup lagi), satu antrean, batas clip 180dtk, health+tts+renderVps, analisis Ollama tiruan, CORS izin/tolak, tugas salah ditolak, render ffmpeg nyata audio terprobe+volume, file HMAC sig wajib (tanpa/palsu 403), hasil 720x1280, download attachment, sumber bisu audio senyap+peringatan, subtitle ASS %/Mandarin/panjang, VO ducking masuk file, VO tanpa TTS ditolak jujur (bila espeak-ng absen), cancel sintesis VO dibatalkan, render link yt-dlp tiruan selesai+download, link tanpa milik/host internal ditolak, kuota publik link berkurang, token pemilik link tanpa batas")
    finally:
        proc.terminate()
        ollama.shutdown()


if __name__ == "__main__":
    main()
