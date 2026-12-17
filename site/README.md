# 30 Day Map Challenge: the Philippines

Thirty live web maps of the Philippines, one for each [#30DayMapChallenge](https://30daymapchallenge.com/2026/) 2026 prompt, built with Claude Code. Each map starts from a shared globe centred on the Philippines.

## Run locally

```sh
cd site && python3 -m http.server 8000
```

Then open http://localhost:8000. No build step: plain HTML, CSS and JS, with MapLibre GL JS loaded from unpkg.

## Layout

- `index.html`: gallery page with the half-globe hero and a card per day.
- `globe.js`: the shared base map in three views, `globe`, `horizon` and `flat` (`createGlobe(element, { view })` returns `{ map, setView }`).
- `days.js`: the 30 prompts; set `live: true` and a `title` when a day's map is published.
- `days/00/`: the full-screen base map with the view switch. Each day is a copy of it in `days/NN/`, with `thumb.jpg` (4:3) for its card.
- `data/`: Natural Earth land (1:50m) and Philippines outline (1:10m), public domain.
- `fonts/`: Archivo (SIL Open Font License), subset to Latin.

## Add a day

1. `cp -r days/00 days/05` and add your layers after `createGlobe(...)` returns the map.
2. Save a 4:3 screenshot as `days/05/thumb.jpg`.
3. In `days.js`, mark day 5 `live: true` with a title.

## Deploy

Cloudflare Workers static assets, set in `wrangler.jsonc` at the repo root. Connected to this repo with build command empty, deploy command `npx wrangler deploy`, and preview (non-production branch) command `npx wrangler versions upload`. Every push to `main` deploys; other branches get a preview link.
