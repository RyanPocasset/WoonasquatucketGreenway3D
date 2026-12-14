"""Planting space and canopy goals for the AGIKS-Psi WRWC package: the final versions of the notebook's cells, gathered in one file.

Run it after exec(open("wrwclib.py").read()), with OUT set to the package folder. For each site, plant_site(site) returns:
  utc     0.5 m urban-tree-canopy classes: 1 existing canopy, 2 possible (vegetated), 3 possible (impervious), 4 not suitable
  plant   0.5 m plantable space: 1 small, 2 medium, 3 large tree; 0 none
  sites   candidate planting sites (row, col, size, zone), placed edges first, then open lawn and meadow
and goals(site, result) the per-unit table. The viewer's grid file and site lists, the GIS zips and the workbook sheets are written from these.

Ground classes (grass, thicket, bare ground, paving) are re-derived from the NAIP photos laid onto the ground: the land-cover layer uses them shifted
onto the canopy (METHODS step 1), which puts ground edges 1.6-3.4 m off. Offsets are rolls in 0.5 m cells (rows, cols), from gradient correlation of
each NAIP year (as used) against the RIGIS April 2022 leaf-off photo, which matches the lidar's ground-return intensity with no shift."""

import os, json
import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import shape, Polygon
from rasterio.features import rasterize
from rasterio.transform import from_origin

ROLL = {("manton_riverside", 2018): (0, 3), ("manton_riverside", 2021): (0, 3), ("manton_riverside", 2023): (-4, 4), ("manton_riverside", 2025): (1, 5),
        ("donigian", 2018): (1, -5), ("donigian", 2021): (0, 6), ("donigian", 2023): (-3, -1), ("donigian", 2025): (1, 8),
        ("greystone", 2018): (0, -3), ("greystone", 2021): (-1, -4), ("greystone", 2023): (-6, 3), ("greystone", 2025): (0, 0),
        ("leo", 2018): (-2, 2), ("leo", 2021): (2, 10), ("leo", 2023): (-4, -4), ("leo", 2025): (1, -7)}
# active recreation areas drawn from the ground-aligned 2023 photo: (name, kind, polygon in (col, row) of the site's 0.5 m grid)
REC = {"manton_riverside": [("Merino Park playing fields", "field", [(1440,1395),(1530,1405),(1545,1470),(1520,1620),(1515,1760),(1275,1760),(1265,1640),(1330,1560),(1380,1470)]),
                            ("Merino Park courts", "court", [(1705,1540),(1795,1540),(1795,1615),(1705,1615)]),
                            ("Riverside Park play area", "playground", [(2345,1680),(2410,1680),(2410,1740),(2345,1740)]),
                            ("Riverside Park garden beds (tentative)", "garden", [(2205,1590),(2275,1590),(2275,1645),(2205,1645)])],
       "donigian": [("Donigian Park soccer field", "field", [(308,168),(442,168),(442,300),(308,300)]),
                    ("Donigian Park mini-pitch", "court", [(312,115),(398,115),(398,165),(312,165)]),
                    ("Donigian Park playground", "playground", [(415,120),(465,120),(465,160),(415,160)]),
                    ("Donigian Park basketball court", "court", [(505,282),(562,282),(562,345),(505,345)])],
       "greystone": [], "leo": []}
VEC = {"manton_riverside": "prov", "donigian": "prov", "greystone": "grey", "leo": "leo"}
ROAD_W = {3: 8.0}; ROAD_W_DEFAULT = 14.0        # half-width of the road band around E-911 centrelines (roadclass 3 local streets)
SIZE = {3: dict(name="large", r_clear=7.0, pave=2.0, crown=7.5, spacing=12.0), 2: dict(name="medium", r_clear=4.5, pave=1.5, crown=5.0, spacing=9.0),
        1: dict(name="small", r_clear=2.5, pave=1.0, crown=3.0, spacing=6.0)}
SET = dict(building=3.0, road=2.0, water=0.5, crown=2.0, rec_field=1.0, rec_other=2.0)
EDGE_M, RIPARIAN_M = 6.0, 15.0


def to_ground(a, k): return ndi.shift(a, k, order=0, mode="nearest")
def tf(G): return from_origin(G["X0"], G["Y1"], 0.5, 0.5)
def rast(G, geoms):
    if not geoms: return np.zeros((G["ny05"], G["nx05"]), bool)
    return rasterize([(g, 1) for g in geoms], out_shape=(G["ny05"], G["nx05"]), transform=tf(G), fill=0, dtype="uint8") > 0
def dist(mask): return ndi.distance_transform_edt(~mask)*0.5 if mask.any() else np.full(mask.shape, 1e6)
def disk(rad):
    r = int(np.ceil(rad/0.5)); y, x = np.ogrid[-r:r+1, -r:r+1]; return (x*x + y*y)*0.25 <= rad*rad, r
def stamp(mask, rr, cc, rad):
    k, r = disk(rad); H, W = mask.shape; r0, r1, c0, c1 = max(0, rr-r), min(H, rr+r+1), max(0, cc-r), min(W, cc+r+1)
    mask[r0:r1, c0:c1] |= k[r0-(rr-r):r1-(rr-r), c0-(cc-r):c1-(cc-r)]


def ground_classes(s):
    """The final land-cover rules (greenest of four summers; brownish = bare) on the ground-aligned photos, for grass, thicket, bare and paved cells."""
    G = grid_of(s); L = np.load(os.path.join(C, f"layers_{s}.npz")); LC = np.load(os.path.join(C, f"landcover_{s}.npy")); ndv = np.load(os.path.join(C, f"ndvi_{s}.npz"))
    nmax = np.max(np.stack([to_ground(ndv[f"y{y}"].astype(np.float32), ROLL[(s, y)]) for y in (2018, 2021, 2023, 2025)]), 0)
    A = np.stack([to_ground(b, ROLL[(s, 2023)]) for b in np.load(os.path.join(C, f"naipA_{s}_2023.npy"))[:3].astype(np.float32)])
    Rr, Bb = A[0], A[2]; bright = A.mean(0); warm = (Rr - Bb > 15) & (bright > 70) & (bright < 215)
    LCg = LC.copy(); vh = L["CHM05"]; redo = G["proc05"] & np.isin(LC, [2, 3, 5, 6]) & ~L["BLD05"] & ~G["water05"]
    LCg[redo & (vh >= 0.5) & (nmax >= 0.1)] = 6; LCg[redo & (vh >= 0.5) & (nmax < 0.1)] = 3
    low = redo & (vh < 0.5); LCg[low & (nmax >= 0.15)] = 5
    nonveg = low & (nmax < 0.15); LCg[nonveg & warm] = 2; LCg[nonveg & ~warm] = 3
    return LCg


def plant_site(s):
    G = grid_of(s); L = np.load(os.path.join(C, f"layers_{s}.npz")); LC = np.load(os.path.join(C, f"landcover_{s}.npy")); LCg = ground_classes(s)
    V = json.load(open(os.path.join(C, f"vec_{VEC[s]}.json")))["roads"]["features"]
    road = rast(G, [shape(f["geometry"]).buffer(ROAD_W.get(f["properties"].get("roadclass"), ROAD_W_DEFAULT)) for f in V if f.get("geometry")]) & (LCg == 3)
    recg = [(n, k, Polygon([(G["X0"] + c*0.5, G["Y1"] - r*0.5) for c, r in pts])) for n, k, pts in REC[s]]
    recF = rast(G, [p for _, k, p in recg if k == "field"]); recO = rast(G, [p for _, k, p in recg if k != "field"])
    site, water = G["site05"], G["water05"] | (LC == 1)
    canopy = np.isin(LC, [7, 8, 9]); bld = (LC == 4) | L["BLD05"]; paved = LCg == 3
    utc = np.zeros(LC.shape, np.uint8)
    utc[site & np.isin(LCg, [2, 5, 6])] = 2; utc[site & paved & ~road] = 3; utc[site & (water | bld | road)] = 4; utc[site & canopy] = 1; utc[site & (utc == 0)] = 2
    d_bld, d_pave, d_road, d_wat, d_can = dist(bld), dist(paved), dist(road), dist(water), dist(canopy)
    base = site & np.isin(LCg, [5, 6]) & ~canopy & (d_bld >= SET["building"]) & (d_road >= SET["road"]) & (d_wat >= SET["water"]) & (d_can >= SET["crown"]) \
           & (dist(recF) >= SET["rec_field"]) & (dist(recO) >= SET["rec_other"])
    r_clear = np.minimum.reduce([d_bld, d_can, np.minimum(dist(recF), dist(recO))])
    plant = np.zeros(LC.shape, np.uint8)
    for k in (1, 2, 3): plant[base & (r_clear >= SIZE[k]["r_clear"]) & (d_pave >= SIZE[k]["pave"])] = k
    edge = (np.minimum(d_can, d_pave) <= EDGE_M) & (plant > 0)
    sites, blocked = [], {k: np.zeros(LC.shape, bool) for k in (1, 2, 3)}
    for zmask, zone in ((plant > 0) & edge, "edge"), ((plant > 0) & ~edge, "open"):
        for k in (3, 2, 1):
            rr, cc = np.nonzero(zmask & (plant >= k)); order = np.argsort(-r_clear[rr, cc], kind="stable")
            for i in order:
                r_, c_ = rr[i], cc[i]
                if blocked[k][r_, c_]: continue
                sites.append((int(r_), int(c_), k, zone))
                for k2 in (1, 2, 3): stamp(blocked[k2], r_, c_, (SIZE[k]["spacing"] + SIZE[k2]["spacing"])/2)
    return dict(LCg=LCg, utc=utc, plant=plant, edge=edge, recF=recF, recO=recO, road=road, rec_geoms=recg, r_clear=r_clear, sites=sites,
                canopy=canopy, water=water, d_wat=d_wat, d_pave=d_pave)


def rank_and_gain(s, R):
    """Order toward a goal (river edge, then path shade, then the rest; larger first; most open first) and the new canopy each site adds in that order."""
    G = grid_of(s); land = G["site05"] & ~R["water"]; U = G["unit05"]
    S = [dict(r=r_, c=c_, k=k, zone=z, unit=int(U[r_, c_]), grp=0 if R["d_wat"][r_, c_] <= RIPARIAN_M else 1 if R["d_pave"][r_, c_] <= EDGE_M else 2,
              clear=float(R["r_clear"][r_, c_])) for r_, c_, k, z in R["sites"]]
    order = sorted(range(len(S)), key=lambda i: (S[i]["grp"], -S[i]["k"], -S[i]["clear"]))
    def gains(idx, region):
        cur = R["canopy"] & region; out = {}
        for i in idx:
            m = np.zeros(region.shape, bool); stamp(m, S[i]["r"], S[i]["c"], SIZE[S[i]["k"]]["crown"]); out[i] = float((m & region & ~cur).sum())*0.25; cur |= m & region
        return out
    gS = gains(order, land); gU, pU = {}, {}
    for u in sorted({s_["unit"] for s_ in S}):
        idx = [i for i in order if S[i]["unit"] == u]; gU.update(gains(idx, land & (U == u))); pU.update({i: n + 1 for n, i in enumerate(idx)})
    for n, i in enumerate(order): S[i].update(prioS=n + 1, gainS=gS[i], prioU=pU.get(i, 0), gainU=gU.get(i, 0.0))
    return sorted(S, key=lambda x: x["prioS"])


def goals(s, R):
    """Per unit: land, existing and possible canopy, room for trees, candidate sites, canopy when grown (edge sites only, all sites)."""
    G = grid_of(s); site = G["site05"]; land_all = site & ~R["water"]; U = G["unit05"]
    fut = {"edge": R["canopy"].copy(), "all": R["canopy"].copy()}
    for r_, c_, k, z in R["sites"]:
        stamp(fut["all"], r_, c_, SIZE[k]["crown"])
        if z == "edge": stamp(fut["edge"], r_, c_, SIZE[k]["crown"])
    rows = []
    for ui, un in [(0, "Whole site")] + [(i + 1, n) for i, n in enumerate(G["units"])]:
        m = site if ui == 0 else site & (U == ui); lm = m & ~R["water"]
        if not lm.any(): continue
        ha = lambda a: round(float(a.sum())*0.25/1e4, 3); pct = lambda a: round(100*float(a.sum())/max(1, lm.sum()), 1)
        inu = [x for x in R["sites"] if m[x[0], x[1]]]; cnt = lambda k, z=None: sum(1 for x in inu if x[2] == k and (z is None or x[3] == z))
        rows.append(dict(unit=un, land_ha=ha(lm), canopy_pct=pct(R["canopy"] & lm), possible_veg_pct=pct((R["utc"] == 2) & lm), possible_imp_pct=pct((R["utc"] == 3) & lm),
                         unsuitable_pct=pct((R["utc"] == 4) & lm), rec_ha=ha((R["recF"] | R["recO"]) & lm),
                         plantable_ha={SIZE[k]["name"]: ha((R["plant"] == k) & lm) for k in (3, 2, 1)},
                         sites_all={SIZE[k]["name"]: cnt(k) for k in (3, 2, 1)}, sites_edge={SIZE[k]["name"]: cnt(k, "edge") for k in (3, 2, 1)},
                         canopy_mature_edge_pct=pct(fut["edge"] & lm), canopy_mature_all_pct=pct(fut["all"] & lm)))
    return rows
