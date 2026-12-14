# Day 5 · Sight: a beam sweeps around Mayon's summit and lights every patch of land in view.
# python3 render.py still|cover dark|light 9x16|4x5 T  -> PNG at time T (still = half size, cover = full size)
# python3 render.py lq|hq dark|light 9x16|4x5           -> silent mp4 (lq = half-size preview)
# Fonts go in fonts/. Set LOGO=path/to/signoff.png to add a sign-off in the lower right.
import sys, os, re, json, subprocess, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon as MPoly
import matplotlib.patheffects as pe
from shapely.geometry import shape, Polygon
from multiprocessing import Pool

D = 'data'
for f in os.listdir('fonts'): fm.fontManager.addfont(f'fonts/{f}')
TITLE, TEXT, NUM = 'Familjen Grotesk', 'Funnel Sans', 'Martian Mono'
THEMES = dict(
    dark=dict(bg='#0E1014', fg='#ECE8DF', muted='#A3A8B1', foot='#8C929C', land='#1D2129', ring='#2E333D', vis='#FFC53D', core='#FFF6DC'),
    light=dict(bg='#F0F3F8', fg='#111111', muted='#4E545E', foot='#5C5C5C', land='#D5DBE4', ring='#BCC4D0', vis='#E8590C', core='#B23E00'))
mode, theme, fmt = sys.argv[1], sys.argv[2], sys.argv[3]; th = THEMES[theme]
L = np.load(f'{D}/layers.npz'); J = json.load(open(f'{D}/layers.json'))
frac, amin, cumarea, ext = L['frac'], L['amin'], L['cumarea'], L['ext']; lon0, lat0 = L['summit']
PROV = J['prov']; far = J['far']; NPROV = len(PROV)
pretty = lambda s: re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', s)
C = np.cos(np.radians(12.5))
kx, ky = 111320 * np.cos(np.radians(lat0)), 110574.
def at(az, km): return (lon0 + km * 1e3 * np.sin(np.radians(az)) / kx) * C, lat0 + km * 1e3 * np.cos(np.radians(az)) / ky

# ---------- timeline: sweep 0 -> 360 deg (slows at Kanlaon), short payoff, quick rewind to frame 1
FPS = 30; SW, HOLD, REW = 11.0, 0.5, 1.3; T = SW + HOLD + REW
A0 = 8.0                                                         # start just past north so frame 1 already shows land lit
_g = np.linspace(A0, 360 + A0, 7201)
_sp = (1 - 0.68 * np.exp(-((_g - far['az']) / 7) ** 2))        # slow down through Kanlaon
_s = np.r_[0, np.cumsum(1 / _sp[1:])]; _s /= _s[-1]
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
def theta(t):
    if t <= SW: return float(np.interp(t / SW, _s, _g))
    if t <= SW + HOLD: return 360. + A0
    return A0 + 360. * (1 - ease((t - SW - HOLD) / REW))

PX = 1080; S = 1 if mode in ('hq', 'cover') else 0.5
# layout per format, in px on the 1080-wide canvas. 9:16 keeps text out of the Reels overlays:
# nothing but the footer below y 1250, nothing in the right 230 px of the lower half.
LAY = {'9x16': dict(H=1920, title=290, num=560, ycen=949, foot=1560, scrim=(760, 1470)),
       '4x5': dict(H=1350, title=70, num=340, ycen=800, foot=1196, scrim=(560, 1150))}[fmt]
H = LAY['H']
pt = lambda px: px * 0.72                                        # px on the 1080 canvas -> pt at dpi 100
fy = lambda y: 1 - y / H                                         # px from top -> figure fraction
X = lambda x: x / PX
STROKE = [pe.withStroke(linewidth=4, foreground=th['bg'])]

OFF = dict(CamarinesSur=(-0.2, 0.12), Sorsogon=(0.3, -0.12), Catanduanes=(0.1, 0.12), CamarinesNorte=(0.6, -0.08), Batangas=(0, -0.12), Biliran=(-0.25, 0), Leyte=(0, -0.1), Samar=(-0.2, 0),
           Iloilo=(0.1, 0), Capiz=(0.05, 0.1), Antique=(-0.2, 0), Aklan=(-0.05, 0.12), OccidentalMindoro=(0.3, -0.14), OrientalMindoro=(0.2, 0.1))
HIDE = {'Albay', 'NegrosOccidental'}                             # Mayon and Kanlaon labels already name these
def build():
    fig = plt.figure(figsize=(10.8, H / 100), dpi=100 * S, facecolor=th['bg'])
    ax = fig.add_axes((0, 0, 1, 1)); ax.axis('off'); ax.set_facecolor(th['bg'])
    # map frame: Mayon right of centre, Kanlaon low, everything in view between title and footer
    cx, cy, half_w, ycen = 123.2, 12.2, 2.9, LAY['ycen']         # ycen: px row where lat cy sits
    ax.set_xlim((cx - half_w) * C, (cx + half_w) * C); hh = 2 * half_w * C * H / PX; top = cy + hh * ycen / H; ax.set_ylim(top - hh, top)
    rings = []
    for ft in json.load(open(f'{D}/gadm41_PHL_1.json'))['features']:
        g = shape(ft['geometry'])
        for q in ([g] if isinstance(g, Polygon) else g.geoms):
            if q.area < 2e-4: continue
            a = np.asarray(q.simplify(0.003).exterior.coords); rings.append(np.c_[a[:, 0] * C, a[:, 1]])
    ax.add_collection(PolyCollection(rings, facecolor=th['land'], edgecolor=th['land'], lw=0.4, zorder=1))
    for r in (100, 200, 300):
        az = np.arange(0, 361, 1.0); ax.plot(*at(az, r), color=th['ring'], lw=1.1, zorder=2)
        ax.text(*at({100: 80, 200: 42, 300: 245}[r], r), f'{r} km', color=th['foot'], fontsize=pt(20), family=NUM, path_effects=STROKE, zorder=6, ha='left', va='bottom')
    rgba = np.zeros(frac.shape + (4,), np.float32); rgba[..., :3] = matplotlib.colors.to_rgb(th['vis'])
    im = ax.imshow(rgba, extent=(ext[0] * C, ext[1] * C, ext[2], ext[3]), origin='upper', zorder=3, interpolation='bilinear')
    wedge = [ax.add_patch(MPoly(np.zeros((3, 2)), closed=True, facecolor=th['vis'], edgecolor='none', alpha=0, zorder=4)) for _ in range(14)]
    glow = [ax.plot([], [], color=th['vis'], lw=w, alpha=0, solid_capstyle='round', zorder=5)[0] for w in (16, 8, 3.5)]
    core = ax.plot([], [], color=th['core'], lw=1.6, zorder=6)[0]
    ax.plot(lon0 * C, lat0, '^', ms=13, color=th['fg'], mec=th['bg'], mew=2, zorder=8)
    ax.text(lon0 * C + 0.12, lat0 + 0.06, 'Mayon', color=th['fg'], fontsize=pt(26), family=TITLE, weight='semibold', path_effects=STROKE, zorder=8)
    # province labels, next to the land they describe
    plabs = [ax.text((p['lon'] + OFF.get(p['name'], (0, 0))[0]) * C, p['lat'] + OFF.get(p['name'], (0, 0))[1], '' if p['name'] in HIDE else pretty(p['name']), color=th['fg'], fontsize=pt(21), family=TEXT, ha='center', va='center',
                     path_effects=STROKE, zorder=7, alpha=0) for p in PROV]
    # Kanlaon payoff
    kx_, ky_ = far['lon'] * C, far['lat']
    kring = ax.plot(kx_, ky_, 'o', ms=12, mfc='none', mec=th['fg'], mew=2, zorder=8, alpha=0)[0]
    kpulse = ax.plot(kx_, ky_, 'o', ms=12, mfc='none', mec=th['vis'], mew=2.5, zorder=8, alpha=0)[0]
    klink = ax.plot([lon0 * C, kx_], [lat0, ky_], color=th['fg'], lw=1.3, ls=(0, (2, 3)), zorder=7, alpha=0)[0]
    kt1 = ax.text(kx_ - 0.1, ky_ + 0.42, 'Kanlaon Volcano', color=th['fg'], fontsize=pt(28), family=TITLE, weight='semibold', ha='right', va='bottom', path_effects=STROKE, zorder=8, alpha=0)
    kt2 = ax.text(kx_ - 0.1, ky_ + 0.4, f'Negros Occidental, {far["km"]:.0f} km away', color=th['muted'], fontsize=pt(22), family=TEXT, ha='right', va='top', path_effects=STROKE, zorder=8, alpha=0)
    # partial scrims so the map shows through under the header and footer
    g = np.linspace(0, 1, 256)[:, None]
    for y0, y1, gr in [(fy(LAY['scrim'][0]), 1.0, g ** 1.3), (0.0, fy(LAY['scrim'][1]), g[::-1] ** 1.3)]:
        s = fig.add_axes([0, y0, 1, y1 - y0], zorder=5); s.axis('off')
        sc = np.zeros((256, 1, 4)); sc[..., :3] = matplotlib.colors.to_rgb(th['bg']); sc[..., 3] = gr * 0.85
        s.imshow(sc, aspect='auto', extent=(0, 1, 0, 1), origin='lower')
    x0 = X(56); ty, ny_, fo = LAY['title'], LAY['num'], LAY['foot']
    fig.text(x0, fy(ty), f'From the top of Mayon,\nyou can see {NPROV} provinces', color=th['fg'], fontsize=pt(58), family=TITLE, weight='semibold', va='top', linespacing=1.04, zorder=10)
    fig.text(x0, fy(ty + 152), 'Every patch of land in a straight line\nfrom the summit, on a perfectly clear day*', color=th['muted'], fontsize=pt(28), family=TEXT, va='top', linespacing=1.3, zorder=10)
    num = fig.text(x0, fy(ny_), '0', color=th['vis'] if theme == 'dark' else th['fg'], fontsize=pt(84), family=NUM, weight='medium', va='top', zorder=10, path_effects=STROKE)
    numl = fig.text(x0 + X(150), fy(ny_ + 18), 'provinces in view', color=th['fg'], fontsize=pt(26), family=TEXT, va='top', zorder=10, path_effects=STROKE)
    km = fig.text(x0 + X(150), fy(ny_ + 56), '', color=th['muted'], fontsize=pt(24), family=NUM, va='top', zorder=10, path_effects=STROKE)
    # footer + sign-off (bottom band; sign-off right edge at x 912)
    fig.text(x0, fy(fo), '*Eye 1.7 m above the 2,462 m summit. Earth curvature, refraction,\ntrees and buildings included. A province counts at 5+ km² in view.',
             color=th['foot'], fontsize=pt(20), family=TEXT, va='top', linespacing=1.35, zorder=10)
    fig.text(x0, fy(fo + 72), 'Data: Copernicus DEM GLO-30 (ESA) · Boundaries: GADM 4.1', color=th['foot'], fontsize=pt(20), family=TEXT, va='top', zorder=10)
    if os.environ.get('LOGO'):
        logo = plt.imread(os.environ['LOGO'])
        lax = fig.add_axes([X(912 - 179), fy(fo + 82 + 15), X(179), 30 / H], zorder=10); lax.axis('off'); lax.imshow(logo, alpha=0.84 if theme == 'dark' else 1)
    return fig, dict(im=im, rgba=rgba, wedge=wedge, glow=glow, core=core, plabs=plabs, k=(kring, kpulse, klink, kt1, kt2), num=num, km=km)

BASE_A = (np.clip(frac * 1.8, 0, 1) ** 0.8 * 0.95).astype(np.float32)
CUMX = np.r_[0, np.arange(1, 7201) / 20]
def update(A, t):
    th_ = theta(t); sweep = t <= SW + HOLD
    reveal = np.clip((th_ - amin) / 3, 0, 1)
    A['rgba'][..., 3] = BASE_A * reveal; A['im'].set_data(A['rgba'])
    ba = 1.0                                                     # the beam never leaves: it rides the rewind back
    L_ = 360; x1, y1 = at(th_, L_)
    for ln, base in zip(A['glow'], (0.06, 0.16, 0.5)): ln.set_data([lon0 * C, x1], [lat0, y1]); ln.set_alpha(base * ba)
    A['core'].set_data([lon0 * C, x1], [lat0, y1]); A['core'].set_alpha(ba)
    sgn = 1 if sweep else -1
    for i, w in enumerate(A['wedge']):
        a0, a1 = th_ - sgn * (i + 1) * 1.8, th_ - sgn * i * 1.8
        xs, ys = at(np.linspace(a0, a1, 6), L_)
        w.set_xy(np.c_[np.r_[lon0 * C, xs], np.r_[lat0, ys]]); w.set_alpha(0.11 * (1 - i / 14) ** 1.6 * ba)
    n = sum(1 for p in PROV if p['az'] <= th_)
    area = np.interp(th_, CUMX, np.r_[0, cumarea])
    A['num'].set_text(str(n)); A['km'].set_text(f'{area:,.0f} km² of land')
    for p, tx in zip(PROV, A['plabs']):
        d = th_ - p['az']
        tx.set_alpha(ease(d / 4) * (1 - 0.65 * ease((d - 40) / 20) if sweep else 0.35))   # bright as the beam passes, then dims
    kring, kpulse, klink, kt1, kt2 = A['k']
    ka = ease((th_ - far['az']) / 2.5)
    for o in (kring, kt1, kt2): o.set_alpha(ka)
    klink.set_alpha(0.7 * ka)
    tk = (th_ - far['az']) / 14 if sweep else -1
    if 0 < tk < 1: kpulse.set_alpha(1 - tk); kpulse.set_markersize(12 + 60 * tk)
    else: kpulse.set_alpha(0)

def render_range(args):
    i0, i1, out = args
    fig, A = build()
    for i in range(i0, i1):
        update(A, i / FPS); fig.savefig(f'{out}/{i:04d}.png', facecolor=th['bg'])
    return i1 - i0

if __name__ == '__main__':
    out = 'out'; os.makedirs(out, exist_ok=True)
    if mode in ('still', 'cover'):
        t = float(sys.argv[4]); fig, A = build(); update(A, t); p = f'{out}/{mode}-{theme}-{fmt}-{t:.1f}.png'; fig.savefig(p, facecolor=th['bg']); print(p)
    else:
        fr = f'frames-{theme}-{fmt}-{mode}'; os.makedirs(fr, exist_ok=True); N = int(round(T * FPS)); k = 4
        with Pool(k) as pool: pool.map(render_range, [(N * j // k, N * (j + 1) // k, fr) for j in range(k)])
        p = f'{out}/day05-mayon-{theme}-{fmt}{"-lowq" if mode == "lq" else ""}.mp4'
        enc = ['-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', '12', '-maxrate', '12M', '-bufsize', '24M'] if mode == 'hq' else \
              ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'veryfast', '-crf', '26']
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{fr}/%04d.png', *enc, '-movflags', '+faststart', p], check=True); print(p, T)
