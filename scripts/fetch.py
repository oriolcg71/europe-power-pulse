#!/usr/bin/env python3
"""Fetch measured European electricity data from Energy-Charts (Fraunhofer ISE, CC BY 4.0).

  cbpf          cross-border physical flows, GW, 15 min (+ import, - export)  -> data/raw/cbpf.json
  public_power  generation mix incl. renewable share of load and solar, MW    -> data/raw/pp.json

The public API allows about 2 requests a minute, so one request is made every PAUSE seconds.
Window: yesterday and today (UTC dates)."""
import argparse, datetime as dt, json, os, sys, time, urllib.error, urllib.request

BASE = "https://api.energy-charts.info/v2/"
COUNTRIES = ("at ba be bg ch cz de dk ee es fi fr ge gr hr hu ie it lt lu lv md me mk "
             "nl no pl pt ro rs se si sk ua uk xk").split()   # cy returns 404 (no cross-border data)
PAUSE = 31


def get(endpoint, country, start, end, tries=4):
    url = f"{BASE}{endpoint}?country={country}&start={start}&end={end}"
    err = "unknown"
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "europe-power-pulse (Carta Blanca Labs)"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r), None
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code == 429:
                time.sleep(int(e.headers.get("Retry-After") or 60) + 1); continue
            return None, err
        except Exception as e:
            err = type(e).__name__; time.sleep(10)
    return None, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", choices=["cbpf", "public_power"], default="cbpf")
    ap.add_argument("--only", help="comma separated country codes (tests)")
    a = ap.parse_args()
    countries = a.only.split(",") if a.only else COUNTRIES
    today = dt.datetime.now(dt.timezone.utc).date()
    start, end = (today - dt.timedelta(days=1)).isoformat(), today.isoformat()
    out = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "endpoint": a.endpoint, "source": "energy-charts.info (Fraunhofer ISE)",
           "licence": "CC BY 4.0, attribution: energy-charts.info", "status": "MEASURED",
           "window": [start, end], "countries": {}, "failed": {}}
    keep = None if a.endpoint == "cbpf" else ["renewable_share_of_load", "solar", "load"]
    for i, c in enumerate(countries):
        if i: time.sleep(PAUSE)
        d, err = get(a.endpoint, c, start, end)
        if err or not d or not d.get("data"):
            out["failed"][c] = err or "no data"; print(c, "FAILED", out["failed"][c], flush=True); continue
        ids = [s["id"] for s in d["series"]] if keep is None else [k for k in keep if any(s["id"] == k for s in d["series"])]
        out["countries"][c] = {"timezone": d.get("timezone"), "unit": d.get("unit"),
                               "available_until": d.get("available_until"), "columns": ["timestamp"] + ids,
                               "data": [[r["timestamp"]] + [r["values"].get(k) for k in ids] for r in d["data"]]}
        print(c, len(d["data"]), "rows until", d.get("available_until"), flush=True)
    if not out["countries"]:
        sys.exit("Nothing fetched: previous file kept. " + json.dumps(out["failed"]))
    name = "cbpf" if a.endpoint == "cbpf" else "pp"
    os.makedirs("data/raw", exist_ok=True)
    json.dump(out, open(f"data/raw/{name}.json", "w"), separators=(",", ":"))
    print("ok", len(out["countries"]), "countries; failed:", out["failed"])


if __name__ == "__main__":
    main()
