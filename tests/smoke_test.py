"""python tests/smoke_test.py  -> runs main.py on SYNTHETIC data into results/smoke/ (git-ignored)."""
import subprocess, sys, tempfile, os
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
from make_synthetic import make
with tempfile.TemporaryDirectory() as d:
    f = os.path.join(d, "synthetic.csv"); make(f)
    subprocess.run([sys.executable, str(root / "main.py"), "--data", f, "--out", str(root / "results" / "smoke")], check=True)
