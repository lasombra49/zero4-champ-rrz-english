"""One-command check (the pre-commit hook runs this): every test under tests/ plus the text lint once it exists."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
rc = 0
tests = sorted(f for f in os.listdir("tests") if f.startswith("test_") and f.endswith(".py")) if os.path.isdir("tests") else []
for t in tests:
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join("tests", t)])
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {t}")
    rc |= r.returncode
if os.path.exists(os.path.join("tools", "lint.py")):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join("tools", "lint.py")])
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} lint")
    rc |= r.returncode
sys.exit(1 if rc else 0)
