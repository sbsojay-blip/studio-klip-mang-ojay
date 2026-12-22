#!/usr/bin/env python3
"""Cloudflare Quick Tunnel gratis untuk agent Studio Klip.

Tanpa domain, tanpa akun, tanpa port publik: cloudflared membuka koneksi
keluar ke Cloudflare dan memberi alamat acak https://*.trycloudflare.com.
Alamat berubah tiap tunnel restart; alamat terakhir ditulis ke
tunnel-url.txt agar HQ bisa melaporkannya. Mode amal publik tanpa token
(keputusan pemilik): pengaman anti-penyalahgunaan di studio_klip_agent.py
(satu render sekali jalan, batas upload/durasi, rate limit per IP,
hasil kedaluwarsa).
"""
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
URL_FILE = os.path.join(BASE, "tunnel-url.txt")
PORT = os.environ.get("STUDIO_KLIP_AGENT_PORT", "8791")


def main():
    cmd = ["cloudflared", "tunnel", "--no-autoupdate",
           "--url", f"http://127.0.0.1:{PORT}"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    try:
        for baris in proc.stdout:
            sys.stdout.write(baris); sys.stdout.flush()
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", baris)
            if m:
                with open(URL_FILE, "w") as f:
                    f.write(m.group(0) + "/clip\n")
                print(f"TUNNEL_URL={m.group(0)}/clip", flush=True)
    finally:
        proc.terminate()
    return proc.wait()


if __name__ == "__main__":
    sys.exit(main())
