"""Climatologia giornaliera della temperatura a 850 hPa (NCEP/NCAR Reanalysis 1, media 1991-2020).

Il file originale (~260 MB) viene scaricato una sola volta e ridotto a un piccolo .npz
con solo il livello 850 hPa (365 giorni x 73 x 144), che GitHub Actions tiene in cache.
"""
from __future__ import annotations

import datetime as dt
import os

import numpy as np
from scipy import ndimage

URL = "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis.derived/pressure/air.day.ltm.1991-2020.nc"


def ensure(cache_dir: str) -> str | None:
    """Restituisce il percorso del .npz della climatologia (lo crea se manca)."""
    os.makedirs(cache_dir, exist_ok=True)
    out = os.path.join(cache_dir, "t850_ltm_1991_2020.npz")
    if os.path.exists(out):
        return out
    nc = os.path.join(cache_dir, "air.day.ltm.1991-2020.nc")
    try:
        import requests
        print("Climatologia: scarico", URL)
        with requests.get(URL, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(nc, "wb") as f:
                for chunk in r.iter_content(1 << 22):
                    f.write(chunk)
        from netCDF4 import Dataset
        with Dataset(nc) as ds:
            levels = np.array(ds.variables["level"][:], dtype=float)
            k = int(np.argmin(np.abs(levels - 850)))
            t = np.array(ds.variables["air"][:, k, :, :], dtype=np.float32)   # (365, lat, lon)
            lat = np.array(ds.variables["lat"][:], dtype=np.float32)
            lon = np.array(ds.variables["lon"][:], dtype=np.float32)
        if np.nanmean(t) > 100:      # Kelvin -> °C
            t -= 273.15
        np.savez_compressed(out, t=t, lat=lat, lon=lon)
        os.remove(nc)
        print(f"Climatologia pronta: {t.shape}")
        return out
    except Exception as e:
        print(f"!! Climatologia non disponibile ({e}): niente mappe di anomalia")
        return None


class Clima:
    def __init__(self, path):
        z = np.load(path)
        t, lat, lon = z["t"], z["lat"], z["lon"]
        if lat[0] > lat[-1]:
            lat, t = lat[::-1], t[:, ::-1, :]
        # colonna ciclica per interpolare oltre 357.5°
        self.t = np.concatenate([t, t[:, :, :1]], axis=2)
        self.lat = lat
        self.lon = np.append(lon, lon[0] + 360.0)

    def on_grid(self, when: dt.datetime, lats, lons):
        """Climatologia del giorno `when` interpolata sulla griglia (lats, lons)."""
        try:
            doy = dt.date(2001, when.month, when.day).timetuple().tm_yday - 1
        except ValueError:            # 29 febbraio
            doy = dt.date(2001, 2, 28).timetuple().tm_yday - 1
        field = self.t[min(doy, self.t.shape[0] - 1)]
        LA, LO = np.meshgrid(lats, np.mod(lons, 360.0), indexing="ij")
        jj = (LA - self.lat[0]) / (self.lat[1] - self.lat[0])
        ii = (LO - self.lon[0]) / (self.lon[1] - self.lon[0])
        return ndimage.map_coordinates(field, [jj, ii], order=1, mode="nearest").astype(np.float32)
