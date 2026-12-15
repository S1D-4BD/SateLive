#!/usr/bin/env python3
import shutil
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from datetime import datetime, timezone, timedelta

def run(playwright):
    browser = playwright.chromium.launch(headless=True)
    user_agent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    context = browser.new_context(user_agent=user_agent)
    page = context.new_page()
    now = datetime.now(timezone.utc)

    if now.hour < 19:
        now -= timedelta(days=1)

    date = now.strftime("%Y%m%d")

    base_url = f"https://dd.meteo.gc.ca/{date}/WXO-DD/satellite/goes/east/"
    hour_folder = "17/"
    #base_url = "https://dd.meteo.gc.ca/today/satellite/goes/east/"
    #hour_folder = "17/"
    response = page.goto(base_url + hour_folder) # utc 17 plus ou moins image frontale pleine
    if response and response.status >= 400:
        raise RuntimeError(f"satellite site returned HTTP {response.status}.")

    links = page.eval_on_selector_all("a", "links => links.map(link => link.getAttribute('href'))") # every single link of the page
    wanted_file_ending = "DayCloudType-NightMicrophysics_1km.tif" # le nom change everydamn time mais it ends like this , always
    image_name = None
    for link in links:
        if link and link.endswith(wanted_file_ending): # if the link valid + ends eith MCP go
            image_name = link

    if image_name is None:
        raise RuntimeError("No matching satellite image was found")

    with page.expect_download() as download_info:
        page.get_by_role("link", name=image_name).click()
    download = download_info.value
    
    ######### have to figure out multiple folders pour avoir natural colors aussi
    project_folder = Path(__file__).parent
    data_folder = project_folder / "data"
    latest_folder = project_folder / "latest"
    data_folder.mkdir(exist_ok=True)
    latest_folder.mkdir(exist_ok=True)

    downloaded_file = data_folder / download.suggested_filename
    download.save_as(downloaded_file)
    shutil.copyfile(downloaded_file, latest_folder / "latest.tif")

    Image.MAX_IMAGE_PIXELS = None
    image = Image.open(latest_folder / "latest.tif").convert("RGB")
    image.save(latest_folder / "latest.png")

    image.thumbnail((2000, 2000))
    image.save(latest_folder / "preview.jpg", quality=90)

    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
