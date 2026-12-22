#!/usr/bin/env python3
"""Agent analisis sorotan Studio Klip untuk VPS pemilik.

Keamanan mode amal publik (keputusan pemilik 2026-12-22):
- Hanya bind 127.0.0.1 (tidak pernah port publik dari script ini).
- Publik render gratis tanpa token (amal, 5/hari/IP) lewat Cloudflare
  Quick Tunnel. Token pemilik OPSIONAL satu untuk selamanya: dibuat
  acak di HP pemilik (tombol di Dapur AI), HP hanya mengirim hash
  SHA-256 ke POST /pair saat jendela pairing sekali dibuka installer/HQ
  (file pairing-sampai.txt, kedaluwarsa otomatis, tertutup sesudah satu
  pairing berhasil); token tidak pernah lewat chat/repo/aplikasi publik
  dan tidak ada file token di VPS; header token benar = tanpa batas.
- Anti-penyalahgunaan: satu render sekali jalan (job aktif lain ditolak
  429, bukan antre menumpuk), batas upload, batas durasi sumber/clip,
  rate limit per IP untuk render dan analisis, hasil kedaluwarsa
  otomatis, sumber dihapus sesudah render.
- Analisis hanya JSON kecil. Render menerima file video milik/berlisensi
  yang dikirim eksplisit dari aplikasi ATAU link satu video platform
  milik/berlisensi (checkbox wajib): agent VPS mengambilnya dengan
  yt-dlp resmi (tanpa shell, tanpa login/cookie, tanpa bypass DRM),
  lalu merender ffmpeg di VPS. Host link dibatasi daftar platform agar
  endpoint publik tidak jadi proksi/SSRF ke jaringan internal. Sumber
  hasil unduhan dihapus sesudah render, hasil kedaluwarsa otomatis.
- Suara: stream audio terkeras dipilih (bukan asal stream pertama),
  hasil selalu punya stream audio AAC 48 kHz, sumber bisu/pelan
  dilaporkan jujur (peringatan di status job). Voice over mode
  ducking/vo disintesis di VPS (espeak-ng untuk Indonesia/Jawa/
  Mandarin/dll, ffmpeg flite khusus Inggris); bila mesin TTS bahasa
  itu tidak ada, render ditolak dengan pesan jelas, bukan diam-diam
  menghasilkan file tanpa VO.
- Subtitle dibakar sebagai ASS (libass, maks 200 segmen): bungkus
  baris otomatis, font Noto Sans CJK SC, karakter % aman.
- File hasil wajib tanda tangan HMAC (sig+exp dari status job);
  tanpa tanda tangan sah file ditolak 403. Kunci tanda tangan hanya
  di VPS (kunci-tanda-file.txt chmod 600, dibuat installer sekali).
- Otak: Ollama lokal VPS (mis. model yang dipakai Hermes), gratis.
"""
import base64
import glob
import hashlib
import hmac
import json
import os
import re
import secrets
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
YTDLP = os.environ.get("STUDIO_KLIP_YTDLP", "yt-dlp")
MAX_LINK_BODY = 256 * 1024
UNDUH_TIMEOUT = int(os.environ.get("STUDIO_KLIP_UNDUH_TIMEOUT_DETIK", "1200"))
# Daftar tertutup host platform: endpoint amal publik tidak boleh jadi
# proksi/SSRF ke alamat internal atau sembarang. Subdomain ikut diizinkan.
HOST_LINK_IZIN = {".".join(x) for x in [
    ("youtube", "com"), ("youtu", "be"), ("youtube-nocookie", "com"),
    ("tiktok", "com"), ("instagram", "com"), ("instagr", "am"),
    ("facebook", "com"), ("fb", "watch"), ("fb", "com"),
    ("facebook", "watch"), ("x", "com"), ("twitter", "com"),
    ("threads", "net"), ("threads", "com"), ("snackvideo", "com"),
    ("snackvideo", "co", "id"), ("vimeo", "com"), ("twitch", "tv"),
    ("rumble", "com"), ("bilibili", "com"), ("b23", "tv"),
    ("dailymotion", "com"), ("dai", "ly"), ("reddit", "com"),
    ("redd", "it"), ("drive", "google", "com"), ("dropbox", "com"),
    ("onedrive", "live", "com"), ("1drv", "ms"),
    ("sharepoint", "com"), ("mega", "nz"), ("mediafire", "com"),
    ("archive", "org"),
]}
TOKEN_HASH_FILE = os.environ.get("STUDIO_KLIP_TOKEN_HASH_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "token-pemilik-hash.txt"))
PAIRING_FILE = os.environ.get("STUDIO_KLIP_PAIRING_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "pairing-sampai.txt"))
RENDER_DIR = os.environ.get("STUDIO_KLIP_RENDER_DIR", os.path.join(tempfile.gettempdir(), "studio-klip-render"))
HASIL_TTL = int(os.environ.get("STUDIO_KLIP_HASIL_TTL_DETIK", "3600"))
JOBS = {}
JOBS_LOCK = threading.Lock()
RENDER_SEMAPHORE = threading.BoundedSemaphore(1)
ORIGIN_IZIN = {"https://studio-klip.pages.dev"}
RATE = {}
RATE_LOCK = threading.Lock()
ANALISIS_SEMAPHORE = threading.BoundedSemaphore(1)
FILE_SIGN_KEY_FILE = os.environ.get("STUDIO_KLIP_FILE_SIGN_KEY_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kunci-tanda-file.txt"))
_KUNCI_TANDA_CACHE = None

# Bahasa VO -> suara espeak-ng. Jawa memakai suara Indonesia sebagai
# pendekatan terdekat bila suara jv tidak tersedia di paket espeak-ng.
SUARA_ESPEAK = {
    "id": "id", "jv": "id", "su": "id", "ms": "ms", "en": "en",
    "zh": "cmn", "ja": "ja", "ko": "ko", "ar": "ar", "hi": "hi",
    "es": "es", "fr": "fr", "de": "de", "pt": "pt", "ru": "ru",
    "th": "th", "vi": "vi", "tr": "tr", "it": "it", "nl": "nl",
}




def origin_diizinkan(origin):
    if not origin:
        return None
    if origin in ORIGIN_IZIN:
        return origin
    if re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$", origin):
        return origin
    return None


def mesin_tts():
    mesin = []
    if shutil.which("espeak-ng"):
        mesin.append("espeak-ng")
    if shutil.which("ffmpeg"):
        try:
            out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                                 capture_output=True, text=True, timeout=10)
            if re.search(r"\bflite\b", out.stdout):
                mesin.append("flite-ffmpeg (Inggris)")
        except Exception:
            pass
    return mesin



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


def _job_dibatalkan(job_id):
    with JOBS_LOCK:
        return JOBS.get(job_id, {}).get("status") == "dibatalkan"


def _job_update_aktif(job_id, **kw):
    """Update status hanya bila job belum dibatalkan. True bila diterapkan."""
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job or job.get("status") == "dibatalkan":
            return False
        job.update(kw)
        return True



def _ffprobe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-show_entries", "stream=index,codec_type,codec_name,width,height,channels",
         "-of", "json", path],
        capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        raise ValueError("file bukan video yang bisa dibaca ffmpeg")
    data = json.loads(out.stdout or "{}")
    streams = data.get("streams") or []
    if not any(x.get("codec_type") == "video" for x in streams):
        raise ValueError("file tidak punya aliran video")
    audio = [x for x in streams if x.get("codec_type") == "audio"]
    return float((data.get("format") or {}).get("duration") or 0), audio


def _volume_rata(path, indeks_audio, mulai, durasi):
    """Mean volume (dB) satu stream audio pada rentang klip; -inf bila bisu."""
    try:
        out = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostdin", "-ss", f"{mulai:.3f}",
             "-t", f"{max(0.1, durasi):.3f}", "-i", path,
             "-map", f"0:a:{indeks_audio}", "-af", "volumedetect",
             "-f", "null", "-"],
            capture_output=True, text=True, timeout=120)
        m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf) dB", out.stderr)
        if not m:
            return float("-inf")
        return float("-inf") if m.group(1) == "-inf" else float(m.group(1))
    except Exception:
        return float("-inf")


def _pilih_audio(path, daftar_audio, mulai, durasi):
    """Pilih stream audio terkeras. Kembalikan (indeks, mean_db) atau (None, -inf)."""
    if not daftar_audio:
        return None, float("-inf")
    if len(daftar_audio) == 1:
        return 0, _volume_rata(path, 0, mulai, durasi)
    terbaik, db_terbaik = 0, float("-inf")
    for i in range(len(daftar_audio)):
        db = _volume_rata(path, i, mulai, durasi)
        if db > db_terbaik:
            terbaik, db_terbaik = i, db
    return terbaik, db_terbaik


def _ass_waktu(detik):
    detik = max(0.0, float(detik))
    j = int(detik // 3600)
    m = int((detik % 3600) // 60)
    d = detik % 60
    return f"{j}:{m:02d}:{d:05.2f}"


def _ass_teks(teks):
    # ASS: kurung kurawal adalah tag override, backslash escape; % aman.
    t = str(teks or "").replace("\\", "\\\\").replace("{", "(").replace("}", ")")
    return t.replace("\r", " ").replace("\n", "\\N").strip()


def _tulis_ass(path_ass, lebar, tinggi, teks_judul, segmen):
    """Tulis subtitle ASS: libass membungkus baris + fallback font CJK."""
    ukuran_sub = max(28, round(lebar / 16))
    ukuran_judul = max(34, round(lebar / 13))
    baris = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {lebar}",
        f"PlayResY: {tinggi}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Subtitle,Noto Sans CJK SC,{ukuran_sub},&H00FFFFFF,&H0000FFFF,"
        f"&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,36,36,"
        f"{max(90, tinggi // 9)},1",
        f"Style: Judul,Noto Sans CJK SC,{ukuran_judul},&H0000D7FF,&H0000FFFF,"
        f"&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,8,36,36,"
        f"{max(48, tinggi // 18)},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if teks_judul:
        akhir_judul = segmen[-1]["selesai"] if segmen else 3.0
        baris.append(
            f"Dialogue: 0,{_ass_waktu(0)},{_ass_waktu(max(3.0, akhir_judul))},"
            f"Judul,,0,0,0,,{_ass_teks(teks_judul)}")
    for seg in segmen:
        baris.append(
            f"Dialogue: 1,{_ass_waktu(seg['mulai'])},{_ass_waktu(seg['selesai'])},"
            f"Subtitle,,0,0,0,,{_ass_teks(seg['teks'])}")
    with open(path_ass, "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")


def _filter_video(opsi, path_ass):
    lebar = int(opsi.get("lebar") or 720); tinggi = int(opsi.get("tinggi") or 1280)
    if (lebar, tinggi) not in ((540, 960), (720, 1280), (1080, 1920)):
        lebar, tinggi = 720, 1280
    mode = opsi.get("mode") if opsi.get("mode") in ("blur", "crop", "fit") else "blur"
    if mode == "crop":
        rantai = f"[0:v]scale={lebar}:{tinggi}:force_original_aspect_ratio=increase,crop={lebar}:{tinggi},setsar=1[v0]"
    elif mode == "fit":
        rantai = f"[0:v]scale={lebar}:{tinggi}:force_original_aspect_ratio=decrease,pad={lebar}:{tinggi}:(ow-iw)/2:(oh-ih)/2:black,setsar=1[v0]"
    else:
        rantai = (f"[0:v]split=2[a][b];"
                  f"[a]scale={lebar}:{tinggi}:force_original_aspect_ratio=increase,crop={lebar}:{tinggi},gblur=sigma=24[bg];"
                  f"[b]scale={lebar}:{tinggi}:force_original_aspect_ratio=decrease[fg];"
                  f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v0]")
    durasi = max(0.1, float(opsi["selesai"]) - float(opsi["mulai"]))
    langkah = []
    if path_ass:
        # Path dibuat agent sendiri (job id hex) sehingga aman di filter.
        langkah.append(f"subtitles=filename='{path_ass}'")
    if opsi.get("bar", True):
        langkah.append(f"drawbox=x=0:y=ih-10:w='iw*min(1\\,t/{durasi:.3f})':h=10:color=yellow@0.95:t=fill")
    if langkah:
        rantai += ";[v0]" + ",".join(langkah) + "[v]"
    else:
        rantai += ";[v0]null[v]"
    return rantai


def _sintesis_vo(segmen, bahasa, folder, job_id):
    """Sintesis WAV per segmen VO. Kembalikan daftar (path, offset, durasi)."""
    kode = str(bahasa or "id").lower().split("-")[0]
    suara = SUARA_ESPEAK.get(kode)
    pakai_espeak = bool(shutil.which("espeak-ng")) and suara
    pakai_flite = (not pakai_espeak) and kode == "en" and bool(shutil.which("ffmpeg"))
    if not pakai_espeak and not pakai_flite:
        raise ValueError(
            "Voice over ke file butuh mesin TTS di VPS untuk bahasa "
            f"'{kode}'. Pasang espeak-ng di VPS (mis. apt install espeak-ng), "
            "atau pilih mode suara asli. Render tidak diteruskan agar hasil "
            "tidak diam-diam tanpa VO.")
    hasil = []
    for i, seg in enumerate(segmen):
        if _job_dibatalkan(job_id):
            raise ValueError("render dibatalkan")
        teks = str(seg.get("teks") or "").strip()[:600]
        if not teks:
            continue
        wav = os.path.join(folder, f"{job_id}-vo{i}.wav")
        if pakai_espeak:
            cmd = ["espeak-ng", "-v", suara, "-s", "155", "-w", wav, teks]
        else:
            teks_aman = teks.replace("\\", " ").replace("'", " ").replace(":", " ")
            cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-f", "lavfi",
                   "-i", f"flite=text='{teks_aman}':voice=slt",
                   "-ar", "48000", "-ac", "2", wav]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if out.returncode != 0 or not os.path.exists(wav) or os.path.getsize(wav) == 0:
            raise ValueError("sintesis voice over gagal di VPS: " +
                             (out.stderr or "")[-200:])
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", wav], capture_output=True, text=True, timeout=30)
        try:
            dur = float(probe.stdout.strip())
        except Exception:
            dur = 0.0
        hasil.append((wav, max(0.0, float(seg.get("mulai") or 0)), dur))
    if not hasil:
        raise ValueError("segmen voice over kosong; isi transkrip dulu atau pilih suara asli.")
    return hasil


def _render_job(job_id, sumber, opsi):
    hasil = os.path.join(RENDER_DIR, job_id + "-hasil.mp4")
    path_ass = None
    berkas_vo = []
    proc = None
    try:
        with RENDER_SEMAPHORE:
            if _job_dibatalkan(job_id):
                return
            persen_awal = int(opsi.get("_persenAwal") or 1)
            persen_akhir = int(opsi.get("_persenAkhir") or 100)
            if not _job_update_aktif(job_id, status="rendering", persen=persen_awal,
                                     detail="ffmpeg VPS mulai merender"):
                return
            durasi_total, daftar_audio = _ffprobe(sumber)
            if _job_dibatalkan(job_id):
                return
            if durasi_total > MAX_DURASI_SUMBER:
                raise ValueError(f"video sumber terlalu panjang (maks {MAX_DURASI_SUMBER//60} menit)")
            mulai = max(0.0, float(opsi.get("mulai") or 0))
            selesai = float(opsi.get("selesai") or min(durasi_total, mulai + 30))
            if durasi_total:
                selesai = min(selesai, durasi_total)
            if selesai <= mulai or selesai - mulai > MAX_DURASI_CLIP:
                raise ValueError(f"rentang render tidak valid (maks {MAX_DURASI_CLIP} detik)")
            opsi["mulai"], opsi["selesai"] = mulai, selesai
            durasi_klip = selesai - mulai

            indeks_audio, db_audio = _pilih_audio(sumber, daftar_audio, mulai, durasi_klip)
            peringatan = ""
            if indeks_audio is None:
                peringatan = "video sumber tidak punya stream audio; hasil diberi audio senyap"
            elif db_audio == float("-inf") or db_audio < -55:
                peringatan = ("stream audio sumber senyap/sangat pelan "
                              f"(mean {db_audio if db_audio != float('-inf') else '-inf'} dB); "
                              "hasil mengikuti sumber")

            # Subtitle: semua segmen (maks 200), akhir = segmen berikut
            # atau +3 detik, tidak tumpang tindih.
            mentah = []
            for seg in (opsi.get("segmenSubtitle") or [])[:200]:
                try:
                    sm = max(0.0, float(seg.get("mulai") or 0))
                    ss = float(seg.get("selesai") or 0)
                    st = str(seg.get("teks") or "").strip()[:600]
                except Exception:
                    continue
                if st and sm < durasi_klip:
                    mentah.append({"mulai": sm, "selesai": ss, "teks": st})
            mentah.sort(key=lambda s: s["mulai"])
            segmen = []
            for i, seg in enumerate(mentah):
                batas = mentah[i + 1]["mulai"] if i + 1 < len(mentah) else durasi_klip
                akhir = seg["selesai"] if seg["selesai"] > seg["mulai"] else seg["mulai"] + 3
                akhir = min(akhir, batas, durasi_klip)
                if akhir <= seg["mulai"]:
                    akhir = min(batas, seg["mulai"] + 0.8)
                if akhir > seg["mulai"]:
                    segmen.append({"mulai": seg["mulai"], "selesai": akhir, "teks": seg["teks"]})
            teks = str(opsi.get("teks") or "").strip()[:300]
            if teks or segmen:
                path_ass = os.path.join(RENDER_DIR, job_id + "-subtitle.ass")
                lebar = int(opsi.get("lebar") or 720); tinggi = int(opsi.get("tinggi") or 1280)
                if (lebar, tinggi) not in ((540, 960), (720, 1280), (1080, 1920)):
                    lebar, tinggi = 720, 1280
                _tulis_ass(path_ass, lebar, tinggi, teks, segmen)

            # Voice over ke file (mode ducking/vo).
            mode_suara = str(opsi.get("suaraMode") or "asli").lower()
            if mode_suara not in ("asli", "ducking", "vo"):
                mode_suara = "asli"
            vo = []
            if mode_suara in ("ducking", "vo"):
                seg_vo = opsi.get("segmenVo") or segmen
                vo = _sintesis_vo(seg_vo, opsi.get("bahasaVo") or "id",
                                  RENDER_DIR, job_id)
                berkas_vo = [v[0] for v in vo]
            if _job_dibatalkan(job_id):
                return

            # Semua input dinyatakan dulu, baru opsi output (aturan ffmpeg).
            cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y",
                   "-ss", f"{mulai:.3f}", "-i", sumber]
            indeks_senyap = None
            if indeks_audio is None and mode_suara != "vo":
                indeks_senyap = 1
                cmd += ["-f", "lavfi", "-t", f"{durasi_klip:.3f}",
                        "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
            indeks_vo_awal = 1 + (1 if indeks_senyap is not None else 0)
            for wav, _offset, _dur in vo:
                cmd += ["-i", wav]

            filter_grafik = _filter_video(opsi, path_ass)
            # Rantai audio.
            if mode_suara == "vo":
                label_vo = []
                for i, (_wav, offset, dur_vo) in enumerate(vo):
                    batas = vo[i + 1][1] if i + 1 < len(vo) else durasi_klip
                    jendela = max(0.5, batas - offset)
                    tempo = 1.0
                    if dur_vo > jendela:
                        tempo = min(1.8, dur_vo / jendela)
                    rantai = (f"[{indeks_vo_awal + i}:a]aresample=48000,"
                              f"atempo={tempo:.3f},adelay={int(offset * 1000)}:all=1[vo{i}]")
                    filter_grafik += ";" + rantai
                    label_vo.append(f"[vo{i}]")
                if len(label_vo) == 1:
                    filter_grafik += f";{label_vo[0]}apad,atrim=0:{durasi_klip:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
                else:
                    filter_grafik += (";" + "".join(label_vo) +
                                      f"amix=inputs={len(label_vo)}:duration=longest:normalize=0,"
                                      f"apad,atrim=0:{durasi_klip:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
            elif mode_suara == "ducking":
                sumber_audio = (f"[0:a:{indeks_audio}]" if indeks_audio is not None
                                else f"[{indeks_senyap}:a]")
                filter_grafik += (f";{sumber_audio}aresample=48000,volume=0.15[asli]")
                label_vo = []
                for i, (_wav, offset, dur_vo) in enumerate(vo):
                    batas = vo[i + 1][1] if i + 1 < len(vo) else durasi_klip
                    jendela = max(0.5, batas - offset)
                    tempo = min(1.8, dur_vo / jendela) if dur_vo > jendela else 1.0
                    filter_grafik += (f";[{indeks_vo_awal + i}:a]aresample=48000,"
                                      f"atempo={tempo:.3f},adelay={int(offset * 1000)}:all=1[vo{i}]")
                    label_vo.append(f"[vo{i}]")
                semua = "[asli]" + "".join(label_vo)
                filter_grafik += (f";{semua}amix=inputs={1 + len(label_vo)}:duration=first:normalize=0,"
                                  f"apad,atrim=0:{durasi_klip:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
            else:
                sumber_audio = (f"[0:a:{indeks_audio}]" if indeks_audio is not None
                                else f"[{indeks_senyap}:a]")
                filter_grafik += (f";{sumber_audio}aresample=48000,apad,"
                                  f"atrim=0:{durasi_klip:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

            cmd += ["-filter_complex", filter_grafik,
                    "-map", "[v]", "-map", "[aout]",
                    "-t", f"{durasi_klip:.3f}",
                    "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
                    "-preset", "veryfast", "-crf", "21", "-g", "60", "-keyint_min", "60",
                    "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
                    "-movflags", "+faststart", hasil]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, text=True)
            _job_update(job_id, proc=proc, hasil=hasil, peringatan=peringatan)
            if _job_dibatalkan(job_id):
                proc.terminate()
            ekor = []
            for baris in proc.stderr:
                ekor.append(baris.strip())
                if len(ekor) > 60:
                    ekor = ekor[-60:]
                m = re.search(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", baris)
                if m:
                    t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                    persen_ffmpeg = min(99, max(1, round(t / durasi_klip * 100)))
                    persen = persen_awal + round(
                        persen_ffmpeg / 100 * max(1, persen_akhir - persen_awal))
                    _job_update_aktif(job_id, persen=persen,
                                      detail=f"ffmpeg VPS merender {persen}%")
            kode = proc.wait()
            if _job_dibatalkan(job_id):
                return
            if kode != 0 or not os.path.exists(hasil) or os.path.getsize(hasil) == 0:
                raise RuntimeError("ffmpeg gagal: " + " | ".join(ekor[-3:])[:300])
            _job_update_aktif(job_id, status="selesai", persen=100,
                              detail="render VPS selesai, preview hasil siap",
                              ukuran=os.path.getsize(hasil), peringatan=peringatan)
    except Exception as e:
        _job_update_aktif(job_id, status="gagal", detail=str(e)[:300])
    finally:
        for f in [sumber, path_ass] + berkas_vo:
            if f:
                try: os.unlink(f)
                except OSError: pass
        _job_update(job_id, proc=None, sumber=None)


def validasi_url_link(url):
    """Validasi link platform untuk yt-dlp; kembalikan URL bersih."""
    url = str(url or "").strip()
    if not url or len(url) > 2048 or any(c.isspace() for c in url):
        raise ValueError("link video tidak valid")
    try:
        u = urllib.parse.urlsplit(url)
        port = u.port
    except Exception:
        raise ValueError("link video tidak valid")
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("link harus http/https ke satu video platform")
    if u.username or u.password:
        raise ValueError("link berisi kredensial tidak diterima")
    if port not in (None, 80, 443):
        raise ValueError("port link tidak diizinkan")
    host = u.hostname.lower().rstrip(".")
    if not any(host == h or host.endswith("." + h) for h in HOST_LINK_IZIN):
        raise ValueError(
            "host link belum didukung render VPS (" + host + "). "
            "Pakai link satu video platform terdaftar, atau insert "
            "file video milik sendiri lewat 📎.")
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, u.query, ""))


def _yt_dlp_path():
    return shutil.which(YTDLP) or (
        YTDLP if os.path.isfile(YTDLP) and os.access(YTDLP, os.X_OK) else None)


def _bersihkan_sumber_job(job_id):
    for f in glob.glob(os.path.join(RENDER_DIR, job_id + "-sumber*")):
        try: os.unlink(f)
        except OSError: pass


def _periksa_link_yt_dlp(job_id, url):
    """Metadata ringan yt-dlp: durasi/live/judul, tanpa login/cookie."""
    ytdlp = _yt_dlp_path()
    if not ytdlp:
        raise ValueError("yt-dlp belum terpasang di VPS — jalankan pasang-tunnel.sh terbaru di VPS")
    cmd = [ytdlp, "--no-playlist", "--no-warnings", "--skip-download",
           "--socket-timeout", "30", "--retries", "2",
           "--print", "%(duration)s\t%(is_live)s\t%(title)s", url]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    _job_update(job_id, proc=proc)
    try:
        out, err = proc.communicate(timeout=120)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise ValueError("yt-dlp VPS timeout memeriksa link (120 detik); platform lambat/memblokir VPS")
    finally:
        _job_update(job_id, proc=None)
    if _job_dibatalkan(job_id):
        raise ValueError("render dibatalkan")
    if proc.returncode != 0:
        pesan = (err or out or "").strip().splitlines()
        raise ValueError("yt-dlp VPS tidak bisa membaca link: " +
                         (pesan[-1][:240] if pesan else "platform menolak VPS/login/DRM"))
    baris = (out or "").strip().splitlines()
    if not baris:
        raise ValueError("yt-dlp VPS tidak menemukan video di link itu")
    bagian = baris[0].split("\t", 2)
    try:
        durasi = float(bagian[0]) if bagian and bagian[0] not in ("NA", "None", "") else 0
    except ValueError:
        durasi = 0
    is_live = len(bagian) > 1 and bagian[1].strip().lower() in ("true", "1", "yes")
    judul = bagian[2].strip()[:160] if len(bagian) > 2 else ""
    if is_live:
        raise ValueError("link live belum bisa dirender; pakai VOD/rekaman video milik/berlisensi")
    if durasi and durasi > MAX_DURASI_SUMBER:
        raise ValueError(f"video sumber terlalu panjang (maks {MAX_DURASI_SUMBER//60} menit)")
    return durasi, judul


def _unduh_link_yt_dlp(job_id, url, mulai, selesai, pakai_section=True):
    """Unduh rentang link dengan yt-dlp; progres masuk status job."""
    ytdlp = _yt_dlp_path()
    if not ytdlp:
        raise ValueError("yt-dlp belum terpasang di VPS — jalankan pasang-tunnel.sh terbaru di VPS")
    _bersihkan_sumber_job(job_id)
    template = os.path.join(RENDER_DIR, job_id + "-sumber.%(ext)s")
    format_video = ("bv*[height<=1080][ext=mp4]+ba[ext=m4a]/"
                    "b[height<=1080][ext=mp4]/bv*[height<=1080]+ba/"
                    "b[height<=1080]/b")
    cmd = [ytdlp, "--no-playlist", "--newline", "--progress",
           "--no-warnings", "--restrict-filenames",
           "--socket-timeout", "30", "--retries", "3",
           "--fragment-retries", "3", "--concurrent-fragments", "4",
           "--max-filesize", f"{MAX_UPLOAD // 1048576}M",
           "-f", format_video, "--merge-output-format", "mp4"]
    if pakai_section:
        cmd += ["--download-sections", f"*{mulai:.3f}-{selesai:.3f}",
                "--force-keyframes-at-cuts"]
    cmd += ["-o", template, url]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    _job_update(job_id, proc=proc)
    ekor = []
    mulai_unduh = time.time()
    try:
        for baris in proc.stdout:
            if _job_dibatalkan(job_id):
                proc.terminate()
                break
            if time.time() - mulai_unduh > UNDUH_TIMEOUT:
                proc.kill()
                raise ValueError("unduh link di VPS melewati batas waktu; coba rentang lebih pendek")
            teks = baris.strip()
            if teks:
                ekor = (ekor + [teks])[-40:]
            m = re.search(r"\[download\]\s+(\d+(?:\.\d+)?)%", teks)
            if m:
                persen_unduh = min(100.0, float(m.group(1)))
                _job_update_aktif(
                    job_id, status="mengunduh",
                    persen=2 + round(persen_unduh * 0.43),
                    detail=f"yt-dlp VPS mengunduh potongan link {persen_unduh:.0f}%")
        kode = proc.wait()
    finally:
        _job_update(job_id, proc=None)
    if _job_dibatalkan(job_id):
        _bersihkan_sumber_job(job_id)
        raise ValueError("render dibatalkan")
    kandidat = [f for f in glob.glob(os.path.join(RENDER_DIR, job_id + "-sumber.*"))
                if not f.endswith((".part", ".ytdl", ".temp"))
                and os.path.isfile(f) and os.path.getsize(f) > 0]
    if kode != 0 or not kandidat:
        _bersihkan_sumber_job(job_id)
        pesan = [x for x in ekor if "error" in x.lower()]
        raise ValueError("yt-dlp VPS gagal mengunduh link: " +
                         ((pesan[-1] if pesan else (ekor[-1] if ekor else "platform menolak VPS/login/DRM"))[:260]))
    sumber = max(kandidat, key=os.path.getsize)
    if os.path.getsize(sumber) > MAX_UPLOAD:
        _bersihkan_sumber_job(job_id)
        raise ValueError(f"hasil unduh link lebih dari {MAX_UPLOAD//1048576} MB; pilih rentang lebih kecil")
    return sumber


def _render_link_job(job_id, url, opsi):
    """Link platform -> yt-dlp VPS -> ffmpeg VPS, satu job/progres."""
    try:
        if not _job_update_aktif(job_id, status="mengunduh", persen=1,
                                 detail="yt-dlp VPS memeriksa link milik/berlisensi"):
            return
        durasi_total, judul = _periksa_link_yt_dlp(job_id, url)
        mulai = max(0.0, float(opsi.get("mulai") or 0))
        selesai = float(opsi.get("selesai") or (mulai + 30))
        if durasi_total:
            if mulai >= durasi_total:
                raise ValueError("titik mulai melewati durasi video dari link")
            selesai = min(selesai, durasi_total)
        if selesai <= mulai or selesai - mulai > MAX_DURASI_CLIP:
            raise ValueError(f"rentang render tidak valid (maks {MAX_DURASI_CLIP} detik)")
        if judul and not str(opsi.get("teks") or "").strip():
            opsi["teks"] = judul
        _job_update_aktif(job_id, persen=2,
                          detail="yt-dlp VPS mengunduh potongan link milik/berlisensi")
        try:
            sumber = _unduh_link_yt_dlp(job_id, url, mulai, selesai, True)
            opsi_render = dict(opsi, mulai=0, selesai=selesai - mulai,
                               _persenAwal=45, _persenAkhir=100)
        except ValueError as e_section:
            if _job_dibatalkan(job_id) or "belum terpasang" in str(e_section):
                raise
            _job_update_aktif(
                job_id, status="mengunduh", persen=3,
                detail="potongan link ditolak platform; yt-dlp VPS mencoba unduh video terbatas")
            sumber = _unduh_link_yt_dlp(job_id, url, mulai, selesai, False)
            opsi_render = dict(opsi, mulai=mulai, selesai=selesai,
                               _persenAwal=45, _persenAkhir=100)
        if _job_dibatalkan(job_id):
            _bersihkan_sumber_job(job_id)
            return
        _job_update_aktif(job_id, status="rendering", persen=45,
                          detail="unduh link selesai, ffmpeg VPS mulai merender",
                          sumber=sumber)
        _render_job(job_id, sumber, opsi_render)
    except Exception as e:
        _bersihkan_sumber_job(job_id)
        _job_update_aktif(job_id, status="gagal", detail=str(e)[:300])
    finally:
        _job_update(job_id, proc=None)


def _kunci_tanda_file():
    """Kunci HMAC file hasil: file kunci installer, else hash token
    pemilik, else kunci acak seumur proses (tanda tangan kedaluwarsa
    bersama hasil 1 jam). Kunci tidak pernah keluar dari VPS."""
    global _KUNCI_TANDA_CACHE
    if _KUNCI_TANDA_CACHE:
        return _KUNCI_TANDA_CACHE
    for path in (FILE_SIGN_KEY_FILE, TOKEN_HASH_FILE):
        try:
            with open(path) as f:
                isi = f.read().strip()
            if isi:
                _KUNCI_TANDA_CACHE = isi.encode()
                return _KUNCI_TANDA_CACHE
        except OSError:
            pass
    _KUNCI_TANDA_CACHE = secrets.token_bytes(32)
    return _KUNCI_TANDA_CACHE


def tanda_file(job_id, exp):
    return hmac.new(_kunci_tanda_file(), f"{job_id}.{exp}".encode(),
                    hashlib.sha256).hexdigest()


def tanda_file_benar(job_id, sig, exp):
    try:
        exp = int(exp)
    except (TypeError, ValueError):
        return False
    if exp < int(time.time()) or not sig:
        return False
    return hmac.compare_digest(str(sig), tanda_file(job_id, exp))



def pairing_terbuka():
    """True bila jendela pairing pemilik sedang dibuka installer/HQ."""
    try:
        with open(PAIRING_FILE) as f:
            return float(f.read().strip()) > time.time()
    except (OSError, ValueError):
        return False


def token_pemilik_terpasang():
    try:
        return os.path.getsize(TOKEN_HASH_FILE) > 0
    except OSError:
        return False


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
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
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
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_OPTIONS(self):
        origin = origin_diizinkan(self.headers.get("Origin", ""))
        if not origin:
            self.kirim_json(403, {"error": "origin tidak diizinkan"})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Studio-Opsi, X-Studio-Nama, Authorization")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def _normalkan_jalur(self):
        # Alamat tunnel berakhiran /clip; app baru memotongnya, tetapi
        # app cache lama bisa mengirim /clip/render, /clip/kuota, dst.
        # Terima keduanya. POST /clip polos tetap endpoint analisis.
        if self.path.startswith("/clip/"):
            self.path = self.path[len("/clip"):]

    def do_GET(self):
        self._normalkan_jalur()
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
            with JOBS_LOCK:
                aktif = sum(1 for j in JOBS.values()
                            if j.get("status") in ("antre", "mengunduh", "rendering"))
            self.kirim_json(200, {"ok": True, "layanan": "studio-klip-agent",
                                  "ollama": ollama_ok, "model": MODEL,
                                  "renderVps": bool(shutil.which("ffmpeg")),
                                  "ytDlp": bool(_yt_dlp_path()),
                                  "renderLink": bool(shutil.which("ffmpeg") and _yt_dlp_path()),
                                  "tts": mesin_tts(),
                                  "jobAktif": aktif, "maksAntre": 1,
                                  "maksUploadMB": MAX_UPLOAD // 1048576,
                                  "publikTanpaToken": True,
                                  "pairingTerbuka": pairing_terbuka(),
                                  "tokenPemilikTerpasang": token_pemilik_terpasang(),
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
                                  "pairingTerbuka": pairing_terbuka(),
                                  "tokenPemilikTerpasang": token_pemilik_terpasang(),
                                  "maksRenderPerHariPerIp": RATE_RENDER_PER_HARI,
                                  "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini(),
                                  "renderLink": bool(shutil.which("ffmpeg") and _yt_dlp_path()),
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
                       "peringatan": job.get("peringatan", ""),
                       "ukuran": job.get("ukuran")}
            if job.get("status") == "selesai":
                exp = int(time.time()) + HASIL_TTL
                balasan["fileExp"] = exp
                balasan["fileSig"] = tanda_file(job_id, exp)
            self.kirim_json(200, balasan); return
        if bagian[2] != "file" or job.get("status") != "selesai" or not job.get("hasil") or not os.path.exists(job["hasil"]):
            self.kirim_json(404, {"error": "hasil render belum siap"}); return
        kueri = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if not tanda_file_benar(job_id, kueri.get("sig", [""])[0],
                                kueri.get("exp", [""])[0]):
            self.kirim_json(403, {"error": "tanda tangan file hasil tidak sah/kedaluwarsa; cek status job lagi untuk tanda tangan baru"}); return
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
        # studio-klip.pages.dev ke VPS lewat tunnel; atribut download HTML
        # diabaikan browser untuk lintas-origin sehingga tanpa header ini
        # klik download hanya menavigasi/memutar video, bukan mengunduh).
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
            sibuk = any(j.get("status") in ("antre", "mengunduh", "rendering") for j in JOBS.values())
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

    def tangani_render_link_post(self):
        if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
            self.kirim_json(403, {"error": "origin tidak diizinkan"}); return
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.kirim_json(503, {"error": "ffmpeg belum terpasang di VPS"}); return
        if not _yt_dlp_path():
            self.kirim_json(503, {"error": "yt-dlp belum terpasang di VPS — jalankan pasang-tunnel.sh terbaru di VPS"}); return
        try:
            panjang = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            panjang = 0
        if panjang <= 0 or panjang > MAX_LINK_BODY:
            self.kirim_json(413, {"error": "payload link kosong atau terlalu besar"}); return
        try:
            payload = json.loads(self.rfile.read(panjang).decode())
            assert isinstance(payload, dict) and payload.get("milik") is True
            url = validasi_url_link(payload.get("url"))
            opsi = payload.get("opsi") or {}
            assert isinstance(opsi, dict)
            mulai = float(opsi.get("mulai") or 0)
            selesai = float(opsi.get("selesai") or 0)
            assert mulai >= 0 and selesai > mulai
        except ValueError as e:
            self.kirim_json(400, {"error": str(e)}); return
        except Exception:
            self.kirim_json(400, {"error": "opsi render link tidak valid / kepemilikan belum dicentang"}); return
        if selesai - mulai > MAX_DURASI_CLIP:
            self.kirim_json(400, {"error": f"clip maks {MAX_DURASI_CLIP} detik"}); return
        _job_bersih_kedaluwarsa()
        with JOBS_LOCK:
            sibuk = any(j.get("status") in ("antre", "mengunduh", "rendering")
                        for j in JOBS.values())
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
        with JOBS_LOCK:
            JOBS[job_id] = {"status": "mengunduh", "persen": 0,
                            "dibuat": time.time(),
                            "detail": "link diterima VPS, yt-dlp memeriksa video milik/berlisensi"}
        threading.Thread(target=_render_link_job,
                         args=(job_id, url, opsi), daemon=True).start()
        self.kirim_json(202, {"id": job_id, "status": "mengunduh", "persen": 0,
                              "pemilik": bool(pemilik),
                              "sisaRenderHariIni": None if pemilik else self.sisa_render_hari_ini(),
                              "detail": "link diterima VPS, yt-dlp memeriksa video milik/berlisensi"})

    def tangani_pair(self):
        """Daftarkan hash token pemilik dari HP pemilik, sekali saja.

        Hanya saat jendela pairing dibuka installer/HQ di VPS
        (pairing-sampai.txt berisi epoch kedaluwarsa). HP membuat token
        acak sendiri dan hanya mengirim hash SHA-256; token tidak pernah
        sampai ke VPS/chat. Pairing berhasil menutup jendela."""
        if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
            self.kirim_json(403, {"error": "origin tidak diizinkan"}); return
        if not self.rate_ok("pair", 10, 3600):
            self.kirim_json(429, {"error": "terlalu banyak percobaan pairing, coba lagi nanti"}); return
        if not pairing_terbuka():
            self.kirim_json(403, {"error": "jendela pairing tertutup — minta HQ membuka pairing di VPS, lalu ketuk Buat token pemilik lagi",
                                  "pairingTerbuka": False}); return
        try:
            panjang = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            panjang = 0
        if panjang <= 0 or panjang > 4096:
            self.kirim_json(413, {"error": "payload pairing tidak valid"}); return
        try:
            payload = json.loads(self.rfile.read(panjang).decode())
        except Exception:
            self.kirim_json(400, {"error": "payload bukan JSON valid"}); return
        hash_token = str((payload or {}).get("hash") or "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", hash_token):
            self.kirim_json(400, {"error": "hash token tidak valid"}); return
        if not pairing_terbuka():  # cek ulang tepat sebelum menulis
            self.kirim_json(403, {"error": "jendela pairing tertutup — minta HQ membuka pairing di VPS, lalu ketuk Buat token pemilik lagi",
                                  "pairingTerbuka": False}); return
        tmp = TOKEN_HASH_FILE + ".tmp"
        with open(tmp, "w") as f:
            f.write(hash_token + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, TOKEN_HASH_FILE)
        try:
            os.remove(PAIRING_FILE)
        except OSError:
            pass
        self.kirim_json(200, {"ok": True, "pemilik": True, "pairingTerbuka": False,
                              "detail": "token pemilik terdaftar selamanya; jendela pairing ditutup"})


    def do_POST(self):
        self._normalkan_jalur()
        if self.path.rstrip("/") == "/pair":
            self.tangani_pair(); return
        if self.path.rstrip("/") == "/render":
            self.tangani_render_post(); return
        if self.path.rstrip("/") == "/render-link":
            self.tangani_render_link_post(); return
        m = re.fullmatch(r"/render/([0-9a-f]{32})/cancel", self.path.rstrip("/"))
        if m:
            if self.headers.get("Origin") and not origin_diizinkan(self.headers["Origin"]):
                self.kirim_json(403, {"error": "origin tidak diizinkan"}); return
            with JOBS_LOCK:
                job = JOBS.get(m.group(1))
                proc = job.get("proc") if job else None
                if job and job.get("status") in ("antre", "mengunduh", "rendering"):
                    job.update(status="dibatalkan", detail="render dibatalkan pemilik")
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
