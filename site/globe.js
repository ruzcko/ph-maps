// Shared base for every day's map, centred on the Philippines, in three views:
//   globe   - the whole globe
//   horizon - the globe rising from the bottom of the screen, the Philippines on its curve
//   flat    - a flat (Web Mercator) map of the Philippines
// Usage: const globe = createGlobe(element, { view: "horizon" }); globe.setView("flat");
// The element must sit inside a box with overflow: hidden (the horizon view is taller than it).
import * as maplibregl from "https://unpkg.com/maplibre-gl@6.22.0/dist/maplibre-gl.mjs";

export { maplibregl };
export const PH = [122, 12.5];

const base = new URL(".", import.meta.url);
const token = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function graticule(step = 15) {
  const lines = [];
  for (let lng = -180; lng < 180; lng += step) {
    lines.push(Array.from({ length: 37 }, (_, i) => [lng, -90 + i * 5]));
  }
  for (let lat = -75; lat <= 75; lat += step) {
    lines.push(Array.from({ length: 73 }, (_, i) => [-180 + i * 5, lat]));
  }
  return { type: "Feature", properties: {}, geometry: { type: "MultiLineString", coordinates: lines } };
}

function themePaint() {
  return {
    ocean: { "background-color": token("--globe-ocean") },
    grid: { "line-color": token("--globe-grid"), "line-width": 0.6 },
    land: { "fill-color": token("--globe-land") },
    ph: { "fill-color": token("--accent") },
    "ph-glow": { "line-color": token("--accent"), "line-width": 6, "line-blur": 6, "line-opacity": 0.45 },
  };
}

// Half view: the globe's top edge sits just under `above` (the title), the
// Philippines rides below it and the rest of the globe falls below the fold.
function frameHalf(map, box, above) {
  const w = box.clientWidth;
  const h = box.clientHeight;
  const radius = Math.min(w, Math.max(0.62 * w, 0.95 * h));
  const crest = Math.max(0.3 * h, above ? above.offsetTop + above.offsetHeight : 0);
  const phY = crest + 0.3 * h;
  const centerY = crest + radius;
  const height = Math.ceil(Math.max(centerY + 80, h));
  map.getContainer().style.height = `${height}px`;
  map.resize();
  let lat = PH[1] - 40;
  map.jumpTo({ center: [PH[0], lat], zoom: 2, padding: { top: Math.max(0, 2 * centerY - height), bottom: Math.max(0, height - 2 * centerY), left: 0, right: 0 } });
  // The camera has perspective, so find the drawn edge and the Philippines and nudge
  // zoom and latitude until both sit where we want them.
  for (let i = 0; i < 8; i++) {
    let edge = Infinity;
    for (let l = lat; l <= 90; l += 1) edge = Math.min(edge, map.project([PH[0], l]).y);
    map.setZoom(map.getZoom() + Math.log2(radius / (centerY - edge)));
    const y = map.project(PH).y;
    lat += ((phY - y) / ((radius * Math.PI) / 180)) * 0.8;
    map.setCenter([PH[0], lat]);
  }
}

export const VIEWS = ["globe", "horizon", "flat"];
const PH_BOUNDS = [[115.5, 4.2], [127.5, 21.4]];

export function createGlobe(container, { view = "globe", below } = {}) {
  const box = container.parentElement;
  const paint = themePaint();
  const map = new maplibregl.Map({
    container,
    attributionControl: false,
    renderWorldCopies: false,
    maxPitch: 0,
    style: {
      version: 8,
      projection: { type: view === "flat" ? "mercator" : "globe" },
      sources: {
        grid: { type: "geojson", data: graticule() },
        land: { type: "geojson", data: new URL("data/land.geojson", base).href },
        ph: { type: "geojson", data: new URL("data/ph.geojson", base).href },
      },
      sky: {
        "sky-color": token("--bg"),
        "horizon-color": token("--accent"),
        "fog-color": token("--globe-ocean"),
        "atmosphere-blend": 0.6,
      },
      // Sun behind the globe, upper right, fixed to the screen: a sunlit arc along the top edge.
      light: { anchor: "viewport", position: [1.15, 150, 30] },
      layers: [
        { id: "ocean", type: "background", paint: paint.ocean },
        { id: "grid", type: "line", source: "grid", paint: paint.grid },
        { id: "land", type: "fill", source: "land", paint: paint.land },
        { id: "ph-glow", type: "line", source: "ph", paint: paint["ph-glow"] },
        { id: "ph", type: "fill", source: "ph", paint: paint.ph },
      ],
    },
    center: PH,
    zoom: 2,
  });
  map.touchZoomRotate.disableRotation();

  const frame = () => {
    if (view === "horizon") return frameHalf(map, box, below);
    container.style.height = "100%";
    map.resize();
    const padding = { top: 0, bottom: 0, left: 0, right: 0 };
    map.setPadding(padding);
    if (view === "flat") {
      map.fitBounds(PH_BOUNDS, { padding: { top: 72, bottom: 88, left: 24, right: 24 }, animate: false });
    } else {
      // Fill about 80% of the shorter side with the globe. The camera has perspective,
      // so measure the drawn edge and correct the zoom a few times.
      const radius = 0.4 * Math.min(box.clientWidth, box.clientHeight);
      map.jumpTo({ center: [PH[0], 0], zoom: 1 });
      for (let i = 0; i < 4; i++) {
        const c = map.project([PH[0], 0]);
        let edge = Infinity;
        for (let l = 0; l <= 90; l += 1) edge = Math.min(edge, map.project([PH[0], l]).y);
        map.setZoom(map.getZoom() + Math.log2(radius / (c.y - edge)));
      }
      map.setCenter(PH);
    }
  };

  const setView = (next) => {
    view = next;
    map.setProjection({ type: view === "flat" ? "mercator" : "globe" });
    // The horizon view keeps its framing, so zooming there would break it.
    if (view === "horizon") map.scrollZoom.disable();
    else map.scrollZoom.enable();
    frame();
  };

  map.once("load", () => setView(view));
  new ResizeObserver(frame).observe(box);

  matchMedia("(prefers-color-scheme: light)").addEventListener("change", () => {
    for (const [layer, props] of Object.entries(themePaint())) {
      for (const [prop, value] of Object.entries(props)) map.setPaintProperty(layer, prop, value);
    }
  });

  return { map, setView, get view() { return view; } };
}
