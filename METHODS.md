# AGIKS-Psi: Woonasquatucket River Greenway — methods and limits

PPLT-AGIKS lidar analysis, December 2026. Coordinates EPSG:6348 (NAD83(2011) / UTM zone 19N, metres); elevations NAVD88 (GEOID18) metres.

## What the package holds

- **3D model** (web page): 2022 lidar thinned for display (Manton–Riverside 545,335, Donigian 92,110, Westcott & Cricket 95,335, Leo Bouchard 39,053 points); zooming in loads every 2022 return not flagged as noise or withheld, in 64 m tiles (Manton–Riverside 4,692,315, Donigian 647,329, Westcott & Cricket 854,698, Leo Bouchard 405,479). Colour by land cover, aerial photo (NAIP 2023 on crowns, a ground photo below them: see "Ground under the trees"), ground relief (a multi-directional hillshade of a 0.5 m ground model, relief doubled), height, leaf type, condition or 2011–22 growth; hide points above a chosen height to see the ground; click a tree to isolate it. Scroll zooms toward the point under the pointer; zoomed in, the ground photo is draped on the 1 m ground model under the points. Street view walks that ground model at 1.65 m eye height through the same points, with a minimap and a link to Google Street View at the same spot. The model holds points only within about 10 m of each site outline, so at eye level the 3D world ends there; beyond it only the photo-draped ground continues. An inferred leaf-on foliage layer (below) can be shown over the measured points. Buildings can be shown as smoothed solids (below), and plantable space with candidate planting sites (below). Navigation follows ArcGIS Scene Viewer: drag pans the ground, right-drag rotates and tilts around the point under the pointer, the wheel zooms to the pointer. It picks on height grids (the 1 m ground model plus a 1 m canopy and roof surface), not on the point cloud.
- **Forest tables** (.xlsx): summary, parks and units, land cover, structure and condition, change 2011–2022, the 25 tallest trees per site, an inventory of all 2,515 trees ≥ 5 m, canopy goals by unit, and the 1,682 candidate planting sites.
- **GIS zips**, one per dataset: site boundaries; land cover; tree crowns; treetops; canopy change 2011–2022; canopy height and ground 2022; buildings and infrastructure; 3D models of the 25 tallest trees per site; canopy goals (existing and possible canopy); plantable space; candidate planting sites; ball fields and play areas; and, separately, the classified 2022 point cloud of each site. Each zip has a README with its files and fields.

## Sites

WRWC holds no land in fee in RIGIS's 2026 conservation-lands layer or Providence's 2025 tax roll, so the sites are Greenway places WRWC built and stewards on land others own. Every outline comes from public layers and is approximate.

| Site and unit | Outline |
|---|---|
| Manton Gateway | 35 m around its point in the Rhode Island SCORP 2024 recreation inventory, plus the spur path |
| Merino Park and Adventure Park | RIGIS conservation lands (Merino Park parcels) joined with the 2020 land-use recreation polygon |
| Riverside Park | RIGIS conservation lands (Trust for Public Land and City of Providence parcels) joined with the 2020 recreation polygon |
| Greenway path corridor | 20 m either side of the RIDOT off-road bike path between Manton Gateway and Riverside Park; the Dyerville/Buttonhole tract inside the loop is left out |
| Donigian Park | RIGIS conservation lands joined with the 2020 recreation polygon |
| Greenway path along the river | 20 m either side of the bike path south of Donigian Park |
| Westcott Park | RIGIS conservation lands (Octeau parcel) |
| Cricket Field | RIGIS 2020 recreation polygon plus 6 m |
| River reach between the parks | The 1:24,000 river line plus 18 m, between Westcott Park and Cricket Field |
| Leo Bouchard Center grounds | Drawn: within 135 m of 5 Waterview Drive, on the reservoir side of Waterview Drive, less ponds, other buildings and roads. No parcel boundary was available. |

## Data

| Epoch | Source | Season | Returns per m² | Use |
|---|---|---|---|---|
| 2022 (March) | USGS 3DEP RI_Statewide_D22, QL1 | leaf-off | 12.6–16.1 | ground, heights, trees, buildings, land cover |
| 2011 (spring) | USGS ARRA-LFTNE Rhode Island | leaf-off | 2.6–3.1 | change 2011–2022 |
| 2022 | USGS 1 m DEM from the same survey | — | — | check of the ground model |
| 2012–2025 | NAIP 4-band (2012, 2014, 2016, 2018, 2021, 2023, 2025) | summer | — | greenness, condition, bare vs paved, true colour |
| 2022 (April) | RIGIS 3-inch natural-colour aerial photo (RI_202204_RGB_3in_spf, URI EDC image service) | leaf-off | — | viewer only: ground colour under trees |
| 2020–2026 | RIGIS building footprints 2022, conservation lands 2026, land use 2020, lakes and ponds, rivers and streams, E-911 roads; RIDOT bike paths; SCORP 2024 | — | — | site outlines, buildings, water |

The 2022 survey has no building class (non-ground returns are all class 1), and its water class covers Stillwater Reservoir and the Greystone pond but not the narrow river through Providence. There is no leaf-on lidar for these sites.

## Processing

1. **Alignment.** The 2022 ground model matches the USGS 1 m DEM within 2 mm on median at every site (median absolute difference 4–6 mm). The 2011 lidar was fit to the 2022 ground on sloped terrain: shifts of 0.08–0.18 m horizontally and 0.02–0.09 m vertically, leaving 4–8 cm median absolute differences. Each NAIP year was shifted 0.4–4.3 m onto the lidar canopy.
2. **Buildings and other structures.** Returns inside RIGIS 2022 footprints, at or within 1.5 m of the roof, are building; flat, single-return clusters of 20 m² or more with no green in NAIP, which the footprints miss, were added. Railings, lights and signs within 3.5 m above bridge decks were taken out of the vegetation, and one-cell spikes (wires, poles) over open ground were removed from the canopy model.
3. **Heights.** Ground model at 1 m from 2022 ground returns; canopy height model at 0.5 m. A tree's height is its tallest 2022 return above the ground directly beneath that return; that return is the treetop. Where ground relief within 3 m of the treetop exceeds 2 m (river banks, walls, road and rail embankments: Manton–Riverside 466, Donigian 21, Westcott & Cricket 8, Leo Bouchard 6 trees), the height above the highest ground within 3 m is also given, and ranking uses it.
4. **Trees.** Marker-controlled watershed on the smoothed 0.5 m canopy model from local maxima ≥ 5 m; neighbouring tops were kept apart only where the canopy dips ≥ 2 m between them; crowns trimmed below 35% of tree height; segments under 2 m² that touched another crown were merged into it. A tree belongs to the site whose outline holds the centre of its crown top. Objects that are not trees were removed (Manton–Riverside 41, Donigian 8, Westcott & Cricket 3, Leo Bouchard 2): flat or single-return structures with no green, wires and high-based objects with little green, poles, clusters under 8 returns, and wires, lights and signs hanging over open ground (under 40 returns, most within 2 m of the top: Manton–Riverside 6, Donigian 1, Westcott & Cricket 1, Leo Bouchard 0), the last checked on point profiles and imagery. Narrow crowns (under 2.5 m) over 8 m tall that are barely green in any summer image are kept but flagged for a field check as a possible pole, snag or light (Manton–Riverside 6, Donigian 1, Westcott & Cricket 0, Leo Bouchard 0).
5. **Leaf type.** From leaf-off crown closure (first returns ≥ 2 m ÷ all first returns) and single-return share: evergreen where single-return share ≥ 0.08 and closure ≥ 0.75; deciduous where single-return share < 0.04 or closure < 0.70; mixed/uncertain between; unknown under 20 first returns. The thresholds come from Dutch Island crowns whose leaf type was clear from leaf-on vs leaf-off lidar. A two-group mixture model fit on these sites split deciduous crowns rather than finding the evergreens, so it was not used.
6. **Condition.** Each crown's median summer NDVI against the median of tall crowns (≥ 8 m) of the same leaf type at the same site in the same year. Dead/dying: 2023–25 NDVI ≥ 0.20 below that and down ≥ 0.10 since 2014–18; stressed/declining: ≥ 0.10 below and down ≥ 0.08. Crowns that read low in every year (paving, water or shade under them) and crowns under 10 m² are not assessed.
7. **Land cover (0.5 m).** Trees ≥ 5 m take their crown's class (deciduous, evergreen or dead/dying); buildings from step 2; water from the lidar water class, lidar gaps with a NAIP water signal, and RIGIS ponds; shrub/vine thicket 0.5–5 m and green; grass/herbaceous under 0.5 m and green; bare ground where not green and brownish in NAIP 2023 (soil, clay infields, dirt tracks); paved/hard surface where not green otherwise (asphalt, concrete, courts, artificial turf, bridge decks). "Green" uses the greenest of NAIP 2018, 2021, 2023 and 2025, so dry late-summer grass is not called bare. Ground under wires, lights and poles takes the class of its own surface.
8. **Change 2011–2022.** 2022 returns thinned at random to the 2011 density at each site (keeping Manton–Riverside 0.19, Donigian 0.21, Westcott & Cricket 0.18, Leo Bouchard 0.13); canopy maxima on 2 m cells for both years; gain or loss where height changed ≥ 2 m, single-cell patches dropped. Cells not green in NAIP 2012 (for 2011) or NAIP 2021/2023 (for 2022) count as open, so buildings and poles built or pulled down in between do not read as canopy change. Lost crowns: 2011 local maxima ≥ 5 m (≥ 3 supporting returns, green in 2012) with no 2022 canopy ≥ 2 m within about 2 m. Tree growth = 2022 treetop minus the 2011 maximum within 1.5 m, less the undershoot that thinning 2022 to 2011 density produces (median Manton–Riverside 0.47 m, Donigian 0.43 m, Westcott & Cricket 0.38 m, Leo Bouchard 0.55 m).
9. **3D tree models.** Crown envelopes of the 25 tallest trees at each site: 1 m height slices × 12 compass sectors, radius = 90th percentile of the tree's 2022 returns in each bin, gaps interpolated and lightly smoothed, closed at the crown base and the treetop. Stems are schematic (0.15 m radius, straight to the ground): stem diameter was not estimated. Envelope volume is a median 63% of the convex-hull volume in the tables (range 34%–133%; above 100% only on narrow crowns with few returns, where the smoothed envelope is wider than the hull).

## Buildings and infrastructure

The buildings and infrastructure GIS zip holds buildings, bridge decks, and pole, wire, light and sign objects, all measured from the 2022 returns and land cover used everywhere else here. They cover each site plus its 10 m margin. The viewer's "Buildings" switch draws the buildings as smoothed solids.

- **Buildings.** Building returns, as in Processing, with each building's land-cover cells as its outline, straightened to about 0.5 m. Wall returns within 1.5 m outside a building, unvegetated in summer and no higher than its roof, are counted with it. The roof is the highest return in each 0.5 m cell, outlier cells dropped, median-filtered over 2.5 m and snapped to planes fitted by RANSAC (up to six per building, slopes up to about 48°). It never strays more than 10 cm outside the local range of the filtered roof. Walls drop from the roof edge to the 1 m ground model, except where the building runs past the model's edge. Roof top, typical roof height and lowest roof edge are read off this smoothed roof, so chimneys, rooftop units and antennas are not counted.
- **Bridge decks.** Returns in the lidar's bridge-deck class (class 17), smoothed the same way with gentler slopes (up to about 19°). Lidar-only flat structures that touch a deck, or that have ground returns under at least 60% of their area (overpass pieces, open canopies), are counted as decks rather than buildings.
- **Poles, wires, lights and signs.** The objects 5 m and taller that the tree survey set aside as such, one point each.
- **In the viewer.** While "Buildings" is ticked, the returns that the smoothed buildings replace are hidden: Manton–Riverside 49,429 of 4,692,315 (1.1%); Donigian 20,257 of 647,329 (3.1%); Westcott & Cricket 2,418 of 854,698 (0.3%); Leo Bouchard 4,849 of 405,479 (1.2%). Decks, paving and small structures stay as measured points.
- **Counts.** Manton–Riverside 54 buildings (5 mostly in the site) and 15 decks; Donigian 18 buildings (3 mostly in the site) and 2 decks; Westcott & Cricket 7 buildings (1 mostly in the site) and 1 deck; Leo Bouchard 12 buildings (1 mostly in the site) and 0 decks.

Limits: outlines carry the land cover's errors, so a footprint that is out of date or offset carries through. A building cut at the model's edge is measured only in part. Deck heights above the ground use a ground model interpolated across the river, so they are approximate.

## Inferred leaf-on foliage (viewer only)

The 2022 lidar was flown leaf-off in March, so deciduous crowns appear as bare branches. For the 3D viewer only, synthetic foliage points fill them:

- **Where:** 0.5 m cells of deciduous, mixed/uncertain and unknown-type crowns (not evergreen, not dead/dying), inside the viewer's area, with canopy at least 2 m tall and summer NDVI of at least 0.15 in the greenest of NAIP 2021, 2023 and 2025. Shrub/vine thicket cells outside crowns are filled too, where NDVI is at least 0.12. About 99% of these crown cells are green in summer, so the photo trims little.
- **How many:** about 12 points per m² of crown footprint (half that for mixed/uncertain crowns; edge cells twice as many), and 6 per m² in thickets.
- **How high:** between the tree's crown base and the measured 2022 canopy top in that cell, most of them near the top (depth below the top drawn from a Beta(1.3, 2.6) share of crown depth). In crown-edge cells, 60% of points spread evenly down the full depth so crowns have sides. Thicket points spread from 0.2 m to the measured thicket top. No point sits above the measured canopy top.
- **How they look:** they take the same colouring as measured points (photo, land cover, tree attributes) and are shaded darker toward a crown's interior.
- **Counts:** Manton–Riverside 1,200,984, Donigian 173,200, Westcott & Cricket 252,188, Leo Bouchard 136,419; 1,762,791 in all.

These points are a picture of a plausible summer crown, not data. Leaf density, crown thickness and exact edges are assumed, not observed. There is no leaf-on lidar for these sites to check them against. They sit in their own files (`data/*_foliage/`) and enter no height, cover, inventory or change figure, and no GIS or point-cloud product.

## Ground under the trees (viewer only)

Draped on every return, a summer photo paints the canopy seen from above onto the ground beneath it, so street view under trees showed green crowns on the forest floor. In "Aerial photo" colouring the viewer now colours the ground model, and every return no higher than 2 m above ground or below its tree's estimated crown base (whichever is higher), from a ground photo per site (`data/*_ground_rgb.jpg`, the same 0.5 m grid as the NAIP image). Crowns, and the inferred foliage, keep NAIP 2023.

- **Under trees and shrubs** (2022 canopy model ≥ 1.5 m, edges feathered over about 1 m): the RIGIS spring 2022 3-inch natural-colour photo (RI_202204_RGB_3in_spf), flown leaf-off the spring of the lidar, fetched at 0.1 m. Each 0.5 m cell takes the mean of its brightest 10 of 25 pixels: the sunlit floor, without the long April tree shadows and most of the bare-branch overlay. That lifts the floor's brightness by 12–15% over a plain average (Manton–Riverside 15%, Donigian 14%, Westcott & Cricket 12%, Leo Bouchard 12%).
- **Under evergreens**, which hide the floor in April too: the colour is filled in from the visible deciduous floor nearby (Gaussian-weighted, σ 5 m, widened to 20 m where none is that close), 80% fill and 20% photo. This is an estimate, not a photo. It covers 6% of woody cover at Manton–Riverside, 14% at Donigian, 5% at Westcott & Cricket and 24% at Leo Bouchard.
- **In the open**: NAIP 2023 moved back onto the ground. Each NAIP year was shifted onto the lidar canopy (step 1), which puts its ground features 1.6–3.4 m off; the leaf-off photo matched the lidar's ground-return intensity with no shift at Manton–Riverside, Donigian and Westcott & Cricket (gradient correlation 0.29, 0.18, 0.37). NAIP was moved by its offset to the leaf-off photo: Manton–Riverside 2.0 m east and 2.0 m north, Donigian 0.5 m west and 1.5 m north, Westcott & Cricket 1.5 m east and 3.0 m north, Leo Bouchard 2.0 m west and 2.0 m north. At the first three sites that offset is exactly the reverse of NAIP's own offset from the lidar intensity. At Leo Bouchard the lidar match is weak (correlation 0.11, best within 0.5 m), so its NAIP offset rests on the photo pair alone.

Limits: it is an April floor of leaf litter, not the summer herb layer. Under dense leaf-off crowns (lidar first-return closure ≥ 0.85) the floor colour differs from that under open crowns (closure < 0.3) by at most 10 levels in brightness, in no consistent direction, so twigs and red maple flowers were not separated out. On open paving, which should read grey, the April photo runs slightly warm at every site (red 6 levels above green), while NAIP 2023 runs green at Manton–Riverside and Donigian (red 6–8 levels below green), so the floor can look a little pink beside the summer photo. It was left as flown. The photo leans tall objects away from its centre, so next to buildings the ground can carry a sliver of roof. Nothing measured uses this image: no table, figure or GIS file. The code is `analysis/wrwc_ground_photo.py`.

## Planting space and canopy goals

Where canopy is now, where it could be, and where a tree fits today, at 0.5 m within each site. The code is `analysis/wrwc_planting.py`.

**Ground classes.** The land cover keys grass, thicket, bare ground and paving to NAIP shifted onto the canopy (step 1), which leaves ground edges 1.6–3.4 m off. For planting, where a metre matters, these four classes were re-derived with the same rules (greenest of NAIP 2018, 2021, 2023 and 2025; brownish = bare). Each NAIP year was first moved onto the ground by its offset from the April 2022 leaf-off photo, which matches the lidar ground returns. Class areas barely change (Manton–Riverside grass 10.92 → 10.70 ha, paving 3.22 → 3.42 ha). Edges move: 10.5% of site cells change class at Manton–Riverside, 9.2% at Donigian, 6.3% at Westcott & Cricket and 2.5% at Leo Bouchard. The published land cover is unchanged.

**Existing and possible canopy**, as in an urban tree canopy (UTC) assessment:
- Existing canopy is tree crowns 5 m and taller, the canopy figure used everywhere else here.
- Possible canopy, vegetated, is grass, thicket and bare ground.
- Possible canopy, impervious, is paving other than roads.
- Not suitable is buildings, water and road surface: paving within 8 m of an E-911 street centreline, 14 m for larger road classes.

Possible canopy ignores use, so ball fields and lawns count. It is a ceiling, not a target.

**Ball fields and play areas** were drawn by hand from the 2023 photo laid on the ground, where goals, worn goalmouths, court markings or play equipment show:
- Merino Park: the playing fields and the courts.
- Riverside Park: a play area, plus what look like garden beds; the garden beds are tentative.
- Donigian Park: the soccer field, a mini-pitch, the playground and the basketball court.

Cricket Field showed no markings and is not drawn.

**Plantable space.** A 0.5 m cell can take a trunk when all of these hold:
- It is grass or thicket. Bare ground is left out: here it is mostly paths, infields, worn turf and play surfacing.
- It is outside the drawn fields (by 1 m) and play areas, courts and gardens (by 2 m).
- It is at least 3 m from buildings, 2 m from road surface, 2 m from existing crowns and 0.5 m from water.
- It is at least 1 m (small), 1.5 m (medium) or 2 m (large) from other paving.

The size that fits comes from the clear radius: the distance to the nearest building, existing crown, field or play area. Small needs 2.5 m or more, giving a crown about 6 m across when grown. Medium needs 4.5 m (about 10 m). Large needs 7 m (about 15 m). Crowns may grow out over paving and water. These thresholds are PPLT-AGIKS picks close to common siting practice, not a standard.

**Candidate planting sites** were placed greedily:
- Cells within 6 m of existing crowns or paving come first ("edge"), then open lawn and meadow.
- Within each setting, large trees go first, then medium, then small, the most open spots first.
- Trunks of the same size stand at least 12, 9 or 6 m apart; mixed sizes use the mean of the two.

**Toward a goal**, sites are taken in this order: river edge first (within 15 m of water), then path shade (within 6 m of paving), then the rest, larger trees first within each. That order is a PPLT-AGIKS pick; WRWC may rank differently. Each site's gain is the area its grown crown adds, overlap with existing canopy and with earlier sites removed. The viewer's goal box adds sites in that order until the target is met.

| | Manton–Riverside | Donigian | Westcott & Cricket | Leo Bouchard |
|---|---|---|---|---|
| Existing canopy (% of land) | 29.7 | 29.7 | 40.6 | 79.6 |
| Possible canopy at most (%) | 95.6 | 92.8 | 95.9 | 99.2 |
| Ball fields and play areas drawn (ha) | 2.19 | 0.69 | 0 | 0 |
| Room for a large / medium / small tree (ha) | 2.62 / 1.21 / 1.96 | 0.06 / 0.12 / 0.31 | 0.45 / 0.17 / 0.22 | 0.00 / 0.01 / 0.04 |
| Candidate sites, large · medium · small | 277 · 334 · 702 | 19 · 49 · 104 | 45 · 54 · 68 | 3 · 5 · 22 |
| Of which at edges of crowns or paving | 1,217 | 167 | 142 | 30 |
| Canopy when grown, edge sites only (%) | 62.9 | 53.7 | 74.5 | 86.3 |
| Canopy when grown, all sites (%) | 65.7 | 54.2 | 80.9 | 86.3 |

Limits: canopy when grown is canopy at maturity, decades out, before any losses; plant more than the count. Not mapped here:
- underground utilities (Dig Safe, 811);
- overhead wires (the lidar's thin returns over open ground were mostly crown-edge speckle, not wires);
- soils, drainage and compaction;
- sight lines;
- easements;
- the parks' own plans.

Thicket may be invasive and need a look before it is cleared. The drawn fields and play areas come from one summer photo and may be incomplete. Every site needs a visit before planting.

## Main results

- Tallest trees: Manton–Riverside #1 33.08 m, treetop 45.17 m NAVD88 (41.820271, -71.457411); Donigian #1 30.00 m, treetop 35.16 m NAVD88 (41.823147, -71.440003); Westcott & Cricket #1 27.71 m, treetop 62.88 m NAVD88 (41.869008, -71.494137); Leo Bouchard #1 29.00 m, treetop 97.39 m NAVD88 (41.898381, -71.539527).
- Trees ≥ 5 m: Manton–Riverside 1,837 (78/ha), Donigian 221 (61/ha), Westcott & Cricket 188 (70/ha), Leo Bouchard 269 (189/ha). Trees 20 m or taller: Manton–Riverside 695, Donigian 42, Westcott & Cricket 76, Leo Bouchard 177.
- Evergreens hold Manton–Riverside 5%, Donigian 15%, Westcott & Cricket 4%, Leo Bouchard 18% of crown area.
- Tree canopy (crowns ≥ 5 m) covers Manton–Riverside 29.7%, Donigian 29.7%, Westcott & Cricket 40.6%, Leo Bouchard 79.6% of land; buildings and paving cover Manton–Riverside 14%, Donigian 21%, Westcott & Cricket 6%, Leo Bouchard 2%.
- Woody cover ≥ 2 m (density-matched): Manton–Riverside 36.6% → 41.9% (loss 2.24 ha, gain 4.21 ha, 71 crowns ≥ 5 m gone), Donigian 40.1% → 40.1% (loss 0.38 ha, gain 0.71 ha, 30 crowns ≥ 5 m gone), Westcott & Cricket 51.1% → 48.3% (loss 0.32 ha, gain 0.38 ha, 13 crowns ≥ 5 m gone), Leo Bouchard 86.8% → 89.1% (loss 0.14 ha, gain 0.43 ha, 0 crowns ≥ 5 m gone).
- Median height growth 2011–2022: Manton–Riverside 1.05 m, Donigian 1.50 m, Westcott & Cricket 0.94 m, Leo Bouchard 1.37 m.
- Condition: dead/dying Manton–Riverside 11, Donigian 6, Westcott & Cricket 0, Leo Bouchard 1; stressed/declining Manton–Riverside 22, Donigian 5, Westcott & Cricket 3, Leo Bouchard 3.

## Accuracy and limits

- **No field validation.** Leaf type, condition and land cover are remote-sensing classes, not species or ground-checked condition.
- **Heights** are more likely slightly low than high: lidar can miss the very tip, more so in leaf-off deciduous crowns. QL1 ground is accurate to roughly a decimetre in the open; on banks and walls the ground reference is the main height error, which is why steep-ground trees carry a second height. On a steep bank a crown leaning over lower ground can read taller than the tree is from its base.
- **Ground under the tallest trees** is well sampled: within 2 m of the 25 tallest treetops per site there are a median Manton–Riverside 121, Donigian 100, Westcott & Cricket 131, Leo Bouchard 104 ground returns, and the ground model sits within 1.4–2.3 cm of them on median, 7 cm at most. A few tops at Donigian and Leo Bouchard have only 2–3 ground returns within 2 m, so the ground there is interpolated. Trees within a few tenths of a metre are effectively tied: #1 and #2 differ by Manton–Riverside 0.51 m, Donigian 0.32 m, Westcott & Cricket 1.23 m, Leo Bouchard 0.49 m.
- **Crowns** are automatic. Neighbours with touching crowns can be merged and one large crown with several leaders can be split; understory trees under taller canopy are not counted. At Merino Park the tallest Manton–Riverside tree and 2 of the next four have treetops within 6 m of it, so they may be leaders of one or two large trees rather than separate trees.
- **Leaf type** has no independent check here: there is no leaf-on lidar for these sites, and the thresholds are borrowed from Dutch Island. Mixed/uncertain: Manton–Riverside 55, Donigian 11, Westcott & Cricket 10, Leo Bouchard 31.
- **Land cover** has not been compared with an independent map. Leaf-off lidar sees deciduous shrubs poorly, so thicket is likely under-counted and grass over-counted. Paved/hard surface includes courts, artificial turf and bridge decks; dark roofs outside the RIGIS footprints that showed no flat lidar surface may sit in it too.
- **Condition** rests on summer NAIP, whose calibration differs by year; that is why each crown is compared with similar crowns in the same year. Not assessed: Manton–Riverside 337, Donigian 36, Westcott & Cricket 12, Leo Bouchard 33 crowns, of which Manton–Riverside 326, Donigian 30, Westcott & Cricket 11, Leo Bouchard 32 are under 10 m²; the rest overhang paving, water or deep shade.
- **Change** uses 2011 lidar at about 2.6–3.1 returns/m², so it works on 2 m cells and 2 m height steps; small or slow changes are not resolved. Canopy gain counts growth as well as new canopy.
- **Negative growth.** Of trees with a 2011 measurement, Manton–Riverside 10.8%, Donigian 8.7%, Westcott & Cricket 6.3%, Leo Bouchard 1.3% read more than 1 m lower in 2022. Every tree that dropped more than 2 m had taller canopy over the same crown in 2011, so read a negative value as canopy lost at that spot (a broken top, or a taller neighbour since gone), not a shrinking tree.
- **Site outlines** are approximate (see Sites). Parcel outlines from WRWC, the City of Providence and the Towns of North Providence, Johnston and Smithfield would sharpen every area figure; the Leo Bouchard outline most of all.

## Worth checking in the field

- The 7 flagged narrow objects (Manton–Riverside 6, Donigian 1, Westcott & Cricket 0, Leo Bouchard 0): pole, snag, light or tree.
- The cluster of tall tops at Merino Park: one tree with several leaders, or several trees.
- Trees flagged STEEP (Manton–Riverside 466, Donigian 21, Westcott & Cricket 8, Leo Bouchard 6): which ground reference is right.
- Dead/dying crowns (Manton–Riverside 11, Donigian 6, Westcott & Cricket 0, Leo Bouchard 1).
- Canopy loss 2011–2022 (gain/loss patches and lost crowns in the change zip), above all the 2.24 ha at Manton–Riverside, where 46 of the 71 lost crowns now stand in grass and 17 on paving.
- The Leo Bouchard outline.
