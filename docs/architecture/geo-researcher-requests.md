# Needs from the Geo Researcher (Proposed; priority order)
| # | Deliverable | Format / location | Needed by |
|---|---|---|---|
| G1 | Anchor point (lat/lon, ±1 m) for ENU origin (proposed Mirpur 10 circle) and bbox for M2 1 km²; polygon of full first area (Mirpur 10/11, Pallabi, Agargaon) | `Data/geo/areas.geojson` | P0 |
| G2 | OSM extract for first area + **audit report** (completeness of roads, lanes, oneway, maxspeed, junction type, traffic signals, crossings, footways, buildings, `height`/`building:levels`, landuse, POIs) with gap list | `Data/geo/osm/*.geojson` + `docs/geo/osm-audit.md` | P0 |
| G3 | Provenance + licence manifest per dataset (source, date, licence e.g. ODbL, attribution text, allowed use in a commercial game) | `Data/geo/PROVENANCE.json` | P0 |
| G4 | Road facts missing from OSM: carriageway width, lane count, medians, flyovers/elevated expressway segments (Mirpur 10–Agargaon corridor), one-way patterns, roundabout geometry | `Data/geo/roads_survey.geojson` | P1 |
| G5 | Building heights/levels evidence, building typology per block (RCC mid-rise, tin-shed, slum, market), setbacks | `Data/geo/buildings_meta.json` | P1 |
| G6 | Pedestrian infrastructure: footpaths, footbridges, crossings, markets/street-vendor zones, bus stops/terminals, rickshaw stands | `Data/geo/pedestrian.geojson` | P2 |
| G7 | Traffic behaviour references: mode share (rickshaw, CNG, bus, private car, motorbike), peak hours, typical densities, signal timing where known | `docs/geo/traffic-behaviour.md` with citations | P2 |
| G8 | Landmarks list (Mirpur 10 circle, Agargaon govt offices, Pallabi, stadium, etc.) with reference-imagery licence status; say which are safe to depict | `docs/geo/landmarks.md` | P3 |
| G9 | Terrain/hydrology: elevation (DEM), canals/lakes/drainage, flood-prone zones | `Data/geo/terrain/` (GeoTIFF via LFS) | P3 |
| G10 | Signage/language/street-furniture references (Bangla/English signage, rickshaw art, utility poles) with usage rights | `docs/geo/street-style.md` | P4 |
Constraints: all geometry WGS84 GeoJSON; no copyrighted imagery committed; every feature keeps source id (`osm:way:<id>`).
