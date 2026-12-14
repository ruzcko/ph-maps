# Day 5 · Sight: What you can see from the top of Mayon

A beam sweeps around the summit of Mayon Volcano and lights up every patch of land in a straight line of sight from it, on a perfectly clear day. 21 provinces have at least 5 km² in view. The farthest land in view is Kanlaon Volcano on Negros, 321 km away.

It renders 1080×1920 (9:16) and 1080×1350 (4:5) videos, 30 fps, 12.8 s, that loop back to their first frame, each in a dark and a light version.

## Run it

Python 3.10+ and ffmpeg.

```sh
pip install -r requirements.txt
python3 fetch_dem.py   # Copernicus DEM GLO-30 tiles for 9–18°N, 119–128°E into data/dem.npy (~2 GB)
```

Download the GADM 4.1 province boundaries for the Philippines (level 1, GeoJSON) from [gadm.org](https://gadm.org/download_country.html) and save them as `data/gadm41_PHL_1.json`. Put the fonts in `fonts/`: [Familjen Grotesk](https://fonts.google.com/specimen/Familjen+Grotesk), [Funnel Sans](https://fonts.google.com/specimen/Funnel+Sans) and [Martian Mono](https://fonts.google.com/specimen/Martian+Mono).

```sh
python3 viewshed.py          # line-of-sight rays -> data/vis.npz, prints km² per province
python3 layers.py            # display rasters and province timing -> data/layers.npz, data/layers.json
python3 render.py lq dark 9x16         # half-size preview -> out/
python3 render.py hq light 4x5         # full quality -> out/
python3 render.py cover dark 9x16 6.6  # one full-size frame at 6.6 s
```

## How it works

- The eye sits 1.7 m above the 2,462 m summit. Rays leave it every 0.05° of bearing and sample the terrain every 45 m out to 420 km.
- A sample is visible when its elevation angle from the eye is at least as high as every sample before it on the ray. The drop of the Earth's curve uses standard refraction (k = 0.13).
- Copernicus DEM is a surface model, so trees and buildings block the view too.
- Only land inside the GADM provinces counts. A province counts when at least 5 km² of it is in view; with a 1 km² cut-off the count is 23.

## Data

- Elevation: [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/), © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA
- Provinces: [GADM 4.1](https://gadm.org/) (free for non-commercial use)
