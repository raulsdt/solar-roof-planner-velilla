import json, math, csv, os, html

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(BASE)
os.makedirs(OUT, exist_ok=True)
r = json.load(open(f'{BASE}/result.json'))
pv = {}
for a, asp in [(15, 76), (15, -104), (32, 76), (32, -104)]:
    pv[(a, asp)] = [x['E_m'] * 0.44 for x in json.load(open(f'{BASE}/pvgis_{a}_{asp}.json'))['outputs']['monthly']['fixed']]

AREA_TXT = {'W15': 'Calle (oeste) 15°', 'W32': 'Calle (oeste) 32°', 'E15': 'Jardín (este) 15°',
            'E32': 'Jardín (este) 32°', 'PORCH': 'Porche jardín 15°'}
HOUSE_TXT = {'IZQ': ('Vivienda norte', 'U-40 · la vecina'),
             'DER': ('Vivienda sur', 'U-38 · tu casa')}
SEAS = [('Invierno', [12, 1, 2], '12', '21 dic'), ('Primavera', [3, 4, 5], '3', '21 mar'),
        ('Verano', [6, 7, 8], '6', '21 jun'), ('Otoño', [9, 10, 11], '9', '21 sep')]
RAMP = ['#cde2fb', '#b7d3f6', '#9ec5f4', '#86b6ef', '#6da7ec', '#5598e7', '#3987e5', '#2a78d6', '#256abf', '#1c5cab', '#184f95', '#104281']

def key(x):
    return (32 if x['area'].endswith('32') else 15, 76 if x['area'].startswith('W') else -104)

def mins(t):
    h, m = map(int, t.split(':')); return h * 60 + m

def intervals(lst):
    if not lst: return []
    out = []; s = p = lst[0][0]
    for t, _ in lst[1:]:
        if mins(t) - mins(p) > 5: out.append((s, p)); s = t
        p = t
    out.append((s, p)); return out

def merge(ivs):
    ivs = sorted((mins(a), mins(b)) for a, b in ivs); out = []
    for a, b in ivs:
        if out and a <= out[-1][1] + 10: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [f'{a//60:02d}:{a%60:02d}–{b//60:02d}:{b%60:02d}' for a, b in out]

def loss(x): return max(0.0, 100 * (1 - x['kwh'] / x['unshaded']))

def fmt(v): return f'{v:,.0f}'.replace(',', '.')

def seas_stats(x, ms):
    p = sum(x['kwh_m'][m - 1] for m in ms); u = sum(pv[key(x)][m - 1] for m in ms)
    hrs = sum(len(x['shade'].get(str(m), [])) for m in ms) * 5 / 60 / len(ms)
    return max(0.0, 100 * (1 - p / u)), hrs

def color(l):
    return RAMP[min(len(RAMP) - 1, int(l / 20 * (len(RAMP) - 1) + 0.5))]

def footprint(x, ys):
    u0, u1, s0, s1 = x['rect']
    a = math.radians(32 if x['area'].endswith('32') else 15)
    side = 1 if x['area'] in ('E15', 'E32', 'PORCH') else -1
    ox = 4.95 if x['area'] == 'PORCH' else 0
    xa, xb = side * (ox + s0 * math.cos(a)), side * (ox + s1 * math.cos(a))
    # plan: X = -y (north left), Y = -x (garden up)
    X0, X1 = sorted((-ys * u0, -ys * u1)); Y0, Y1 = sorted((-xa, -xb))
    return X0, Y0, X1 - X0, Y1 - Y0

def svg_house(h, xs, sel_ids):
    ys = 1 if h == 'IZQ' else -1
    S = 46
    X0, X1 = (-7.2, 2.3) if h == 'IZQ' else (-2.3, 7.2)
    Y0, Y1 = -9.6, 6.6
    W, H = (X1 - X0) * S, (Y1 - Y0) * S
    T = lambda X, Y: ((X - X0) * S, (Y - Y0) * S)
    def rect(X, Y, w, hgt, **kw):
        x, y = T(X, Y); a = ' '.join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w*S:.1f}" height="{hgt*S:.1f}" {a}/>'
    def line(Xa, Ya, Xb, Yb, **kw):
        (xa, ya), (xb, yb) = T(Xa, Ya), T(Xb, Yb); a = ' '.join(f'{k.rstrip("_").replace("_", "-")}="{v}"' for k, v in kw.items())
        return f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" {a}/>'
    def text(X, Y, t, cls='lbl', anchor='middle'):
        x, y = T(X, Y); return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{t}</text>'
    yl = (lambda u: -ys * u)
    hx = sorted((yl(0), yl(6.725)))
    g = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" class="roof" role="img" aria-label="Planta de cubierta {HOUSE_TXT[h][0]}">']
    # porch, main roof, dormer, strip
    px = sorted((yl(0), yl(5.475)))
    g.append(rect(px[0], -9.05, px[1] - px[0], 4.1, class_='porch'))
    g.append(rect(hx[0], -5.4125, hx[1] - hx[0], 10.825, class_='roof-main'))
    dx = sorted((yl(0), yl(4.75)))
    g.append(rect(dx[0], -3.6525, dx[1] - dx[0], 7.305, class_='dormer'))
    g.append(line(hx[0], 0, hx[1], 0, class_='ridge'))
    g.append(line(0, -9.3, 0, 5.9, class_='party'))
    cx = sorted((yl(0), yl(0.5)))
    g.append(rect(cx[0], -0.4625, cx[1] - cx[0], 1.375, class_='chimney'))
    # panels
    for x in xs:
        X, Y, w, hh = footprint(x, ys)
        sel = (x['area'], x['idx']) in sel_ids
        l = loss(x)
        tip = [f"{AREA_TXT[x['area']]} · hueco {x['area']}-{x['idx']}",
               f"{x['kwh']:.0f} kWh/año · pérdida por sombra {l:.1f}%"]
        for sname, _, rep, day in SEAS:
            iv = merge(intervals(x['shade'].get(rep, [])))
            tip.append(f"{day}: " + (', '.join(iv) if iv else 'sin sombra'))
        tip.append(('Configuración mínima' if sel_ids[(x['area'], x['idx'])] <= 16 else 'Ampliación') if sel else 'Descartado (demasiada sombra)')
        cls = ('pan sel' if sel_ids[(x['area'], x['idx'])] <= 16 else 'pan sel ext') if sel else 'pan alt'
        g.append(f'<g class="{cls}" data-tip="{html.escape(" | ".join(tip))}"><title>{html.escape(chr(10).join(tip))}</title>'
                 + rect(X + 0.03, Y + 0.03, w - 0.06, hh - 0.06, fill=color(l) if sel else '#ffffff', rx=2)
                 + (text(X + w / 2, Y + hh / 2 + 0.16, str(sel_ids[(x['area'], x['idx'])]), 'pnum' if l < 9 else 'pnum inv') if sel else '')
                 + '</g>')
    # labels
    mid = (hx[0] + hx[1]) / 2
    g.append(text(mid, 6.25, 'Calle · faldones oeste (256°)', 'axis'))
    g.append(text(mid, -9.3, 'Jardín · faldones este (76°)', 'axis'))
    g.append(text(0.12 if h == 'DER' else -0.12, 5.75, 'medianera', 'small', 'start' if h == 'DER' else 'end'))
    g.append(line(-0.1 if h == 'DER' else 0.1, 0, -0.5 if h == 'DER' else 0.5, 0, class_='ridge'))
    g.append(text(-0.6 if h == 'DER' else 0.6, 0.12, 'cumbrera', 'small', 'end' if h == 'DER' else 'start'))
    g.append(text(-0.6 if h == 'DER' else 0.6, -0.75, 'chimenea', 'small', 'end' if h == 'DER' else 'start'))
    g.append(text(-0.6 if h == 'DER' else 0.6, -2.4, 'vivienda norte' if h == 'DER' else 'vivienda sur', 'small', 'end' if h == 'DER' else 'start'))
    # north arrow: true north = local +y rotated 14 deg toward +x  -> plan: left & slightly up
    nx, ny = (X1 - 0.9, -8.6) if h == 'IZQ' else (X0 + 1.5, -9.1)
    ang = math.radians(14); dxn, dyn = -math.cos(ang) * 0.7, -math.sin(ang) * 0.7
    g.append(line(nx - dxn, ny - dyn, nx + dxn, ny + dyn, class_='narrow', marker_end='url(#arr)'))
    g.append(text(nx + dxn * 1.7, ny + dyn * 1.7 + 0.12, 'N', 'axis'))
    g.append('</svg>')
    return '\n'.join(g)

rows_csv = []
HD = {}
sections = []
summary_rows = []
md = ['# Estudio de placas solares · pareado U-38 / U-40', '']
for h in ['DER', 'IZQ']:
    xs = [x for x in r if x['house'] == h]
    ranked = sorted(xs, key=lambda x: -x['kwh'])
    core = ranked[:16]
    sel = core + [x for x in ranked[16:] if loss(x) <= 12.5]
    sel_ids = {(x['area'], x['idx']): i + 1 for i, x in enumerate(sel)}
    n = len(sel)
    tot = sum(x['kwh'] for x in sel); un = sum(x['unshaded'] for x in sel)
    tot16 = sum(x['kwh'] for x in core); un16 = sum(x['unshaded'] for x in core)
    counts = {a: sum(1 for x in sel if x['area'] == a) for a in AREA_TXT}
    west = counts['W15'] + counts['W32']; east = n - west
    seas_rows = []
    for sname, ms, rep, day in SEAS:
        p = sum(x['kwh_m'][m - 1] for x in sel for m in ms)
        u = sum(pv[key(x)][m - 1] for x in sel for m in ms)
        affected = {}
        for x in sel:
            ivs = intervals(x['shade'].get(rep, []))
            if ivs: affected.setdefault(x['area'], []).extend(ivs)
        desc = '; '.join(f"{AREA_TXT[a]} ({sum(1 for x in sel if x['area']==a and x['shade'].get(rep))} pl.): {', '.join(merge(v))}"
                         for a, v in affected.items()) or 'Sin sombras relevantes'
        seas_rows.append((sname, day, p, u - p, 100 * (1 - p / u), desc))
    summary_rows.append((h, n, tot, un, west, east, tot16, un16))
    # per-panel seasonal table
    prow = []
    for i, x in enumerate(sel):
        cells = []
        for sname, ms, rep, day in SEAS:
            cells.append(seas_stats(x, ms))
        prow.append((i + 1, x, cells))
    def cell(lp, hrs):
        bg = color(lp * 2) if lp >= 0.5 else 'transparent'
        ink = '#ffffff' if lp * 2 >= 9 else ('#0b0b0b' if lp >= 0.5 else 'var(--ink)')
        return f'<td class="num" style="background:{bg};color:{ink}">{lp:.1f}%<br><span class="hrs">{hrs:.1f} h</span></td>'
    ptab = ''.join(f"<tr class=\"{'core' if k <= 16 else 'ext'}\"><td class=\"num\">{k}</td><td>{AREA_TXT[x['area']]}</td><td class=\"num\">{x['kwh']:.0f}</td><td class=\"num\">{loss(x):.1f}%</td>"
                   + ''.join(cell(lp, hr) for lp, hr in c) + '</tr>' for k, x, c in prow)
    csv_extra = {(x['area'], x['idx']): c for k, x, c in prow}
    for x in xs:
        c = []
        for sname, ms, rep, day in SEAS:
            lp, hr = seas_stats(x, ms); c += [round(lp, 1), round(hr, 1)]
        k = sel_ids.get((x['area'], x['idx']), '')
        rows_csv.append([HOUSE_TXT[h][0], x['area'], x['idx'], AREA_TXT[x['area']],
                         ('base' if k and k <= 16 else 'ampliacion') if k else 'no', k, x['kwh'], round(loss(x), 1)] + c + x['kwh_m'])
    st = ''.join(f'<tr><td>{s}</td><td class="num">{fmt(p)}</td><td class="num">{fmt(l)}</td><td class="num">{lp:.1f}%</td><td class="desc"><b>{day}:</b> {html.escape(d)}</td></tr>'
                 for s, day, p, l, lp, d in seas_rows)
    HD[h] = dict(xs=xs, sel=sel, sel_ids=sel_ids, n=n, tot=tot, un=un, tot16=tot16, un16=un16,
                 counts=counts, west=west, east=east, seas_rows=seas_rows, prow=prow)
    t, sub = HOUSE_TXT[h]
    sections.append(f'''
<section>
  <h2>{t} <span class="sub">{sub}</span></h2>
  <div class="kpis">
    <div class="kpi"><div class="v">{n} × 440 Wp</div><div class="k">{n*0.44:.2f} kWp (mínimo 16 = 7,04 kWp)</div></div>
    <div class="kpi"><div class="v">{fmt(tot)} kWh</div><div class="k">al año con {n} paneles · {fmt(tot16)} con 16</div></div>
    <div class="kpi"><div class="v">{100*(1-tot/un):.1f}%</div><div class="k">pérdida anual por sombras ({100*(1-tot16/un16):.1f}% con 16)</div></div>
    <div class="kpi"><div class="v">{west} oeste · {east} este</div><div class="k">reparto por orientación</div></div>
  </div>
  <div class="grid">
    <div>{svg_house(h, xs, sel_ids)}
      <div class="legend"><span>Pérdida anual por sombra</span><span class="ramp"></span><span>0%</span><span style="margin-left:auto">20%</span></div>
      <div class="legend"><span class="sw sel"></span>1–16 mínimo <span class="sw ext"></span>ampliación <span class="sw alt"></span>hueco descartado</div>
    </div>
    <div>
      <table><thead><tr><th>Estación</th><th>kWh</th><th>kWh perdidos</th><th>Pérdida</th><th>Franjas de sombra en el día tipo (paneles elegidos)</th></tr></thead><tbody>{st}</tbody></table>
      <h3>Configuración por faldón</h3>
      <ul>{''.join(f"<li>{AREA_TXT[a]}: <b>{n}</b> paneles</li>" for a, n in counts.items() if n)}</ul>
    </div>
  </div>
  <h3>Sombra de cada panel por estación</h3>
  <p class="note">% = energía perdida por sombra en la estación · h = horas al día con sombra en ≥10% del panel (media de los tres meses de la estación). Filas 1–16 = configuración mínima; {17 if n > 16 else ''}{'–' + str(n) if n > 17 else ''} = ampliación.</p>
  <table class="ptab"><thead><tr><th>#</th><th>Faldón</th><th>kWh/año</th><th>Pérdida anual</th><th>Invierno</th><th>Primavera</th><th>Verano</th><th>Otoño</th></tr></thead><tbody>{ptab}</tbody></table>
</section>'''.replace('{tot:,.0f}', ''))
    md += [f'## {t} ({sub})', '', f'- Recomendado: {n} paneles × 440 Wp = {n*0.44:.2f} kWp · **{fmt(tot)} kWh/año** · pérdida por sombras {100*(1-tot/un):.1f}%',
           f'- Mínimo 16 paneles: {fmt(tot16)} kWh/año · pérdida {100*(1-tot16/un16):.1f}%',
           f'- Reparto: {west} oeste (calle) · {east} este (jardín) → ' + ', '.join(f"{AREA_TXT[a]}: {n}" for a, n in counts.items() if n), '',
           '| Estación | kWh | kWh perdidos | Pérdida | Sombras día tipo |', '|---|---:|---:|---:|---|']
    md += [f'| {s} | {fmt(p)} | {fmt(l)} | {lp:.1f}% | {day}: {d} |' for s, day, p, l, lp, d in seas_rows]
    md += ['', '### Sombra por panel (pérdida % de la estación / horas de sombra al día, media de la estación)', '',
           '| # | Faldón | kWh/año | Pérdida anual | Invierno | Primavera | Verano | Otoño |', '|---:|---|---:|---:|---:|---:|---:|---:|']
    md += [f"| {k}{'' if k <= 16 else ' (ampl.)'} | {AREA_TXT[x['area']]} | {x['kwh']:.0f} | {loss(x):.1f}% | " + ' | '.join(f'{lp:.1f}% / {hr:.1f} h' for lp, hr in c) + ' |' for k, x, c in prow]
    md += ['']

with open(f'{OUT}/paneles_por_vivienda.csv', 'w', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['vivienda', 'faldon', 'hueco', 'descripcion', 'seleccion', 'ranking', 'kwh_anual', 'perdida_sombra_%',
                'inv_perdida_%', 'inv_horas_sombra_dia', 'prim_perdida_%', 'prim_horas_sombra_dia',
                'ver_perdida_%', 'ver_horas_sombra_dia', 'oto_perdida_%', 'oto_horas_sombra_dia'] +
               ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'])
    w.writerows(rows_csv)

CSS = '''
:root{--surface:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a897f;--line:#d9d8d2;--roof:#f3efe6;--dormer:#ebe4d4;--porch:#efeee9}
@media (prefers-color-scheme: dark){:root{--surface:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--muted:#8a897f;--line:#45443f;--roof:#26251f;--dormer:#302e27;--porch:#22221f}}
body{font-family:-apple-system,system-ui,Segoe UI,sans-serif;background:var(--surface);color:var(--ink);max-width:1180px;margin:32px auto;padding:0 20px;line-height:1.45}
h1{font-size:24px;margin-bottom:4px} h2{font-size:20px;margin:40px 0 12px;border-top:1px solid var(--line);padding-top:24px} h3{font-size:15px;margin:18px 0 6px}
.sub{color:var(--ink2);font-weight:400;font-size:15px} p,li{color:var(--ink2)} .note{font-size:13px}
.kpis{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}.kpi{border:1px solid var(--line);border-radius:8px;padding:10px 14px;min-width:170px}
.kpi .v{font-size:19px;font-weight:600}.kpi .k{font-size:12px;color:var(--ink2)}
.grid{display:grid;grid-template-columns:minmax(300px,380px) 1fr;gap:28px;align-items:start}
@media (max-width:860px){.grid{grid-template-columns:1fr}}
svg.roof{width:100%;height:auto}
.roof-main{fill:var(--roof);stroke:var(--muted);stroke-width:1}.dormer{fill:var(--dormer);stroke:var(--muted);stroke-width:1;stroke-dasharray:4 3}
.porch{fill:var(--porch);stroke:var(--muted);stroke-width:1}.ridge{stroke:var(--ink2);stroke-width:2}.party{stroke:var(--ink);stroke-width:1.5;stroke-dasharray:6 4}
.chimney{fill:#52514e;stroke:var(--ink);stroke-width:1}
.pan.sel rect{stroke:#0d366b;stroke-width:1.5}.pan.ext rect{stroke:#eb6834;stroke-width:2.5}.hrs{font-size:11px;opacity:.85}.ptab td,.ptab th{text-align:center}.ptab td:nth-child(2){text-align:left}tr.ext td:first-child{box-shadow:inset 3px 0 #eb6834}.pan.alt rect{stroke:var(--muted);stroke-width:1;stroke-dasharray:3 3;fill-opacity:.35}
.pan:hover rect{stroke:var(--ink);stroke-width:2.5}
.pnum{font-size:12px;font-weight:600;fill:#0b0b0b}.pnum.inv{fill:#ffffff}
.lbl{font-size:12px;fill:var(--ink2)}.axis{font-size:12px;fill:var(--ink);font-weight:600}.small{font-size:11px;fill:var(--ink2)}
.narrow{stroke:var(--ink);stroke-width:2;color:var(--ink)}
.legend{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--ink2);margin-top:8px}
.ramp{display:inline-block;width:150px;height:10px;border-radius:2px;background:linear-gradient(90deg,#cde2fb,#86b6ef,#3987e5,#1c5cab,#104281)}
.sw{display:inline-block;width:14px;height:10px;border-radius:2px;margin-left:8px}.sw.sel{background:#3987e5;border:1.5px solid #0d366b}.sw.alt{border:1px dashed var(--muted)}.sw.ext{background:#3987e5;border:2.5px solid #eb6834}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{color:var(--ink2);font-weight:600}td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}td.desc{color:var(--ink2);font-size:12px}
#tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px 10px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;max-width:320px}
.assume li{font-size:13px}
'''
JS = '''
const tip=document.getElementById('tip');
document.querySelectorAll('.pan').forEach(g=>{g.addEventListener('mousemove',e=>{tip.innerHTML=g.dataset.tip.split(' | ').join('<br>');tip.style.display='block';tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px'});g.addEventListener('mouseleave',()=>tip.style.display='none')});
'''
cmp = ''.join(f'<tr><td>{HOUSE_TXT[h][0]} <span class="sub">({HOUSE_TXT[h][1]})</span></td><td class="num">{fmt(t16)} kWh · {100*(1-t16/u16):.1f}%</td><td class="num"><b>{n}</b> ({n*0.44:.2f} kWp)</td><td class="num">{fmt(t)} kWh · {100*(1-t/u):.1f}%</td><td class="num">{w} / {e}</td></tr>'
              for h, n, t, u, w, e, t16, u16 in summary_rows)
page = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Estudio de placas solares · pareado U-38 / U-40</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body>
<svg width="0" height="0" style="position:absolute"><defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs></svg>
<h1>Estudio de placas solares · pareado U-38 / U-40</h1>
<p>Simulación 3D a partir de los planos del proyecto (planta de cubierta, secciones B-B / C-C y alzados), con el sol calculado cada 5 minutos el día 21 de cada mes
y la producción por orientación de PVGIS (Comisión Europea), con la ubicación redondeada a nivel comarcal (40,4° N · 3,5° O). Paneles de 1722 × 1134 mm y 440 Wp, a 30 cm de bordes, chimenea, muro de la buhardilla y medianera.
Pasa el ratón por cada panel para ver a qué horas recibe sombra.</p>
<table><thead><tr><th>Vivienda</th><th>Con 16 paneles (kWh/año · pérdida)</th><th>Paneles recomendados</th><th>Con los recomendados</th><th>Oeste / este</th></tr></thead><tbody>{cmp}</tbody></table>
{''.join(sections)}
<h2>Supuestos y límites</h2>
<ul class="assume">
<li>Orientación: calle a 166°/346° (OpenStreetMap) → faldones a 256° (calle) y 76° (jardín). Las dos viviendas se dividen por la medianera que pasa por la chimenea, perpendicular a la cumbrera y a la calle: la vivienda norte (U-40) y la vivienda sur (U-38). Cada una tiene su faldón a la calle, su faldón al jardín y su mitad del porche. En los dibujos el jardín está arriba, así que el norte queda a la izquierda.</li>
<li>Geometría leída de fotos de los planos: cubierta quebrada 32° (1,76 m junto al alero) + 15° (3,65 m hasta cumbrera) en la zona central de 4,75 m por vivienda, con un muro vertical de ~1,3 m (ventanas del bajo cubierta); extremos de 1,975 m a 32° completos. Chimenea 1,0 × 1,375 m, ~1,17 m sobre cumbrera. Porche de 15° en el jardín.</li>
<li>Entorno: pareados vecinos de la misma tipología a 6,45 m al sur y la fila de enfrente al otro lado de los jardines (~35 m). No se han modelado árboles, antenas, ni la urbanización al otro lado de la calle.</li>
<li>Las sombras se aplican a la radiación directa; la difusa se considera sin pérdida. Producción PVGIS con 14% de pérdidas de sistema. Un panel parcialmente sombreado se cuenta en proporción a su superficie (equivale a usar optimizadores o microinversores).</li>
<li>Es un estudio orientativo para la compra: antes de instalar, el instalador debe verificar cotas reales de la chimenea, la normativa municipal y la estructura de la cubierta.</li>
</ul>
<div id="tip"></div><script>{JS}</script></body></html>'''
open(f'{OUT}/informe_placas_solares.html', 'w').write(page)
open(f'{OUT}/resumen.md', 'w').write('\n'.join(md))
import importlib.util
_spec = importlib.util.spec_from_file_location('report_pdf', f'{BASE}/report_pdf.py')
report_pdf = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(report_pdf)
report_pdf.build(globals())
print('ok', OUT)
