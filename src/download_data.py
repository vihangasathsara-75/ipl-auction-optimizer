# download_data.py
# Downloads the Cricsheet IPL ball-by-ball data and unzips it into data/raw/.
# data/raw/ is in .gitignore, so the raw files are not pushed to GitHub.

import os
import zipfile
from urllib.request import Request, urlopen

URL = "https://cricsheet.org/downloads/ipl_json.zip"
RAW_DIR = os.path.join("data", "raw")
ZIP_PATH = os.path.join(RAW_DIR, "ipl_json.zip")
OUT_DIR = os.path.join(RAW_DIR, "ipl_json")


def download(url, path):
    print("Downloading", url)
    # some sites block requests that don't look like a browser
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req) as response, open(path, "wb") as f:
        f.write(response.read())

    # if we got a web page instead of the zip, stop here
    if not zipfile.is_zipfile(path):
        os.remove(path)
        print("Did not get a zip file. Download it by hand from", url)
        return False
    return True


def unzip(zip_path, out_dir):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(out_dir)
    print("Unzipped to", out_dir)


if __name__ == "__main__":
    os.makedirs(RAW_DIR, exist_ok=True)
    if os.path.exists(ZIP_PATH) or download(URL, ZIP_PATH):
        unzip(ZIP_PATH, OUT_DIR)
