"""Day 3 · Polygons: the ten most common Philippine surnames, province by province."""
import json, glob, os, sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from shapely.geometry import shape, Polygon

GEO_DIR = 'data/geojson'
FONT = 'Archivo'
for f in glob.glob('data/fonts/*.ttf'): fm.fontManager.addfont(f)
plt.rcParams['font.family'] = FONT

BG = '#0e1014'; FG = '#ece8df'; MUTED = '#8d929b'; FOOT = '#6a6f78'; NODATA = '#1e2127'
CM = LinearSegmentedColormap.from_list('d3', ['#1c2430', '#2f4a5a', '#6f6a4e', '#d99a3a', '#ffd27a', '#fff1c9'])
C = np.cos(np.radians(12)); XL = (116.6 * C, 127.0 * C); YL = (4.6, 21.2)

NAMES = json.load(open('data/top10.json'))['names']  # ranked; per_million = share of surnames in each province
for n in NAMES: n['home'] = max(n['per_million'], key=n['per_million'].get)
def prov_of(n):  # shape-file province name -> name used in the surname data
    if n == 'City of Isabela (Not a Province)': return 'Basilan'
    if n in (None, 'Special Geographic Area') or n.startswith('Maguindanao'): return 'Maguindanao'
    if n.startswith('NCR'): return 'Metro Manila'
    return n
GEO = {}
for f in glob.glob(f'{GEO_DIR}/regions/medres/*.json'):
    for ft in json.load(open(f))['features']:
        g = shape(ft['geometry']).simplify(0.004); ps = [g] if isinstance(g, Polygon) else list(g.geoms)
        GEO.setdefault(prov_of(ft['properties']['adm2_en']), []).extend(
            np.c_[np.asarray(p.exterior.coords)[:, 0] * C, np.asarray(p.exterior.coords)[:, 1]] for p in ps)
P = sorted(GEO); PIX = {p: i for i, p in enumerate(P)}
assert all(p in PIX for n in NAMES for p in n['per_million'])
POLYS = [(i, p) for i, nm in enumerate(P) for p in GEO.get(nm, [])]
PI = np.array([i for i, _ in POLYS])

def colours(rec):
    vals = {PIX[p]: v for p, v in rec['per_million'].items()}; mx = max(vals.values())
    per = np.array([CM((vals[i] / mx) ** 0.7) if i in vals else to_rgba(NODATA) for i in range(len(P))])
    return per[PI]
# Closing map: the ten names together, as a share of all surnames in each province.
TOTAL = {p: sum(n['per_million'].get(p, 0) for n in NAMES) for p in P}
TOTAL = dict(name='Top 10', per_million=TOTAL, home=max(TOTAL, key=TOTAL.get), low=min(TOTAL, key=TOTAL.get))
COL = [colours(n) for n in NAMES] + [colours(TOTAL)]; GREY = np.array([to_rgba(NODATA)] * len(PI))
ICONS = {n: plt.imread(f'icons/{n}.png') for n in ['brand-x', 'brand-linkedin', 'brand-instagram']}

TITLE = "4 of the 5 most common\nsurnames peak in Bulacan"
FOOTNOTE = "*Estimated from surnames of local election candidates 2001–2025 and barangay officials 2023, weighted by town population."
CREDITS = "Data: OpenHalalan (Robert R. Leung, ODbL) · DILG · Shapes: PSA PSGC via faeldon/philippines-json-maps"
# Layouts in figure fractions. map = [x, y, w, h]; grid = (x0, top, col width, map height, columns)
LX = dict(size=(1080, 1350), title=(0.955, 34), sub=0.86, chart=(0.66, 0.815, 0.29, 0.135), map=[0.40, 0.085, 0.58, 0.72],
          rank=(0.53, 120), name=(0.465, 40), share=0.445, key=(0.05, 0.24), grid=(0.04, 0.76, 0.188, 0.245, 5, 0.35),
          foot=0.075, cred=0.052, handle=0.025, fnw=None)
LIG = dict(size=(1080, 1920), title=(0.855, 30), sub=0.79, chart=(0.63, 0.735, 0.28, 0.105), map=[0.40, 0.21, 0.58, 0.50],
           rank=(0.56, 120), name=(0.513, 40), share=0.50, key=(0.05, 0.40), grid=(0.04, 0.69, 0.158, 0.145, 5, 0.19),
           foot=0.185, cred=0.165, handle=0.145, fnw=True)

# Timing (s): intro, one name every STEP, fade between names, then the closing grid.
ENDING = 'total'  # 'total': end on the ten names together; 'grid': end on ten small maps
FPS = 30; INTRO = 1.0; STEP = 2.4; FADE = 0.5; GRID_IN = 1.0; HOLD = 3.0
T_GRID = INTRO + 10 * STEP
T_END = T_GRID + (4.5 if ENDING == 'total' else GRID_IN + HOLD)
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

def frame(t, L, path, scale=1.0):
    W, H = L['size']; fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * scale, facecolor=BG)
    def tx(x, y, s, a, dy=0, **kw):
        if a > 0.01: fig.text(x, y + dy, s, alpha=a, **kw)
    fig.text(0.05, L['title'][0], TITLE, color=FG, fontsize=L['title'][1], weight='bold', va='top', linespacing=1.05)
    fig.text(0.05, L['sub'], "Philippines · Where the 10 most common surnames are most common*" if L is LX else "Philippines · Where the 10 most common\nsurnames are most common*", color=MUTED,
             fontsize=14 if L is LX else 13, va='top', wrap=True)
    g = ease((t - T_GRID) / GRID_IN) if ENDING == 'grid' else 0  # 0 = single map, 1 = grid
    k = int(np.clip((t - INTRO) // STEP, 0, 10 if ENDING == 'total' else 9)); tk = t - INTRO - k * STEP  # current name and time into it
    if g < 1:
        a = 1 - g
        if t < INTRO: cols, cur = GREY + (COL[0] - GREY) * ease((t - INTRO + FADE) / FADE), None
        elif k > 0 and tk < FADE: cols, cur = COL[k - 1] + (COL[k] - COL[k - 1]) * ease(tk / FADE), k
        else: cols, cur = COL[k], k
        ax = fig.add_axes(L['map']); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_aspect('equal'); ax.axis('off')
        cols = cols.copy(); cols[:, 3] *= a
        ax.add_collection(PolyCollection([p for _, p in POLYS], facecolor=cols, edgecolor=BG, linewidth=0.3))
        if cur is not None:
            home = (NAMES + [TOTAL])[cur]['home']
            ha = a * ease((tk - FADE * (k > 0)) / 0.4)
            ax.add_collection(PolyCollection(GEO[home], facecolor='none', edgecolor=FG, linewidth=1.6, alpha=ha))
            big = max(GEO[home], key=len); hx, hy = big.mean(0); lx = 118.6 * C  # leader into the sea west of Luzon
            ax.plot([lx + 0.15, hx - 0.25], [hy, hy], color=MUTED, lw=0.8, alpha=ha)
            ax.text(lx, hy, home, color=MUTED, fontsize=14, ha='right', va='center', alpha=ha)
            # Rank, name and share: old one slides up and out, new one in.
            for j, al, dy in ((cur, ease(tk / FADE) if k > 0 else ease((t - INTRO + FADE) / FADE), -0.012), (cur - 1, 1 - ease(tk / FADE), 0.012)):
                if j < 0 or (j == cur - 1 and k == 0): continue
                d = dy * (1 - al) if j == cur else dy * (1 - al) * -1
                al *= a
                if j == 10:
                    one_in = round(1e6 / TOTAL['per_million'][TOTAL['home']]); low = round(1e6 / TOTAL['per_million'][TOTAL['low']])
                    tx(0.05, L['rank'][0], f"1 in {one_in}", al, d, color=FG, fontsize=L['rank'][1] * 0.8, weight='bold', va='bottom')
                    tx(0.05, L['name'][0] + 0.035, f"surnames in {TOTAL['home']}\nare one of the top 10", al, d, color=MUTED, fontsize=24, va='top', linespacing=1.2)
                    tx(0.05, L['share'] - 0.04, f"In {TOTAL['low']}: 1 in {low}", al, d, color=MUTED, fontsize=19, va='top')
                    continue
                n = NAMES[j]
                tx(0.05, L['rank'][0], f"{n['rank']}", al, d, color=FG, fontsize=L['rank'][1], weight='bold', va='bottom')
                tx(0.05, L['name'][0], n['name'], al, d, color=FG, fontsize=L['name'][1], weight='bold', va='bottom')
                tx(0.05, L['share'], f"1 in {n['one_in']} surnames\nin {n['home']}", al, d, color=MUTED, fontsize=19, va='top', linespacing=1.2)
        # Small chart: each name's share in its peak province.
        cx, cy, cw, ch = L['chart']; tx(cx, cy + ch + 0.006, "Share in its peak province", a, color=MUTED, fontsize=12, va='bottom')
        cax = fig.add_axes([cx, cy, cw, ch]); cax.axis('off'); sh = [1 / n['one_in'] for n in NAMES]
        cax.set_xlim(0, max(sh) * 1.55); cax.set_ylim(10.5, 0.5)
        for j, s in enumerate(sh):
            on = cur is not None and j == cur
            cax.barh(j + 1, s, height=0.62, color=FG if on else MUTED, alpha=a * (1 if on else 0.45))
            cax.text(s + max(sh) * 0.04, j + 1, NAMES[j]['name'], color=FG if on else MUTED, alpha=a * (1 if on else 0.7),
                     fontsize=9.5 if L is LX else 9, va='center')
        # Colour key
        kx, ky = L['key']; kax = fig.add_axes([kx, ky, 0.16, 0.012]); kax.axis('off')
        kax.imshow(np.linspace(0, 1, 256)[None, :], cmap=CM, aspect='auto', alpha=a)
        tx(kx, ky + 0.018, "Share of surnames", a, color=MUTED, fontsize=12, va='bottom')
        tx(kx, ky - 0.006, "Lower", a, color=MUTED, fontsize=11, va='top'); tx(kx + 0.16, ky - 0.006, "Highest", a, color=MUTED, fontsize=11, va='top', ha='right')
    if g > 0:
        x0, top, cw, mh, nc, pitch = L['grid']; lab = 0.05 if L is LX else 0.035
        for j, n in enumerate(NAMES):
            c, r = j % nc, j // nc; x = x0 + c * cw; y = top - mh - r * pitch
            al = g * ease((t - T_GRID - j * 0.04) / GRID_IN * 1.4)
            ax = fig.add_axes([x, y, cw, mh]); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_aspect('equal'); ax.axis('off')
            cl = COL[j].copy(); cl[:, 3] *= al
            ax.add_collection(PolyCollection([p for _, p in POLYS], facecolor=cl, edgecolor=BG, linewidth=0.15))
            fs = 15 if L is LX else 13
            tx(x + 0.005, y + mh + lab * 0.5, f"{n['rank']}  {n['name']}", al, color=FG, fontsize=fs, weight='bold', va='bottom')
            tx(x + 0.005, y + mh + lab * 0.42, f"1 in {n['one_in']} in {n['home']}", al, color=MUTED, fontsize=fs - 4.5, va='top')
    fig.text(0.05, L['foot'], FOOTNOTE if not L['fnw'] else FOOTNOTE.replace(', weighted', ',\nweighted'), color=FOOT, fontsize=10, va='baseline')
    fig.text(0.05, L['cred'], CREDITS if not L['fnw'] else CREDITS.replace(' · Shapes', '\nShapes'), color=FOOT, fontsize=10, va='top', linespacing=1.3)
    fig.text(0.95, L['handle'], "@ruzcko", color=FG, fontsize=13, ha='right', weight='bold', va='bottom')
    for i, nm in enumerate(['brand-instagram', 'brand-linkedin', 'brand-x']):
        ix = fig.add_axes([0.84 - i * 0.028, L['handle'] - 0.002, 0.02, 0.016 * 1350 / H]); ix.axis('off'); ix.imshow(ICONS[nm])
    fig.savefig(path, facecolor=BG); plt.close(fig)

if __name__ == '__main__':
    # python3 top10_video.py still x|ig T...   |   python3 top10_video.py frames x|ig [fps] [scale]
    L = LIG if sys.argv[2] == 'ig' else LX
    if sys.argv[1] == 'still':
        for t in map(float, sys.argv[3:]): frame(t, L, f"still-{sys.argv[2]}-{t:g}.png")
    else:
        fps = int(sys.argv[3]) if len(sys.argv) > 3 else FPS; sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        od = f"frames_{sys.argv[2]}"; os.makedirs(od, exist_ok=True); n = int(T_END * fps)
        lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, n)
        for i in range(lo, min(hi, n)): frame(i / fps, L, f"{od}/{i:04d}.png", sc)
