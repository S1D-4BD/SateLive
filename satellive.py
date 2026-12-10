#/usr/bin/env python3
import re
import shutil
from pathlib import Path
from PIL import Image
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    page.goto("https://dd.meteo.gc.ca/today/satellite/goes/east/23/")
    with page.expect_download() as download_info:
        page.get_by_role("link", name="20261209T2340Z_MSC_GOES-East_DayCloudType-NightMicrophysics_1km.tif").click()
    download = download_info.value

    #################3
    base = Path(__file__).parent
    data_dir = base / "data"
    latest_dir = base / "latest"
    data_dir.mkdir(exist_ok=True)
    latest_dir.mkdir(exist_ok=True)

    download.save_as(data_dir / download.suggested_filename)
    shutil.copyfile(data_dir / download.suggested_filename, latest_dir / "latest.tif")

    Image.MAX_IMAGE_PIXELS = None
    img = Image.open(latest_dir / "latest.tif").convert("RGB")
    img.save(latest_dir / "latest.png")

    # GitHub refuse les fichiers > 100 MB, le README affiche donc un aperçu réduit
    img.thumbnail((2000, 2000))
    img.save(latest_dir / "preview.jpg", quality=90)

    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
