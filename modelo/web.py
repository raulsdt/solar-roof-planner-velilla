"""Builds index.html: savings and payback simulator for the panel layouts of the study."""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(BASE)
r = json.load(open(f'{BASE}/result.json'))

HOUSES = {'DER': ('Vivienda sur', 'U-38 · tu casa'), 'IZQ': ('Vivienda norte', 'U-40 · la vecina')}
data = {}
for h, (name, sub) in HOUSES.items():
    ranked = sorted((x for x in r if x['house'] == h), key=lambda x: -x['kwh'])
    sel = ranked[:16] + [x for x in ranked[16:] if 1 - x['kwh'] / x['unshaded'] <= 0.125]
    data[h] = dict(name=name, sub=sub, panels=[dict(area=x['area'], kwh_m=x['kwh_m'], hourly=x['hourly']) for x in sel])

page = open(f'{BASE}/web_template.html').read().replace('__DATA__', json.dumps(data, separators=(',', ':')).replace('</', '<\\/'))
open(f'{OUT}/index.html', 'w').write(page)
print('ok', f'{OUT}/index.html')
