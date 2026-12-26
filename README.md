# Cameron Pass snow report

A static conditions page for Cameron Pass, Colorado, rebuilt every morning and served with GitHub Pages from `docs/`.

**Page:** https://jadonroberts.github.io/snow_report/

## What it shows
- CAIC avalanche danger, problems and forecaster summary for the zone that contains the pass
- NWS gridded 7-day forecast (temperature, wind chill, wind, gusts, snowfall), forecast periods, alerts and discussion key messages
- NRCS SNOTEL snow depth, SWE and temperature at five nearby sites
- A terrain map (OpenTopoMap base) with slope-angle and avalanche-problem shading

## Running it
```bash
uv run snow-report
```
This fetches every source and writes:
- `docs/data.json`, which the page reads
- `out/slack_message.txt`, the morning Slack post (not committed)

A source that fails is recorded in `data.json` under `errors` and flagged on the page and in the post. Old numbers are never reused.

`docs/terrain.json` is a fixed elevation grid (AWS Terrain Tiles, ~118 m cells) and doesn't change day to day.

## Daily refresh
A Claude scheduled task runs at 5:45 AM Mountain time: it runs `uv run snow-report`, commits `docs/data.json`, pushes to `main` and posts the Slack message.

## GitHub Pages
Settings → Pages → Deploy from a branch → `main` / `docs`.

*An automated summary of public data. It is not an avalanche forecast. Always read the full CAIC forecast before travelling in avalanche terrain.*
