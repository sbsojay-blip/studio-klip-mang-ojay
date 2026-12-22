#!/usr/bin/env bash
# Buka jendela pairing token pemilik sekali (30 menit) di VPS.
# Pemilik lalu mengetuk "Buat token pemilik selamanya" di Dapur AI;
# HP membuat token acak dan hanya mengirim hash SHA-256 ke agent.
# Pairing berhasil menutup jendela ini otomatis.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
python3 - "$DIR" <<'PYEOF'
import os, sys, time
p = os.path.join(sys.argv[1], "pairing-sampai.txt")
with open(p, "w") as f:
    f.write(str(int(time.time()) + 1800) + "\n")
os.chmod(p, 0o600)
print("PAIRING_TERBUKA_SAMPAI=" + time.strftime("%Y-%m-%d %H:%M:%S %Z", time.localtime(time.time() + 1800)))
PYEOF
