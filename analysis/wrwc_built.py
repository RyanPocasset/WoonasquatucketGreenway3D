"""Smoothed buildings and infrastructure for the AGIKS-Psi WRWC viewer and GIS zip.

The final versions of the functions run in the notebook (the cells after the GIS export), gathered in one file.
Run it after exec(open("wrwclib.py").read()), with OUT set to the package folder. built_mesh_site(site) returns the
meshes, voxels, building and deck records, and the keys of the measured returns that each product replaces
(keys_h for every product, keys_hb for the buildings alone, which is what the viewer draws)."""

import os, json
import numpy as np, pandas as pd
from scipy import ndimage as ndi

K_ROOF, K_WALL, K_PAVE, K_DECK, K_FASC, K_UTIL, K_OTHER = 1, 2, 3, 4, 5, 6, 7   # kind codes in the built files

import math, time, io as _io, zlib

import rasterio.features as rf

from rasterio.transform import from_origin

from shapely.geometry import shape

from shapely import contains_xy, make_valid

from PIL import Image

Image.MAX_IMAGE_PIXELS = None

LIGHT = np.array([-0.5, 0.5, 0.70710678])

LIGHT /= np.linalg.norm(LIGHT)

LH = np.array([-0.70710678, 0.70710678])

NT_UTIL = ["pole or small object", "wire, light or sign at height", "wire or high-based structure", "wire"]

NT_STRUCT = ["flat or single-return structure"]

def flat_polys(g):
    if g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [p for q in getattr(g, "geoms", []) for p in flat_polys(q)]

def polys_of(mask_c, X0c, Y1c, simp):
    out = []
    for gj, val in rf.shapes(mask_c.astype(np.uint8), mask=mask_c, transform=from_origin(X0c, Y1c, 0.5, 0.5), connectivity=8):
        p = shape(gj)
        if simp: p = p.simplify(simp, preserve_topology=True)
        out += [q for q in flat_polys(make_valid(p)) if q.area > 0.2]
    return out

def orient(poly):
    co = np.asarray(poly.minimum_rotated_rectangle.exterior.coords); e = np.diff(co[:3], axis=0); L = np.hypot(e[:, 0], e[:, 1]); k = int(np.argmax(L))
    return math.atan2(e[k, 1], e[k, 0]), float(L.max()), float(L.min())

def lattice(poly, sp, th):
    c = poly.centroid; ct, st = math.cos(th), math.sin(th); co = np.asarray(poly.exterior.coords); dx, dy = co[:, 0]-c.x, co[:, 1]-c.y
    u = dx*ct + dy*st; w = -dx*st + dy*ct
    us = np.arange(math.floor(u.min()/sp)*sp + sp/2, u.max(), sp); ws = np.arange(math.floor(w.min()/sp)*sp + sp/2, w.max(), sp)
    U, Wm = np.meshgrid(us, ws); X = (c.x + U*ct - Wm*st).ravel(); Y = (c.y + U*st + Wm*ct).ravel(); k = contains_xy(poly, X, Y)
    if not k.any(): rp = poly.representative_point(); return np.array([rp.x]), np.array([rp.y])
    return X[k], Y[k]

def _lam(self, x, y):
    r2, c2, k = self._k(x, y); a = self.gx[r2, c2].copy(); b = -self.gy[r2, c2].copy()   # dz/dx, dz/dy (grid rows run south)
    m = k >= 0
    if m.any(): a[m] = self.P[k[m], 0]; b[m] = self.P[k[m], 1]
    n = np.stack([-a, -b, np.ones_like(a)], -1); n /= np.linalg.norm(n, axis=1, keepdims=True); return np.clip(n @ LIGHT, 0, 1)

def png_bytes(b, Wd=2048, level=9):
    n = len(b); px = -(-n // 3); H = -(-px // Wd)
    arr = np.zeros(H*Wd*3, np.uint8); arr[:n] = np.frombuffer(b, np.uint8)
    rgba = np.concatenate([arr.reshape(H, Wd, 3), np.full((H, Wd, 1), 255, np.uint8)], axis=2)
    bio = _io.BytesIO(); Image.fromarray(rgba, "RGBA").save(bio, format="PNG", compress_level=level); return bio.getvalue()

def unpng(path, nbytes):
    return np.asarray(Image.open(path).convert("RGBA"))[:, :, :3].reshape(-1)[:nbytes].copy()

def keys_of(buf, n):
    xq = np.frombuffer(buf[:2*n].tobytes(), np.uint16).astype(np.int64); yq = np.frombuffer(buf[2*n:4*n].tobytes(), np.uint16).astype(np.int64); zq = np.frombuffer(buf[4*n:6*n].tobytes(), np.uint16).astype(np.int64)
    return (xq << 32) | (yq << 16) | zq

def in_sorted(a, keys):
    p = np.searchsorted(a, keys); p = np.minimum(p, len(a)-1); return a[p] == keys if len(a) else np.zeros(len(keys), bool)

def quant(D, M):
    q, x0m, y0m = M["q"], M["x0"], M["y0"]
    xq = np.clip(np.round((D["x"]-x0m)/q), 0, 65535).astype(np.uint16); yq = np.clip(np.round((D["y"]-y0m)/q), 0, 65535).astype(np.uint16)
    zq = np.clip(np.round((D["z"]+5)/0.01), 0, 65535).astype(np.uint16); hq = np.clip(np.round(D["h"]/0.2), 0, 255).astype(np.uint8)
    S = M["tiles"]["S"]; tx = np.floor(xq*q/S).astype(np.int64); ty = np.floor(yq*q/S).astype(np.int64)
    return xq, yq, zq, hq, tx, ty

from scipy.spatial import Delaunay

import shapely

def tri_poly(poly, sp_int, sp_edge, th=None):
    """Triangulate a polygon (holes kept): densified rings plus an interior lattice, Delaunay, triangles kept if their centroid is inside."""
    ring_pts = []
    for ring in [poly.exterior, *poly.interiors]:
        co = np.asarray(ring.coords)[:-1]
        for a, b in zip(co, np.roll(co, -1, 0)):
            L = math.hypot(*(b-a)); n = max(1, int(math.ceil(L/sp_edge))); ring_pts.append(a + (b-a)*(np.arange(n)/n)[:, None])
    Bv = np.vstack(ring_pts)
    if th is None: th = orient(poly)[0]
    X, Y = lattice(poly, sp_int, th)
    if len(X): dd = shapely.distance(poly.boundary, shapely.points(X, Y)); X, Y = X[dd > 0.4*sp_int], Y[dd > 0.4*sp_int]
    V = np.vstack([Bv, np.c_[X, Y]]) if len(X) else Bv
    V = np.unique(np.round(V, 3), axis=0)
    if len(V) < 3: return V, np.zeros((0, 3), np.int64)
    T = Delaunay(V).simplices; cen = V[T].mean(1); T = T[contains_xy(poly, cen[:, 0], cen[:, 1])]
    return V, T

import shutil, shapefile, zipfile

from shapely.geometry.polygon import orient as shp_orient

from pyproj import CRS as PCRS

def ransac(x, y, z, tol, maxp, minfrac, minc, iters=256, seed=7, maxslope=1.8):
    rng = np.random.default_rng(seed); n = len(z); planes = []; rem = np.ones(n, bool)
    for _ in range(maxp):
        idx = np.nonzero(rem)[0]; need = max(minc, int(minfrac*n))
        if len(idx) < max(need, 3): break
        S_ = rng.choice(idx, (iters, 3)); A = np.stack([x[S_], y[S_], np.ones((iters, 3))], -1); ok = np.abs(np.linalg.det(A)) > 1e-6
        if not ok.any(): break
        cf = np.zeros((iters, 3)); cf[ok] = np.linalg.solve(A[ok], z[S_][ok][..., None])[..., 0]
        good = ok & (np.hypot(cf[:, 0], cf[:, 1]) <= maxslope)
        res = np.abs(cf[:, :1]*x[idx][None] + cf[:, 1:2]*y[idx][None] + cf[:, 2:3] - z[idx][None]); cnt = (res <= tol).sum(1); cnt[~good] = -1
        b = int(np.argmax(cnt))
        if cnt[b] < need: break
        inl = idx[res[b] <= tol]
        for _r in range(2):
            c2, *_ = np.linalg.lstsq(np.c_[x[inl], y[inl], np.ones(len(inl))], z[inl], rcond=None)
            inl = idx[np.abs(c2[0]*x[idx] + c2[1]*y[idx] + c2[2] - z[idx]) <= tol]
        if len(inl) < need or math.hypot(c2[0], c2[1]) > maxslope: break
        planes.append(c2); rem[inl] = False
    assign = np.full(n, -1, np.int16)
    if planes:
        P_ = np.array(planes); R = np.abs(P_[:, :1]*x[None] + P_[:, 1:2]*y[None] + P_[:, 2:3] - z[None]); kb = R.argmin(0)
        assign = np.where(R[kb, np.arange(n)] <= tol*1.75, kb, -1).astype(np.int16)
    return planes, assign

class Surf:
    """Smoothed surface on 0.5 m cells: 5x5 median of cell values, snapped to RANSAC planes where they fit, never outside the local 3x3 range."""
    def __init__(self, zcell, mask, X0c, Y1c, tol, maxp, minfrac=0.06, minc=12, maxslope=1.1):
        self.X0c, self.Y1c, self.mask = X0c, Y1c, mask
        zf = fillnan(np.where(mask & np.isfinite(zcell), zcell, np.nan)); self.zm = zm = ndi.median_filter(zf, size=5, mode="nearest")
        self.zlo = ndi.minimum_filter(zm, size=3, mode="nearest") - 0.1; self.zhi = ndi.maximum_filter(zm, size=3, mode="nearest") + 0.1
        rr, cc = np.nonzero(mask); xs = X0c + (cc+0.5)*0.5; ys = Y1c - (rr+0.5)*0.5; zs = zm[rr, cc]; self.xm, self.ym = xs.mean(), ys.mean()
        self.planes, assign = ransac(xs-self.xm, ys-self.ym, zs, tol, maxp, minfrac, minc, maxslope=maxslope)
        self.P = np.array(self.planes) if self.planes else np.zeros((0, 3))
        self.A = np.full(mask.shape, -1, np.int16); self.A[rr, cc] = assign
        self.nidx = ndi.distance_transform_edt(~mask, return_distances=False, return_indices=True)
        self.gy, self.gx = np.gradient(zm, 0.5)
        zfin = zs.copy(); a = assign >= 0
        if a.any(): zfin[a] = self.P[assign[a], 0]*(xs[a]-self.xm) + self.P[assign[a], 1]*(ys[a]-self.ym) + self.P[assign[a], 2]
        zfin = np.clip(zfin, self.zlo[rr, cc], self.zhi[rr, cc])
        self.cells = dict(rr=rr, cc=cc, x=xs, y=ys, z=zfin, assign=assign)
    def _k(self, x, y):
        r = np.clip(((self.Y1c-y)/0.5).astype(int), 0, self.mask.shape[0]-1); c = np.clip(((x-self.X0c)/0.5).astype(int), 0, self.mask.shape[1]-1)
        r2, c2 = self.nidx[0][r, c], self.nidx[1][r, c]; return r2, c2, self.A[r2, c2]
    def z(self, x, y):
        r2, c2, k = self._k(x, y); out = ndi.map_coordinates(self.zm, [(self.Y1c-y)/0.5-0.5, (x-self.X0c)/0.5-0.5], order=1, mode="nearest"); m = k >= 0
        if m.any(): out[m] = self.P[k[m], 0]*(x[m]-self.xm) + self.P[k[m], 1]*(y[m]-self.ym) + self.P[k[m], 2]
        return np.clip(out, self.zlo[r2, c2], self.zhi[r2, c2])

Surf.lam = _lam

import inspect, textwrap

_Surf_init = Surf.__init__

def _surf_init(self, zcell, mask, X0c, Y1c, tol, maxp, minfrac=0.06, minc=12, maxslope=1.1):
    zc = np.where(mask, zcell, np.nan); v = zc[np.isfinite(zc)]
    if len(v) >= 8:
        hi = np.percentile(v, 98) + 0.5          # a branch or antenna over a corner cell must not become roof
        zcell = np.where(np.isfinite(zcell) & (zcell > hi), np.nan, zcell)
    _Surf_init(self, zcell, mask, X0c, Y1c, tol, maxp, minfrac, minc, maxslope)

Surf.__init__ = _surf_init

def built_mesh_site(s):
    t0 = time.time(); G = grid_of(s); X0, Y1, nx05, ny05 = G["X0"], G["Y1"], G["nx05"], G["ny05"]
    M = json.load(open(os.path.join(OUT, "data", f"{s}_meta.json"))); x0m, y0m, q = M["x0"], M["y0"], M["q"]
    P = load_npz(f"D22_{s}.npz"); hag = np.load(os.path.join(C, f"hag22_{s}.npy")); tid = np.load(os.path.join(C, f"tid22_{s}.npy")).astype(np.int64)
    bld = np.load(os.path.join(C, f"bld22_{s}.npy")); fur = np.load(os.path.join(C, f"brgfurn22_{s}.npy"))
    LCr = np.load(os.path.join(C, f"landcover_{s}.npy")); L = np.load(os.path.join(C, f"layers_{s}.npz")); DTM = L["DTM1"].astype(np.float64)
    DECK, FP = L["DECK05"], L["FP05"]; ndv = np.load(os.path.join(C, f"ndvi_{s}.npz")); NDV = (ndv["y2023"] + ndv["y2025"])/2
    TR = pd.read_pickle(os.path.join(C, f"trees_raw_{s}.pkl")); F = pd.read_pickle(os.path.join(C, f"trees_final_{s}.pkl"))
    view, site, unit = G["view05"], G["site05"], G["unit05"]
    ix = np.clip(((P["x"]-X0)/0.5).astype(int), 0, nx05-1); iy = np.clip(((Y1-P["y"])/0.5).astype(int), 0, ny05-1)
    v = ~P["wh"] & ~np.isin(P["cls"], (7, 18)) & view[iy, ix]
    x, y, z = P["x"][v], P["y"][v], P["z"][v].astype(float); cls = P["cls"][v]; h = hag[v].astype(float); t = tid[v]; b_ = bld[v]; f_ = fur[v]; ix, iy = ix[v], iy[v]
    del P, hag, tid, bld, fur
    keep = np.zeros(max(int(t.max()), int(F.index.max()))+2, bool); keep[F.index.values] = True; tk = keep[t]
    util_ids = TR.index[TR.not_tree.isin(NT_UTIL)].values; struct_ids = TR.index[TR.not_tree.isin(NT_STRUCT)].values
    lcp = LCr[iy, ix]; gzf = lambda X, Y: bilin(DTM, X0, Y1, 1.0, X, Y)
    def vat(X, Y):
        r = np.floor((Y1-Y)/0.5).astype(int); c = np.floor((X-X0)/0.5).astype(int); ok = (r >= 0) & (r < ny05) & (c >= 0) & (c < nx05)
        o = np.zeros(len(X), bool); o[ok] = view[r[ok], c[ok]]; return o
    MV = {k: [] for k in ("x", "y", "z", "k", "sh", "h", "id")}; MT = []; nvert = [0]
    def addm(X, Y, Z, Tri, kind, sh, H, bid):
        n = len(X)
        if not n or not len(Tri): return
        MV["x"].append(np.asarray(X, float)); MV["y"].append(np.asarray(Y, float)); MV["z"].append(np.asarray(Z, float)); MV["k"].append(np.full(n, kind, np.uint8))
        MV["sh"].append(np.clip(np.round(np.broadcast_to(sh, (n,))*255), 0, 255).astype(np.uint8)); MV["h"].append(np.asarray(H, float)); MV["id"].append(np.full(n, bid, np.uint16))
        MT.append(np.asarray(Tri, np.int64) + nvert[0]); nvert[0] += n
    def wall_mesh(poly, zfun, sp, kind, bid, depth=None):
        for ring in [poly.exterior, *poly.interiors]:
            co = np.asarray(ring.coords)
            for (xa, ya), (xb, yb) in zip(co[:-1], co[1:]):
                Ls = math.hypot(xb-xa, yb-ya)
                if Ls < 0.05: continue
                ns = max(1, int(math.ceil(Ls/sp))); tt = np.arange(ns+1)/ns; qx = xa+(xb-xa)*tt; qy = ya+(yb-ya)*tt
                nx_, ny_ = (yb-ya)/Ls, -(xb-xa)/Ls
                if contains_xy(poly, (xa+xb)/2 + 0.25*nx_, (ya+yb)/2 + 0.25*ny_): nx_, ny_ = -nx_, -ny_
                ok = vat(qx + 0.4*nx_, qy + 0.4*ny_)
                top = zfun(qx - 0.2*nx_, qy - 0.2*ny_); gz = gzf(qx + 0.4*nx_, qy + 0.4*ny_); bot = gz if depth is None else np.maximum(top - depth, gz + 0.05)
                ok &= (top - bot) > 0.25; seg = ok[:-1] & ok[1:]
                if not seg.any(): continue
                m = ns + 1; Xv = np.r_[qx, qx]; Yv = np.r_[qy, qy]; Zv = np.r_[bot, top]; Hv = np.r_[bot - gz, top - gz]
                j = np.nonzero(seg)[0]; Tri = np.r_[np.c_[j, j+1, m+j+1], np.c_[j, m+j+1, m+j]]
                addm(Xv, Yv, Zv, Tri, kind, 0.5 + 0.3*((nx_*LH[0] + ny_*LH[1]) + 1)/2, np.maximum(Hv, 0), bid)
    def ctr_ll(polys):
        A_ = sum(p.area for p in polys); cxw = sum(p.centroid.x*p.area for p in polys)/A_; cyw = sum(p.centroid.y*p.area for p in polys)/A_
        g = M["geo"]; xr, yr = cxw-x0m, cyw-y0m
        return cxw, cyw, round(g["lat"][0]+g["lat"][1]*xr+g["lat"][2]*yr, 6), round(g["lon"][0]+g["lon"][1]*xr+g["lon"][2]*yr, 6)
    gis = {"bld": [], "deck": [], "obj": []}
    # ---------- buildings
    B = (LCr == 4) & view; lb, nb = ndi.label(B, np.ones((3, 3), bool))
    bpt = b_ | ((lcp == 4) & (cls == 1) & ~tk)
    Zb = grid_reduce(x[bpt], y[bpt], z[bpt], X0, Y1, 0.5, nx05, ny05, "max")
    # lidar-only flat 'buildings' touching a bridge deck are parts of the bridge (sidewalks, approaches): treat them as deck
    Ddil = ndi.binary_dilation(DECK & view, iterations=4); labs = np.arange(1, nb+1)
    FPs = ndi.mean(FP, lb, labs) if nb else np.zeros(0); tch = ndi.maximum(Ddil, lb, labs) if nb else np.zeros(0)
    gnd05 = grid_reduce(x[np.isin(cls, (2, 20))], y[np.isin(cls, (2, 20))], z[np.isin(cls, (2, 20))], X0, Y1, 0.5, nx05, ny05, "count") > 0
    gfr = ndi.mean(gnd05, lb, labs) if nb else np.zeros(0)
    # ... and so are lidar-only flat structures with ground returns under most of them (overpass pieces, open canopies)
    decklike = set(int(k) for k in labs[(FPs < 0.5) & ((tch > 0) | (gfr >= 0.6))]) if nb else set()
    recs, tiny_lab, solid_lab, bid = [], [], [], 0
    for k, sl in enumerate(ndi.find_objects(lb), 1):
        if sl is None or k in decklike: continue
        r0, r1 = max(sl[0].start-4, 0), min(sl[0].stop+4, ny05); c0, c1 = max(sl[1].start-4, 0), min(sl[1].stop+4, nx05)
        mc = lb[r0:r1, c0:c1] == k; zc = Zb[r0:r1, c0:c1]
        if mc.sum()*0.25 < 3 or np.isfinite(zc[mc]).sum() < 4: tiny_lab.append(k); continue
        X0c, Y1c = X0 + c0*0.5, Y1 - r0*0.5
        S_ = Surf(zc, mc, X0c, Y1c, tol=0.2, maxp=6, maxslope=1.1); cz = S_.cells; gcell = gzf(cz["x"], cz["y"]); hcell = cz["z"] - gcell
        if np.median(hcell) < 1.0: tiny_lab.append(k); continue
        polys = polys_of(mc, X0c, Y1c, 0.5)
        if not polys: tiny_lab.append(k); continue
        solid_lab.append(k); bid += 1; zfun = lambda X, Y, S_=S_: np.maximum(S_.z(X, Y), gzf(X, Y) + 0.5)
        for pg in polys:
            V, Tri = tri_poly(pg, 0.5, 0.5); Z = zfun(V[:, 0], V[:, 1])
            addm(V[:, 0], V[:, 1], Z, Tri, K_ROOF, 0.6 + 0.4*S_.lam(V[:, 0], V[:, 1]), Z - gzf(V[:, 0], V[:, 1]), bid)
            wall_mesh(pg, zfun, 0.5, K_WALL, bid)
        bnd = (mc & ~ndi.binary_erosion(mc))[cz["rr"], cz["cc"]]; asg = cz["assign"]; nP = len(S_.planes)
        shares = np.array([(asg == j).mean() for j in range(nP)]); slopes = np.degrees(np.arctan(np.hypot(S_.P[:, 0], S_.P[:, 1]))) if nP else np.array([])
        big = shares >= 0.15; cover = (asg >= 0).mean()
        roof = ("flat" if cover >= 0.6 and big.any() and (slopes[big] < 5).all() else "pitched" if cover >= 0.6 and big.any() and (slopes[big] >= 8).all() else "mixed")
        sc = site[r0:r1, c0:c1][mc]; uc = unit[r0:r1, c0:c1][mc & site[r0:r1, c0:c1]]; uu = int(np.bincount(uc).argmax()) if len(uc) and np.bincount(uc).max() > 0 else 0
        cxw, cyw, la, lo = ctr_ll(polys)
        rec = dict(id=bid, x=round(cxw-x0m, 2), y=round(cyw-y0m, 2), area=round(sum(p.area for p in polys), 1), hmax=round(float(hcell.max()), 2), hmed=round(float(np.median(hcell)), 2),
            eave=round(float(np.percentile(hcell[bnd], 10)) if bnd.any() else float(np.percentile(hcell, 10)), 2), top=round(float(cz["z"].max()), 2), gnd=round(float(np.median(gcell)), 2),
            roof=roof, planes=nP, insite=round(float(sc.mean()), 2), unit=uu, cut=bool((ndi.binary_dilation(mc) & ~view[r0:r1, c0:c1]).any()),
            src="RIGIS 2022 footprint" if FP[r0:r1, c0:c1][mc].mean() >= 0.5 else "lidar only", lat=la, lon=lo)
        recs.append(rec); gis["bld"].append((shapely.unary_union(polys), rec))
    tiny = np.isin(lb, tiny_lab); SBd = ndi.binary_dilation(np.isin(lb, solid_lab), iterations=3)
    tpts = bpt & (~B[iy, ix] | tiny[iy, ix]) & ~SBd[iy, ix]
    zr7 = ndi.maximum_filter(np.nan_to_num(Zb, nan=-99.0), size=7)
    wallret = SBd[iy, ix] & ~B[iy, ix] & (cls == 1) & ~tk & (h >= 0.3) & (NDV[iy, ix] < 0.3) & (z <= zr7[iy, ix] + 0.5) & ~bpt
    bpt = bpt | wallret
    # ---------- bridge decks
    dk = cls == 17; DL = np.isin(lb, list(decklike)); Dm = (DECK & view) | DL; ld, ndk = ndi.label(Dm, np.ones((3, 3), bool)); Zd = grid_reduce(x[dk], y[dk], z[dk], X0, Y1, 0.5, nx05, ny05, "mean")
    Zd = np.where(np.isfinite(Zd), Zd, np.where(DL, Zb, np.nan))
    brecs, done_deck, gid = [], np.zeros_like(Dm), 0
    for k, sl in enumerate(ndi.find_objects(ld), 1):
        if sl is None: continue
        r0, r1 = max(sl[0].start-4, 0), min(sl[0].stop+4, ny05); c0, c1 = max(sl[1].start-4, 0), min(sl[1].stop+4, nx05)
        mc = ld[r0:r1, c0:c1] == k; zc = Zd[r0:r1, c0:c1]
        if mc.sum()*0.25 < 4 or np.isfinite(zc[mc]).sum() < 4: continue
        X0c, Y1c = X0 + c0*0.5, Y1 - r0*0.5
        S_ = Surf(zc, mc, X0c, Y1c, tol=0.15, maxp=3, minfrac=0.15, maxslope=0.35); polys = polys_of(mc, X0c, Y1c, 0.5)
        if not polys: continue
        gid += 1; bidd = 10000 + gid; done_deck[r0:r1, c0:c1] |= mc
        for pg in polys:
            V, Tri = tri_poly(pg, 0.5, 0.5); Z = S_.z(V[:, 0], V[:, 1])
            addm(V[:, 0], V[:, 1], Z, Tri, K_DECK, 0.7 + 0.3*S_.lam(V[:, 0], V[:, 1]), Z - gzf(V[:, 0], V[:, 1]), bidd)
            wall_mesh(pg, S_.z, 0.5, K_FASC, bidd, depth=0.9)
        cz = S_.cells; clr = cz["z"] - gzf(cz["x"], cz["y"]); big_ = max(polys, key=lambda p: p.area); _, Lm, Wm = orient(big_)
        cxw, cyw, la, lo = ctr_ll(polys); uc = unit[r0:r1, c0:c1][mc & site[r0:r1, c0:c1]]
        rec = dict(id=bidd, x=round(cxw-x0m, 2), y=round(cyw-y0m, 2), area=round(sum(p.area for p in polys), 1), len=round(Lm, 1), wid=round(Wm, 1),
            elev=round(float(np.median(cz["z"])), 2), clear=round(float(np.median(clr)), 2), insite=round(float(site[r0:r1, c0:c1][mc].mean()), 2),
            src="lidar bridge-deck class" if (DECK[r0:r1, c0:c1] & mc).sum() >= 0.3*mc.sum() else "flat structure over open ground",
            unit=int(np.bincount(uc).argmax()) if len(uc) else 0, cut=bool((ndi.binary_dilation(mc) & ~view[r0:r1, c0:c1]).any()), lat=la, lon=lo)
        brecs.append(rec); gis["deck"].append((shapely.unary_union(polys), rec))
    dk_hide = dk & ndi.binary_dilation(done_deck, iterations=1)[iy, ix]
    Zdmax = ndi.maximum_filter(np.nan_to_num(Zd, nan=-99.0), size=3)
    on_deck = ndi.binary_dilation(done_deck, iterations=1)[iy, ix] & (cls == 1) & ~tk & ~f_ & ~bpt & (NDV[iy, ix] < 0.25) & (z >= Zdmax[iy, ix] - 0.5)
    # ---------- paved and hard surfaces: outlines straightened (0.3 m), draped on the ground model
    deckD = ndi.binary_dilation(Dm, iterations=1); Pm = (LCr == 3) & view & ~deckD & ~B
    lp, _ = ndi.label(Pm); szp = np.bincount(lp.ravel()); sm = szp < 8; sm[0] = False; Pm &= ~sm[lp]
    gy1, gx1 = np.gradient(DTM, 1.0)
    for gj, val in rf.shapes(Pm.astype(np.uint8), mask=Pm, transform=from_origin(X0, Y1, 0.5, 0.5), connectivity=4):
        for pg in flat_polys(make_valid(shape(gj).simplify(0.45, preserve_topology=True))):
            if pg.area < 1.0: continue
            V, Tri = tri_poly(pg, 1.0, 0.6, th=0.0)
            if not len(Tri): continue
            XX, YY = V[:, 0], V[:, 1]
            a = ndi.map_coordinates(gx1, [(Y1-YY)-0.5, (XX-X0)-0.5], order=1, mode="nearest"); bb = -ndi.map_coordinates(gy1, [(Y1-YY)-0.5, (XX-X0)-0.5], order=1, mode="nearest")
            nrm = np.stack([-a, -bb, np.ones_like(a)], -1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); lam = np.clip(nrm @ LIGHT, 0, 1)
            addm(XX, YY, gzf(XX, YY) + 0.04, Tri, K_PAVE, np.clip(0.92 + 0.5*(lam - 0.7071), 0.6, 1.0), np.full(len(XX), 0.04), 0)
    pav = Pm[iy, ix]
    pav_ret = pav & (np.isin(cls, (2, 20)) | (h < 0.3)) & ~dk & ~bpt
    obj_pav = pav & (cls == 1) & (h >= 0.3) & ~tk & ~bpt & ~f_ & (NDV[iy, ix] < 0.25)
    useg = np.isin(t, util_ids) & (cls == 1) & ~bpt & ~dk; sseg = np.isin(t, struct_ids) & (cls == 1) & ~bpt & ~dk & ~useg
    # ---------- poles, wires, lights, signs; railings, vehicles and small structures: snapped to a 0.2 m voxel lattice
    VX = {k: [] for k in ("x", "y", "z", "k", "sh", "h", "id")}
    util_src = useg | (obj_pav & (h >= 4.0)); oth_src = ((obj_pav & (h < 4.0)) | sseg | f_ | tpts | on_deck) & ~util_src; vs = 0.2
    for src_, kind, shv in ((util_src, K_UTIL, 1.0), (oth_src, K_OTHER, 0.92)):
        if not src_.any(): continue
        a1 = np.floor((x[src_]-X0)/vs).astype(np.int64); a2 = np.floor((Y1-y[src_])/vs).astype(np.int64); a3 = np.floor((z[src_]+20)/vs).astype(np.int64)
        key = (a1 << 42) | (a2 << 21) | a3; u, inv = np.unique(key, return_inverse=True); hm = np.bincount(inv, h[src_])/np.bincount(inv); n = len(u)
        u1, u2, u3 = u >> 42, (u >> 21) & ((1 << 21)-1), u & ((1 << 21)-1)
        VX["x"].append(X0 + (u1+0.5)*vs); VX["y"].append(Y1 - (u2+0.5)*vs); VX["z"].append((u3+0.5)*vs - 20); VX["k"].append(np.full(n, kind, np.uint8))
        VX["sh"].append(np.full(n, int(round(shv*255)), np.uint8)); VX["h"].append(hm); VX["id"].append(np.zeros(n, np.uint16))
    # utility objects for GIS: one point per not-tree segment in view
    for sid in np.unique(t[useg]):
        m = useg & (t == sid); gis["obj"].append(dict(x=float(np.median(x[m])), y=float(np.median(y[m])), kind=str(TR.not_tree.get(sid, "")), top=float(z[m].max()), h=float(h[m].max()), n=int(m.sum()),
                                                     insite=bool(site[iy[m], ix[m]].mean() >= 0.5)))
    hidden = bpt | dk_hide | f_ | pav_ret | obj_pav | useg | sseg | on_deck
    cat = lambda D: {k: (np.concatenate(D[k]) if D[k] else np.zeros(0)) for k in D}
    MVc, VXc = cat(MV), cat(VX); TRI = np.concatenate(MT) if MT else np.zeros((0, 3), np.int64)
    info = dict(n_view=len(x), hidden=int(hidden.sum()), verts=len(MVc["x"]), tris=len(TRI), vox=len(VXc["x"]), paved_model_ha=round(float(Pm.sum())*0.25/1e4, 3),
                paved_site_ha=round(float((Pm & site).sum())*0.25/1e4, 3), tiny=len(tiny_lab), sec=round(time.time()-t0, 1))
    hide_bld = bpt & ~tpts & ~DL[iy, ix]
    keys_hb = np.unique((np.round((x[hide_bld]-x0m)/q).astype(np.int64) << 32) | (np.round((y[hide_bld]-y0m)/q).astype(np.int64) << 16) | np.round((z[hide_bld]+5)/0.01).astype(np.int64))
    keys_h = np.unique((np.round((x[hidden]-x0m)/q).astype(np.int64) << 32) | (np.round((y[hidden]-y0m)/q).astype(np.int64) << 16) | np.round((z[hidden]+5)/0.01).astype(np.int64))
    return dict(s=s, M=M, keys_hb=keys_hb, n_hide_bld=int(hide_bld.sum()), mv=MVc, tri=TRI, vx=VXc, recs=recs, brecs=brecs, info=info, keys_h=keys_h, gis=gis, units=G["units"])


def pack_buildings(r):
    """Viewer file for the smoothed buildings alone: roof and wall mesh, no voxels, and bit masks (thinned cloud, then
    each 64 m tile in list order) of the measured returns those buildings replace. Layout matches the viewer's parser."""
    s, M = r["s"], r["M"]; D_ = os.path.join(OUT, "data"); kh = r["keys_hb"]
    mv = r["mv"]; keep = np.isin(mv["k"], (K_ROOF, K_WALL)); tri = r["tri"]; tri = tri[keep[tri].all(1)]
    newi = np.cumsum(keep) - 1; tri = newi[tri]; mvb = {k: v[keep] for k, v in mv.items()}
    xq, yq, zq, hq, _, _ = quant(mvb, M); nv = len(xq)
    vb = b"".join(a.tobytes() for a in (xq, yq, zq, mvb["id"].astype(np.uint16), mvb["k"], mvb["sh"], hq)); vb += b"\0"*((-len(vb)) % 4); off_i = len(vb)
    tb = tri.astype(np.uint32).tobytes(); off_p = off_i + len(tb); off_hb = off_p
    bbuf = unpng(os.path.join(OUT, M["base"]), M["base_bytes"])
    if (zlib.adler32(bbuf.tobytes()) & 0xffffffff) != M["base_adler"]: raise RuntimeError("base adler mismatch")
    hide_b = in_sorted(kh, keys_of(bbuf, M["n"])); hb = np.packbits(hide_b, bitorder="little").tobytes(); off_ht = off_hb + len(hb)
    parts, hid = [], 0
    for ent in M["tiles"]["list"]:
        buf = unpng(os.path.join(OUT, M["tiles"]["dir"], f"{ent[0]}_{ent[1]}.png"), ent[3])
        if (zlib.adler32(buf.tobytes()) & 0xffffffff) != ent[4]: raise RuntimeError("tile adler mismatch")
        hd = in_sorted(kh, keys_of(buf, ent[2])); hid += int(hd.sum()); parts.append(np.packbits(hd, bitorder="little").tobytes())
    b = vb + tb + hb + b"".join(parts); f = f"data/{s}_built.png"; open(os.path.join(OUT, f), "wb").write(png_bytes(b))
    BK = ["id", "x", "y", "area", "hmax", "hmed", "eave", "top", "gnd", "roof", "planes", "insite", "unit", "cut", "src", "lat", "lon"]
    M.pop("built", None)
    M["built"] = {"file": f, "bytes": len(b), "adler": zlib.adler32(b) & 0xffffffff, "nv": nv, "nt": len(tri), "np": 0, "off_i": off_i, "off_p": off_p, "off_hb": off_hb, "off_ht": off_ht,
                  "buildings": {k: [rr[k] for rr in r["recs"]] for k in BK}, "n_bld_model": len(r["recs"]), "bld_model_m2": round(sum(rr["area"] for rr in r["recs"]), 0), "hidden": hid}
    open(os.path.join(D_, f"{s}_meta.json"), "w").write(json.dumps(M, separators=(",", ":")))
    return dict(site=s, verts=nv, tris=len(tri), hidden_tiles=hid, hidden_points=r["n_hide_bld"], hidden_base=int(hide_b.sum()), raw_MB=round(len(b)/1e6, 2), png_MB=round(os.path.getsize(os.path.join(OUT, f))/1e6, 2))
