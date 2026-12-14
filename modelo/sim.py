"""Shading simulation for a semi-detached pair (U-38 / U-40), Madrid region.

Local frame: x -> azimuth 76 (garden/east), y -> azimuth 346 (north, along ridge), z up.
Origin: ridge top at the party wall. North house (U-40) = y>0. South house (U-38) = y<0.
"""
import json, math, os, datetime as dt
import numpy as np

LAT, LON = 40.4, -3.5                # rounded on purpose
BASE = os.path.dirname(os.path.abspath(__file__))
T15, T32 = math.tan(math.radians(15)), math.tan(math.radians(32))
XD, XE = 3.6525, 5.4125          # dormer front, eave (horizontal from ridge)
YC, YH = 4.75, 6.725             # central dormer half-width, roof half-length
PANEL_L, PANEL_S = 1.722, 1.134
WP = 440

# ---------------- geometry (triangles) ----------------
tris = []
def quad(a, b, c, d):
    tris.append((a, b, c)); tris.append((a, c, d))

def pair(dx=0.0, dy=0.0, porch=True):
    P = lambda x, y, z: np.array([x + dx, y + dy, z])
    for s in (-1, 1):
        # central 15 deg plane
        quad(P(0, -YC, 0), P(s*XD, -YC, -T15*XD), P(s*XD, YC, -T15*XD), P(0, YC, 0))
        # dormer front wall
        quad(P(s*XD, -YC, -T32*XD), P(s*XD, YC, -T32*XD), P(s*XD, YC, -T15*XD), P(s*XD, -YC, -T15*XD))
        # 32 deg band
        quad(P(s*XD, -YC, -T32*XD), P(s*XE, -YC, -T32*XE), P(s*XE, YC, -T32*XE), P(s*XD, YC, -T32*XD))
        for e in (-1, 1):
            # 32 deg end strips
            quad(P(0, e*YC, 0), P(s*XE, e*YC, -T32*XE), P(s*XE, e*YH, -T32*XE), P(0, e*YH, 0))
            # dormer cheek walls (triangles)
            tris.append((P(0, e*YC, 0), P(s*XD, e*YC, -T15*XD), P(s*XD, e*YC, -T32*XD)))
            # gable walls down to ground
            quad(P(0, e*YH, 0), P(s*XE, e*YH, -T32*XE), P(s*XE, e*YH, -10.5), P(0, e*YH, -10.5))
    # chimney box
    x0, x1, y0, y1, zb, zt = -0.9125, 0.4625, -0.5, 0.5, -0.7, 1.17
    quad(P(x0, y0, zt), P(x1, y0, zt), P(x1, y1, zt), P(x0, y1, zt))
    quad(P(x0, y0, zb), P(x1, y0, zb), P(x1, y0, zt), P(x0, y0, zt))
    quad(P(x0, y1, zb), P(x1, y1, zb), P(x1, y1, zt), P(x0, y1, zt))
    quad(P(x0, y0, zb), P(x0, y1, zb), P(x0, y1, zt), P(x0, y0, zt))
    quad(P(x1, y0, zb), P(x1, y1, zb), P(x1, y1, zt), P(x1, y0, zt))
    # east facade above porch and porch roof
    quad(P(4.95, -6.5, -10.5), P(4.95, 6.5, -10.5), P(4.95, 6.5, -T32*4.95), P(4.95, -6.5, -T32*4.95))
    if porch:
        quad(P(4.95, -5.475, -5.76), P(9.05, -5.475, -5.76 - T15*4.1), P(9.05, 5.475, -5.76 - T15*4.1), P(4.95, 5.475, -5.76))

pair()                                   # our pair
for k in (1, 2):                         # pairs to the south along the row
    pair(dy=-19.9 * k)
for k in (-2, -1, 0, 1):                 # back-to-back row beyond the gardens
    pair(dx=35.3, dy=19.9 * k)
TR = np.array(tris)                      # (n,3,3)

# ---------------- panel slots ----------------
def plane(kind, side):
    """returns origin fn(u)->3D, v-dir, normal for a roof area. side: +1 east, -1 west."""
    if kind == '15':
        a = math.radians(15); o = np.array([0, 0, 0.0])
    elif kind == '32':
        a = math.radians(32); o = np.array([0, 0, 0.0])
    else:  # porch
        a = math.radians(15); o = np.array([4.95, 0, -5.76])
    v = np.array([side*math.cos(a), 0, -math.sin(a)])
    n = np.array([side*math.sin(a), 0, math.cos(a)])
    return o, v, n

AREAS = {
    # name: (kind, side, [(|y|0,|y|1,s0,s1), ...])   |y| from party wall, s along slope from area origin
    'W15': ('15', -1, [(0.85, 2.572, 0.30, 1.434), (2.592, 4.314, 0.30, 1.434),
                        (0.30, 1.434, 1.454, 3.176), (1.454, 2.588, 1.454, 3.176), (2.608, 3.742, 1.454, 3.176)]),
    'E15': ('15', +1, [(0.85, 2.572, 0.30, 1.434), (2.592, 4.314, 0.30, 1.434),
                        (0.30, 1.434, 1.454, 3.176), (1.454, 2.588, 1.454, 3.176), (2.608, 3.742, 1.454, 3.176)]),
    'W32': ('32', -1, [(0.30, 2.022, 4.607, 5.741), (2.042, 3.764, 4.607, 5.741), (3.784, 5.506, 4.607, 5.741),
                        (5.05, 6.184, 0.30, 2.022), (5.05, 6.184, 2.042, 3.764)]),
    'E32': ('32', +1, [(0.30, 2.022, 4.607, 5.741), (2.042, 3.764, 4.607, 5.741), (3.784, 5.506, 4.607, 5.741),
                        (5.05, 6.184, 0.30, 2.022), (5.05, 6.184, 2.042, 3.764)]),
    'PORCH': ('porch', +1, [(0.30, 1.434, 0.787, 2.509), (1.454, 2.588, 0.787, 2.509), (2.608, 3.742, 0.787, 2.509),
                             (3.762, 4.896, 0.787, 2.509), (0.30, 2.022, 2.529, 3.663), (2.042, 3.764, 2.529, 3.663)]),
}
HOUSES = {'IZQ': +1, 'DER': -1}   # y sign

slots = []
NU, NV = 6, 4
for h, ys in HOUSES.items():
    for name, (kind, side, rects) in AREAS.items():
        o, v, n = plane(kind, side)
        for i, (u0, u1, s0, s1) in enumerate(rects):
            pts = []
            for a in np.linspace(0.08, 0.92, NU):
                for b in np.linspace(0.1, 0.9, NV):
                    u = u0 + (u1 - u0) * a; s = s0 + (s1 - s0) * b
                    p = o + v * s + np.array([0, ys * u, 0]) + n * 0.02
                    pts.append(p)
            slots.append(dict(house=h, area=name, idx=i + 1, kind=kind, side=side, n=n, pts=np.array(pts),
                              rect=(u0, u1, s0, s1)))
ALLP = np.concatenate([s['pts'] for s in slots])

# ---------------- sun ----------------
def sunpos(t_utc):
    n = t_utc.timetuple().tm_yday; h = t_utc.hour + t_utc.minute / 60
    g = 2 * math.pi / 365 * (n - 1 + (h - 12) / 24)
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.radians((h * 60 + eot + 4 * LON) / 4 - 180); la = math.radians(LAT)
    cz = math.sin(la) * math.sin(dec) + math.cos(la) * math.cos(dec) * math.cos(ha)
    z = math.acos(max(-1, min(1, cz)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(dec) * math.cos(la))) + 180
    return 90 - math.degrees(z), az % 360

def sun_local(el, az):
    e, a = math.radians(el), math.radians(az)
    enu = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    xh = np.array([math.sin(math.radians(76)), math.cos(math.radians(76)), 0])
    yh = np.array([math.sin(math.radians(346)), math.cos(math.radians(346)), 0])
    return np.array([enu @ xh, enu @ yh, enu[2]])

def occluded(P, d):
    """Moller-Trumbore, all points vs all triangles for one direction."""
    v0, v1, v2 = TR[:, 0], TR[:, 1], TR[:, 2]
    e1, e2 = v1 - v0, v2 - v0
    pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    T = P[:, None, :] - v0[None]
    u = (T * pv[None]).sum(2) * inv
    q = np.cross(T, e1[None])
    vv = (q * d).sum(2) * inv
    t = (q * e2[None]).sum(2) * inv
    hit = ok & (u >= 0) & (u <= 1) & (vv >= 0) & (u + vv <= 1) & (t > 1e-4)
    return hit.any(1)

BEAM_SHARE = [0.60, 0.62, 0.65, 0.65, 0.68, 0.75, 0.78, 0.76, 0.70, 0.64, 0.60, 0.58]
STEP = 5
res = {i: dict(beam=np.zeros(12), lost=np.zeros(12), bh=np.zeros((12, 24)), shade={}) for i in range(len(slots))}
DIFF = np.zeros((12, 24))                 # diffuse proxy (sin elevation) per local clock hour
for m in range(1, 13):
    d = dt.date(2026, m, 21)
    off = 2 if 4 <= m <= 10 else 1
    for mins in range(4 * 60, 23 * 60, STEP):
        lt = dt.datetime.combine(d, dt.time(mins // 60, mins % 60))
        el, az = sunpos(lt - dt.timedelta(hours=off))
        if el <= 1: continue
        am = 1 / (math.sin(math.radians(el)) + 0.50572 * (el + 6.07995) ** -1.6364)
        dni = 1361 * 0.7 ** (am ** 0.678)
        sv = sun_local(el, az)
        DIFF[m - 1, mins // 60] += math.sin(math.radians(el))
        occ = occluded(ALLP, sv)
        k = 0
        for i, s in enumerate(slots):
            npnt = len(s['pts']); o = occ[k:k + npnt]; k += npnt
            c = float(s['n'] @ sv)
            if c <= 0: continue
            frac = o.mean()
            res[i]['beam'][m - 1] += dni * c * STEP / 60
            res[i]['lost'][m - 1] += dni * c * frac * STEP / 60
            res[i]['bh'][m - 1, mins // 60] += dni * c * (1 - frac) * STEP / 60
            if frac >= 0.10:
                res[i]['shade'].setdefault(m, []).append((lt.strftime('%H:%M'), round(frac, 2)))

pv = {}
for a, asp in [(15, 76), (15, -104), (32, 76), (32, -104)]:
    pv[(a, asp)] = [x['E_m'] for x in json.load(open(f'{BASE}/pvgis_{a}_{asp}.json'))['outputs']['monthly']['fixed']]

out = []
for i, s in enumerate(slots):
    key = (32 if s['kind'] == '32' else 15, 76 if s['side'] < 0 else -104)
    r = res[i]
    lossm = np.where(r['beam'] > 0, r['lost'] / np.maximum(r['beam'], 1e-9), 0) * np.array(BEAM_SHARE)
    em = np.array(pv[key]) * WP / 1000 * (1 - lossm)
    bs = np.array(BEAM_SHARE)[:, None]
    hw = bs * r['bh'] / np.maximum(r['beam'], 1e-9)[:, None] + (1 - bs) * DIFF / DIFF.sum(1, keepdims=True)
    hw = hw / hw.sum(1, keepdims=True)    # share of each month's energy produced in each local hour
    out.append(dict(house=s['house'], area=s['area'], idx=s['idx'], rect=s['rect'],
                    hourly=[[round(float(v), 4) for v in row] for row in hw],
                    kwh_m=[round(x, 1) for x in em], kwh=round(float(em.sum()), 1),
                    unshaded=round(float(np.array(pv[key]).sum() * WP / 1000), 1),
                    shade={m: v for m, v in r['shade'].items()}))
json.dump(out, open(f'{BASE}/result.json', 'w'))
print('done', len(out))
