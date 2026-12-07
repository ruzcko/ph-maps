# Day 3 · Polygons: Where the most common surnames are most common

An animated map of the ten most common surnames in the Philippines. Each name shades the provinces by its share of surnames there, and the brightest province is labelled with "1 in N surnames". Four of the top five (Dela Cruz, Reyes, Santos, Cruz) peak in Bulacan. It ends on the ten names together: in Bulacan, 1 in 10 surnames is one of them. Set `ENDING = 'grid'` in `top10_video.py` to end on ten small maps instead.

It renders two videos, 30 fps and about 30 seconds long:

- 1080×1350 (4:5)
- 1080×1920 (9:16), with text kept clear of the Reels and TikTok app overlays

## Run it

Python 3.10+ and ffmpeg.

```sh
pip install -r requirements.txt
./fetch_data.sh                          # province shapes and the Archivo font
python3 top10_video.py frames x          # 4:5 frames into frames_x/
python3 top10_video.py frames ig         # 9:16 frames into frames_ig/
ffmpeg -framerate 30 -i frames_x/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart surnames_4x5.mp4
ffmpeg -framerate 30 -i frames_ig/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart surnames_9x16.mp4
```

`python3 top10_video.py still x 4.5 27` renders single frames at those times in seconds. `frames x 15 0.5` renders a quick preview at 15 fps and half size.

## Data

`data/top10.json` holds, for each of the ten names, its national rank, its share in every province (per million surnames) and the "1 in N" figure for its top province. These are province totals only, for 82 areas: 81 provinces with Maguindanao del Norte and del Sur counted together as Maguindanao (the surname data predates the 2022 split), plus Metro Manila.

They are estimated from the surnames of local election candidates 2001–2025 and barangay officials 2023, with each town weighted by its population. Officials and candidates are not a random sample of residents, so treat the shares as estimates.

## Credits

- Local election candidates: [OpenHalalan](https://robertrleung.github.io/OpenHalalan/) by Robert R. Leung, under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/). `data/top10.json` is shared under the same licence.
- Barangay officials 2023: Department of the Interior and Local Government (DILG).
- Province shapes: PSA Philippine Standard Geographic Code, via [faeldon/philippines-json-maps](https://github.com/faeldon/philippines-json-maps) (MIT).
- Font: [Archivo](https://fonts.google.com/specimen/Archivo) (SIL Open Font License).
