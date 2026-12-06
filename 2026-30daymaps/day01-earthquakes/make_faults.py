"""Build faults.json: GEM active faults and PB2002 plate boundaries near the Philippines."""
import json, urllib.request

GEM = "https://raw.githubusercontent.com/GEMScienceTools/gem-global-active-faults/master/geojson/gem_active_faults_harmonized.geojson"
PB = "https://raw.githubusercontent.com/fraxen/tectonicplates/master/GeoJSON/PB2002_boundaries.json"
BOX = (-5, 27, 111, 132)  # lat min, lat max, lon min, lon max


def lines(url, name_key):
    out = []
    for f in json.load(urllib.request.urlopen(url))["features"]:
        g = f["geometry"]
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for p in parts:
            p = [[x, y] for x, y, *_ in p]
            if any(BOX[0] <= y <= BOX[1] and BOX[2] <= x <= BOX[3] for x, y in p):
                out.append([p, f["properties"].get(name_key) or ""])
    return out


json.dump({"pb": lines(PB, "Name"), "gem": lines(GEM, "name")}, open("faults.json", "w"))
