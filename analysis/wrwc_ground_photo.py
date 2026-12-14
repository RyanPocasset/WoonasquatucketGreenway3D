"""Ground photo for the AGIKS-Psi WRWC viewer: what colours the ground and everything below the crowns.

The final versions of the notebook's last cells, gathered in one file. Run it after exec(open("wrwclib.py").read()),
with OUT set to the package folder. ground_photo(site) writes data/<site>_ground_rgb.jpg on the same 0.5 m grid
as data/<site>_naip2023.jpg and returns it with a few summary numbers.

Under woody cover (2022 canopy model >= 1.5 m) the colour comes from the RIGIS spring 2022 3-inch leaf-off photo,
fetched at 0.1 m; each 0.5 m cell keeps the mean of its brightest 10 of 25 pixels (sunlit floor, without the
April tree shadows and most of the bare-branch overlay). Under evergreen crowns, which hide the floor in April too,
the colour is filled in from the visible deciduous floor nearby (Gaussian-weighted, sigma 5 m, then 20 m where
nothing is that close). In the open it is NAIP 2023 moved back onto the ground: the NAIP layers were shifted onto
the lidar canopy for the crown work, so on the ground they sit 1.6-3.4 m off."""

import os, io, time
import numpy as np, requests
from scipy import ndimage as ndi
from PIL import Image

RIGIS_IMG = "https://maps.edc.uri.edu/rigis/rest/services/IMG"
LEAFOFF = "RI_202204_RGB_3in_spf"
# leaf-off photo -> NAIP 2023 (as used) offset, in 0.5 m cells (rows, cols), from gradient correlation over open ground
# (manton_riverside, donigian, greystone: the NAIP-to-lidar-intensity offset is the exact opposite; leo: from the photo pair only)
SHIFT = {"manton_riverside": (4, -4), "donigian": (3, 1), "greystone": (6, -3), "leo": (4, 4)}
_S = requests.Session()


def export_jpg(nm, bbox, w, h):
    p = {"bbox": ",".join(f"{v:.3f}" for v in bbox), "bboxSR": 6348, "imageSR": 6348, "size": f"{w},{h}", "format": "jpg",
         "compressionQuality": 92, "interpolation": "RSP_BilinearInterpolation", "f": "image"}
    for k in range(4):
        try:
            r = _S.get(f"{RIGIS_IMG}/{nm}/ImageServer/exportImage", params=p, timeout=600); r.raise_for_status()
            if not r.headers.get("content-type", "").startswith("image"): raise RuntimeError(r.text[:300])
            im = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB")); assert im.shape[:2] == (h, w), im.shape; return im
        except Exception:
            if k == 3: raise
            time.sleep(3*(k + 1))


def floor_estimate(s, step=800, top=10):
    """Sunlit-floor colour per 0.5 m cell: mean of the brightest `top` of the 25 pixels at 0.1 m. Also returns the plain mean."""
    G = grid_of(s); X0, Y1, nx, ny = G["X0"], G["Y1"], G["nx05"], G["ny05"]
    F = np.zeros((ny, nx, 3), np.float32); A = np.zeros((ny, nx, 3), np.float32)
    for r0 in range(0, ny, step):
        r1 = min(ny, r0 + step)
        for c0 in range(0, nx, step):
            c1 = min(nx, c0 + step); box = (X0 + c0*0.5, Y1 - r1*0.5, X0 + c1*0.5, Y1 - r0*0.5)
            im = export_jpg(LEAFOFF, box, (c1 - c0)*5, (r1 - r0)*5)
            b = im.reshape(r1 - r0, 5, c1 - c0, 5, 3).transpose(0, 2, 1, 3, 4).reshape(r1 - r0, c1 - c0, 25, 3).astype(np.float32)
            L = b @ np.array([0.299, 0.587, 0.114], np.float32)
            idx = np.argpartition(L, 25 - top, axis=2)[..., 25 - top:]
            F[r0:r1, c0:c1] = np.take_along_axis(b, idx[..., None], axis=2).mean(2); A[r0:r1, c0:c1] = b.mean(2)
    return F, A


def fill_from(src, mask, sigmas=(10, 40)):
    """Normalized convolution: colour of `src` where `mask`, spread to the rest, widening sigma (cells) until a cell has support."""
    out = np.full(src.shape, np.nan, np.float32)
    for sg in sigmas:
        den = ndi.gaussian_filter(mask.astype(np.float32), sg)
        num = np.stack([ndi.gaussian_filter(src[..., c]*mask, sg) for c in range(3)], -1)
        ok = (den > 0.02) & np.isnan(out[..., 0])
        out[ok] = (num/np.maximum(den, 1e-6)[..., None])[ok]
    miss = np.isnan(out[..., 0])
    if miss.any(): out[miss] = np.median(src[mask], 0) if mask.any() else src[miss]
    return out, miss


def ground_photo(s, F=None):
    G = grid_of(s); L = np.load(os.path.join(C, f"layers_{s}.npz")); LC = np.load(os.path.join(C, f"landcover_{s}.npy"))
    if F is None: F, _ = floor_estimate(s)
    naip = np.load(os.path.join(C, f"naipA_{s}_2023.npy"))[:3].astype(np.float32); dy, dx = SHIFT[s]
    naip_g = np.stack([ndi.shift(b, (-dy, -dx), order=0, mode="nearest") for b in naip], -1)   # NAIP back onto the ground
    woody = L["CHM05"] >= 1.5
    w = np.clip(ndi.gaussian_filter(woody.astype(np.float32), 1.5)*1.25, 0, 1)[..., None]
    ever = ndi.binary_dilation(LC == 8, iterations=1)                                              # evergreen crowns, plus 0.5 m
    floor_m = woody & ~ever & ~L["BLD05"] & ~G["water05"]
    inferred, miss = fill_from(F, floor_m)
    F2 = np.where(ever[..., None], 0.8*inferred + 0.2*F, F)
    comp = np.clip(w*F2 + (1 - w)*naip_g, 0, 255).round().astype(np.uint8)
    Image.fromarray(comp).save(os.path.join(OUT, "data", f"{s}_ground_rgb.jpg"), quality=88)
    return comp, dict(evergreen_cells=int(ever.sum()), evergreen_wide_fill=int((miss & ever).sum()))
