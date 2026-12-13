# Viewshed samples -> display rasters and per-province timing for the video.
import json, numpy as np
from shapely.geometry import shape
v = np.load('data/vis.npz'); names = [f['properties']['NAME_1'] for f in json.load(open('data/gadm41_PHL_1.json'))['features']]
RES = 0.004; X0, X1, Y0, Y1 = 119.0, 128.0, 9.0, 18.0; nx, ny = int((X1 - X0) / RES), int((Y1 - Y0) / RES)
def px(lo, la): return np.clip(((Y1 - la) / RES).astype(int), 0, ny - 1), np.clip(((lo - X0) / RES).astype(int), 0, nx - 1)
nl = np.zeros((ny, nx), np.float32); np.add.at(nl, px(v['land_lon'], v['land_lat']), 1)
nv = np.zeros((ny, nx), np.float32); r, c = px(v['lon'], v['lat']); np.add.at(nv, (r, c), 1)
amin = np.full((ny, nx), 999., np.float32); np.minimum.at(amin, (r, c), v['az'])
frac = np.where(nl > 0, nv / np.maximum(nl, 1), 0).astype(np.float32)
# provinces: azimuth (clockwise from north) where each passes 5 km2, and where to put its label
o = np.argsort(v['az']); az, ar, pv, lo, la = v['az'][o], v['area'][o], v['prov'][o], v['lon'][o], v['lat'][o]
prov = []
for k in np.unique(pv):
    m = pv == k; cum = np.cumsum(ar[m])
    if cum[-1] < 5: continue
    w = ar[m]; prov.append(dict(name=names[k - 1], az=float(az[m][np.searchsorted(cum, 5)]), km2=float(cum[-1]),
                                lon=float((lo[m] * w).sum() / w.sum()), lat=float((la[m] * w).sum() / w.sum())))
prov.sort(key=lambda p: p['az'])
h, _ = np.histogram(v['az'], bins=7200, range=(0, 360), weights=v['area'])
k = v['km'].argmax(); far = dict(lon=float(v['lon'][k]), lat=float(v['lat'][k]), km=float(v['km'][k]), az=float(v['az'][k]))
np.savez_compressed('data/layers.npz', frac=frac, amin=amin, cumarea=np.cumsum(h), ext=np.array([X0, X1, Y0, Y1]), summit=v['summit'])
json.dump(dict(prov=prov, far=far, total_km2=float(v['area'].sum())), open('data/layers.json', 'w'), indent=1)
for p in prov: print(f"{p['az']:6.1f} {p['name']:20s} {p['km2']:7.1f}  {p['lon']:.2f},{p['lat']:.2f}")
print(far)
