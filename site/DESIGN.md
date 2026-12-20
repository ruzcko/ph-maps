# Design

**Concept:** feels like the ISS passing over the Philippines at dusk.

The page opens on a half globe: a live 3D globe centred on the Philippines, cropped so its curve rises from the bottom of the screen like a horizon seen from orbit. Every day's map starts from the same base, so the series reads as one set.

## Views

The base map has three views, switched with a control at the bottom of the screen (thumb reach on phones) and kept in the URL (`#globe`, `#horizon`, `#flat`) so a link opens the same view:

- **Globe:** the whole globe, centred on the Philippines, filling about 80% of the shorter side.
- **Horizon:** the half globe from the gallery hero. Zoom is off here so the framing holds; drag still spins it.
- **Flat:** a flat Web Mercator map fitted to the Philippines, for maps that need detail or exact areas side by side.

## Motion

- **Switching views** moves the camera in one smooth 1.4 s ease (slow, fast, slow). Between Globe or Horizon and Flat, the globe unrolls into the flat map (and rolls back) in step with the camera, so it reads as one object changing shape rather than a cut.
- **Springy drag:** drag freely, but let go after pulling the Philippines too far away and the map bounces back to it with a small overshoot, like a spring. Too far means more than 30° off in Globe, outside the middle 70% of the screen in Flat, and any drag at all in Horizon, which always settles back to its framing. A short drag stays where it was left, and zoom is kept.

## Look

- **Background:** near-black space (`--bg`), with a faint blue glow where the globe sits. Dark keeps screen recordings punchy on phones.
- **One bright element:** the Philippines, and the title, in city-light amber (`--accent`). Everything else (other land, grid lines, labels) stays dim grey so the islands carry the page.
- **Sunlit arc:** the sun sits behind the globe at the upper right, fixed to the screen, so a thin arc of light runs along the top edge and leans right. Drawn by MapLibre's atmosphere layer; it marks the horizon.
- **Light theme:** a cool grey-white page (not cream), pale blue ocean, deep amber Philippines. It follows the device setting.

## Type

Archivo, self-hosted as a variable font. Headings use its widest setting (`font-stretch: 125%`) at weight 800, which gives the title a broad, horizon-like shape; body text uses normal width. Counts and day numbers use tabular figures so the digits line up.

## Tokens

All colours are CSS variables on `:root` in `style.css`, with a light override under `prefers-color-scheme: light`. The globe reads the same variables (`--globe-ocean`, `--globe-land`, `--globe-grid`, `--accent`) and repaints when the theme changes.

Contrast checked in both themes: body and muted text are at least 4.8:1 on every background they sit on, and the amber title is 9.8:1 (dark) and 4.7:1 (light).

## Components

- **Hero globe:** drag to spin, scroll passes through to the page. The framing is recomputed on resize, so the curve and the Philippines stay in place on any screen.
- **Base map** (`days/00/`): the three views, full-screen. Each day's map is a copy of this page plus its own layers. The gallery's "Explore" button opens it.
- **View switch:** a segmented control (a row of joined buttons where one is selected). The selected view is filled amber; the others are muted text.
- **Day cards:** a grid of 30, one per #30DayMapChallenge 2026 prompt. A finished day shows its thumbnail and links to its map; others show the day number, which is the card's content rather than a section label.
- Buttons are 8 px rounded rectangles with a 44 × 44 px minimum hit area. Icons are Tabler outline icons, inline SVG with `currentColor`.

## Copy

Plain and short: title, handle, live count, prompt names. No taglines or emoji.
