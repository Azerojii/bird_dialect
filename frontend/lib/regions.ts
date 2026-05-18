export interface RegionInfo {
  id: string;
  name: string;
  color: string;
  center: [number, number];
  bounds: [[number, number], [number, number]];
  description: string;
  habitat: string;
  funFact: string;
  range: string;
}

// Static fallback if API is unavailable
export const REGIONS_STATIC: RegionInfo[] = [
  {
    id: "san_francisco_bay",
    name: "San Francisco Bay",
    color: "#e41a1c",
    center: [37.75, -122.25],
    bounds: [
      [37.0, -123.0],
      [38.5, -121.5],
    ],
    description:
      "The San Francisco Bay dialect is one of the most studied sparrow dialects in North America. Birds here sing with a distinctive buzzy trill that differs sharply from neighboring populations.",
    habitat: "Coastal scrub, salt marshes, and chaparral surrounding the San Francisco Bay",
    funFact:
      "Young males learn their dialect within the first 50 days of life and can never fully acquire a new dialect after this critical period.",
    range: "San Francisco Bay Area, CA",
  },
  {
    id: "central_california_coast",
    name: "Central California Coast",
    color: "#377eb8",
    center: [35.75, -121.25],
    bounds: [
      [34.5, -122.5],
      [37.0, -120.0],
    ],
    description:
      "Stretching along the rugged Big Sur coastline, this dialect features a longer, more melodic introductory whistle. Isolation from the Santa Lucia Mountains has allowed unique song traditions to develop.",
    habitat: "Coastal sage scrub, maritime chaparral, and grassy headlands along Highway 1",
    funFact:
      "Recordings from the 1960s and today show the same song structure — cultural transmission has been nearly perfect across 60+ years.",
    range: "Central California Coast, CA",
  },
  {
    id: "pacific_northwest",
    name: "Pacific Northwest",
    color: "#4daf4a",
    center: [47.0, -122.5],
    bounds: [
      [45.0, -124.0],
      [49.0, -121.0],
    ],
    description:
      "Pacific Northwest birds breed at higher elevations, giving rise to a crisper, higher-pitched dialect. Dense forest creates an acoustic environment that shapes how songs propagate.",
    habitat: "Coniferous forest edges, alpine meadows, and coastal scrub from Oregon to British Columbia",
    funFact:
      "These migratory birds return to the exact same territory year after year, reinforcing the local dialect across multiple breeding seasons.",
    range: "Pacific Northwest (OR, WA, BC)",
  },
  {
    id: "southern_california",
    name: "Southern California",
    color: "#ff7f00",
    center: [33.5, -118.0],
    bounds: [
      [32.5, -120.0],
      [34.5, -116.0],
    ],
    description:
      "Southern California birds inhabit a fragmented mosaic of urban parks, chaparral, and coastal scrub. Their dialect is notably faster-paced and varies between urban and rural environments.",
    habitat: "Coastal sage scrub, urban parks, and chaparral from Los Angeles to San Diego",
    funFact:
      "Urban birds have shifted their song frequencies upward over recent decades — singing higher notes to be heard above city traffic noise.",
    range: "Southern California (LA to San Diego)",
  },
  {
    id: "rocky_mountain",
    name: "Rocky Mountain",
    color: "#984ea3",
    center: [41.0, -108.0],
    bounds: [
      [37.0, -112.0],
      [45.0, -104.0],
    ],
    description:
      "Rocky Mountain birds occupy high-elevation sagebrush and alpine zones. Thin mountain air transmits sound differently, producing longer inter-note intervals and more deliberate phrasing.",
    habitat: "Sagebrush steppe, subalpine meadows, and timberline habitat",
    funFact:
      "Some populations show dialect boundaries that precisely follow mountain ridgelines — natural sound barriers frozen in song.",
    range: "Rocky Mountains (CO, WY, UT, MT)",
  },
];

export function getRegionByName(name: string, regions: RegionInfo[]): RegionInfo | undefined {
  return regions.find((r) => r.name === name);
}

export function getRegionColor(name: string, regions: RegionInfo[]): string {
  return getRegionByName(name, regions)?.color ?? "#64748b";
}
