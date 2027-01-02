![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![GOES East](https://img.shields.io/badge/Satellite-GOES%20East-0055A4)
![Formats](https://img.shields.io/badge/Formats-TIFF%20%7C%20PNG-orange)
![Data source](https://img.shields.io/badge/Data-Environment%20Canada%20MSC-red)

# SateLive

Showcasing the Americas via the GOES East satellite, original TIFFs and their metadata are archived in [GitHub Releases](https://github.com/S1D-4BD/SateLive/releases)

## Picture of the day
<!-- satellite-image:start -->
![GOES East cloud type and nighttime microphysics imagery over the Americas, 01 Jan 2027, 17:50 UTC](images/goes-2027-01-01.webp)

Colours indicate cloud properties, including cloud type and phase; their interpretation differs between day and night.

[Download original TIFF (28.3 MiB)](https://github.com/S1D-4BD/SateLive/releases/download/20270101T1750Z_MSC_GOES-East_DayCloudType-NightMicrophysics_1km/20270101T1750Z_MSC_GOES-East_DayCloudType-NightMicrophysics_1km.tif) | [Metadata and checksum](images/2027-01-01.json) | [Source](https://dd.meteo.gc.ca/20270101/WXO-DD/satellite/goes/east/17/20270101T1750Z_MSC_GOES-East_DayCloudType-NightMicrophysics_1km.tif)
<!-- satellite-image:end -->

## Publishing


For local development, install `requirements.txt` and Chromium with `playwright install chromium`, run tests with `python -m unittest`

`python satelive.py prepare` stages a download in `data/staging/`; publishing it locally with `python satelive.py publish` assumes the TIFF release already exists

Edit `page_template.html` to change the page layout or CSS. The script regenerates `index.html` from this template when publishing, so changes made only to `index.html` will be replaced.


