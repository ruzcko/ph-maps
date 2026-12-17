// The 30 prompts of #30DayMapChallenge 2026. Add `live: true` when a day's map is built.
export const days = [
  "Points", "Lines", "Polygons", "Clusters", "Senses: Sight", "Vintage", "10 minute map",
  "Utopia", "Urban-rural", "Prompting only", "Senses: Sound", "Power", "Interactions",
  "Borgesian map", "Inside out", "Collaborative map", "Light & dark", "NULL", "Senses: Smell",
  "Hexagons", "OpenStreetMap", "Projections", "Senses: Taste", "Network", "Is this a map?",
  "Water", "New tool", "Senses: Feeling", "Raster", "Pen & paper",
].map((prompt, i) => ({ day: i + 1, prompt, title: "", live: false }));
