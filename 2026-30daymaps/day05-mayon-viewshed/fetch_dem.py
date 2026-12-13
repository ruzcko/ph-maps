# Copernicus DEM GLO-30 (AWS open data) mosaic for lon 119-128, lat 9-18 -> dem.npy (int16, metres).
import numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
W, E, S, N, P = 119, 128, 9, 18, 3600
URL = 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM/Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM.tif'
import os; os.makedirs('data', exist_ok=True)
dem = np.zeros(((N - S) * P, (E - W) * P), np.int16)
def get(la, lo):
    try:
        with rasterio.open('/vsicurl/' + URL.format(la=la, lo=lo)) as r: a = r.read(1)
    except rasterio.errors.RasterioIOError: return 0  # all-sea tile, not published
    i, j = (N - 1 - la) * P, (lo - W) * P
    dem[i:i + P, j:j + P] = np.round(a[:P, :P]).astype(np.int16); return 1
with ThreadPoolExecutor(12) as ex:
    n = sum(ex.map(lambda t: get(*t), [(la, lo) for la in range(S, N) for lo in range(W, E)]))
np.save('data/dem.npy', dem); print(n, 'tiles', dem.shape, dem.max())
