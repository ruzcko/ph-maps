# Day 4 · Clusters: Where Jollibees cluster

An animated map of every Jollibee store in the Philippines. The stores pop in while a count rises to 1,200. Then it lights up the cities with the most stores in Luzon (Quezon City 102, Manila 57, Makati 44), the Visayas (Cebu City 30, Bacolod 17, Iloilo City 17) and Mindanao (Davao City 32, Cagayan de Oro 18, Zamboanga 13, General Santos 13). It ends on the finding: 400 of the 1,200 stores, 1 in 3, are in Metro Manila, home to 1 in 8 Filipinos.

It renders two videos, 30 fps and about 26 seconds long:

- 1080×1350 (4:5)
- 1080×1920 (9:16), with text kept clear of the Reels and TikTok app overlays

## Run it

Python 3.10+ and ffmpeg.

```sh
pip install -r requirements.txt
./fetch_data.sh                          # town shapes and the Archivo font
python3 prep.py                          # optional: rebuilds data/jollibee.csv from Overture Maps (~160 MB download)
python3 jollibee_video.py frames x       # 4:5 frames into frames_x/
python3 jollibee_video.py frames ig      # 9:16 frames into frames_ig/
ffmpeg -framerate 30 -i frames_x/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart jollibee_4x5.mp4
ffmpeg -framerate 30 -i frames_ig/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart jollibee_9x16.mp4
```

`python3 jollibee_video.py still x 12 25` renders single frames at those times in seconds. `frames x 15 0.5` renders a quick preview at 15 fps and half size.

## Data

`data/jollibee.csv` lists 1,200 stores: Overture Maps places (release 2026-11-18.0) that Overture matched to the Jollibee brand, are a restaurant, and fall inside the Philippines, with the town and province each sits in. Jollibee reports over 1,300 stores in the Philippines at the end of 2025, so a small share of stores is missing. About 900 more places are named "Jollibee" without the brand match; most sit a few hundred metres from a matched store and are duplicates or closed stores, so they are left out.

Island groups follow regions, with the Negros Island Region in the Visayas. Metro Manila's share of the population comes from the 2024 census: 14,001,751 of 112,729,484.

## Credits

- Stores: [Overture Maps Foundation](https://overturemaps.org) places, under [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/). `data/jollibee.csv` is shared under the same licence.
- Population: Philippine Statistics Authority, 2024 Census of Population.
- Town and province shapes: PSA Philippine Standard Geographic Code, via [faeldon/philippines-json-maps](https://github.com/faeldon/philippines-json-maps) (MIT).
- Font: [Archivo](https://fonts.google.com/specimen/Archivo) (SIL Open Font License).
