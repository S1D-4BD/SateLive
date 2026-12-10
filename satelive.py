#/usr/bin/env python3
import re
import shutil
from pathlib import Path
from PIL import Image
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context()
    page = context.new_page()
    base_url = "https://dd.meteo.gc.ca/today/satellite/goes/east/"
    page.goto(base_url)
    hrefs = page.eval_on_selector_all("a", "els => els.map(e => e.getAttribute('href'))")
    hour = max(h for h in hrefs if re.fullmatch(r"\d{2}/", h or ""))
    page.goto(base_url + hour)
    hrefs = page.eval_on_selector_all("a", "els => els.map(e => e.getAttribute('href'))")
    name = max(h for h in hrefs if h and h.endswith("DayCloudType-NightMicrophysics_1km.tif"))
    with page.expect_download() as download_info:
        page.get_by_role("link", name=name).click()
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

    ## need to fix asap 
    img.thumbnail((2000, 2000))
    img.save(latest_dir / "preview.jpg", quality=90)

    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
