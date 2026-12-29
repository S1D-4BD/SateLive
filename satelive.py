#!/usr/bin/env python3
import argparse
import hashlib
import html
import json
import logging
import re
import shutil #### pretty much to modify files
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urljoin

from PIL import Image


ROOT = Path(__file__).resolve().parent ## getting this project folder
RELEASES_URL = "https://github.com/S1D-4BD/SateLive/releases/download"
PRODUCT = "Day Cloud Type / Nighttime Microphysics"
FILENAME_PATTERN = re.compile(r"^(\d{8}T\d{4}Z)_MSC_GOES-East_DayCloudType-NightMicrophysics_1km\.tif$")
BEGIN = "<!-- satellite-image:start -->"
END = "<!-- satellite-image:end -->"
LOG = logging.getLogger("satelive")


def write_json(path, value):
    folder = path.parent
    folder.mkdir(parents=True, exist_ok=True) ## create folder to store the json files

    json_text = json.dumps(value, indent=2)
    json_text = json_text + "\n" ###########
    path.write_text(json_text, encoding="utf-8")


def stage_image(root, source, source_url):

    match = FILENAME_PATTERN.fullmatch(source.name) # is it named correctly
    if not match:
        raise ValueError(f"Unexpected source filename: {source.name}")

    capture = datetime.strptime(match.group(1), "%Y%m%dT%H%MZ") 
    capture = capture.replace(tzinfo=timezone.utc)
    date = capture.date().isoformat() # now we have the capture date 

    digest = hashlib.sha256() 
    with source.open("rb") as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)

    stage = root / "data" / "staging" # the directory for staging 
    stage.mkdir(parents=True, exist_ok=True)
    original = stage / source.name
    if source.resolve() != original.resolve():
        shutil.copyfile(source, original)

    release_url = f"{RELEASES_URL}/{quote(source.stem)}/{quote(source.name)}"
    metadata = {
        "satellite": "GOES East",
        "product": PRODUCT,
        "capture_time_utc": capture.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_url": source_url,
        "file_size_bytes": source.stat().st_size,
        "sha256": digest.hexdigest(),
        "original_filename": source.name,
        "original_download_url": release_url,
        "preview_filename": f"goes-{date}.webp",
    }
    LOG.info(
        "Downloaded %s bytes; SHA-256 %s",
        metadata["file_size_bytes"],
        metadata["sha256"],
    )
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(source) as image:
        image.thumbnail((2000, 2000))
        preview = image.convert("RGB")
        preview_path = stage / metadata["preview_filename"]
        preview.save(preview_path, "WEBP", quality=82, method=4)

    write_json(stage / f"{date}.json", metadata)
    write_json(stage / "current.json", metadata)
    return metadata


def render(root, metadata, failure=None):

    readme = root / "README.md"
    if readme.exists():
        existing = readme.read_text(encoding="utf-8")
    else:
        existing = "# SateLive\n"

    if BEGIN not in existing or END not in existing:
        existing += f"\n{BEGIN}\n{END}\n"
    banner_html = ""
    banner_md = ""
    if failure:
        when = failure.strftime("%d %b %Y, %H:%M UTC")
        banner_html = f'''        <p class="notice" role="status">
            The latest update failed at {when}, showing the last available image
        </p>
'''
        banner_md = f"> **Update failed at {when}, showing the last available image**\n\n"
    if metadata:
        capture = datetime.strptime(metadata["capture_time_utc"], "%Y-%m-%dT%H:%M:%SZ")
        capture_text = capture.strftime("%d %b %Y, %H:%M UTC")
        date = capture.date().isoformat()
        alt = f"GOES East cloud type and nighttime microphysics imagery over the Americas, {capture_text}"
        preview = f'images/{metadata["preview_filename"]}'
        download = metadata["original_download_url"]
        size = f'{metadata["file_size_bytes"] / (1024 * 1024):.1f} MiB'
        content = f'''        <p class="meta">GOES East &nbsp; / &nbsp; {html.escape(PRODUCT)} &nbsp; / &nbsp; {capture_text}</p>
        <img
            class="satellite"
            src="{html.escape(preview, quote=True)}"
            alt="{html.escape(alt, quote=True)}"
        >
        <p>Colours indicate cloud properties, including cloud type and phase; their interpretation differs between day and night.</p>
        <p>
            <a class="download" href="{html.escape(download, quote=True)}">Download original TIFF ({size})</a>
            <a href="images/{date}.json">Metadata and checksum</a>
            <a href="{html.escape(metadata["source_url"], quote=True)}">Source</a>
        </p>
'''
        markdown = (f'{banner_md}![{alt}]({preview})\n\n'
                    'Colours indicate cloud properties, including cloud type and phase; their interpretation differs between day and night.\n\n'
                    f'[Download original TIFF ({size})]({download}) | [Metadata and checksum](images/{date}.json) | '
                    f'[Source]({metadata["source_url"]})\n')
    else:
        content = '''        <p>No new image has been published yet.</p>
        <img
            class="satellite"
            src="latest/preview.jpg"
            alt="Previous GOES East satellite image; capture time unavailable"
        >
        <p>Colours indicate cloud properties, including cloud type and phase; their interpretation differs between day and night.</p>
    '''
        markdown = (
            banner_md
            + '![Previous GOES East satellite image; capture time unavailable](latest/preview.jpg)\n\n'
            + 'Colours indicate cloud properties, including cloud type and phase; their interpretation differs between day and night.\n'
        )

    template_path = ROOT / "page_template.html"
    page = template_path.read_text(encoding="utf-8")
    page = page.replace("${banner_html}", banner_html)
    page = page.replace("${content}", content)

    page_path = root / "index.html"
    page_path.write_text(page, encoding="utf-8")

    readme_parts = existing.split(BEGIN, 1)
    before_image = readme_parts[0]
    image_and_after = readme_parts[1]
    image_parts = image_and_after.split(END, 1)
    after_image = image_parts[1]
    updated_readme = f"{before_image}{BEGIN}\n{markdown}{END}{after_image}"
    readme.write_text(updated_readme, encoding="utf-8")


def publish_staged(root):

    stage = root / "data" / "staging"
    metadata = json.loads((stage / "current.json").read_text(encoding="utf-8"))
    date = metadata["capture_time_utc"][:10]
    images = root / "images"
    images.mkdir(exist_ok=True)
    existing_metadata = images / f"{date}.json"
    if existing_metadata.exists():
        published_text = existing_metadata.read_text(encoding="utf-8")
        published_metadata = json.loads(published_text)
        if published_metadata != metadata:
            raise RuntimeError(f"A different image is already published for {date}")

    for name in (metadata["preview_filename"], f"{date}.json"):
        destination = images / name
        if destination.exists() and destination.read_bytes() != (stage / name).read_bytes():
            raise RuntimeError(f"Refusing to overwrite immutable asset {destination}")
    for name in (metadata["preview_filename"], f"{date}.json"):
        shutil.copyfile(stage / name, images / name)
    render(root, metadata)
    write_json(root / "latest" / "current.json", metadata)
    LOG.info("Published image captured %s", metadata["capture_time_utc"])


def mark_failure(root, when, reason):

    current = root / "latest" / "current.json"
    metadata = None
    if current.exists():
        metadata = json.loads(current.read_text(encoding="utf-8"))
    render(root, metadata, when)
    LOG.error("Update failed: %s", reason)


def prepare(root):

    from playwright.sync_api import sync_playwright

    stage = root / "data" / "staging"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    now = datetime.now(timezone.utc)
    target = now
    if now.hour < 19:
        target = now - timedelta(days=1)

    base_url = f'https://dd.meteo.gc.ca/{target:%Y%m%d}/WXO-DD/satellite/goes/east/17/'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            user_agent = (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
            context = browser.new_context(user_agent=user_agent)
            page = context.new_page()
            response = page.goto(base_url, wait_until="domcontentloaded")
            if not response:
                raise RuntimeError("Satellite directory unavailable: no response")
            if not response.ok:
                raise RuntimeError(f"Satellite directory unavailable: {response.status}")

            links = page.eval_on_selector_all("a", "links => links.map(link => link.getAttribute('href'))")
            matches = []
            for link in links:
                if link and FILENAME_PATTERN.fullmatch(link):
                    matches.append(link)
            matches.sort()
            if not matches:
                raise RuntimeError("No matching satellite image was found")
            image_name = matches[-1]
            source_url = urljoin(base_url, image_name)
            with page.expect_download() as download_info:
                page.locator("a").filter(has_text=image_name).first.click()
            source = stage / image_name
            download_info.value.save_as(source)
            stage_image(root, source, source_url)
        finally:
            browser.close()


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("prepare", "publish", "fail"), nargs="?", default="prepare")
    parser.add_argument("--reason", default="daily job failed")

    args = parser.parse_args()
    log_dir = ROOT / "data"
    log_dir.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s UTC %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(log_dir / "run.log")],
    )
    logging.Formatter.converter = time.gmtime
    LOG.info("%s started", args.command)
    try:
        if args.command == "prepare":
            prepare(ROOT)
        elif args.command == "publish":
            publish_staged(ROOT)
        else:
            mark_failure(ROOT, datetime.now(timezone.utc), args.reason)
    except Exception:
        LOG.exception("%s failed", args.command)
        raise
    finally:
        LOG.info("%s finished", args.command)


if __name__ == "__main__":
    main()