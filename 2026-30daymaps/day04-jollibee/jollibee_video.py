"""Day 4 · Clusters: every Jollibee in the Philippines, and the cities where they cluster."""
import glob, json, os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
import matplotlib.patheffects as PE
from matplotlib import font_manager as fm
from matplotlib.collections import PolyCollection
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

FONT = 'Archivo'
for f in glob.glob('data/fonts/*.ttf'): fm.fontManager.addfont(f)
plt.rcParams['font.family'] = FONT

BG = '#0e1014'; LAND = '#1a1d23'; FG = '#ece8df'; MUTED = '#8d929b'; FOOT = '#6a6f78'
DOT = '#d8473b'; HI = '#ffc93c'
C = np.cos(np.radians(12)); XL = (116.6 * C, 127.0 * C); YL = (4.6, 21.2)
ZX = (120.90 * C, 121.16 * C); ZY = (14.34, 14.78)  # Metro Manila panel
POP_NCR, POP_PH = 14_001_751, 112_729_484  # PSA 2024 census

S = pd.read_csv('data/jollibee.csv')
X = np.c_[S.lon * C, S.lat]; N = len(S); IN_NCR = (S.province == 'Metro Manila').values; N_NCR = int(IN_NCR.sum())

def rings(g):
    return [np.c_[np.asarray(q.exterior.coords)[:, 0] * C, np.asarray(q.exterior.coords)[:, 1]]
            for q in ([g] if isinstance(g, Polygon) else g.geoms)]
LANDP = [r for fn in glob.glob('data/geojson/country/medres/*.json') for f in json.load(open(fn))['features']
         for r in rings(shape(f['geometry']).simplify(0.003))]
TOWN, TG, REG = {}, [], []
for fn in glob.glob('data/geojson/provdists/medres/*.json'):
    for f in json.load(open(fn))['features']:
        g = shape(f['geometry']); TG.append(g); REG.append(f['properties']['adm1_psgc'] // 100000000)
        TOWN.setdefault(f['properties']['adm3_en'], []).append(g)
NCRP = rings(unary_union([shape(f['geometry']) for fn in glob.glob('data/geojson/regions/medres/*.json')
                          for f in json.load(open(fn))['features'] if f['properties']['adm2_en'].startswith('NCR')]).buffer(0))
# Island group of each store, from the region code of its town.
tree = STRtree(TG)
def region(x, y):
    p = Point(x, y); i = next((i for i in tree.query(p) if TG[i].contains(p)), None)
    return REG[tree.nearest(p) if i is None else i]
GROUP_OF = {6: 'Visayas', 7: 'Visayas', 8: 'Visayas', 18: 'Visayas', 9: 'Mindanao', 10: 'Mindanao', 11: 'Mindanao',
            12: 'Mindanao', 16: 'Mindanao', 19: 'Mindanao'}
S['group'] = [GROUP_OF.get(region(x, y), 'Luzon') for x, y in zip(S.lon, S.lat)]
WORDMARK = plt.imread('data/wordmark.png') if os.path.exists('data/wordmark.png') else None  # optional, not in the repo
ICONS = {n: plt.imread(f'icons/{n}.png') for n in ['brand-x', 'brand-linkedin', 'brand-instagram']}

def short(t):
    s = t.replace('City of ', '').replace('Cagayan De Oro', 'Cagayan de Oro')
    return s + ' City' if s in ('Cebu', 'Davao', 'Iloilo') else s
# Top 3 cities per island group, ties at third place included.
GROUPS = []
for g in ('Luzon', 'Visayas', 'Mindanao'):
    vc = S[S.group == g].town.value_counts()
    GROUPS.append(dict(name=g, n=int((S.group == g).sum()), top=list(vc[vc >= vc.iloc[2]].items())))
# Label offsets (degrees) for cities outside Metro Manila; Metro Manila cities are labelled in the panel.
OFFSET = {'City of Cebu': (0.55, 0.0), 'City of Bacolod': (0.45, 0.55), 'City of Iloilo': (-0.5, -0.45),
          'City of Davao': (-0.9, 0.35), 'City of Cagayan De Oro': (-0.2, 0.7), 'City of Zamboanga': (-0.4, -0.55),
          'City of General Santos': (-0.5, -0.55)}

TITLE = f"1 in {round(N / N_NCR)} Jollibees\nis in Metro Manila"
SUB = "Philippines · Every Jollibee store*"
FOOTNOTE = f"*{N:,} stores in Overture Maps, Nov 2026. Jollibee reports over 1,300 stores in the Philippines."
CREDITS = "Data: Overture Maps Foundation (places) · PSA 2024 census · Shapes: PSA PSGC via faeldon/philippines-json-maps"

LX = dict(size=(1080, 1350), title=(0.955, 34), sub=0.85, map=[0.36, 0.075, 0.62, 0.76], count=0.74, grp=0.635,
          zoom=[0.04, 0.12, 0.30, 0.33], foot=0.075, cred=0.052, handle=0.025, wrap=False)
LIG = dict(size=(1080, 1920), title=(0.855, 32), sub=0.79, map=[0.32, 0.2, 0.66, 0.57], count=0.725, grp=0.66,
           zoom=[0.04, 0.33, 0.30, 0.17], foot=0.185, cred=0.165, handle=0.145, wrap=True)

# Timing (s): stores pop in while the count rises, then one island group at a time, then Metro Manila.
FPS = 30; POP0, POP1 = 0.8, 8.0; GRP0, GRP_LEN = 8.8, 4.0; T_END = GRP0 + 3 * GRP_LEN; HOLD = 5.0; TOTAL = T_END + HOLD
ORDER = np.random.default_rng(4).permutation(N) / N
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def frame(t, L, path, scale=1.0):
    W, H = L['size']; fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * scale, facecolor=BG)
    def tx(x, y, s, a=1, **kw):
        if a > 0.01: fig.text(x, y, s, alpha=a, **kw)
    seen = ease((t - POP0 - ORDER * (POP1 - POP0 - 0.3)) / 0.3)
    k = int((t - GRP0) // GRP_LEN) if GRP0 <= t < T_END else None  # current island group
    tk = t - GRP0 - (k or 0) * GRP_LEN
    ga = ease(tk / 0.5) * (1 - ease((tk - GRP_LEN + 0.5) / 0.5)) if k is not None else 0
    end = ease((t - T_END) / 0.8)
    G = GROUPS[k] if k is not None else None

    # Dot colours: dim stores outside the current group and light its top cities; at the end, light Metro Manila.
    rgba = np.tile(matplotlib.colors.to_rgba(DOT), (N, 1)); rgba[:, 3] = seen
    hi_rgb = np.array(matplotlib.colors.to_rgb(HI))
    if G:
        rgba[(S.group != G['name']).values, 3] *= 1 - 0.75 * ga
        hi = S.town.isin([c for c, _ in G['top']]).values
        rgba[hi, :3] += (hi_rgb - rgba[hi, :3]) * ga
    if end > 0:
        rgba[~IN_NCR, 3] *= 1 - 0.6 * end
        rgba[IN_NCR, :3] += (hi_rgb - rgba[IN_NCR, :3]) * end

    if WORDMARK is not None:  # wordmark above the title, 60 px tall
        h = 60 / H; w = h * H / W * WORDMARK.shape[1] / WORDMARK.shape[0]
        wx = fig.add_axes([0.05, L['title'][0] + 0.012, w, h]); wx.axis('off'); wx.imshow(WORDMARK)
    tx(0.05, L['title'][0], TITLE, color=FG, fontsize=L['title'][1], weight='bold', va='top', linespacing=1.05)
    tx(0.05, L['sub'], SUB, color=MUTED, fontsize=14 if not L['wrap'] else 13, va='top')

    def draw(ax, s):
        ax.add_collection(PolyCollection(LANDP, facecolor=LAND, edgecolor='none'))
        ax.scatter(X[:, 0], X[:, 1], s=s, c=rgba, linewidths=0)
    ax = fig.add_axes(L['map']); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_aspect('equal'); ax.axis('off')
    draw(ax, 9)
    # Metro Manila panel, with a box on the main map and leader lines.
    zax = fig.add_axes(L['zoom']); zax.set_xlim(*ZX); zax.set_ylim(*ZY); zax.set_aspect('equal'); zax.axis('off')
    zax.apply_aspect(); zx, zy, zw, zh = zax.get_position().bounds
    za = ease((t - 0.3) / 1.0)
    if za > 0.01:
        draw(zax, 14)
        zax.add_collection(PolyCollection(NCRP, facecolor='none', edgecolor=FG, linewidth=1.2, alpha=end))
        ax.plot([ZX[0], ZX[1], ZX[1], ZX[0], ZX[0]], [ZY[0], ZY[0], ZY[1], ZY[1], ZY[0]], color=MUTED, lw=0.8, alpha=za)
        inv = fig.transFigure.inverted()
        for (mx, my), (px, py) in [((ZX[0], ZY[1]), (zx + zw, zy + zh)), ((ZX[0], ZY[0]), (zx + zw, zy))]:
            fx, fy = inv.transform(ax.transData.transform((mx, my)))
            fig.lines.append(plt.Line2D([px, fx], [py, fy], color=MUTED, lw=0.6, alpha=za * 0.8, transform=fig.transFigure, figure=fig))
        fig.lines.append(plt.Line2D([zx, zx + zw, zx + zw, zx, zx], [zy, zy, zy + zh, zy + zh, zy], color=MUTED, lw=0.6,
                                    alpha=za * 0.8, transform=fig.transFigure, figure=fig))
        tx(zx, zy - 0.008, "Metro Manila", za, color=MUTED, fontsize=12, va='top')

    # City outlines and labels for the current group.
    stroke = [PE.withStroke(linewidth=3, foreground=BG)]
    if G:
        for town, n in G['top']:
            on = zax if G['name'] == 'Luzon' else ax
            on.add_collection(PolyCollection([r for g in TOWN[town] for r in rings(g)], facecolor='none', edgecolor=FG, linewidth=1.0, alpha=ga))
            cx, cy = unary_union(TOWN[town]).representative_point().coords[0]
            if G['name'] == 'Luzon':
                zax.text(cx * C, cy, f"{short(town)}\n{n}", color=FG, fontsize=12, ha='center', va='center', alpha=ga,
                         weight='bold', linespacing=1.1, path_effects=stroke)
            else:
                ox, oy = OFFSET[town]; lx, ly = (cx + ox) * C, cy + oy
                ax.plot([cx * C, lx], [cy, ly], color=MUTED, lw=0.8, alpha=ga)
                ax.text(lx, ly, f"{short(town)} {n}", color=FG, fontsize=13, weight='bold', alpha=ga, path_effects=stroke,
                        ha='left' if ox > 0.1 else 'right' if ox < -0.1 else 'center', va='bottom' if oy > 0.1 else 'top' if oy < -0.1 else 'center')

    # Left column: the count, the current island group, then the finding.
    cnt = N if t >= POP1 else int(round(N * ease((t - POP0) / (POP1 - POP0))))
    ca = ease((t - POP0) / 0.5) * (1 - end)
    tx(0.05, L['count'], f"{cnt:,}", ca, color=FG, fontsize=40, weight='bold', va='bottom', fontfeatures=['tnum'])
    tx(0.05, L['count'] - 0.006, "stores", ca, color=MUTED, fontsize=15, va='top')
    if G:
        tx(0.05, L['grp'], f"{G['name']} · {G['n']} stores", ga, color=FG, fontsize=17, weight='bold', va='top')
        for i, (town, n) in enumerate(G['top']):
            y = L['grp'] - 0.035 - i * 0.027
            tx(0.05, y, short(town), ga, color=MUTED, fontsize=15, va='top')
            tx(0.30, y, f"{n}", ga, color=HI, fontsize=15, weight='bold', va='top', ha='right')
    tx(0.05, L['count'], f"{N_NCR}", end, color=HI, fontsize=40, weight='bold', va='bottom')
    tx(0.05, L['count'] - 0.006, f"of {N:,}* stores are in Metro Manila,\nhome to 1 in {round(POP_PH / POP_NCR)} Filipinos",
       end, color=MUTED, fontsize=15, va='top', linespacing=1.25)

    fig.text(0.05, L['foot'], FOOTNOTE if not L['wrap'] else FOOTNOTE.replace(' Jollibee reports', '\nJollibee reports'), color=FOOT, fontsize=10, va='baseline')
    fig.text(0.05, L['cred'], CREDITS if not L['wrap'] else CREDITS.replace(' · Shapes', '\nShapes'), color=FOOT, fontsize=10, va='top', linespacing=1.3)
    fig.text(0.95, L['handle'], "@ruzcko", color=FG, fontsize=13, ha='right', weight='bold', va='bottom')
    for i, nm in enumerate(['brand-instagram', 'brand-linkedin', 'brand-x']):
        ix = fig.add_axes([0.84 - i * 0.028, L['handle'] - 0.002, 0.02, 0.016 * 1350 / H]); ix.axis('off'); ix.imshow(ICONS[nm])
    fig.savefig(path, facecolor=BG); plt.close(fig)

if __name__ == '__main__':
    # python3 jollibee_video.py still x|ig T...   |   python3 jollibee_video.py frames x|ig [fps] [scale] [first last]
    L = LIG if sys.argv[2] == 'ig' else LX
    if sys.argv[1] == 'still':
        for t in map(float, sys.argv[3:]): frame(t, L, f"still-{sys.argv[2]}-{t:g}.png")
    else:
        fps = int(sys.argv[3]) if len(sys.argv) > 3 else FPS; sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        od = f"frames_{sys.argv[2]}"; os.makedirs(od, exist_ok=True); n = int(TOTAL * fps)
        lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, n)  # frame range, to split across processes
        for i in range(lo, min(hi, n)): frame(i / fps, L, f"{od}/{i:04d}.png", sc)
