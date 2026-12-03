# Needs from the Geo Researcher (Proposed; priority order; rev 2: M2 core reduced to 0.5 km × 0.5 km, streamed area ~1 km²)
| # | Deliverable | Format / location | Needed by |
|---|---|---|---|
| G1 | Anchor point (lat/lon, ±1 m) for ENU origin (proposed Mirpur 10 circle) and bboxes for the M2 dense core (0.5 km × 0.5 km) and the ~1 km² streamed area; polygon of full first area (Mirpur 10/11, Pallabi, Agargaon) | `data/geo/areas.geojson` | P0 |
| G2 | OSM extract for first area + **audit report** (completeness of roads, lanes, oneway, maxspeed, junction type, traffic signals, crossings, footways, buildings, `height`/`building:levels`, landuse, POIs) with gap list | `data/geo/osm/*.geojson` + `docs/geo/osm-audit.md` | P0 |
| G3 | Provenance + licence manifest per dataset (source, date, licence e.g. ODbL, attribution text, allowed use in a commercial game) | `data/geo/PROVENANCE.json` | P0 |
| G4 | Road facts missing from OSM: carriageway width, lane count, medians, flyovers/elevated expressway segments (Mirpur 10–Agargaon corridor), one-way patterns, roundabout geometry | `data/geo/roads_survey.geojson` | P1 |
| G5 | Building heights/levels evidence, building typology per block (RCC mid-rise, tin-shed, slum, market), setbacks | `data/geo/buildings_meta.json` | P1 |
| G6 | Pedestrian infrastructure: footpaths, footbridges, crossings, markets/street-vendor zones, bus stops/terminals, rickshaw stands | `data/geo/pedestrian.geojson` | P2 |
| G7 | Traffic behaviour references: mode share (rickshaw, CNG, bus, private car, motorbike), peak hours, typical densities, signal timing where known | `docs/geo/traffic-behaviour.md` with citations | P2 |
| G8 | Landmarks and real brands list (Mirpur 10 circle, Agargaon govt offices, Pallabi, stadium, shops/brands) — **real brands/landmarks are allowed (Owner)**; give accurate depiction notes and source/licence for reference imagery (no copied copyrighted imagery) | `docs/geo/landmarks.md` | P3 |
| G9 | Terrain/hydrology: elevation (DEM), canals/lakes/drainage, flood-prone zones | `data/geo/terrain/` (GeoTIFF kept outside git; manifest only) | P3 |
| G10 | Signage/language/street-furniture references (Bangla/English signage, rickshaw art, utility poles) with usage rights | `docs/geo/street-style.md` | P4 |
Constraints: all geometry WGS84 GeoJSON; ODbL accepted (record attribution text); keep committed data small (free LFS; ADR-004) — large rasters like DEM stay outside git with a checksummed manifest; no copyrighted imagery committed; every feature keeps source id (`osm:way:<id>`).
