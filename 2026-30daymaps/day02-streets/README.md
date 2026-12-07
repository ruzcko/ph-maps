# Day 2 · Lines: Which Philippine city has the densest road network?

A 3×3 grid of street maps of nine Philippine cities. Starting at each city centre, streets light up as a walker at 5 km/h reaches them, from 0 to 60 minutes. At the end each city shows how many kilometres of street lie within a one-hour walk.

| City | Street in reach, 60 min | 30 min |
| --- | ---: | ---: |
| Manila | 802 km | 190 km |
| Bacolod | 509 km | 150 km |
| Cebu | 508 km | 159 km |
| Davao | 488 km | 155 km |
| Cagayan de Oro | 486 km | 165 km |
| Zamboanga | 419 km | 143 km |
| Baguio | 409 km | 127 km |
| Iloilo | 383 km | 122 km |
| Naga | 326 km | 134 km |

It renders two 14-second videos (10 s walk, 4 s hold), 1080×1350 (4:5) and 1080×1920 (9:16).

## Run it

Python 3.10+ and ffmpeg.

```sh
pip install -r requirements.txt
python3 fetch_data.py          # Overture roads and water, plus the Barlow font (~30 s)
python3 render.py still x 60   # one frame -> out/x-60.png
python3 render.py video x      # 4:5 video -> out/walk-x.mp4
python3 render.py video ig     # 9:16 video -> out/walk-ig.mp4
```

Add `--fps 15` for a quick preview.

## How it works

- The cities are three each from Luzon, Visayas and Mindanao, one island group per column.
- Roads within 0.07° of each centre come from Overture's transportation segments. Each tile shows ±5.2 km around the centre.
- Street ends within 5 m are joined into one walking network. Expressways (`motorway`) are drawn as dashed lines but left out of the walk, because pedestrians can't use them; footpaths and steps are left out because their coverage varies a lot between cities.
- Walking starts at the street node nearest the centre, in the largest connected part of the network, and uses shortest paths (Dijkstra).
- "Street in reach" adds up every ~30 m piece of street whose midpoint is within 5 km of walking. It measures how dense and connected the grid is, not how pleasant it is to walk.
- Colours follow road class: pink main roads (motorway, trunk, primary), amber secondary, teal tertiary, grey local streets.

## Data

- Roads and water: [Overture Maps Foundation](https://overturemaps.org/), release 2026-11-18.0, which includes data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL)
- Font: [Barlow](https://github.com/jpt/barlow) (SIL Open Font License)
