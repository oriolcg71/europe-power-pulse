#!/usr/bin/env python3
"""Build the decade memory: for each country and month, the mean of every local hour.
Downloads one month per request from Energy-Charts (MEASURED, CC BY 4.0), keeps only 24 numbers
per series in data/decade/profiles.json and discards the raw file. Resumable; stops after --minutes.
  cbpf 'sum'            -> net position with neighbours, GW (+ import, - export)
  public_power 'solar'  -> solar output, GW (June only)"""
import argparse, calendar, datetime as dt, glob, json, os, time, urllib.request
BASE = "https://api.energy-charts.info/v2/"; OUT = "data/decade/profiles.json"; PAUSE = 31
COUNTRIES = ("de es fr nl it pl uk pt ch at be dk se no fi cz hu ro gr ie sk si hr bg rs ba lt lv ee lu me mk md ua ge xk").split()

def profile(d, key, scale=1.0):
    h = {}
    for r in d.get("data", []):
        v = r["values"].get(key)
        if v is not None: h.setdefault(int(r["timestamp"][11:13]), []).append(v * scale)
    return None if len(h) < 24 else [round(sum(h[i]) / len(h[i]), 2) for i in range(24)]

def load():
    return json.load(open(OUT)) if os.path.exists(OUT) else {"cbpf": {}, "solar": {}, "none": []}

def save(p):
    os.makedirs("data/decade", exist_ok=True); json.dump(p, open(OUT, "w"), separators=(",", ":"))

def todo(p, first_year):
    now = dt.date.today(); months = [6, 12, 3, 9, 1, 2, 4, 5, 7, 8, 10, 11]
    for m in months:
        for c in COUNTRIES:
            for y in range(first_year, now.year + 1):
                if (y, m) >= (now.year, now.month): continue          # only finished months
                k = f"{y}-{m:02d}"
                if k not in p["cbpf"].get(c, {}) and f"cbpf {c} {k}" not in p["none"]: yield "cbpf", c, y, m
                if m == 6 and k not in p["solar"].get(c, {}) and f"public_power {c} {k}" not in p["none"]: yield "public_power", c, y, m

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--minutes", type=float, default=40)
    ap.add_argument("--first-year", type=int, default=2015); ap.add_argument("--from-folder")
    a = ap.parse_args(); p = load()
    if a.from_folder:                                                  # ingest files already downloaded
        for f in sorted(glob.glob(a.from_folder + "/*.json")):
            parts = os.path.basename(f)[:-5].split("_"); c, y, m = parts[-3:]; ep = "_".join(parts[:-3])
            d = json.load(open(f))
            pr = profile(d, "sum") if ep == "cbpf" else profile(d, "solar", 0.001)
            if pr: p["cbpf" if ep == "cbpf" else "solar"].setdefault(c, {})[f"{y}-{m}"] = pr
        save(p); print("ingested", sum(len(v) for v in p["cbpf"].values()), "flow months,", sum(len(v) for v in p["solar"].values()), "solar months"); return
    end = time.time() + a.minutes * 60; n = 0
    for ep, c, y, m in todo(p, a.first_year):
        if time.time() > end: break
        last = calendar.monthrange(y, m)[1]; k = f"{y}-{m:02d}"
        url = f"{BASE}{ep}?country={c}&start={k}-01&end={k}-{last}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "europe-power-pulse"}), timeout=120) as r: d = json.load(r)
            pr = profile(d, "sum") if ep == "cbpf" else profile(d, "solar", 0.001)
        except Exception as e:
            pr = None; print(ep, c, k, "failed", type(e).__name__)
        if pr: p["cbpf" if ep == "cbpf" else "solar"].setdefault(c, {})[k] = pr
        else: p["none"].append(f"{ep} {c} {k}")
        n += 1; save(p); time.sleep(PAUSE)
    print("requests this run:", n)

if __name__ == "__main__":
    main()
