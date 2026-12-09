"""Download roads and water around nine Philippine cities from Overture Maps (S3, no account needed)."""
import os, pickle, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
import fsspec, pyarrow.compute as pc, pyarrow.parquet as pq
from shapely import box, from_wkb

RELEASE = '2026-11-18.0'
BUCKET = 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
CITIES = {  # city centre (lat, lon)
    'Manila': (14.592, 120.98), 'Cebu City': (10.3, 123.895), 'Davao City': (7.072, 125.612),
    'Baguio': (16.411, 120.596), 'Iloilo City': (10.7, 122.562), 'Cagayan de Oro': (8.478, 124.646),
    'Naga': (13.624, 123.185), 'Bacolod': (10.672, 122.95), 'Zamboanga City': (6.912, 122.076),
}
R = 0.07  # degrees around each centre
fs = fsspec.filesystem('http', client_kwargs={'trust_env': True})

def keys(theme, typ):
    url = f'{BUCKET}?list-type=2&prefix=release/{RELEASE}/theme={theme}/type={typ}/'
    return re.findall(r'<Key>([^<]*\.parquet)</Key>', urllib.request.urlopen(url).read().decode())

def near(x0, x1, y0, y1, la, lo):
    return (x1 > lo - R) & (x0 < lo + R) & (y1 > la - R) & (y0 < la + R)

def row_groups(key):
    """Row groups whose bbox statistics touch any city."""
    md = pq.ParquetFile(fs.open(BUCKET + key, block_size=2**20)).metadata
    ix = {md.schema.column(i).path: i for i in range(md.num_columns)}
    out = []
    for r in range(md.num_row_groups):
        st = lambda n: md.row_group(r).column(ix[n]).statistics
        b = st('bbox.xmin').min, st('bbox.xmax').max, st('bbox.ymin').min, st('bbox.ymax').max
        if any(near(*b, la, lo) for la, lo in CITIES.values()):
            out.append((key, r))
    return out

def read(kr, filt=None):
    t = pq.ParquetFile(fs.open(BUCKET + kr[0], block_size=2**22)).read_row_group(
        kr[1], columns=['bbox', 'subtype', 'class', 'geometry'])
    if filt: t = t.filter(pc.equal(t['subtype'], filt))
    b = t['bbox'].combine_chunks()
    X0, X1, Y0, Y1 = (b.field(f).to_numpy() for f in ('xmin', 'xmax', 'ymin', 'ymax'))
    sub, cls, geom = t['subtype'].to_pylist(), t['class'].to_pylist(), t['geometry'].to_pylist()
    out = {}
    for city, (la, lo) in CITIES.items():
        for i in near(X0, X1, Y0, Y1, la, lo).nonzero()[0]:
            out.setdefault(city, []).append((sub[i], cls[i], from_wkb(geom[i])))
    return out

def fetch(theme, typ, filt=None):
    with ThreadPoolExecutor(16) as ex:
        rgs = sum(ex.map(row_groups, keys(theme, typ)), [])
    print(typ, len(rgs), 'row groups', flush=True)
    res = {c: [] for c in CITIES}
    with ThreadPoolExecutor(8) as ex:
        for o in ex.map(lambda kr: read(kr, filt), rgs):
            for c, v in o.items(): res[c].extend(v)
    return res

FONT = 'https://raw.githubusercontent.com/google/fonts/main/ofl/barlow/Barlow-{}.ttf'

if __name__ == '__main__':
    os.makedirs('data', exist_ok=True); os.makedirs('fonts', exist_ok=True)
    for w in ('Regular', 'Bold'):
        urllib.request.urlretrieve(FONT.format(w), f'fonts/Barlow-{w}.ttf')
    roads = fetch('transportation', 'segment', 'road')
    roads = {c: [(cl, g) for _, cl, g in v] for c, v in roads.items()}
    water = fetch('base', 'water')
    water = {c: [(s, cl, g.intersection(box(lo - R, la - R, lo + R, la + R))) for s, cl, g in v]
             for (c, v), (la, lo) in zip(water.items(), CITIES.values())}
    for c in CITIES: print(f'  {c}: {len(roads[c])} roads, {len(water[c])} water')
    pickle.dump((CITIES, roads, water), open('data/overture.pkl', 'wb'))
