# download_data.py
# Downloads the Cricsheet ball-by-ball data and unzips it into data/raw/:
#   - IPL (used since stage 1)
#   - extra men's T20 leagues (added in stage 3, the weights are in src/clean_leagues.py)
#   - the Cricsheet player register (people.csv, names.csv), used to match player names
# data/raw/ is in .gitignore, so the raw files are not pushed to GitHub.
# Cricsheet data is licensed under ODC-By 1.0, see the README for the credit.

import os
import time
import zipfile
from urllib.request import Request, urlopen

BASE = "https://cricsheet.org/downloads/"
RAW_DIR = os.path.join("data", "raw")
ZIP_PATH = os.path.join(RAW_DIR, "ipl_json.zip")
OUT_DIR = os.path.join(RAW_DIR, "ipl_json")
LEAGUE_DIR = os.path.join(RAW_DIR, "leagues")
REGISTER_DIR = os.path.join(RAW_DIR, "register")

# Cricsheet file code -> league (men's JSON zip, e.g. sma -> sma_male_json.zip)
LEAGUES = {
    "sma": "Syed Mushtaq Ali Trophy (SMAT)",
    "bbl": "Big Bash League",
    "sat": "SA20",
    "ntb": "T20 Blast (Vitality Blast)",
    "psl": "Pakistan Super League",
    "cpl": "Caribbean Premier League",
    "ilt": "International League T20 (ILT20)",
    "mlc": "Major League Cricket",
    "lpl": "Lanka Premier League",
    "bpl": "Bangladesh Premier League",
    "hnd": "The Hundred (only downloaded to check its format, it is not used in the ratings)",
}
REGISTER_FILES = ["people.csv", "names.csv"]
TRIES = 4


def get(url, path, check):
    # Cricsheet sometimes sends a "One moment, please..." web page first, so I try a few times
    for attempt in range(TRIES):
        print("Downloading", url, "(try", attempt + 1, ")")
        # some sites block requests that don't look like a browser
        req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(req) as response, open(path, "wb") as f:
            f.write(response.read())
        if check(path):
            return True
        os.remove(path)
        time.sleep(15)
    print("Did not get the right file. Download it by hand from", url)
    return False


def is_csv(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.readline().startswith("identifier")


def unzip(zip_path, out_dir):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(out_dir)
    print("Unzipped to", out_dir)


if __name__ == "__main__":
    os.makedirs(RAW_DIR, exist_ok=True)

    # IPL
    url = BASE + "ipl_json.zip"
    if os.path.exists(ZIP_PATH) or get(url, ZIP_PATH, zipfile.is_zipfile):
        unzip(ZIP_PATH, OUT_DIR)

    # extra leagues (skipped if already there)
    os.makedirs(LEAGUE_DIR, exist_ok=True)
    for code in LEAGUES:
        zip_path = os.path.join(LEAGUE_DIR, code + "_male_json.zip")
        out_dir = os.path.join(LEAGUE_DIR, code + "_male_json")
        if not os.path.exists(zip_path):
            if not get(BASE + code + "_male_json.zip", zip_path, zipfile.is_zipfile):
                continue
        if not os.path.isdir(out_dir):
            unzip(zip_path, out_dir)

    # player register
    os.makedirs(REGISTER_DIR, exist_ok=True)
    for name in REGISTER_FILES:
        path = os.path.join(REGISTER_DIR, name)
        if not os.path.exists(path):
            get("https://cricsheet.org/register/" + name, path, is_csv)
