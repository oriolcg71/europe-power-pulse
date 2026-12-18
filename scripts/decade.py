#!/usr/bin/env python3
"""data/decade/profiles.json -> the 'decade' block of data/static.json (June, December, June solar)."""
import json
p = json.load(open('data/decade/profiles.json'))
def month(mm, src):
    out = {}
    for c, d in p[src].items():
        for k, v in d.items():
            if k.endswith('-' + mm): out.setdefault(c, {})[k[:4]] = v
    return out
st = json.load(open('data/static.json')); st.pop('pend', None)
st['decade'] = {'june': month('06', 'cbpf'), 'december': month('12', 'cbpf'), 'solar_june': month('06', 'solar')}
json.dump(st, open('data/static.json', 'w'), separators=(',', ':'))
print('june:', {c: len(v) for c, v in st['decade']['june'].items()})
