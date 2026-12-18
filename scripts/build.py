#!/usr/bin/env python3
"""src/template.html + src/geo.json + site/data.json -> site/index.html (one self-contained file)."""
import os
t = open('src/template.html').read()
html = t.replace('__GEO__', open('src/geo.json').read()).replace('__DATA__', open('site/data.json').read())
assert '__GEO__' not in html and '__DATA__' not in html
assert '—' not in html, 'long dash found'
open('site/index.html', 'w').write(html)
print('site/index.html', os.path.getsize('site/index.html'), 'bytes')
