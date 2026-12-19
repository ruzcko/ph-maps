# Mayon summit viewshed over Copernicus DEM GLO-30.
# Rays every 0.05 deg out to 420 km, sampled every 45 m. Earth curvature with standard refraction (k = 0.13).
# A land sample is visible when its elevation angle from the eye is >= every angle before it on the ray.
import json, numpy as np
from rasterio import features
from rasterio.transform import from_origin
from shapely.geometry import shape

W0, N0, P = 119, 18, 3600
dem = np.load('data/dem.npy', mmap_mode='r')
LAT0, LON0 = 13.2570, 123.6850                      # PHIVOLCS summit (approx.)
r0, c0 = int((N0 - LAT0) * P), int((LON0 - W0) * P)
win = np.asarray(dem[r0 - 60:r0 + 60, c0 - 60:c0 + 60]); i, j = np.unravel_index(win.argmax(), win.shape)
r0, c0 = r0 - 60 + i, c0 - 60 + j; lat0, lon0 = N0 - (r0 + .5) / P, W0 + (c0 + .5) / P
H_SUMMIT = 2462; h0 = H_SUMMIT + 1.7                # official summit height + eye
print('DEM summit', lat0, lon0, int(win.max()), 'm')
R = 6371e3 / (1 - 0.13)

# provinces raster (GADM 4.1 level 1), 0.0025 deg
G = json.load(open('data/gadm41_PHL_1.json'))['features']
names = [f['properties']['NAME_1'] for f in G]
PR = 0.0025; pt = from_origin(W0, N0, PR, PR); pshape = (int(9 / PR), int(9 / PR))
pid = features.rasterize(((shape(f['geometry']), k + 1) for k, f in enumerate(G)), out_shape=pshape, transform=pt, dtype='int16')

dA = 0.05; A = np.radians(np.arange(0, 360, dA))
dD = 45.; D = np.arange(90, 420e3, dD)
ky, kx = 110574., 111320. * np.cos(np.radians(lat0))
drop = D ** 2 / (2 * R); area1 = D * np.radians(dA) * dD / 1e6          # km2 per sample at distance D
out = dict(lon=[], lat=[], az=[], km=[], area=[], prov=[]); land_lon = []; land_lat = []
for a0 in range(0, len(A), 400):
    a = A[a0:a0 + 400, None]
    la = lat0 + D * np.cos(a) / ky; lo = lon0 + D * np.sin(a) / kx
    rr = np.clip(((N0 - la) * P).astype(np.int32), 0, dem.shape[0] - 1); cc = np.clip(((lo - W0) * P).astype(np.int32), 0, dem.shape[1] - 1)
    e = np.asarray(dem[rr.ravel(), cc.ravel()]).reshape(rr.shape).astype(np.float32)
    ang = (np.maximum(e, 0) - h0 - drop) / D
    vis = ang >= np.maximum.accumulate(ang, axis=1) - 1e-9
    p = pid[np.clip(((N0 - la) / PR).astype(int), 0, pshape[0] - 1), np.clip(((lo - W0) / PR).astype(int), 0, pshape[1] - 1)]
    land = (p > 0) & (e > 0); sel = vis & land
    out['lon'].append(lo[sel]); out['lat'].append(la[sel]); out['az'].append(np.broadcast_to(np.degrees(a), la.shape)[sel])
    out['km'].append(np.broadcast_to(D / 1e3, la.shape)[sel]); out['area'].append(np.broadcast_to(area1, la.shape)[sel]); out['prov'].append(p[sel])
    land_lon.append(lo[land]); land_lat.append(la[land])
o = {k: np.concatenate(v) for k, v in out.items()}
np.savez_compressed('data/vis.npz', **o, summit=np.array([lon0, lat0]), land_lon=np.concatenate(land_lon), land_lat=np.concatenate(land_lat))
tot = np.bincount(o['prov'], weights=o['area'], minlength=len(names) + 1)
order = np.argsort(-tot)
print('visible land km2', round(o['area'].sum()))
for k in order[:40]:
    if tot[k] > 0: print(f'{names[k-1]:24s} {tot[k]:8.1f}')
print('provinces >= 5 km2:', int((tot[1:] >= 5).sum()), '>=1:', int((tot[1:] >= 1).sum()))
k = o['km'].argsort()[::-1][:15]
for i in k: print('far', round(o['km'][i], 1), round(o['lat'][i], 4), round(o['lon'][i], 4), names[o['prov'][i]-1], round(o['az'][i], 2))
