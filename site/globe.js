// Shared base for every day's map, centred on the Philippines, in three views:
//   globe   - the whole globe
//   horizon - the globe rising from the bottom of the screen, the Philippines on its curve
//   flat    - a flat (Web Mercator) map of the Philippines
// Usage: const globe = createGlobe(element, { view: "horizon" }); globe.setView("flat");
// Switching views animates the camera, and morphs the globe into the flat map and back.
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
      projection: { type: "globe" },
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

  // All views share one map box, tall enough for the horizon view; the part
  // below the visible box is cut off by the parent's overflow: hidden.
  let layout;
  const measureLayout = () => {
    const w = box.clientWidth;
    const h = box.clientHeight;
    const radius = Math.min(w, Math.max(0.62 * w, 0.95 * h));
    const crest = Math.max(0.3 * h, below ? below.offsetTop + below.offsetHeight : 0);
    const centerY = crest + radius;
    const height = Math.ceil(Math.max(centerY + 80, h));
    layout = { w, h, radius, crest, centerY, height };
    container.style.height = `${height}px`;
    map.resize();
  };

  // Highest point of the drawn globe along the meridian through `lng`.
  const globeTop = (lng, fromLat) => {
    let top = Infinity;
    for (let l = fromLat; l <= 90; l += 1) top = Math.min(top, map.project([lng, l]).y);
    return top;
  };

  // Camera for the globe and horizon views. The camera has perspective, so jump
  // there, measure the drawn globe and nudge until it sits right. Needs the
  // globe projection; the caller restores the current camera afterwards.
  const measureGlobeView = (name) => {
    const { h, radius, crest, centerY, height } = layout;
    if (name === "horizon") {
      const padding = { top: Math.max(0, 2 * centerY - height), bottom: Math.max(0, height - 2 * centerY), left: 0, right: 0 };
      const phY = crest + 0.3 * h;
      let lat = PH[1] - 40;
      map.jumpTo({ center: [PH[0], lat], zoom: 2, padding });
      for (let i = 0; i < 8; i++) {
        map.setZoom(map.getZoom() + Math.log2(radius / (centerY - globeTop(PH[0], lat))));
        lat += ((phY - map.project(PH).y) / ((radius * Math.PI) / 180)) * 0.8;
        map.setCenter([PH[0], lat]);
      }
      return { center: [PH[0], lat], zoom: map.getZoom(), padding };
    }
    // Globe: about 80% of the shorter side, centred in the visible box.
    const padding = { top: 0, bottom: height - h, left: 0, right: 0 };
    const target = 0.4 * Math.min(layout.w, h);
    map.jumpTo({ center: [PH[0], 0], zoom: 1, padding });
    for (let i = 0; i < 4; i++) {
      const c = map.project([PH[0], 0]);
      map.setZoom(map.getZoom() + Math.log2(target / (c.y - globeTop(PH[0], 0))));
    }
    return { center: PH, zoom: map.getZoom(), padding };
  };

  // Flat: fit the Philippines in Web Mercator, worked out on paper (no measuring needed).
  const flatView = () => {
    const { w, h, height } = layout;
    const padding = { top: 72, bottom: height - h + 88, left: 24, right: 24 };
    const mx = (lng) => (lng + 180) / 360;
    const my = (lat) => (1 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / Math.PI) / 2;
    const [[w0, s0], [e0, n0]] = PH_BOUNDS;
    const dx = mx(e0) - mx(w0);
    const dy = my(s0) - my(n0);
    const zoom = Math.log2(Math.min((w - padding.left - padding.right) / dx, (h - 72 - 88) / dy) / 512);
    const cy = (my(s0) + my(n0)) / 2;
    const lat = (Math.atan(Math.sinh(Math.PI * (1 - 2 * cy))) * 180) / Math.PI;
    return { center: [(w0 + e0) / 2, lat], zoom, padding };
  };

  const GLOBE = { type: "globe" };
  const MERCATOR = { type: "mercator" };
  let cameras = {};

  // Work out the camera for every view at the current size.
  const measureAll = () => {
    measureLayout();
    const saved = { center: map.getCenter(), zoom: map.getZoom(), padding: map.getPadding() };
    const wasFlat = view === "flat";
    if (wasFlat) map.setProjection(GLOBE);
    cameras = { globe: measureGlobeView("globe"), horizon: measureGlobeView("horizon"), flat: flatView() };
    if (wasFlat) map.setProjection(MERCATOR);
    map.jumpTo(saved);
  };

  const applyControls = () => {
    // The horizon view keeps its framing, so zooming there would break it.
    if (view === "horizon") map.scrollZoom.disable();
    else map.scrollZoom.enable();
  };

  let anim = 0;
  const setView = (next, { animate = true } = {}) => {
    const from = view;
    view = next;
    applyControls();
    const cam = cameras[next];
    if (!cam) return; // not loaded yet: the load handler shows `view`
    if (!animate) {
      cancelAnimationFrame(anim);
      map.setProjection(next === "flat" ? MERCATOR : GLOBE);
      map.jumpTo(cam);
      return;
    }
    animateTo(cam, { morph: (from === "flat") !== (next === "flat") });
  };

  // One loop moves the camera and, between globe and flat, morphs the projection,
  // so the two stay in step.
  const inOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const backOut = (t) => 1 + 2.2 * Math.pow(t - 1, 3) + 1.2 * Math.pow(t - 1, 2); // overshoots a little
  const lerp = (a, b, k) => a + (b - a) * k;
  const animateTo = (cam, { morph = false, duration = 1400, ease = inOut } = {}) => {
    cancelAnimationFrame(anim);
    const c0 = map.getCenter();
    while (c0.lng - cam.center[0] > 180) c0.lng -= 360; // take the short way round
    while (cam.center[0] - c0.lng > 180) c0.lng += 360;
    const z0 = map.getZoom();
    const p0 = map.getPadding();
    const toFlat = view === "flat";
    const start = performance.now();
    const step = (now) => {
      const t = Math.min(1, Math.max(0, (now - start) / duration)); // a frame can be stamped before `start`
      const k = ease(t);
      if (morph && t < 1) {
        const m = Math.min(1, Math.max(0, toFlat ? k : 1 - k));
        map.setProjection({ type: ["vertical-perspective", "mercator", m] });
      } else if (morph) {
        map.setProjection(toFlat ? MERCATOR : GLOBE);
      }
      map.jumpTo({
        center: [lerp(c0.lng, cam.center[0], k), lerp(c0.lat, cam.center[1], k)],
        zoom: lerp(z0, cam.zoom, k),
        padding: Object.fromEntries(Object.keys(cam.padding).map((key) => [key, Math.max(0, lerp(p0[key], cam.padding[key], k))])),
      });
      if (t < 1) anim = requestAnimationFrame(step);
    };
    anim = requestAnimationFrame(step);
  };

  // Springy drag: let go after dragging the Philippines too far and it bounces back.
  // The horizon view always springs back, so its framing holds.
  const tooFar = () => {
    const c = map.getCenter();
    const home = cameras[view].center;
    if (view === "horizon") return true;
    if (view === "globe") return Math.hypot(c.lng - home[0], c.lat - home[1]) > 30;
    // Flat: spring back once the Philippines leaves the middle 70% of the screen.
    const { x, y } = map.project(home);
    const { w, h } = layout;
    return x < 0.15 * w || x > 0.85 * w || y < 0.15 * h || y > 0.85 * h;
  };
  let dragged = false;
  map.on("dragstart", () => {
    dragged = true;
    cancelAnimationFrame(anim);
  });
  map.on("moveend", () => {
    if (!dragged) return;
    dragged = false;
    if (!tooFar()) return;
    // Keep the zoom the reader chose, except in the horizon view.
    const home = cameras[view];
    animateTo(view === "horizon" ? home : { ...home, zoom: map.getZoom() }, { duration: 900, ease: backOut });
  });

  map.once("load", () => {
    measureAll();
    setView(view, { animate: false });
    new ResizeObserver(() => {
      measureAll();
      map.jumpTo(cameras[view]);
    }).observe(box);
  });

  matchMedia("(prefers-color-scheme: light)").addEventListener("change", () => {
    for (const [layer, props] of Object.entries(themePaint())) {
      for (const [prop, value] of Object.entries(props)) map.setPaintProperty(layer, prop, value);
    }
  });

  return { map, setView, get view() { return view; } };
}
