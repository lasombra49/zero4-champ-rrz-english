"""Identity build (phase 3): build.py --identity re-encodes every segment into its region and rewrites the
message table; the result must equal the original ROM byte for byte. Skips (exit 0) when the ROM is absent."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").exists():
    print("skip: no ROM")
    sys.exit(0)
r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "build.py"), "--identity"], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
sys.exit(r.returncode)
