"""Day 4 · Clusters: every Jollibee in the Philippines from Overture Maps places -> data/jollibee.csv."""
import glob, json, os, numpy as np, pandas as pd, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq, s3fs
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

RELEASE = '2026-11-18.0'
RAW = 'data/ph_places.parquet'
if not os.path.exists(RAW):  # every place in a box around the Philippines (~160 MB, a few minutes)
    d = ds.dataset(f'overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/',
                   filesystem=s3fs.S3FileSystem(anon=True), format='parquet')
    f = (pc.field('bbox', 'xmin') > 114) & (pc.field('bbox', 'xmax') < 128) & (pc.field('bbox', 'ymin') > 4) & (pc.field('bbox', 'ymax') < 22)
    pq.write_table(d.to_table(filter=f, columns=['id', 'names', 'brand', 'taxonomy', 'confidence', 'bbox']), RAW)

p = pq.read_table(RAW).to_pandas()
p['brand_name'] = p.brand.map(lambda b: b['names']['primary'] if b is not None and b['names'] is not None else None)
# Overture's own brand match (the stores' official pages). Unbranded "Jollibee" places are mostly
# duplicates of these, placed a few hundred metres off, or closed stores.
j = p[p.brand_name == 'Jollibee'].copy()
j['category'] = j.taxonomy.map(lambda x: x['primary'] if x is not None else None)
j['lon'] = j.bbox.map(lambda b: b['xmin']); j['lat'] = j.bbox.map(lambda b: b['ymin'])
j = j[j.category.isin({'fast_food_restaurant', 'restaurant', 'filipino_restaurant', 'burger_restaurant', 'chicken_restaurant', 'food_and_drink'})]

# Town and province of each store; drops points outside the Philippines (Sabah, Hong Kong).
G, A = [], []
for fn in glob.glob('data/geojson/provdists/medres/*.json'):
    for f in json.load(open(fn))['features']: G.append(shape(f['geometry'])); A.append(f['properties'])
PROV = {f['properties']['adm2_psgc']: f['properties']['adm2_en']
        for fn in glob.glob('data/geojson/regions/medres/*.json') for f in json.load(open(fn))['features']}
tree = STRtree(G)
def town(x, y):
    pt = Point(x, y)
    i = next((i for i in tree.query(pt) if G[i].contains(pt)), None)
    if i is None:  # stores on the shoreline or reclaimed land, just off the town shape
        i = tree.nearest(pt); i = i if G[i].distance(pt) < 0.02 else None
    return i
j['i'] = [town(x, y) for x, y in zip(j.lon, j.lat)]
j = j[j.i.notna()]
j['town'] = [A[int(i)]['adm3_en'] for i in j.i]
j['province'] = [PROV[A[int(i)]['adm2_psgc']] for i in j.i]
j['province'] = j.province.where(~j.province.str.startswith('NCR'), 'Metro Manila')
j['name'] = j.names.map(lambda n: n['primary'])
j.sort_values('id')[['id', 'name', 'lon', 'lat', 'town', 'province']].round({'lon': 6, 'lat': 6}).to_csv('data/jollibee.csv', index=False)
print(len(j), 'stores;', (j.province == 'Metro Manila').sum(), 'in Metro Manila')
