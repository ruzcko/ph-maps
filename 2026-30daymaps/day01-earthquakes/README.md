# Day 1 · Points: Fifty years of earthquakes in the Philippines

An animated map of every magnitude 4.5+ earthquake around the Philippines from 1976 to 2026, from the USGS catalogue. Dot size shows magnitude and colour shows depth. The map also shows active volcanoes, tsunami runups, plate boundaries, active faults and the depth of the subducting slabs.

It renders two videos, 30 fps and about 30 seconds long:

- 1080×1350 (4:5)
- 1080×1920 (9:16), with text kept clear of the Reels and TikTok app overlays

## Run it

Python 3.10+ and ffmpeg.

```sh
pip install -r requirements.txt
./fetch_data.sh        # USGS earthquakes and NOAA tsunami runups
python3 make_dem.py    # terrain and hillshade, from AWS Terrain Tiles
python3 make_faults.py # active faults and plate boundaries
```

Slab2 sits behind a browser check, so download it by hand. Open the [Slab2 item on ScienceBase](https://www.sciencebase.gov/catalog/item/5aa1b00ee4b0b1c392e86467) and save these depth contour files into `data/slab2/`:

- `phi_slab2_dep_02.26.18_contours.in` (Philippines)
- `man_slab2_dep_02.24.18_contours.in` (Manila Trench)
- `cot_slab2_dep_02.24.18_contours.in` (Cotabato)
- `sul_slab2_dep_02.23.18_contours.in` (Sulawesi)
- `hal_slab2_dep_02.23.18_contours.in` (Halmahera)

Then render the frames and encode them. The frame range can be split across several processes.

```sh
python3 render_eq.py frames 0 885        # 4:5 frames into frames/
python3 render_eq.py frames 0 885 ig     # 9:16 frames into frames_ig/
ffmpeg -framerate 30 -i frames/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart quakes_4x5.mp4
ffmpeg -framerate 30 -i frames_ig/%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p -movflags +faststart quakes_9x16.mp4
```

`python3 render_eq.py still 1990.6 2026.9` renders single frames at those dates.

## How it works

- Dots cover 5°S–27°N, 111–132°E and fade out past Philippine territory. The counts, the bar chart and the M6+ ripples use only the box 3.5–22°N, 115.6–128.5°E.
- Time runs at a steady pace and slows down around six major events, which get a caption card.
- M6+ quakes send out a ring that grows and fades over a second. M7+ quakes send two larger rings over about 1.7 seconds.
- The map shakes for about a third of a second at each major event and at the M7.6 quakes of 2010 and 2012, and more lightly at the other eruptions. Bigger quakes shake it harder. The text, chart and legend stay still.
- When Pinatubo, Mayon, Taal or Kanlaon erupts, its label gains a triangle, an orange ring and the eruption years (for example "Mayon 1993, 2018, 2023"). The label stays bright for a year and a half, then dims.
- The last 3.5 seconds hold a summary.
- Magnitude types are mixed across the decades (mb, Ms, Mw), so treat comparisons between early and recent quakes as close, not exact.

## Data

- Earthquakes: [USGS ComCat](https://earthquake.usgs.gov/fdsnws/event/1/) (public domain)
- Slab depth: [USGS Slab2](https://doi.org/10.5066/F7PV6JNV), Hayes et al. (2018), *Science* 362, 58–61 (public domain)
- Active faults: [GEM Global Active Faults Database](https://github.com/GEMScienceTools/gem-global-active-faults), Styron & Pagani (2020) (CC BY-SA 4.0)
- Plate boundaries: PB2002, Bird (2003), *Geochem. Geophys. Geosyst.* 4(3), via [fraxen/tectonicplates](https://github.com/fraxen/tectonicplates) (ODC-By)
- Tsunami runups: [NOAA NCEI Global Historical Tsunami Database](https://doi.org/10.7289/V5PN93H7)
- Terrain: [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (see their attribution list)
- Active volcanoes: PHIVOLCS list
