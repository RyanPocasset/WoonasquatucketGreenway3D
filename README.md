# AGIKS-Psi: Woonasquatucket River Greenway

A lidar model of four Greenway places stewarded by the Woonasquatucket River Watershed Council (WRWC) in Providence, North Providence, Johnston and Smithfield, Rhode Island. It covers land cover at 0.5 m, buildings and paving included, every tree 5 m and taller as its own crown, the tallest trees in 3D, and canopy change since 2011.

Produced by PPLT-AGIKS, Pocasset Pokanoket Land Trust, December 2026.

## Sites

| Site | Town | Area | What it takes in |
|---|---|---|---|
| Manton Gateway to Riverside Park | Providence | 23.76 ha | Manton Gateway, Merino Park and Adventure Park, Riverside Park, and the off-road Greenway path between them |
| Donigian Park | Providence | 3.75 ha | The park and the Greenway path along the river south of it |
| Westcott Park and Cricket Field | North Providence and Johnston | 3.53 ha | Westcott Park, Cricket Field and the river reach between them |
| Leo Bouchard Conservation Center | Smithfield | 1.43 ha | The wooded grounds between Stillwater Reservoir and Waterview Drive |

WRWC holds no land in fee in RIGIS's 2026 conservation-lands layer or Providence's 2025 tax roll, so these are the places it built and stewards on city, state, town and Trust for Public Land ground. The outlines come from public layers and are approximate; the Leo Bouchard outline was drawn, since no parcel boundary was available. `METHODS.md` says how each was made, and the site boundaries GIS package holds them.

## Viewing the model

The page loads its data with `fetch`, so serve the folder rather than opening `index.html` directly:

```
python3 -m http.server 8000
```

Then go to http://localhost:8000. Once published on GitHub Pages it runs from the repository root as it stands.

Pick a site and colour the points by land cover, aerial photo (2023 summer on the crowns, 2022 leaf-off below them), ground relief, height, leaf type, condition or 2011–22 growth. Zooming in loads the full 2022 point cloud around the view in 64 m tiles: 4.7 million points at Manton–Riverside, 0.65 million at Donigian, 0.85 million at Westcott & Cricket and 0.41 million at Leo Bouchard. To see the ground surface (banks, path grades, ball fields, embankments), colour by ground relief and set Show to ground only. Turn Site outline on to see the edges used for every number here. Click any tree to see its measurements or isolate it at full density.

The mouse works like ArcGIS Scene Viewer. Drag grabs the ground and pans; right-drag (or Ctrl-drag, for a one-button mouse or trackpad) rotates and tilts around the point under the pointer; the wheel zooms smoothly toward the pointer; double-click flies in. Arrow keys or W A S D pan, Q and E rotate, R and F tilt, + and − zoom. On a touch screen, one finger pans, two fingers pinch to zoom, twist to rotate and move together up or down to tilt. A box at the top left reads out what is under the pointer: ground elevation, canopy or roof height, land cover and, where it applies, the room for a tree. Zoomed in, an aerial photo is laid on the ground model under the points, so close views have no see-through gaps ("Photo ground up close" turns it off). Street view puts you on the ground at eye height (1.65 m): drag to look around, scroll to zoom, click the ground or use W A S D or the arrow keys to walk, and click a tree for its card; a minimap shows where you stand and which way you face. "See it from the ground" on a tree's card stands you beside that tree looking up at it. The Street view panel's link opens Google Street View at the same spot and heading, where Google has imagery.

"Leaf-on foliage (inferred)" fills deciduous crowns and shrub thickets with synthetic points, since the March 2022 lidar caught bare branches. It adds 1.76 million points, loads with full detail, and is not measurement: it feeds none of the tables, GIS files or figures here. Untick it to see only measured returns. METHODS.md says how it is built.

Under trees, the ground and everything below the crowns take their colour from the RIGIS April 2022 leaf-off photo, flown the spring of the lidar, so street view shows the forest floor rather than the summer canopy seen from above. Each 0.5 m cell keeps the sunlit floor between the April tree shadows and bare branches. Under evergreens, which hide the floor in April too, the colour is filled in from the nearest floor in view, so there it is an estimate. Crowns keep the 2023 summer photo, and open ground takes the 2023 photo laid back onto the ground. This colouring is for the viewer only.

"Buildings" in the tool bar draws each building as a smoothed solid made from the 2022 lidar, so buildings read apart from the vegetation: the roof snapped to fitted planes, walls down to the ground model. The raw returns a building replaces are hidden while it shows; untick it to see the measured points. Click a building for its roof heights and size. The model holds 91 buildings, 10 of them mostly inside the site outlines. The buildings and infrastructure GIS zip has their outlines and heights, with the bridge decks and the pole, wire, light and sign objects.

"Planting space" in the tool bar shows where a small, medium or large tree fits today: grass or thicket clear of buildings, roads, water, existing crowns, and the ball fields and play areas drawn from the 2023 photo. It also shows 1,682 candidate planting sites, each with its crown circle when grown; click one for its details or to stand there in street view. The side panel's "Planting and canopy goals" section gives existing and possible canopy for each park. Its goal box takes a target canopy for a park or the whole site and works out how many trees, of which sizes, the candidate sites need to reach it. River-edge sites go first, then path shade. "Show on map" highlights those trees.

| | Manton–Riverside | Donigian | Westcott & Cricket | Leo Bouchard |
|---|---|---|---|---|
| Tree canopy now (% of land) | 29.7 | 29.7 | 40.6 | 79.6 |
| Possible canopy at most (% of land) | 95.6 | 92.8 | 95.9 | 99.2 |
| Candidate planting sites (large · medium · small) | 277 · 334 · 702 | 19 · 49 · 104 | 45 · 54 · 68 | 3 · 5 · 22 |
| Canopy with every candidate site grown (% of land) | 65.7 | 54.2 | 80.9 | 86.3 |

Possible canopy is the urban tree canopy measure: all vegetated land and all paving except roads, whatever its use now. The candidate sites are what fits today. Every site needs a visit before planting: underground utilities (Dig Safe, 811), overhead wires, soils and the parks' own plans are not mapped here.

## Contents

| Path | What it is |
|---|---|
| `index.html`, `data/` | The 3D viewer (three.js) and its data: a thinned point cloud per site, the full 2022 point cloud (noise removed) in 64 m tiles under `data/*_tiles/`, tree records, the images that colour the points (NAIP 2023 for crowns; a ground photo per site, April 2022 leaf-off under trees and 2023 in the open; ground relief), a 1 m ground model per site for zooming and street view, the inferred leaf-on foliage under `data/*_foliage/`, the smoothed buildings in `data/*_built.png`, and a grid per site (`data/*_grid.png`) with canopy classes, plantable space and canopy and roof heights for picking and the readout. Binary arrays are packed into lossless PNGs. |
| `tables/WRWC_Greenway_forest_tables.xlsx` | Forest tables: summary, parks and units, land cover, structure and condition, change 2011–2022, tallest 25 per site, tree inventory, canopy goals by unit, candidate planting sites, methods. |
| `tables/Tree_inventory_2022.csv` | One row per tree ≥ 5 m (2,515 trees): heights above ground and NAVD88, crown size, leaf type, condition, field-check flag, growth, coordinates. |
| `METHODS.md` | Sources, processing steps, accuracy and limits. |
| `analysis/` | The working notebook in run order (outputs stripped; superseded and failed cells kept, as run), the helper module it loads, `wrwc_built.py`, the final buildings and infrastructure code in one file, `wrwc_ground_photo.py`, the viewer's ground photo, and `wrwc_planting.py`, the planting space and canopy goals. |
| `gis/` | GIS packages, one zip per dataset, each with a README: site boundaries, land cover, tree crowns, treetops, canopy change 2011–2022, canopy height and ground 2022, buildings and infrastructure (buildings, bridge decks, poles, wires, lights and signs), 3D models (OBJ) of the 25 tallest trees per site, canopy goals (existing and possible canopy, with a table by unit), plantable space, candidate planting sites, and ball fields and play areas. |

The classified 2022 point clouds (LAZ with TreeID, LandCover and height above ground; 42 MB for all four sites) are kept out of the repository and distributed separately.

## Headline numbers

| | Manton–Riverside | Donigian | Westcott & Cricket | Leo Bouchard |
|---|---|---|---|---|
| Site area | 23.76 ha (58.7 acres) | 3.75 ha (9.3 acres) | 3.53 ha (8.7 acres) | 1.43 ha (3.5 acres) |
| Land (water excluded) | 23.51 ha | 3.65 ha | 2.70 ha | 1.42 ha |
| Trees ≥ 5 m (2022) | 1,837 | 221 | 188 | 269 |
| Tallest tree | 33.08 m; treetop 45.17 m NAVD88 | 30.00 m; treetop 35.16 m NAVD88 | 27.71 m; treetop 62.88 m NAVD88 | 29.00 m; treetop 97.39 m NAVD88 |
| Tree canopy (crowns ≥ 5 m) | 29.7% of land | 29.7% of land | 40.6% of land | 79.6% of land |
| Woody cover ≥ 2 m, 2011 → 2022 | 36.6% → 41.9% | 40.1% → 40.1% | 51.1% → 48.3% | 86.8% → 89.1% |
| Canopy lost / gained since 2011 | 2.24 / 4.21 ha | 0.38 / 0.71 ha | 0.32 / 0.38 ha | 0.14 / 0.43 ha |
| Crowns ≥ 5 m gone since 2011 | 71 | 30 | 13 | 0 |
| Median tree height growth 2011–2022 | 1.05 m | 1.50 m | 0.94 m | 1.37 m |

Woody cover grew at Manton–Riverside and Leo Bouchard, held level at Donigian and fell at Westcott & Cricket. Of the 71 crowns gone at Manton–Riverside, 46 stand in grass now and 17 on paving.

## Data

- USGS 3DEP Rhode Island statewide lidar, QL1, March 2022 (leaf-off)
- USGS Rhode Island lidar, spring 2011 (leaf-off)
- USGS 1 m elevation model from the 2022 survey (check of the ground model)
- USDA NAIP 4-band imagery, 2012–2025, via Microsoft Planetary Computer
- RIGIS spring 2022 3-inch natural-colour aerial photo (leaf-off), via the URI Environmental Data Center image service (viewer ground colour only)
- RIGIS 2022 building footprints, 2026 conservation lands, 2020 land use, lakes and ponds, rivers and streams, E-911 road centrelines; RIDOT bike paths; Rhode Island SCORP 2024 recreation inventory

Coordinates are EPSG:6348 (NAD83(2011) / UTM zone 19N, metres). Elevations are NAVD88 (GEOID18) metres.

## License

All rights reserved; see `LICENSE`. The source lidar and imagery are public-domain US government data and remain available from their providers.
