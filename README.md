# Cameron Pass snow report

A static conditions page for Cameron Pass, Colorado, rebuilt every morning and served with GitHub Pages from `docs/`.

**Page:** https://jadonroberts.github.io/snow_report/

## What it shows
- CAIC avalanche danger, problems and forecaster summary for the zone that contains the pass
- NWS gridded 7-day forecast (temperature, wind chill, wind, gusts, snowfall), forecast periods, alerts and discussion key messages
- NRCS SNOTEL snow depth, SWE and temperature at five nearby sites
- CDOT road conditions for CO 14 between County Road 30 and County Road 69 (MP 51–89), with the two MP 63 webcam views (the data behind COtrip)

## Running it
```bash
uv run snow-report   # build docs/data.json and the Slack post
uv run pytest        # tests
```
This fetches every source and writes:
- `docs/data.json`, which the page reads
- `out/slack_message.txt`, the morning Slack post (not committed)

A source that fails is recorded in `data.json` under `errors` and flagged on the page and in the post. Old numbers are never reused.

## Daily refresh
- **GitHub Actions** (`.github/workflows/daily.yml`) runs at about 5:25 AM Mountain time: it runs `uv run snow-report` and commits `docs/data.json`, which republishes the page. It can also be started by hand from the Actions tab.
- **A Claude scheduled task** runs at 5:45 AM: it builds the same data, posts the Slack message and refreshes a private Claude dashboard.

## GitHub Pages
Settings → Pages → Deploy from a branch → `main` / `docs`.

*An automated summary of public data. It is not an avalanche forecast. Always read the full CAIC forecast before travelling in avalanche terrain.*
