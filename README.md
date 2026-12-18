# The Pendulum (Europe Power Pulse) · Carta Blanca Labs

An interactive piece on electricity crossing European borders, hour by hour, built from measured data and updated automatically.

## How it works
- `scripts/fetch.py --endpoint cbpf` downloads cross-border **physical** flows (GW, 15 min) for 36 countries. Every hour.
- `scripts/fetch.py --endpoint public_power` downloads the renewable share of demand and solar output. Every 3 hours.
- `scripts/prep.py` averages to hourly values, keeps one side of each border, drops incomplete trailing rows and writes one almanac file per finished day in `data/almanac/`.
- `scripts/build.py` puts `src/template.html`, `src/geo.json` and `site/data.json` into a single `site/index.html`.
- `.github/workflows/fetch.yml` runs all of this every hour and commits the result.

## The decade
- `scripts/backfill.py` downloads one month per request and keeps only the average of each hour (24 numbers) in `data/decade/profiles.json`. June first, then December, then the other months. About 5,000 requests in total: the `Backfill the decade` workflow does roughly 65 every two hours, so the full history takes about a week. Disable that workflow when it reports zero requests.
- `scripts/decade.py` turns those profiles into the chapter data in `data/static.json`.

## Publishing
Cloudflare Pages project `the-pendulum` is connected to this repository: every commit to `main` publishes `site/` to https://the-pendulum.pages.dev (no build command).

## Publishing (manual)
Connect Cloudflare Pages to this repository: no build command, output directory `site`. Each commit by the workflow republishes the page.
For a manual upload, zip `site/index.html` and drag it into Cloudflare Pages.

## Honesty rules
- Source: energy-charts.info (Fraunhofer ISE), CC BY 4.0. All values are MEASURED. Kettles are an illustrative ESTIMATE (3 kW each). "Break it yourself" is a SCENARIO.
- Readings arrive about two hours late. Ten countries are hourly only. Cyprus has no cross-border data.
- Day-ahead prices are not used: they are not licensed for free re-use.
- No causes are attributed to any event.

## Rate limits
The public API allows about 2 requests a minute, so a full round takes about 19 minutes. This needs a public repository (unlimited Actions minutes on standard runners).
