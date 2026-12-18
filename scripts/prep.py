#!/usr/bin/env python3
"""data/raw/*.json + data/static.json -> site data (hourly, UTC) and the daily almanac.
Every value is MEASURED (energy-charts.info, CC BY 4.0); this script only averages and sums."""
import datetime as dt, glob, json, os
from zoneinfo import ZoneInfo
CET = ZoneInfo("Europe/Brussels")
N2C = {'albania':'al','armenia':'am','austria':'at','azerbaijan':'az','belarus':'by','belgium':'be','bosnia_herzegovina':'ba',
 'bulgaria':'bg','croatia':'hr','czech_republic':'cz','denmark':'dk','estonia':'ee','finland':'fi','france':'fr','germany':'de',
 'greece':'gr','hungary':'hu','ireland':'ie','italy':'it','kosovo':'xk','latvia':'lv','lithuania':'lt','luxembourg':'lu','malta':'mt',
 'moldova':'md','montenegro':'me','netherlands':'nl','north_macedonia':'mk','northern_ireland':'ni','norway':'no','poland':'pl',
 'portugal':'pt','romania':'ro','russia':'ru','serbia':'rs','slovakia':'sk','slovenia':'si','spain':'es','sweden':'se',
 'switzerland':'ch','turkey':'tr','ukraine':'ua','united_kingdom':'uk'}
r3 = lambda x: None if x is None else round(x, 3)

def uh(ts):
    return dt.datetime.fromisoformat(ts).astimezone(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)

def hourly(rows, ncol):
    """mean per UTC hour for each column; trailing all-zero rows are incomplete and dropped"""
    while rows and all((x or 0) == 0 for x in rows[-1][1:]): rows = rows[:-1]
    acc = [dict() for _ in range(ncol)]
    for r in rows:
        h = uh(r[0])
        for i in range(ncol):
            v = r[i + 1]
            if v is not None: acc[i].setdefault(h, []).append(v)
    return [{h: sum(x) / len(x) for h, x in a.items()} for a in acc]

def main():
    raw = json.load(open('data/raw/cbpf.json'))
    edges, net = {}, {}
    for c, v in sorted(raw['countries'].items()):
        cols = v['columns'][1:]
        for n, m in zip(cols, hourly(v['data'], len(cols))):
            if n == 'sum': net[c] = m; continue
            o = N2C.get(n)
            if not o: continue
            a, b = sorted([c, o]); key = f'{a}-{b}'
            if key in edges: continue                       # both sides mirror: keep the first
            sign = -1 if c == a else 1                      # stored as flow a -> b
            edges[key] = {h: sign * x for h, x in m.items()}
    hours = sorted({h for e in edges.values() for h in e})
    hours = [h for h in hours if sum(h in e for e in edges.values()) >= 0.85 * len(edges)]
    E = [{'a': k[:2], 'b': k[3:], 'v': [r3(e.get(h)) for h in hours]} for k, e in sorted(edges.items())]
    NET = {c: [r3(m.get(h)) for h in hours] for c, m in net.items()}
    REN, SOL, LOAD, SSH = {}, {}, {}, {}
    if os.path.exists('data/raw/pp.json'):
        pp = json.load(open('data/raw/pp.json'))
        for c, v in pp['countries'].items():
            cols = v['columns'][1:]; hv = dict(zip(cols, hourly(v['data'], len(cols))))
            if 'renewable_share_of_load' in hv:
                REN[c] = [None if h not in hv['renewable_share_of_load'] else round(min(hv['renewable_share_of_load'][h], 100), 1) for h in hours]
            if 'solar' in hv:
                SOL[c] = [None if h not in hv['solar'] else round(hv['solar'][h] / 1000, 2) for h in hours]
            if 'load' in hv:
                LOAD[c] = [None if h not in hv['load'] else round(hv['load'][h] / 1000, 2) for h in hours]
            if 'solar' in hv and 'load' in hv:
                SSH[c] = [None if (h not in hv['solar'] or not hv['load'].get(h)) else round(min(100 * hv['solar'][h] / hv['load'][h], 100), 1) for h in hours]
    # almanac: one file per complete CET day in the window
    days = {}
    for i, h in enumerate(hours): days.setdefault(h.astimezone(CET).date().isoformat(), []).append(i)
    os.makedirs('data/almanac', exist_ok=True)
    for day, idx in days.items():
        if len(idx) < 23: continue                          # incomplete day (DST days have 23 or 25)
        tot = [(sum(abs(e['v'][i]) for e in E if e['v'][i] is not None), i) for i in idx]
        pk, pi = max(tot)
        best = max(((abs(e['v'][i]), e, i) for e in E for i in idx if e['v'][i] is not None), key=lambda x: x[0])
        g, e, bi = best; fr, to = (e['a'], e['b']) if e['v'][bi] > 0 else (e['b'], e['a'])
        swing = {}
        for c, arr in NET.items():
            vals = [arr[i] for i in idx if arr[i] is not None]
            if len(vals) >= 20: swing[c] = round(max(vals) - min(vals), 2)
        top = max(swing, key=swing.get) if swing else None
        rec = {'date': day, 'status': 'MEASURED', 'peak_total_gw': round(pk, 1),
               'peak_hour_cet': hours[pi].astimezone(CET).strftime('%H:%M'),
               'busiest_border': {'from': fr, 'to': to, 'gw': round(g, 2), 'hour_cet': hours[bi].astimezone(CET).strftime('%H:%M')},
               'largest_swing': {'country': top, 'gw': swing.get(top)}, 'swing_gw': swing,
               'source': 'energy-charts.info (Fraunhofer ISE), CC BY 4.0'}
        json.dump(rec, open(f'data/almanac/{day}.json', 'w'), separators=(',', ':'))
    alm = [json.load(open(p)) for p in sorted(glob.glob('data/almanac/*.json'), reverse=True)[:60]]
    for a in alm: a.pop('swing_gw', None)
    st = json.load(open('data/static.json'))
    out = {'hours': [h.strftime('%Y-%m-%dT%H:00Z') for h in hours], 'edges': E, 'net': NET, 'ren': REN, 'solar': SOL, 'load': LOAD, 'solsh': SSH,
           'decade': st.get('decade'), 'blackout': st['blackout'], 'almanac': alm,
           'missing': raw['failed'], 'generated_at': raw['generated_at'], 'source': raw['source']}
    os.makedirs('site', exist_ok=True)
    json.dump(out, open('site/data.json', 'w'), separators=(',', ':'))
    print(len(hours), 'hours', len(E), 'borders', len(REN), 'renewable series', len(alm), 'almanac days')

if __name__ == '__main__':
    main()
