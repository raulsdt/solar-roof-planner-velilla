"""Print-oriented visual report (A4) rendered to PDF with headless Chrome. Called from gen.py."""
import datetime as dt, html, math, os, re, subprocess

LAT, LON = 40.4, -3.5
SERIES = {'DER': ('#2a78d6', '#9ec5f4'), 'IZQ': ('#eb6834', '#f5b49a')}   # base, extension tint
ORDER = ['DER', 'IZQ']
ROW_AREAS = [('W15', 'Calle 15°'), ('W32', 'Calle 32°'), ('E15', 'Jardín 15°'), ('E32', 'Jardín 32°'), ('PORCH', 'Porche')]
MONTHS = 'E F M A M J J A S O N D'.split()
GRID, MUTED, INK, INK2, NIGHT = '#e1e0d9', '#898781', '#0b0b0b', '#52514e', '#efeee9'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def pc(v, d=1): return f'{v:.{d}f}'.replace('.', ',') + '%'
def num(v): return f'{v:,.0f}'.replace(',', '.')
def mins(t): h, m = map(int, t.split(':')); return h * 60 + m


def sun_el(t):
    n = t.timetuple().tm_yday; h = t.hour + t.minute / 60
    g = 2 * math.pi / 365 * (n - 1 + (h - 12) / 24)
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.radians((h * 60 + eot + 4 * LON) / 4 - 180); la = math.radians(LAT)
    return 90 - math.degrees(math.acos(math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha)))


def daylight(m):
    off = 2 if 4 <= m <= 10 else 1
    up = [k for k in range(4 * 60, 23 * 60, 5)
          if sun_el(dt.datetime.combine(dt.date(2026, m, 21), dt.time(k // 60, k % 60)) - dt.timedelta(hours=off)) > 1]
    return up[0], up[-1]


def svg(w, h, body, label):
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{html.escape(label)}">{body}</svg>'


def t(x, y, s, size=9, fill=MUTED, anchor='middle', weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def monthly_chart(h, d, ymax, W=320, H=175):
    base = [sum(x['kwh_m'][i] for x in d['sel'][:16]) for i in range(12)]
    ext = [sum(x['kwh_m'][i] for x in d['sel'][16:]) for i in range(12)]
    l, r, top, bot = 36, 6, 16, 20
    pw, ph = W - l - r, H - top - bot
    Y = lambda v: top + ph * (1 - v / ymax)
    g = []
    for v in range(0, int(ymax) + 1, 500):
        g.append(f'<line x1="{l}" x2="{W - r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        g.append(t(l - 5, Y(v) + 3, num(v), anchor='end'))
    slot = pw / 12; bw = slot * 0.62
    c0, c1 = SERIES[h]
    imax = max(range(12), key=lambda i: base[i] + ext[i])
    for i in range(12):
        x = l + slot * i + (slot - bw) / 2
        g.append(f'<rect x="{x:.1f}" y="{Y(base[i]):.1f}" width="{bw:.1f}" height="{Y(0) - Y(base[i]):.1f}" fill="{c0}" rx="1.5"/>')
        if ext[i] > 0:
            g.append(f'<rect x="{x:.1f}" y="{Y(base[i] + ext[i]):.1f}" width="{bw:.1f}" height="{max(0, Y(base[i]) - Y(base[i] + ext[i]) - 2):.1f}" fill="{c1}" rx="1.5"/>')
        g.append(t(x + bw / 2, H - 6, MONTHS[i]))
        if i == imax:
            g.append(t(x + bw / 2, Y(base[i] + ext[i]) - 4, num(base[i] + ext[i]), 9, INK, weight=600))
    g.append(f'<line x1="{l}" x2="{W - r}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#c3c2b7" stroke-width="1"/>')
    return svg(W, H, ''.join(g), f'Producción mensual {h}')


def season_bars(ctx, W=703, H=162):
    """Seasonal shading loss, both houses side by side per season."""
    l, r, top, rowh = 92, 60, 8, 34
    vmax = max(lp for h in ORDER for *_, lp, _ in ctx['HD'][h]['seas_rows'])
    vmax = math.ceil(vmax / 2) * 2
    X = lambda v: l + (W - l - r) * v / vmax
    g = []
    for v in range(0, vmax + 1, 2):
        g.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{top}" y2="{top + rowh * 4}" stroke="{GRID}"/>')
        g.append(t(X(v), top + rowh * 4 + 12, pc(v, 0)))
    for si, (sname, *_ ) in enumerate(ctx['SEAS']):
        y = top + si * rowh
        g.append(t(l - 10, y + rowh / 2 + 4, sname, 11, INK, 'end', 600))
        for k, h in enumerate(ORDER):
            lp = ctx['HD'][h]['seas_rows'][si][4]
            yy = y + 5 + k * 12
            g.append(f'<rect x="{l}" y="{yy}" width="{max(2, X(lp) - l):.1f}" height="10" fill="{SERIES[h][0]}" rx="2"/>')
            g.append(t(X(lp) + 5, yy + 8.5, pc(lp), 9.5, INK, 'start', 600))
    return svg(W, H, ''.join(g), 'Pérdida por sombra por estación')


def shade_color(ctx, f):
    R = ctx['RAMP']
    return R[min(len(R) - 1, 3 + int(round(f * 8)))]


def timeline(ctx, d, sname, day, rep, lp, W=345):
    l, r, top, rowh = 74, 8, 26, 18
    areas = [(a, lab) for a, lab in ROW_AREAS if d['counts'].get(a)]
    H = top + rowh * len(areas) + 18
    t0, t1 = 5 * 60, 22 * 60
    X = lambda m: l + (m - t0) / (t1 - t0) * (W - l - r)
    up, down = daylight(int(rep))
    g = [t(0, 12, f'{sname} · {day}', 11, INK, 'start', 600), t(W - r, 12, f'pérdida {pc(lp)}', 10, INK2, 'end')]
    yb = top + rowh * len(areas)
    g.append(f'<rect x="{X(t0):.1f}" y="{top}" width="{X(up) - X(t0):.1f}" height="{yb - top}" fill="{NIGHT}"/>')
    g.append(f'<rect x="{X(down):.1f}" y="{top}" width="{X(t1) - X(down):.1f}" height="{yb - top}" fill="{NIGHT}"/>')
    for hh in range(6, 22, 3):
        g.append(f'<line x1="{X(hh * 60):.1f}" x2="{X(hh * 60):.1f}" y1="{top}" y2="{yb}" stroke="{GRID}"/>')
        g.append(t(X(hh * 60), yb + 12, f'{hh}h'))
    step = X(5) - X(0)
    for ri, (a, lab) in enumerate(areas):
        y = top + ri * rowh
        pans = [x for x in d['sel'] if x['area'] == a]
        g.append(t(l - 6, y + rowh / 2 + 3.5, f'{lab} ({len(pans)})', 9.5, INK2, 'end'))
        g.append(f'<line x1="{l}" x2="{W - r}" y1="{y + rowh:.1f}" y2="{y + rowh:.1f}" stroke="{GRID}"/>')
        acc = {}
        for x in pans:
            for tt, f in x['shade'].get(rep, []):
                acc[mins(tt)] = acc.get(mins(tt), 0) + f
        for m, s in sorted(acc.items()):
            f = s / len(pans)
            g.append(f'<rect x="{X(m) - step / 2:.2f}" y="{y + 3}" width="{step + 0.3:.2f}" height="{rowh - 6}" fill="{shade_color(ctx, f)}"/>')
    return svg(W, H, ''.join(g), f'Franjas de sombra {sname}')


def heat_cell(ctx, lp, hrs=None, scale=2):
    bg = ctx['color'](lp * scale) if lp >= 0.5 else 'transparent'
    ink = '#ffffff' if lp * scale >= 9 else INK
    sub = f'<span class="hrs">{hrs:.1f} h</span>'.replace('.', ',') if hrs is not None else ''
    return f'<td class="hc" style="background:{bg};color:{ink}">{pc(lp)}{sub}</td>'


def house_pages(ctx, h):
    d = ctx['HD'][h]; title, sub = ctx['HOUSE_TXT'][h]; c0 = SERIES[h][0]
    loss_all = 100 * (1 - d['tot'] / d['un']); loss16 = 100 * (1 - d['tot16'] / d['un16'])
    kpis = [(f"{d['n']} placas", f"{d['n'] * 0.44:.2f} kWp".replace('.', ',') + ' · mínimo 16 = 7,04 kWp'),
            (f"{num(d['tot'])} kWh", f"al año · {num(d['tot16'])} kWh con 16 placas"),
            (pc(loss_all), f'pérdida anual por sombras · {pc(loss16)} con 16'),
            (f"{d['west']} / {d['east']}", 'placas a la calle / al jardín')]
    kp = ''.join(f'<div class="kpi"><div class="v">{v}</div><div class="k">{k}</div></div>' for v, k in kpis)
    tiles = ''
    for (sname, day, p, lost, lp, _), (_, ms, rep, _) in zip(d['seas_rows'], ctx['SEAS']):
        w = min(100, lp / 10 * 100)
        tiles += (f'<div class="tile"><div class="tn">{sname}</div><div class="tv">{pc(lp)}</div>'
                  f'<div class="track"><div class="fill" style="width:{w:.0f}%;background:{ctx["color"](lp * 2)}"></div></div>'
                  f'<div class="tk">{num(p)} kWh producidos · {num(lost)} kWh perdidos</div></div>')
    faldones = ' · '.join(f'<b>{n}</b> {ctx["AREA_TXT"][a]}' for a, n in d['counts'].items() if n)
    tls = ''.join(f'<div>{timeline(ctx, d, sname, day, rep, d["seas_rows"][i][4])}</div>'
                  for i, (sname, ms, rep, day) in enumerate(ctx['SEAS']))
    p1 = f'''<section class="page">
  <div class="hhead" style="border-color:{c0}"><h2>{title}</h2><span>{sub}</span></div>
  <div class="kpis">{kp}</div>
  <div class="tiles">{tiles}</div>
  <p class="note">Pérdida por sombra en cada estación con las {d['n']} placas recomendadas (barra llena = 10%). Reparto: {faldones}.</p>
  <div class="two">
    <div class="roofbox">{ctx['svg_house'](h, d['xs'], d['sel_ids'])}
      <div class="legend"><span>Pérdida anual de cada placa</span><span class="ramp"></span><span>0%</span><span>→ 20%</span></div>
      <div class="legend"><span class="sw sel"></span>placas 1–16 <span class="sw ext"></span>ampliación <span class="sw alt"></span>hueco descartado</div>
    </div>
    <div>
      <h3 style="margin-top:0">A qué hora da la sombra (día 21)</h3>
      <div class="tl">{tls}</div>
      <div class="legend"><span class="sw" style="background:{NIGHT}"></span>sol bajo el horizonte</div>
      <div class="legend"><span>Parte del faldón en sombra</span><span class="ramp r2"></span><span>poca → mucha</span></div>
    </div>
  </div>
</section>'''
    rows = ''
    for k, x, cells in d['prow']:
        tag = '<span class="plus">+</span>' if k > 16 else ''
        rows += (f'<tr><td class="n">{k}{tag}</td><td class="f">{ctx["AREA_TXT"][x["area"]]}</td><td class="r">{x["kwh"]:.0f}</td>'
                 + heat_cell(ctx, ctx['loss'](x), scale=1) + ''.join(heat_cell(ctx, lp, hr) for lp, hr in cells) + '</tr>')
    p2 = f'''<section class="page">
  <div class="hhead" style="border-color:{c0}"><h2>{title}</h2><span>sombra de cada placa por estación</span></div>
  <table class="heat"><thead><tr><th>#</th><th class="f">Faldón</th><th>kWh/año</th><th>Anual</th><th>Invierno</th><th>Primavera</th><th>Verano</th><th>Otoño</th></tr></thead>
  <tbody>{rows}</tbody></table>
  <p class="note">% = energía que pierde la placa por sombra · h = horas al día con sombra en al menos el 10% de la placa (media de la estación).
  <span class="plus">+</span> = placa de ampliación (de la 17 en adelante).</p>
</section>'''
    return p1 + p2


def build(ctx):
    HD = ctx['HD']; OUT = ctx['OUT']; BASE = ctx['BASE']
    ymax = max(sum(x['kwh_m'][i] for x in HD[h]['sel']) for h in ORDER for i in range(12))
    ymax = math.ceil(ymax / 500) * 500
    cards = ''
    for h in ORDER:
        d = HD[h]; title, sub = ctx['HOUSE_TXT'][h]
        cards += f'''<div class="card" style="border-top-color:{SERIES[h][0]}">
  <div class="ct">{title} <span>{sub}</span></div>
  <div class="big">{num(d['tot'])} <small>kWh/año</small></div>
  <div class="cl">{d['n']} placas · {f"{d['n'] * 0.44:.2f}".replace('.', ',')} kWp · pérdida por sombra <b>{pc(100 * (1 - d['tot'] / d['un']))}</b></div>
  <div class="cl">Con 16 placas: {num(d['tot16'])} kWh/año · pérdida {pc(100 * (1 - d['tot16'] / d['un16']))}</div>
  {monthly_chart(h, d, ymax)}
  <div class="legend"><span class="sw" style="background:{SERIES[h][0]}"></span>16 placas <span class="sw" style="background:{SERIES[h][1]}"></span>ampliación</div>
</div>'''
    s, n = HD['DER'], HD['IZQ']
    win = lambda d: d['seas_rows'][0][4]
    bullets = [
        f"<b>Tu casa (sur) apenas tiene sombra:</b> pierde un {pc(100 * (1 - s['tot'] / s['un']))} al año. La chimenea está en la medianera y su sombra cae hacia la vivienda norte.",
        f"<b>La vivienda norte pierde un {pc(100 * (1 - n['tot'] / n['un']))} al año</b>, que sube al {pc(win(n))} en invierno: la chimenea tapa sus placas de la calle por la mañana y las del jardín por la tarde.",
        f"<b>Mínimo 16 placas por vivienda; se pueden poner {s['n']} en la sur y {n['n']} en la norte</b> descartando los huecos con más del 12,5% de sombra.",
        "<b>Instalación:</b> inversor con 2 MPPT (calle y jardín por separado) y optimizadores o microinversores en las placas con más sombra de la vivienda norte.",
    ]
    legend_houses = ''.join(f'<span class="sw" style="background:{SERIES[h][0]}"></span>{ctx["HOUSE_TXT"][h][0]} ' for h in ORDER)
    cover = f'''<section class="page">
  <div class="eyebrow">Estudio de placas solares</div>
  <h1>Pareado U-38 / U-40</h1>
  <p class="lead">Simulación 3D de sombras a partir de los planos de cubierta. Sol calculado cada 5 minutos el día 21 de cada mes y producción por orientación de PVGIS. Placas de 440 Wp (1722 × 1134 mm).</p>
  <div class="cards">{cards}</div>
  <h3>Pérdida por sombra en cada estación</h3>
  <div class="legend">{legend_houses}</div>
  {season_bars(ctx)}
  <ul class="bul">{''.join(f'<li>{b}</li>' for b in bullets)}</ul>
</section>'''
    assume = re.search(r'<ul class="assume">(.*?)</ul>', ctx['page'], re.S).group(1)
    last = f'''<section class="page last">
  <h2 class="plain">Recomendaciones</h2>
  <ul class="bul">
    <li><b>Inversor con 2 MPPT</b>: el lado de la calle produce por la tarde y el del jardín por la mañana; con dos entradas cada uno trabaja en su punto óptimo.</li>
    <li><b>Optimizadores o microinversores</b> en las placas cercanas a la chimenea y al muro lateral de la buhardilla (vivienda norte). Sin ellos, una placa en sombra frena toda su cadena y la pérdida real sería mayor que la calculada.</li>
    <li><b>Las placas de ampliación</b> producen sobre todo excedentes en verano. Compensan con compensación de excedentes, coche eléctrico, aerotermia o batería.</li>
    <li><b>Antes de instalar</b>, comprobar con el instalador la altura real de la chimenea: si es más alta de lo estimado, la sombra sobre la vivienda norte aumenta.</li>
  </ul>
  <h2 class="plain">Supuestos y límites</h2>
  <ul class="bul small">{assume}</ul>
</section>'''
    css = re.sub(r'@media \(prefers-color-scheme: dark\)\{:root\{[^}]*\}\}', '', ctx['CSS']) + PDF_CSS
    doc = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Estudio de placas solares · pareado U-38 / U-40</title><style>{css}</style></head><body>
<svg width="0" height="0" style="position:absolute"><defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs></svg>
{cover}{''.join(house_pages(ctx, h) for h in ORDER)}{last}</body></html>'''
    src = os.path.join(BASE, '_informe_pdf.html')
    open(src, 'w').write(doc)
    subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--print-to-pdf-no-header',
                    f'--print-to-pdf={OUT}/informe_placas_solares.pdf', 'file://' + src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


PDF_CSS = '''
@page{size:A4;margin:12mm}
html,body{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{max-width:none;margin:0;padding:0;width:703px;font-size:12px;background:#fff}
.page{page-break-after:always;break-after:page}
.page.last{page-break-after:auto;break-after:auto}
.eyebrow{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#52514e;margin-top:6px}
h1{font-size:30px;margin:2px 0 6px}
.lead{font-size:12.5px;margin:0 0 14px}
h2{border:0;margin:0;padding:0;font-size:22px}
h2.plain{margin:6px 0 8px}
h3{font-size:13px;margin:14px 0 6px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{border:1px solid #e1e0d9;border-top:4px solid;border-radius:8px;padding:10px 10px 6px}
.ct{font-weight:600;font-size:14px}.ct span{font-weight:400;color:#52514e;font-size:12px}
.big{font-size:28px;font-weight:700;margin:4px 0 0}.big small{font-size:12px;font-weight:400;color:#52514e}
.cl{font-size:11px;color:#52514e}
.card svg{margin-top:6px}
.bul{padding-left:18px}.bul li{margin:5px 0;font-size:12px;color:#0b0b0b}.bul.small li{font-size:11px;color:#52514e}
.hhead{border-left:6px solid;padding-left:10px;display:flex;align-items:baseline;gap:10px;margin:2px 0 12px}
.hhead span{color:#52514e;font-size:13px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:10px}
.kpi{min-width:0;padding:8px 10px}.kpi .v{font-size:18px}.kpi .k{font-size:10.5px}
.two{display:grid;grid-template-columns:340px 1fr;gap:18px;align-items:start}
.roofbox svg.roof{width:340px}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.tile{border:1px solid #e1e0d9;border-radius:8px;padding:8px 10px}
.tn{font-size:11px;color:#52514e;font-weight:600}.tv{font-size:20px;font-weight:700}
.track{height:6px;background:#efeee9;border-radius:3px;margin:4px 0 5px;overflow:hidden}.fill{height:100%;border-radius:3px}
.tk{font-size:10px;color:#52514e}
.fald{padding-left:18px;margin:4px 0}.fald li{font-size:12px;margin:2px 0;color:#0b0b0b}
.tl{display:grid;grid-template-columns:345px;gap:8px}
.legend{font-size:10.5px;margin-top:6px;flex-wrap:wrap}
.ramp{width:110px}.ramp.r2{width:90px;background:linear-gradient(90deg,#86b6ef,#3987e5,#1c5cab,#104281)}
.pan.ext rect{stroke:#0b0b0b;stroke-width:2;stroke-dasharray:4 2}.sw.ext{border:2px dashed #0b0b0b}
table.heat{font-size:10.5px;width:100%}
table.heat th{text-align:center;padding:3px 4px;font-size:10px}table.heat th.f{text-align:left}
table.heat td{padding:3px 4px;border-bottom:1px solid #fff;text-align:center;vertical-align:middle}
td.hc{font-variant-numeric:tabular-nums;font-weight:600;line-height:1.15}td.hc .hrs{display:block;font-weight:400;font-size:9px;opacity:.85}
td.n{font-weight:600}td.f{text-align:left!important;color:#52514e}td.r{font-variant-numeric:tabular-nums}
.plus{display:inline-block;margin-left:3px;font-size:9px;font-weight:700;color:#fff;background:#0b0b0b;border-radius:3px;padding:0 3px}
.note{font-size:10px;color:#52514e;margin:6px 0}
'''
