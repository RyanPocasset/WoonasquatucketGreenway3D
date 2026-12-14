
import os, io, time, json, numpy as np, requests, laspy, concurrent.futures as cf
from pyproj import Transformer
from scipy import ndimage as ndi
W = os.environ["CS_WORKDIR"]; C = os.path.join(W, ".cache")
T_CRS = 6348   # NAD83(2011) / UTM zone 19N
sess = requests.Session(); sess.mount("https://", requests.adapters.HTTPAdapter(pool_connections=32, pool_maxsize=32, max_retries=3))
_TF = {}
def tf(a, b):
    if (a,b) not in _TF: _TF[(a,b)] = Transformer.from_crs(a, b, always_xy=True)
    return _TF[(a,b)]
SRC = {"D22": "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/RI_Statewide_1_D22/",
       "U11": "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/ARRA-LFTNE_RhodeIsland_2011/"}
SITE_KEYS = ["manton_riverside", "donigian", "greystone", "leo"]
class EPT:
    def __init__(self, base):
        self.base = base; self.meta = sess.get(base+"ept.json", timeout=60).json()
        B = self.meta["bounds"]; self.B = B; self.cube = B[3]-B[0]; self.h = {}
        self.crs = int(self.meta["srs"]["horizontal"])
    def hier(self, k):
        if k not in self.h:
            r = sess.get(self.base+f"ept-hierarchy/{k}.json", timeout=60); r.raise_for_status(); self.h[k] = r.json()
        return self.h[k]
    def nodes(self, q, maxdepth=99):
        B, cube, out = self.B, self.cube, []
        def nb(k):
            d,a,b,c = map(int,k.split('-')); s = cube/2**d
            return (B[0]+a*s, B[1]+b*s, B[0]+(a+1)*s, B[1]+(b+1)*s)
        def walk(k, h):
            d = int(k.split('-')[0])
            if d > maxdepth: return
            bb = nb(k)
            if bb[2]<q[0] or bb[0]>q[2] or bb[3]<q[1] or bb[1]>q[3]: return
            c = h.get(k)
            if c == -1: h = self.hier(k); c = h.get(k)
            if c and c > 0: out.append(k)
            d,a,b,cc = map(int,k.split('-'))
            for dx in (0,1):
                for dy in (0,1):
                    for dz in (0,1):
                        ck = f"{d+1}-{2*a+dx}-{2*b+dy}-{2*cc+dz}"
                        if ck in h: walk(ck, h)
        walk("0-0-0-0", self.hier("0-0-0-0")); return out
    def read(self, q, keep_fn=None, maxdepth=99, workers=12):
        def rd(k):
            for i in range(6):
                try:
                    r = sess.get(self.base+f"ept-data/{k}.laz", timeout=180); r.raise_for_status(); break
                except Exception:
                    if i == 5: raise
                    time.sleep(2*(i+1))
            L = laspy.read(io.BytesIO(r.content)); X = np.asarray(L.x); Y = np.asarray(L.y)
            m = (X>=q[0])&(X<=q[2])&(Y>=q[1])&(Y<=q[3])
            if not m.any(): return None
            x6, y6 = tf(self.crs, T_CRS).transform(X[m], Y[m])
            idx = np.nonzero(m)[0]
            if keep_fn is not None:
                kk = keep_fn(x6, y6)
                if not kk.any(): return None
                x6, y6, idx = x6[kk], y6[kk], idx[kk]
            names = set(L.point_format.dimension_names)
            return {"x": x6, "y": y6, "z": np.asarray(L.z)[idx].astype(np.float32),
                 "intensity": (np.asarray(L.intensity)[idx] if "intensity" in names else np.zeros(len(idx))).astype(np.uint16),
                 "cls": np.asarray(L.classification)[idx].astype(np.uint8),
                 "rn": np.asarray(L.return_number)[idx].astype(np.uint8),
                 "nr": np.asarray(L.number_of_returns)[idx].astype(np.uint8),
                 "gps": (np.asarray(L.gps_time)[idx] if "gps_time" in names else np.zeros(len(idx))).astype(np.float64),
                 "psid": (np.asarray(L.point_source_id)[idx] if "point_source_id" in names else np.zeros(len(idx))).astype(np.uint16),
                 "wh": (np.asarray(L.withheld)[idx] if "withheld" in names else np.zeros(len(idx))).astype(bool)}
        ks = self.nodes(q, maxdepth); parts = []
        with cf.ThreadPoolExecutor(workers) as ex:
            for p in ex.map(rd, ks):
                if p is not None: parts.append(p)
        if not parts: return None, len(ks)
        return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}, len(ks)
def bbox_to(crs_from, crs_to, b, pad=0):
    xs, ys = tf(crs_from, crs_to).transform([b[0],b[2],b[0],b[2]], [b[1],b[1],b[3],b[3]])
    return (min(xs)-pad, min(ys)-pad, max(xs)+pad, max(ys)+pad)
def grid_reduce(x, y, v, X0, Y1, res, nx, ny, how="max"):
    ix = ((x-X0)/res).astype(np.int64); iy = ((Y1-y)/res).astype(np.int64)
    ok = (ix>=0)&(ix<nx)&(iy>=0)&(iy<ny); f = iy[ok]*nx+ix[ok]; vv = v[ok]
    if how == "count": return np.bincount(f, minlength=nx*ny).reshape(ny,nx).astype(np.float32)
    if how == "sum": return np.bincount(f, weights=vv, minlength=nx*ny).reshape(ny,nx)
    if how == "mean":
        s = np.bincount(f, weights=vv, minlength=nx*ny); n = np.bincount(f, minlength=nx*ny)
        out = np.full(nx*ny, np.nan); out[n>0] = s[n>0]/n[n>0]; return out.reshape(ny,nx)
    out = np.full(nx*ny, np.nan)
    o = np.argsort(vv if how=="max" else -vv, kind="stable"); out[f[o]] = vv[o]
    return out.reshape(ny,nx)
def save_npz(name, d): np.savez(os.path.join(C, name), **d)
def load_npz(name):
    z = np.load(os.path.join(C, name)); return {k: z[k] for k in z.files}
def dtm1(P, X0, Y1, nx, ny, cls=2, res=1.0):
    g = (P["cls"]==cls) & ~P["wh"]
    return grid_reduce(P["x"][g], P["y"][g], P["z"][g].astype(float), X0, Y1, res, nx, ny, "mean")
def fillnan(a):
    m = np.isfinite(a)
    if m.all(): return a
    idx = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True)
    return a[tuple(idx)]
def bilin(G, X0, Y1, res, x, y):
    return ndi.map_coordinates(G, [(Y1-y)/res-0.5, (x-X0)/res-0.5], order=1, mode="nearest")
def tin_fill(G, mask=None):
    from scipy.interpolate import griddata
    ok = np.isfinite(G); rr, cc = np.nonzero(ok); hole = ~ok if mask is None else (~ok & mask)
    hr, hc = np.nonzero(hole)
    if len(hr):
        f = griddata(np.c_[rr,cc], G[rr,cc], np.c_[hr,hc], method="linear"); bad = ~np.isfinite(f)
        if bad.any(): f[bad] = griddata(np.c_[rr,cc], G[rr,cc], np.c_[hr[bad],hc[bad]], method="nearest")
        G = G.copy(); G[hr,hc] = f
    return fillnan(G)
def blk_any(a, f): return a.reshape(a.shape[0]//f, f, a.shape[1]//f, f).any((1,3))
def blk_all(a, f): return a.reshape(a.shape[0]//f, f, a.shape[1]//f, f).all((1,3))
def grid_of(s):
    a = np.load(os.path.join(C, f"aoi_{s}.npz"))
    X0, Y1 = float(a["X0"]), float(a["Y1"]); ny05, nx05 = a["site05"].shape
    G = dict(X0=X0, Y1=Y1, ny05=ny05, nx05=nx05, ny1=ny05//2, nx1=nx05//2, ny2=ny05//4, nx2=nx05//4,
             site05=a["site05"], proc05=a["proc05"], view05=a["view05"], unit05=a["unit05"], units=list(a["units"]))
    G["site1"] = blk_any(G["site05"], 2); G["proc1"] = blk_any(G["proc05"], 2); G["site2"] = blk_all(G["site05"], 4); G["proc2"] = blk_any(G["proc05"], 4)
    lw = os.path.join(C, f"water05_{s}.npy")
    G["water05"] = np.load(lw) if os.path.exists(lw) else np.zeros_like(G["site05"])
    G["land05"] = G["site05"] & ~G["water05"]; G["land1"] = blk_all(G["land05"], 2); G["land2"] = blk_all(G["land05"], 4)
    return G
