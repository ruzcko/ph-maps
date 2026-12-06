"""Build dem.npz: elevation (G) and hillshade (hs) on a 0.0125-degree grid, from AWS Terrain Tiles."""
import io, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

Z = 7
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
lat = np.arange(22.2, 3.3, -0.0125)
lon = np.arange(114.8, 128.7, 0.0125)


def tile_xy(lo, la):
    n = 2 ** Z
    x = (lo + 180) / 360 * n
    y = (1 - np.arcsinh(np.tan(np.radians(la))) / np.pi) / 2 * n
    return x, y


x0, y1 = tile_xy(lon[0], lat[-1])
x1, y0 = tile_xy(lon[-1], lat[0])
tx, ty = range(int(x0), int(x1) + 1), range(int(y0), int(y1) + 1)
rows = []
for y in ty:
    row = []
    for x in tx:
        im = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(URL.format(z=Z, x=x, y=y)).read())).convert("RGB"), float)
        row.append(im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768)
    rows.append(np.hstack(row))
mosaic = np.vstack(rows)

LO, LA = np.meshgrid(lon, lat)
px, py = tile_xy(LO, LA)
G = map_coordinates(mosaic, [(py - ty[0]) * 256, (px - tx[0]) * 256], order=1).astype(np.float32)

# hillshade of the land surface (rows run north to south, about 1,390 m apart)
dy, dx = np.gradient(np.maximum(G, 0), 1390.0)
dx = dx / np.cos(np.radians(LA))
slope = np.arctan(np.hypot(dx, dy) * 3)
aspect = np.arctan2(-dx, dy)
az, alt = np.radians(45), np.radians(45)
hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
hs = np.clip(hs, 0, 1).astype(np.float32)
np.savez_compressed("dem.npz", G=G, hs=hs, lat=lat, lon=lon)
