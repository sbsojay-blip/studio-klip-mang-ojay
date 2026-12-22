#!/usr/bin/env bash
# Pasang jalur render tanpa Tailscale di VPS pemilik (dijalankan HQ bot).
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

# Mode amal publik tanpa token (keputusan pemilik 2026-12-22):
# pengaman di agent = 1 render sekali jalan, batas upload/durasi,
# rate limit per IP, hasil kedaluwarsa. Sisa pairing/token lama dibersihkan.
mkdir -p "$DIR/render"
rm -f "$DIR/pairing-sampai.txt" "$DIR/token-hash.txt"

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
echo "MODE=publik tanpa token (amal); alamat tunnel sudah terisi di aplikasi"
