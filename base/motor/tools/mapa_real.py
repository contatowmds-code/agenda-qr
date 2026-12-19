#!/usr/bin/env python3
"""Baixa o mapa REAL (satélite Esri + luzes noturnas NASA Black Marble) da caixa do motor (lon -58..-44, lat -32.5..-23) e grava
engine/assets/map_real_sat.jpg e map_real_night.jpg em projeção linear lon/lat (2400 px de largura). Rode uma vez: python3 -I tools/mapa_real.py"""
import io, math, os, sys, urllib.request, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
lo0, lo1, la0, la1 = -58.0, -44.0, -32.5, -23.0
Z = 8; UA = {'User-Agent': 'Mozilla/5.0'}
ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
NIGHT = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_Black_Marble/default/2016-01-01/GoogleMapsCompatible_Level8/{z}/{y}/{x}.png'
tx = lambda lon, z: (lon + 180) / 360 * 2 ** z
ty = lambda lat, z: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z
def get(u):
    for _ in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
        except Exception as e: err = e
    raise err
def mosaic(url, z):
    x0, x1, y0, y1 = int(tx(lo0, z)), int(tx(lo1, z)), int(ty(la1, z)), int(ty(la0, z))
    M = Image.new('RGB', ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256)); jobs = [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    def one(a):
        x, y = a
        try: return a, Image.open(io.BytesIO(get(url.format(z=z, x=x, y=y)))).convert('RGB')
        except Exception: return a, None
    bad = 0
    with ThreadPoolExecutor(8) as ex:
        for (x, y), im in ex.map(one, jobs):
            if im is None: bad += 1
            else: M.paste(im, ((x - x0) * 256, (y - y0) * 256))
    print('tiles', len(jobs), 'falhas', bad); return M, x0, y0
def regrid(M, x0, y0, z, W=2400):
    H = int(W * (la1 - la0) / (lo1 - lo0)); lon = np.linspace(lo0, lo1, W); lat = np.linspace(la1, la0, H)
    fx = ((lon + 180) / 360 * 2 ** z - x0) * 256; fy = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * 2 ** z - y0) * 256
    A = np.asarray(M).astype(np.float32); X, Y = np.meshgrid(fx, fy); xi = np.clip(X, 0, A.shape[1] - 1.001); yi = np.clip(Y, 0, A.shape[0] - 1.001)
    x_0, y_0 = xi.astype(int), yi.astype(int); dx, dy = (xi - x_0)[..., None], (yi - y_0)[..., None]
    out = A[y_0, x_0] * (1 - dx) * (1 - dy) + A[y_0, x_0 + 1] * dx * (1 - dy) + A[y_0 + 1, x_0] * (1 - dx) * dy + A[y_0 + 1, x_0 + 1] * dx * dy
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))
os.makedirs('engine/assets', exist_ok=True)
M, x0, y0 = mosaic(ESRI, Z); regrid(M, x0, y0, Z).save('engine/assets/map_real_sat.jpg', quality=90)
M, x0, y0 = mosaic(NIGHT, Z); regrid(M, x0, y0, Z).save('engine/assets/map_real_night.jpg', quality=90)
print('ok')
