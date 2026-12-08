"""Download the RBA dataset from Zenodo (CC BY 4.0) and build the subsets.

Usage:  python data/download.py            # download + unzip + build sample/full
        python data/download.py --skip-download   # if rba-dataset.csv is already in data/raw/
The zip is several GB; this is only needed for --full or to regenerate the sample.
Dataset: Wiefling et al. (2022), Zenodo, doi:10.5281/zenodo.6782155 (v1.0.0, retrieved <DATE>).
"""
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402
from src.make_subset import build  # noqa: E402

if __name__ == "__main__":
    raw_dir = config.RAW_CSV.parent
    raw_dir.mkdir(parents=True, exist_ok=True)
    if "--skip-download" not in sys.argv:
        zpath = raw_dir / "rba-dataset.zip"
        print(f"Downloading {config.ZENODO_URL} -> {zpath} (large!)")
        urllib.request.urlretrieve(config.ZENODO_URL, zpath)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(raw_dir)
    build()
