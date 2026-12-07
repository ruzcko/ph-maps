"""Day 4 · Clusters: every Jollibee in the Philippines, linked to every other store within a growing distance."""
import glob, json, os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection, PolyCollection
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

FONT = 'Archivo'
for f in glob.glob('data/fonts/*.ttf'): fm.fontManager.addfont(f)
plt.rcParams['font.family'] = FONT

BG = '#0e1014'; LAND = '#1a1d23'; FG = '#ece8df'; MUTED = '#8d929b'; FOOT = '#6a6f78'
LONE = '#6b717b'; LINK = '#d8473b'; BIG = '#ffc93c'
C = np.cos(np.radians(12)); XL = (116.6 * C, 127.0 * C); YL = (4.6, 21.2)
ZX = (120.86 * C, 121.20 * C); ZY = (14.33, 14.80)  # Metro Manila panel
POP_NCR, POP_PH = 14_001_751, 112_729_484  # PSA 2024 census

S = pd.read_csv('data/jollibee.csv')
X = np.c_[S.lon * C, S.lat]; N = len(S); IN_NCR = (S.province == 'Metro Manila').values
KM = np.c_[np.radians(S.lon) * C * 6371, np.radians(S.lat) * 6371]
PAIRS = np.array(sorted(cKDTree(KM).query_pairs(2.0)))
PD = np.linalg.norm(KM[PAIRS[:, 0]] - KM[PAIRS[:, 1]], axis=1)
def clusters(d):
    p = PAIRS[PD <= d]
    _, lab = connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), shape=(N, N)), directed=False)
    size = np.bincount(lab); return p, lab, size

def rings(g):
    return [np.c_[np.asarray(q.exterior.coords)[:, 0] * C, np.asarray(q.exterior.coords)[:, 1]]
            for q in ([g] if isinstance(g, Polygon) else g.geoms)]
LANDP = [r for fn in glob.glob('data/geojson/country/medres/*.json') for f in json.load(open(fn))['features']
         for r in rings(shape(f['geometry']).simplify(0.003))]
NCR = unary_union([shape(f['geometry']) for fn in glob.glob('data/geojson/regions/medres/*.json')
                   for f in json.load(open(fn))['features'] if f['properties']['adm2_en'].startswith('NCR')]).buffer(0)
NCRP = rings(NCR)
ICONS = {n: plt.imread(f'icons/{n}.png') for n in ['brand-x', 'brand-linkedin', 'brand-instagram']}

D_END = 2.0  # km
CURVE = np.linspace(0, D_END, 81); CURVE_S = [clusters(d)[2].max() for d in CURVE]
N_NCR = int(IN_NCR.sum())
TITLE = f"1 in {round(N / N_NCR)} Jollibees\nis in Metro Manila"
SUB = "Philippines · Each store linked to any other\nwithin the distance shown"
FOOTNOTE = f"*{N:,} stores in Overture Maps, Nov 2026. Jollibee reports over 1,300 stores in the Philippines."
CREDITS = "Data: Overture Maps Foundation (places) · PSA 2024 census · Shapes: PSA PSGC via faeldon/philippines-json-maps"

# Layouts in figure fractions.
LX = dict(size=(1080, 1350), title=(0.955, 34), sub=0.85, map=[0.36, 0.075, 0.62, 0.76], chart=(0.69, 0.815, 0.26, 0.09),
          dist=0.735, big=0.645, zoom=[0.04, 0.12, 0.30, 0.37], foot=0.075, cred=0.052, handle=0.025, wrap=False)
LIG = dict(size=(1080, 1920), title=(0.855, 32), sub=0.785, map=[0.32, 0.2, 0.66, 0.57], chart=(0.66, 0.76, 0.27, 0.065),
           dist=0.725, big=0.66, zoom=[0.04, 0.37, 0.30, 0.26], foot=0.185, cred=0.165, handle=0.145, wrap=True)

FPS = 30; INTRO = 2.5; GROW = 15.0; T_GROW = INTRO + 0.5; T_END = T_GROW + GROW; HOLD = 5.0; TOTAL = T_END + HOLD
ORDER = np.random.default_rng(4).permutation(N) / N  # stores pop in in random order during the intro
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def dist_at(t): return D_END * ease((t - T_GROW) / GROW)

def frame(t, L, path, scale=1.0):
    W, H = L['size']; fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * scale, facecolor=BG)
    def tx(x, y, s, a=1, **kw):
        if a > 0.01: fig.text(x, y, s, alpha=a, **kw)
    d = dist_at(t); p, lab, size = clusters(d); big = size.argmax()
    seen = ease((t - 0.3 - ORDER * INTRO * 0.8) / 0.3)
    col = np.where(size[lab] == size.max(), 0, np.where(size[lab] > 1, 1, 2)) if d > 0 else np.full(N, 2)
    pal = np.array([matplotlib.colors.to_rgba(c) for c in (BIG, LINK, LONE)])
    end = ease((t - T_END) / 0.8)

    tx(0.05, L['title'][0], TITLE, color=FG, fontsize=L['title'][1], weight='bold', va='top', linespacing=1.05)
    tx(0.05, L['sub'], SUB, color=MUTED, fontsize=14 if not L['wrap'] else 13, va='top', linespacing=1.25)

    def draw(ax, s, lw):
        ax.add_collection(PolyCollection(LANDP, facecolor=LAND, edgecolor='none'))
        if len(p):
            lc = pal[col[p[:, 0]]].copy(); lc[:, 3] = 0.85
            ax.add_collection(LineCollection(np.stack([X[p[:, 0]], X[p[:, 1]]], 1), colors=lc, linewidths=lw))
        c = pal[col].copy(); c[:, 3] *= seen
        o = np.argsort(-col)  # big cluster on top
        ax.scatter(X[o, 0], X[o, 1], s=s, c=c[o], linewidths=0)
    ax = fig.add_axes(L['map']); ax.set_xlim(*XL); ax.set_ylim(*YL); ax.set_aspect('equal'); ax.axis('off')
    draw(ax, 8, 0.6)
    # Metro Manila panel, with a box on the main map and leader lines.
    za = ease((t - 0.5) / 1.0); zx, zy, zw, zh = L['zoom']
    zax = fig.add_axes(L['zoom']); zax.set_xlim(*ZX); zax.set_ylim(*ZY); zax.set_aspect('equal'); zax.axis('off')
    zax.apply_aspect(); zx, zy, zw, zh = zax.get_position().bounds  # the panel as drawn, after equal aspect
    if za > 0.01:
        draw(zax, 9, 0.8)
        zax.add_collection(PolyCollection(NCRP, facecolor='none', edgecolor=FG, linewidth=1.2, alpha=end))
        bx = [ZX[0], ZX[1], ZX[1], ZX[0], ZX[0]]; by = [ZY[0], ZY[0], ZY[1], ZY[1], ZY[0]]
        ax.plot(bx, by, color=MUTED, lw=0.8, alpha=za)
        inv = fig.transFigure.inverted()
        for (mx, my), (px, py) in [((ZX[0], ZY[1]), (zx + zw, zy + zh)), ((ZX[0], ZY[0]), (zx + zw, zy))]:
            fx, fy = inv.transform(ax.transData.transform((mx, my)))
            fig.lines.append(plt.Line2D([px, fx], [py, fy], color=MUTED, lw=0.6, alpha=za * 0.8, transform=fig.transFigure, figure=fig))
        fig.lines.append(plt.Line2D([zx, zx + zw, zx + zw, zx, zx], [zy, zy, zy + zh, zy + zh, zy], color=MUTED, lw=0.6,
                                    alpha=za * 0.8, transform=fig.transFigure, figure=fig))
        tx(zx, zy - 0.008, "Metro Manila", za, color=MUTED, fontsize=12, va='top')

    # Left column: link distance and the biggest cluster, then the finding.
    g = 1 - end
    tx(0.05, L['dist'], f"{d:.1f} km", g * ease(t - T_GROW + 0.5), color=FG, fontsize=40, weight='bold', va='bottom')
    tx(0.05, L['dist'] - 0.006, "Link distance", g * ease(t - T_GROW + 0.5), color=MUTED, fontsize=15, va='top')
    tx(0.05, L['big'], f"{size.max():,}", g * ease(t - T_GROW + 0.5), color=BIG, fontsize=40, weight='bold', va='bottom')
    tx(0.05, L['big'] - 0.006, "stores in the biggest cluster", g * ease(t - T_GROW + 0.5), color=MUTED, fontsize=15, va='top')
    tx(0.05, L['dist'], f"{N_NCR}", end, color=BIG, fontsize=40, weight='bold', va='bottom')
    tx(0.05, L['dist'] - 0.006, f"of {N:,}* stores are in Metro Manila,\nhome to 1 in {round(POP_PH / POP_NCR)} Filipinos",
       end, color=MUTED, fontsize=15, va='top', linespacing=1.25)

    # Small chart: biggest cluster vs link distance, with a moving progress line.
    cx, cy, cw, ch = L['chart']; ca = ease(t - T_GROW + 0.5)
    tx(cx, cy + ch + 0.008, "Biggest cluster", ca, color=MUTED, fontsize=12, va='bottom')
    cax = fig.add_axes([cx, cy, cw, ch]); cax.axis('off'); cax.set_xlim(0, D_END); cax.set_ylim(0, max(CURVE_S) * 1.05)
    cax.fill_between(CURVE, CURVE_S, color=MUTED, alpha=0.25 * ca, linewidth=0)
    k = CURVE <= d + 1e-9; cax.fill_between(CURVE[k], np.array(CURVE_S)[k], color=BIG, alpha=0.8 * ca, linewidth=0)
    if t < T_END + 0.5: cax.axvline(d, color=FG, lw=1, alpha=ca)
    tx(cx, cy - 0.006, "0 km", ca, color=MUTED, fontsize=10, va='top'); tx(cx + cw, cy - 0.006, f"{D_END:g} km", ca, color=MUTED, fontsize=10, va='top', ha='right')

    fig.text(0.05, L['foot'], FOOTNOTE if not L['wrap'] else FOOTNOTE.replace(' Jollibee reports', '\nJollibee reports'), color=FOOT, fontsize=10, va='baseline')
    fig.text(0.05, L['cred'], CREDITS if not L['wrap'] else CREDITS.replace(' · Shapes', '\nShapes'), color=FOOT, fontsize=10, va='top', linespacing=1.3)
    fig.text(0.95, L['handle'], "@ruzcko", color=FG, fontsize=13, ha='right', weight='bold', va='bottom')
    for i, nm in enumerate(['brand-instagram', 'brand-linkedin', 'brand-x']):
        ix = fig.add_axes([0.84 - i * 0.028, L['handle'] - 0.002, 0.02, 0.016 * 1350 / H]); ix.axis('off'); ix.imshow(ICONS[nm])
    fig.savefig(path, facecolor=BG); plt.close(fig)

if __name__ == '__main__':
    # python3 jollibee_video.py still x|ig T...   |   python3 jollibee_video.py frames x|ig [fps] [scale]
    L = LIG if sys.argv[2] == 'ig' else LX
    if sys.argv[1] == 'still':
        for t in map(float, sys.argv[3:]): frame(t, L, f"still-{sys.argv[2]}-{t:g}.png")
    else:
        fps = int(sys.argv[3]) if len(sys.argv) > 3 else FPS; sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        od = f"frames_{sys.argv[2]}"; os.makedirs(od, exist_ok=True); n = int(TOTAL * fps)
        lo, hi = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, n)  # frame range, to split across processes
        for i in range(lo, min(hi, n)): frame(i / fps, L, f"{od}/{i:04d}.png", sc)
