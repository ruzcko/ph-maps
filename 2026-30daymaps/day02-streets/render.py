"""Render the walking-reach grid: stills, frames and video.

  python3 render.py still x 60          # one frame at 60 min -> out/x-60.png
  python3 render.py video x             # 4:5 video -> out/walk-x.mp4
  python3 render.py video ig --fps 15   # 9:16 video at 15 fps (quick preview)
"""
import argparse, os, pickle, subprocess, warnings
from multiprocessing import Pool
import matplotlib; matplotlib.use('Agg'); warnings.filterwarnings('ignore')
import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from shapely import box
from walk import NOT_DRAWN, reach, to_km

HERE = os.path.dirname(os.path.abspath(__file__))
for f in os.listdir(os.path.join(HERE, 'fonts')) if os.path.isdir(os.path.join(HERE, 'fonts')) else []:
    font_manager.fontManager.addfont(os.path.join(HERE, 'fonts', f))
plt.rcParams['font.family'] = 'Barlow'

CENTRES, ROADS, WATER_SHAPES = pickle.load(open(os.path.join(HERE, 'data/overture.pkl'), 'rb'))
CITIES = list(CENTRES)  # columns: Luzon, Visayas, Mindanao
BG, FG, MUTED, FOOT, TILE, WATER = '#0a0c11', '#ece8df', '#8d929b', '#6a6f78', '#111419', '#18293a'
PINK, AMB, TEAL, GREY, XGREY = '#ff4f8b', '#ffb547', '#3fe0cf', '#6b707a', '#b0b4bb'
UNREACHED = matplotlib.colors.to_rgba('#262a32', 0.6)
KEY = [('Main road', PINK), ('Secondary', AMB), ('Tertiary', TEAL), ('Local street', GREY)]
DASH = (0, (3, 3))  # expressways: shown, but not walkable
NOTE = '*3 cities each from Luzon, Visayas and Mindanao    **Not walkable, not counted'
CREDIT = 'Data: Overture Maps Foundation, © OpenStreetMap contributors'
ICONS = {n: plt.imread(os.path.join(HERE, 'icons', f'brand-{n}.png')) for n in ('x', 'linkedin', 'instagram')}
SPEED = 5.0      # km/h
HALF_W = 5.2     # tile half-width, km
T_WALK, T_HOLD = 10, 4  # seconds

def style(c):
    """width, alpha, colour, draw order"""
    if c in ('motorway', 'trunk', 'primary'): return 2.4, 1.0, PINK, 4
    if c == 'secondary': return 1.7, 1.0, AMB, 3
    if c == 'tertiary': return 1.3, 0.95, TEAL, 2
    if c in ('residential', 'living_street', 'unclassified', 'unknown'): return 0.6, 0.55, GREY, 1
    return 0.4, 0.35, GREY, 0

def poly_path(p):
    vs, cs = [], []
    for ring in (p.exterior, *p.interiors):
        a = np.asarray(ring.coords); vs.append(a)
        cs += [Path.MOVETO] + [Path.LINETO] * (len(a) - 2) + [Path.CLOSEPOLY]
    return Path(np.vstack(vs), cs)

def draw_water(ax, city, hw, hh):
    la, lo = CENTRES[city]; bx = box(-hw, -hh, hw, hh)
    for sub, _, g in WATER_SHAPES[city]:
        if g.is_empty or sub == 'human_made': continue
        for p in getattr(g := to_km(g, la, lo).intersection(bx), 'geoms', [g]):
            if p.is_empty: continue
            if p.geom_type == 'Polygon':
                ax.add_patch(PathPatch(poly_path(p), fc=WATER, ec='none', zorder=0.5))
            elif p.geom_type == 'LineString' and sub in ('river', 'canal'):
                a = np.asarray(p.coords)
                ax.plot(*a.T, color=WATER, lw=1.6 if sub == 'river' else 0.8, zorder=0.6, solid_capstyle='round')

CACHE = {}
def streets(city, hh):
    if city not in CACHE:
        la, lo = CENTRES[city]
        P, D, CL = reach(ROADS[city], la, lo, HALF_W, hh)
        st = [style(c) for c in CL]; o = np.argsort([s[3] for s in st], kind='stable')
        CACHE[city] = ([P[i] for i in o], D[o], np.array([st[i][0] for i in o]) * 0.30,
                       np.array([matplotlib.colors.to_rgba(st[i][2], st[i][1]) for i in o]))
    return CACHE[city]

XWAY = {}
def expressways(city):
    if city not in XWAY:
        la, lo = CENTRES[city]
        gs = [to_km(g, la, lo) for c, g in ROADS[city] if c == 'motorway']
        XWAY[city] = [np.asarray(p.coords) for g in gs for p in getattr(g, 'geoms', [g])]
    return XWAY[city]

def footer(fig, x, y, H):
    fig.text(x, y + 22 / H, NOTE, color=FOOT, fontsize=11, va='baseline')
    fig.text(x, y, CREDIT, color=FOOT, fontsize=11, va='baseline')
    xr = 1 - x
    h = fig.text(xr, y, '@' + os.environ.get('HANDLE', 'ruzcko'), color=FG, fontsize=13, ha='right', va='baseline', weight='bold')
    right = xr - h.get_window_extent(fig.canvas.get_renderer()).width / 1080 - 14 / 1080  # icons 14 px left of the handle
    for i, n in enumerate(('instagram', 'x', 'linkedin')):  # reads LinkedIn, X, Instagram
        ix = fig.add_axes([right - 0.02 - i * 0.028, y - 0.0045 * 1350 / H, 0.02, 0.016 * 1350 / H])
        ix.axis('off'); ix.imshow(ICONS[n], interpolation='antialiased')

def frame(fmt, mins, fn, fin=0.0):
    """fmt 'x' (1080x1350) or 'ig' (1080x1920); fin fades in the km labels (0-1)."""
    H = 1350 if fmt == 'x' else 1920; Y = lambda y: 1 - y / H
    fig = plt.figure(figsize=(10.8, H / 100), dpi=100, facecolor=BG)
    M, gut, th, rowgap = 48, 22, 318, 72; tw = (1080 - 2 * M - 2 * gut) / 3
    t0, g0 = (44, 186) if fmt == 'x' else (292, 470)
    fig.text(M / 1080, Y(t0 - 14), 'Philippines', color=FG, fontsize=46, weight='bold', va='top')
    fig.text(M / 1080, Y(t0 + 66), 'Which city* has the densest road network?', color=MUTED, fontsize=15, va='top')
    cx, b = 0.55, t0 + 80
    fig.text(cx, Y(b), f'{int(mins)}', color=FG, fontsize=40, weight='bold', va='baseline', ha='right',
             fontfamily='DejaVu Sans Mono')
    fig.text(cx + 0.012, Y(b - 20), 'min walk', color=FG, fontsize=15, weight='bold', va='baseline')
    fig.text(cx + 0.012, Y(b), 'from city center', color=MUTED, fontsize=11, va='baseline')
    x0 = 1 - M / 1080 - 0.135
    for i, (lab, col) in enumerate(KEY):
        y = Y(t0 + 8 + i * 20)
        fig.add_artist(plt.Line2D([x0, x0 + 0.026], [y, y], color=col, lw=3))
        fig.text(x0 + 0.034, y, lab, color=MUTED, fontsize=12, va='center')
    y = Y(t0 + 8 + len(KEY) * 20)
    fig.add_artist(plt.Line2D([x0, x0 + 0.026], [y, y], color=XGREY, lw=2, ls=DASH))
    fig.text(x0 + 0.034, y, 'Expressway**', color=MUTED, fontsize=12, va='center')
    dk = mins / 60 * SPEED; hh = HALF_W * th / tw
    for n, city in enumerate(CITIES):
        r, q = divmod(n, 3); x = M + q * (tw + gut); y = g0 + r * (th + rowgap)
        fig.text(x / 1080, Y(y - 7), city.replace(' City', ''), color=FG, fontsize=13, va='bottom')
        ax = fig.add_axes([x / 1080, 1 - (y + th) / H, tw / 1080, th / H])
        draw_water(ax, city, HALF_W, hh)
        P, D, w, col = streets(city, hh)
        if fin > 0:
            km = sum(np.hypot(*(p[1] - p[0])) for p, d in zip(P, D) if d <= SPEED)
            fig.text((x + tw) / 1080, Y(y - 7), f'{km:.0f} km', color=MUTED, fontsize=13,
                     va='bottom', ha='right', alpha=fin)
        col = col.copy(); col[D > dk] = UNREACHED
        edge = (D <= dk) & (D > dk - 0.12); col[edge] = (1, 1, 1, 1)  # white walking front
        ax.add_collection(LineCollection(P, linewidths=np.where(edge, w * 1.8, w), colors=col, capstyle='round'))
        ax.add_collection(LineCollection(expressways(city), linewidths=0.8, colors=[XGREY],
                                         linestyles=[DASH], zorder=5))
        ax.plot([0], [0], 'o', color=FG, ms=3, zorder=9)
        ax.set_xlim(-HALF_W, HALF_W); ax.set_ylim(-hh, hh); ax.set_facecolor(TILE)
        ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
    footer(fig, M / 1080, Y(H - 26 if fmt == 'x' else 1620), H)
    fig.savefig(fn, facecolor=BG); plt.close(fig)

def job(a):
    fmt, i, fps, d = a; t = i / fps
    frame(fmt, min(60, 60 * t / T_WALK), f'{d}/{i:04d}.png', float(np.clip((t - T_WALK - 0.3) / 0.6, 0, 1)))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['still', 'video']); ap.add_argument('fmt', choices=['x', 'ig'])
    ap.add_argument('mins', nargs='?', type=float, default=60); ap.add_argument('--fps', type=int, default=30)
    a = ap.parse_args(); os.makedirs('out', exist_ok=True)
    if a.what == 'still':
        frame(a.fmt, a.mins, f'out/{a.fmt}-{a.mins:g}.png', 1.0 if a.mins >= 60 else 0.0)
    else:
        d = f'out/frames-{a.fmt}'; os.makedirs(d, exist_ok=True)
        frame(a.fmt, 0, f'{d}/0000.png')  # fill the cache before forking
        with Pool() as p:
            p.map(job, [(a.fmt, i, a.fps, d) for i in range(a.fps * (T_WALK + T_HOLD))])
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', f'{d}/%04d.png',
                        '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', '12',
                        '-maxrate', '12M', '-bufsize', '24M', '-movflags', '+faststart', f'out/walk-{a.fmt}.mp4'], check=True)
