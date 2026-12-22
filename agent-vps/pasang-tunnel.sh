#!/usr/bin/env bash
# Pasang jalur render tunnel gratis di VPS pemilik (dijalankan HQ bot).
# Cloudflare Quick Tunnel: gratis, tanpa domain/akun, tanpa port publik.
set -euo pipefail
DIR=/workspace/studio-klip-agent
cd "$DIR"

if ! command -v cloudflared >/dev/null 2>&1; then
  ARCH=$(dpkg --print-architecture 2>/dev/null || uname -m)
  case "$ARCH" in
    amd64|x86_64) CF_ARCH=amd64 ;;
    arm64|aarch64) CF_ARCH=arm64 ;;
    *) echo "arsitektur tidak dikenal: $ARCH" >&2; exit 1 ;;
  esac
  echo "Mengunduh cloudflared resmi ($CF_ARCH)..."
  curl -fsSL -o /usr/local/bin/cloudflared \
    "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${CF_ARCH}"
  chmod +x /usr/local/bin/cloudflared
fi
cloudflared --version

# Mode amal publik tanpa token 5 render/hari/IP + token pemilik opsional
# satu untuk selamanya (keputusan pemilik 2026-12-22). Token dibuat SEKALI
# di VPS ini, tidak pernah dicetak ke log/chat; pemilik melihatnya sendiri
# di file token-pemilik.txt (chmod 600) lalu menempel sekali di Dapur AI.
# Agent hanya membaca hash SHA-256. Token lama tidak pernah diganti installer.
mkdir -p "$DIR/render"
rm -f "$DIR/pairing-sampai.txt"
if [ ! -s "$DIR/token-pemilik-hash.txt" ]; then
  python3 - "$DIR" <<'PYEOF'
import hashlib, os, secrets, sys
d = sys.argv[1]
token = "SK-PEMILIK-" + secrets.token_urlsafe(32)
with open(os.path.join(d, "token-pemilik.txt"), "w") as f:
    f.write(token + "\n")
os.chmod(os.path.join(d, "token-pemilik.txt"), 0o600)
with open(os.path.join(d, "token-pemilik-hash.txt"), "w") as f:
    f.write(hashlib.sha256(token.encode()).hexdigest() + "\n")
os.chmod(os.path.join(d, "token-pemilik-hash.txt"), 0o600)
print("TOKEN_PEMILIK_DIBUAT=ya (lihat sendiri di token-pemilik.txt, jangan kirim ke chat)")
PYEOF
else
  echo "TOKEN_PEMILIK_DIBUAT=tidak (token lama dipertahankan selamanya)"
fi

# Kunci tanda tangan HMAC file hasil: dibuat SEKALI, chmod 600,
# tidak pernah dicetak/diganti installer. Agent menerbitkan sig+exp
# di status job; file hasil tanpa tanda tangan sah ditolak 403.
if [ ! -s "$DIR/kunci-tanda-file.txt" ]; then
  python3 - "$DIR" <<'PYEOF'
import os, secrets, sys
p = os.path.join(sys.argv[1], "kunci-tanda-file.txt")
with open(p, "w") as f:
    f.write(secrets.token_hex(32) + "\n")
os.chmod(p, 0o600)
print("KUNCI_TANDA_FILE_DIBUAT=ya (chmod 600, jangan tampilkan isinya)")
PYEOF
else
  echo "KUNCI_TANDA_FILE_DIBUAT=tidak (kunci lama dipertahankan)"
fi

# Mesin TTS voice over + font CJK subtitle: best-effort, kegagalan
# tidak membatalkan tunnel; agent menolak VO bahasa itu dengan pesan
# jujur bila mesinnya belum ada.
if ! command -v espeak-ng >/dev/null 2>&1; then
  (apt-get update -qq && apt-get install -y -qq espeak-ng fonts-noto-cjk) \
    || echo "PERINGATAN: espeak-ng/fonts-noto-cjk belum terpasang; VO Indonesia/Jawa/Mandarin akan ditolak jujur sampai dipasang manual: apt install espeak-ng fonts-noto-cjk"
fi

cp studio-klip-agent.service /etc/systemd/system/
cp studio-klip-tunnel.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now studio-klip-agent.service
systemctl restart studio-klip-agent.service
systemctl enable --now studio-klip-tunnel.service
# Jangan restart tunnel yang sudah jalan: alamat trycloudflare akan berubah
# dan alamat terisi di aplikasi jadi basi. Restart hanya bila belum aktif.
if ! systemctl is-active --quiet studio-klip-tunnel.service; then
  systemctl restart studio-klip-tunnel.service
fi

for i in $(seq 1 30); do
  [ -s "$DIR/tunnel-url.txt" ] && break
  sleep 2
done
echo "HEALTH_LOKAL=$(curl -s http://127.0.0.1:8791/health || true)"
echo "TUNNEL_URL=$(cat "$DIR/tunnel-url.txt" 2>/dev/null || echo BELUM_ADA)"
echo "MODE=publik amal 5 render/hari/IP tanpa token; token pemilik opsional tanpa batas (file token-pemilik.txt di VPS, jangan tampilkan isinya)"
