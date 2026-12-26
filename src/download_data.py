"""Download (if needed) and extract the official dataset into data/raw."""
import sys
import urllib.request
import zipfile

from config import DATA_URL, RAW_DIR, RAW_FILES, ZIP_PATH


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not ZIP_PATH.exists():
        print(f"Downloading {DATA_URL}")
        temp = ZIP_PATH.with_suffix(".part")
        try:
            urllib.request.urlretrieve(DATA_URL, temp)
            temp.replace(ZIP_PATH)
        except OSError as error:
            sys.exit(f"Download failed: {error}\nOpen the URL in a browser and save "
                     f"the file as:\n{ZIP_PATH}\nThen run this script again.")
    with zipfile.ZipFile(ZIP_PATH) as archive:
        missing = set(RAW_FILES) - set(archive.namelist())
        if missing:
            sys.exit(f"ZIP is missing files: {sorted(missing)}")
        for name in RAW_FILES:
            if not (RAW_DIR / name).exists():  # never overwrite raw data
                archive.extract(name, RAW_DIR)
    print(f"Raw data ready in {RAW_DIR}")


if __name__ == "__main__":
    main()
