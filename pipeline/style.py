"""Stile grafico delle mappe — stile meteorologico classico.

Sfondo bianco, palette a bande di colore pieno, linee nere con etichette,
titolo "MODELLO Corsa AAAAMMGG HHZ — variabile — validità (+HHHh)" e scala colori in basso.
"""
from __future__ import annotations

import datetime as dt
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import BoundaryNorm, ListedColormap, to_rgb
import numpy as np
from PIL import Image
from scipy import ndimage

from config import AREAS, CLIMA_CREDIT, CREDITS, MAPS, MODELS

try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    HAS_CARTOPY = True
    PC = ccrs.PlateCarree()
except ImportError:  # solo per i test locali senza cartopy
    HAS_CARTOPY = False
    PC = None

GIORNI = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"]
WHITE_HALO = [pe.withStroke(linewidth=2.2, foreground="white")]

plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": "black", "contour.negative_linestyle": "solid"})


# =========================================================================== palette
def _palette(anchors, levels, under=None, over=None):
    """Colore di ogni banda interpolando i punti (valore, colore); valori ripetuti = salto netto."""
    vals = np.array([a[0] for a in anchors], dtype=float)
    rgb = np.array([to_rgb(a[1]) for a in anchors])
    centers = (np.asarray(levels[:-1], float) + np.asarray(levels[1:], float)) / 2
    cols = np.column_stack([np.interp(centers, vals, rgb[:, k]) for k in range(3)])
    cmap = ListedColormap(cols)
    cmap.set_under(under or cols[0])
    cmap.set_over(over or cols[-1])
    return cmap, BoundaryNorm(levels, cmap.N)


def _listed(colors, levels, under=None, over=None):
    cmap = ListedColormap(colors)
    cmap.set_under(under or colors[0])
    cmap.set_over(over or colors[-1])
    return cmap, BoundaryNorm(levels, cmap.N)


TEMP_ANCHORS = [
    (-56, "#000000"), (-50, "#2a0838"), (-46, "#d8d0e6"), (-44, "#c070d8"), (-40, "#8a30b0"),
    (-34, "#3a1050"), (-30, "#4a0c3c"), (-29.99, "#22105e"), (-24, "#5a2ccc"), (-20.01, "#9a50ff"),
    (-20, "#3040e8"), (-16, "#1a1af0"), (-14, "#0a30c0"), (-10, "#1880d0"), (-6, "#18c8f0"),
    (-4, "#30e0e8"), (0, "#40f0b0"), (4, "#20d040"), (4.01, "#e0e038"), (8, "#f8c040"),
    (14, "#f07020"), (20, "#d83008"), (26, "#900800"), (30, "#500808"), (32, "#200000"),
    (36, "#7a1060"), (44, "#d040c0"), (52, "#f8b0f0"), (56, "#ffe8ff"),
]
T850_LEVELS = np.arange(-46, 37, 2)
T2M_LEVELS = np.arange(-56, 57, 2)

Z500_LEVELS = np.arange(480, 601, 4)
Z500_ANCHORS = [
    (480, "#1a0030"), (488, "#4a1040"), (490, "#2a1470"), (500, "#8a40f0"), (504, "#a050ff"),
    (504.01, "#3040e8"), (512, "#0a30c0"), (520, "#1a80d0"), (528, "#18c0f0"), (536, "#30e8e0"),
    (544, "#40f0a0"), (552, "#20d040"), (552.01, "#e0e038"), (560, "#f8c040"), (568, "#f8a030"),
    (576, "#e85818"), (584, "#d02a08"), (592, "#a01000"), (600, "#600000"),
]

GUST_LEVELS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100,
               110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 220, 240, 260, 280, 300, 320, 340]
GUST_ANCHORS = [
    (0, "#ffffff"), (5, "#c8f0ff"), (10, "#90d8f8"), (15, "#50b8e8"), (20, "#30d0b0"), (25, "#30d870"),
    (30, "#50e040"), (35, "#90e040"), (40, "#d0e830"), (45, "#f8f020"), (50, "#f8d020"), (55, "#f8b030"),
    (60, "#f89038"), (65, "#f0a080"), (70, "#e0a0a0"), (75, "#d8b0b0"), (80, "#c86040"), (90, "#e03030"),
    (100, "#d00000"), (110, "#900000"), (120, "#500010"), (130, "#300030"), (150, "#400080"),
    (180, "#9020c0"), (220, "#e060e0"), (260, "#e0a0e0"), (300, "#9080c0"), (340, "#402080"),
]

PCP_LEVELS = [0.2, 0.5, 1, 2, 4, 6, 10, 15, 20, 30, 40, 60, 80, 100]
PCP_COLORS = ["#c8f0ff", "#90d8f8", "#50a8f0", "#2070e0", "#20b050", "#60d040", "#e0e040",
              "#f8b030", "#f07020", "#e03020", "#c01060", "#9030b0", "#e080f0"]

CAPE_LEVELS = [0, 125, 250, 500, 750, 1000, 1250, 1500, 1750, 2000, 2500, 3000, 3500, 4000, 5000]
CAPE_COLORS = ["#ffffff", "#c6efc6", "#8ee08e", "#4cc84c", "#f7f38c", "#f0d060", "#f0a030", "#e06820",
               "#d02020", "#a01050", "#701070", "#402070", "#1a1a50", "#000000"]

LI_LEVELS = [-12, -10, -8, -6, -4, -2, 0, 2, 4, 6, 8, 10]
LI_COLORS = ["#4a0080", "#880088", "#d00060", "#ff4040", "#ff9a4a", "#ffe080",
             "#ffffff", "#d0e4f8", "#90c4f8", "#4a98f0", "#2266cc"]

SHEAR_LEVELS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 50]
SHEAR_COLORS = ["#ffffff", "#d6eefc", "#a6dbf8", "#5ab8f5", "#f7f38c", "#f0b040", "#e06820", "#d02020", "#701070"]

SRH_LEVELS = [0, 50, 100, 150, 200, 250, 300, 350, 500, 550, 800]
SRH_COLORS = ["#ffffff", "#c8f0c8", "#80d880", "#f7f38c", "#f0b040", "#e06820", "#d02020",
              "#a01050", "#701070", "#402070"]

ANOM_LEVELS = np.arange(-24, 25, 2)


def _anom_palette():
    cmap0 = plt.get_cmap("RdBu_r")
    n = len(ANOM_LEVELS) - 1
    cols = [cmap0(i / (n - 1)) for i in range(n)]
    mid = n // 2
    cols[mid - 1] = cols[mid] = (1, 1, 1, 1)       # -2..2 bianco
    return _listed(cols, ANOM_LEVELS, under="#081d58", over="#5a0010")


# =========================================================================== mappa base
def _new_map(area_id):
    area = AREAS[area_id]
    fig = plt.figure(figsize=(10, 10), dpi=110, facecolor="white")
    rect = [0.045, 0.15, 0.91, 0.79]
    if HAS_CARTOPY:
        lon0, lat0 = area["center"]
        if area_id == "nh":
            proj = ccrs.NorthPolarStereo(central_longitude=lon0)
            ax = fig.add_axes(rect, projection=proj)
            x, y = proj.transform_point(lon0, area["extent"][2], PC)
            r = float(np.hypot(x, y))
            ax.set_xlim(-r, r)
            ax.set_ylim(-r, r)
        else:
            proj = ccrs.LambertConformal(central_longitude=lon0, central_latitude=lat0,
                                         standard_parallels=(lat0 - 8, lat0 + 8))
            ax = fig.add_axes(rect, projection=proj)
            ax.set_extent(area["extent"], crs=PC)
        ax.set_facecolor("white")
        ax.spines["geo"].set_edgecolor("black")
        ax.spines["geo"].set_linewidth(1.0)
    else:
        ax = fig.add_axes(rect)
        e = area["extent"]
        ax.set_xlim(e[0], e[1]); ax.set_ylim(e[2], e[3])
        ax.set_xticks([]); ax.set_yticks([])
    return fig, ax


def _tr():
    return {"transform": PC} if HAS_CARTOPY else {}


_REGIONS = {}


def _regions(countries):
    """Confini di regioni/stati solo per i paesi indicati."""
    if countries not in _REGIONS:
        import cartopy.io.shapereader as shpreader
        path = shpreader.natural_earth("10m", "cultural", "admin_1_states_provinces_lines")
        geoms = []
        for rec in shpreader.Reader(path).records():
            a = {k.lower(): v for k, v in rec.attributes.items()}
            if a.get("adm0_a3") in countries:
                geoms.append(rec.geometry)
        _REGIONS[countries] = cfeature.ShapelyFeature(geoms, PC, facecolor="none")
    return _REGIONS[countries]


def _geo(ax, area_id):
    """Coste nere, confini neri sottili, regioni grigie (come nelle carte classiche)."""
    if not HAS_CARTOPY:
        return
    scale = "110m" if area_id == "nh" else "50m"
    if area_id in ("it", "am"):
        regions = _regions(("ITA",) if area_id == "it" else ("USA", "CAN", "MEX"))
        ax.add_feature(regions, edgecolor="#444444", linewidth=0.35, zorder=5)
    ax.add_feature(cfeature.BORDERS.with_scale(scale), edgecolor="black", linewidth=0.5, zorder=5.1)
    ax.add_feature(cfeature.COASTLINE.with_scale(scale), edgecolor="black", linewidth=0.9, zorder=5.2)
    gl = ax.gridlines(draw_labels=False, linewidth=0.4, color="#777777", alpha=0.35, linestyle="-")
    gl.zorder = 4


def _crop(f, area_id):
    e = AREAS[area_id]["extent"]
    pad_lat = 0.4 * (e[3] - e[2]) + 3
    pad_lon = 0.7 * (e[1] - e[0]) + 5
    if area_id == "nh":
        jy = (f.lats > 0) & (f.lats < 89.9)
        st = max(1, int(round(0.5 / _res(f.lons))))
        lon, lat, d = f.lons[::st], f.lats[jy][::st], f.data[jy, :][::st, ::st]
        if HAS_CARTOPY and len(lon) > 1 and lon[-1] - lon[0] > 359:
            from cartopy.util import add_cyclic_point
            d, lon = add_cyclic_point(d, coord=lon)
        return lon, lat, d
    jy = (f.lats >= e[2] - pad_lat) & (f.lats <= e[3] + pad_lat)
    ix = (f.lons >= e[0] - pad_lon) & (f.lons <= e[1] + pad_lon)
    return f.lons[ix], f.lats[jy], f.data[np.ix_(jy, ix)]


_POLAR_CACHE = {}


def _polar(ax, lon, lat, data):
    """Emisfero nord: ricampiona i dati su una griglia regolare nelle coordinate polari della mappa."""
    r = ax.get_xlim()[1]
    key = (round(r), float(lon[0]), float(lon[-1]), len(lon), float(lat[0]), float(lat[-1]), len(lat))
    if key not in _POLAR_CACHE:
        xs = np.linspace(-r, r, 560)
        X, Y = np.meshgrid(xs, xs)
        ll = PC.transform_points(ax.projection, X, Y)
        lo, la = ll[..., 0], ll[..., 1]
        ii = (lo - lon[0]) / (lon[1] - lon[0])
        jj = (la - lat[0]) / (lat[1] - lat[0])
        _POLAR_CACHE[key] = (X, Y, np.array([jj, ii]))
    X, Y, coords = _POLAR_CACHE[key]
    d = np.where(np.isnan(data), np.nanmean(data), data)
    Z = ndimage.map_coordinates(d, coords, order=1, mode="nearest")
    return X, Y, Z


def _is_polar(ax):
    return HAS_CARTOPY and isinstance(getattr(ax, "projection", None), ccrs.NorthPolarStereo)


def _cf(ax, lon, lat, data, **kw):
    if _is_polar(ax):
        return ax.contourf(*_polar(ax, lon, lat, data), **kw)
    if HAS_CARTOPY:
        X, Y = np.meshgrid(lon, lat)
        return ax.contourf(X, Y, data, transform=PC, transform_first=True, **kw)
    return ax.contourf(lon, lat, data, **kw)


def _ct(ax, lon, lat, data, **kw):
    if _is_polar(ax):
        return ax.contour(*_polar(ax, lon, lat, data), **kw)
    if HAS_CARTOPY:
        X, Y = np.meshgrid(lon, lat)
        return ax.contour(X, Y, data, transform=PC, transform_first=True, **kw)
    return ax.contour(lon, lat, data, **kw)


def _res(lons):
    return float(abs(lons[1] - lons[0])) if len(lons) > 1 else 0.25


def _smooth(data, lons, deg=0.5):
    s = max(deg / _res(lons), 0.5)
    d = np.where(np.isnan(data), np.nanmean(data), data)
    return ndimage.gaussian_filter(d, s)


def _arrows(ax, lon, lat, u, v, n=28, unit=False, scale=None, width=0.0018):
    """Frecce nere: `unit=True` = solo direzione (lunghezza fissa)."""
    if unit:
        sp = np.hypot(u, v)
        sp = np.where(sp < 1e-6, 1, sp)
        u, v = u / sp, v / sp
        scale = scale or 42
    if HAS_CARTOPY:
        return ax.quiver(lon, lat, u, v, transform=PC, regrid_shape=n, color="black",
                         scale=scale, width=width, headwidth=4, headlength=4.5, zorder=7)
    st = max(len(lon) // n, 1)
    return ax.quiver(lon[::st], lat[::st], u[::st, ::st], v[::st, ::st], color="black",
                     scale=scale, width=width, zorder=7)


def _box_labels(texts, size=8):
    for t in texts:
        t.set_fontsize(size)
        t.set_fontweight("bold")
        t.set_bbox(dict(facecolor="white", edgecolor="none", pad=0.6, alpha=0.85))


# =========================================================================== testi
def _title(fig, model, map_id, run, step):
    label = MODELS[model]["label"]
    valid = run + dt.timedelta(hours=step)
    when = f"{GIORNI[valid.weekday()]} {valid:%d-%m-%Y %H:%M} UTC (+{step:03d}h)"
    txt = f"{label} Corsa {run:%Y%m%d %H}Z   —   {MAPS[map_id]['label']}   —   {when}"
    if len(txt) <= 92:
        fig.text(0.5, 0.965, txt, ha="center", va="center", fontsize=11, fontweight="bold")
    else:   # titolo lungo: due righe
        fig.text(0.5, 0.975, MAPS[map_id]["label"], ha="center", va="center", fontsize=11, fontweight="bold")
        fig.text(0.5, 0.955, f"{label} Corsa {run:%Y%m%d %H}Z   —   {when}", ha="center", va="center", fontsize=10.5)


def _colorbar(fig, mappable, label, ticks=None, extend="both"):
    cax = fig.add_axes([0.06, 0.085, 0.88, 0.022])
    cb = fig.colorbar(mappable, cax=cax, orientation="horizontal", ticks=ticks, extend=extend,
                      drawedges=False, format="%g", extendfrac=0.03)
    cb.outline.set_linewidth(0.8)
    cax.tick_params(labelsize=8.5, length=3)
    cb.set_label(label, fontsize=10, fontweight="bold", labelpad=3)
    return cb


def _footer(fig, model, extra=None):
    fig.text(0.5, 0.022 if not extra else 0.03, CREDITS[model], ha="center", va="center", fontsize=8.5, color="#555555")
    if extra:
        fig.text(0.5, 0.012, extra, ha="center", va="center", fontsize=7, color="#555555")


# =========================================================================== mappe
def _draw_z500(ax, fig, fl, area_id):
    lon, lat, z = _crop(fl["z500"], area_id)
    cmap, norm = _palette(Z500_ANCHORS, Z500_LEVELS)
    cf = _cf(ax, lon, lat, _smooth(z, lon, 0.25), levels=Z500_LEVELS, cmap=cmap, norm=norm, extend="both", zorder=1)
    lon, lat, m = _crop(fl["mslp"], area_id)
    cs = _ct(ax, lon, lat, _smooth(m, lon, 0.6), levels=np.arange(940, 1071, 5), colors="black", linewidths=0.9, zorder=6)
    ax.clabel(cs, fmt="%d", fontsize=9, inline=True, inline_spacing=4)
    _colorbar(fig, cf, "Geopotenziale 500 hPa [dam]", ticks=Z500_LEVELS[::2])


def _draw_t850(ax, fig, fl, area_id):
    lon, lat, t = _crop(fl["t850"], area_id)
    cmap, norm = _palette(TEMP_ANCHORS, T850_LEVELS)
    cf = _cf(ax, lon, lat, t, levels=T850_LEVELS, cmap=cmap, norm=norm, extend="both", zorder=1)
    ts = _smooth(t, lon, 0.4)
    cs = _ct(ax, lon, lat, ts, levels=[l for l in np.arange(-44, 37, 4) if l != 0], colors="black", linewidths=0.7, zorder=6)
    _box_labels(ax.clabel(cs, fmt="%d", inline=True, inline_spacing=3))
    c0 = _ct(ax, lon, lat, ts, levels=[0], colors="black", linewidths=1.6, zorder=6.5)
    _box_labels(ax.clabel(c0, fmt="%d", inline=True, inline_spacing=3))
    _colorbar(fig, cf, "Temperatura 850 hPa [°C]", ticks=T850_LEVELS[1::2])


def _draw_anom(ax, fig, fl, area_id):
    lon, lat, a = _crop(fl["t850anom"], area_id)
    cmap, norm = _anom_palette()
    cf = _cf(ax, lon, lat, a, levels=ANOM_LEVELS, cmap=cmap, norm=norm, extend="both", zorder=1)
    cs = _ct(ax, lon, lat, _smooth(a, lon, 0.5), levels=[l for l in np.arange(-24, 25, 4) if l != 0],
             colors="black", linewidths=0.6, zorder=6)
    ax.clabel(cs, fmt="%d", fontsize=8, inline=True)
    _colorbar(fig, cf, "Anomalia temperatura 850 hPa rispetto al 1991-2020 [°C]", ticks=ANOM_LEVELS[::2])
    return CLIMA_CREDIT


def _draw_pcp(ax, fig, fl, area_id):
    cmap, norm = _listed(PCP_COLORS, PCP_LEVELS)
    lon, lat, p = _crop(fl["tp6"], area_id)
    cf = _cf(ax, lon, lat, p, levels=PCP_LEVELS, cmap=cmap, norm=norm, extend="max", zorder=2)
    lon, lat, m = _crop(fl["mslp"], area_id)
    cs = _ct(ax, lon, lat, _smooth(m, lon, 0.6), levels=np.arange(940, 1071, 5), colors="black", linewidths=0.9, zorder=6)
    ax.clabel(cs, fmt="%d", fontsize=9, inline=True, inline_spacing=4)
    _colorbar(fig, cf, "Precipitazione nelle 6 ore [mm]", ticks=PCP_LEVELS, extend="max")


def _draw_t2m(ax, fig, fl, area_id):
    lon, lat, t = _crop(fl["t2m"], area_id)
    cmap, norm = _palette(TEMP_ANCHORS, T2M_LEVELS)
    cf = _cf(ax, lon, lat, t, levels=T2M_LEVELS, cmap=cmap, norm=norm, extend="both", zorder=1)
    ts = _smooth(t, lon, 0.3)
    _ct(ax, lon, lat, ts, levels=np.arange(-56, 57, 4), colors="black", linewidths=0.4, alpha=0.7, zorder=6)
    _ct(ax, lon, lat, ts, levels=[0], colors="black", linewidths=1.4, zorder=6)
    if area_id != "nh":
        _values(ax, lon, lat, t, area_id)
    _colorbar(fig, cf, "Temperatura 2 m [°C]", ticks=T2M_LEVELS[::4])


def _values(ax, lon, lat, data, area_id, ncols=24):
    """Valori numerici su una griglia regolare (come le carte con i numeri)."""
    e = AREAS[area_id]["extent"]
    step = (e[1] - e[0]) / ncols
    xs = np.arange(e[0] + step / 2, e[1], step)
    ys = np.arange(e[2] + step / 2, e[3], step)
    for y in ys:
        j = int(np.argmin(np.abs(lat - y)))
        for x in xs:
            i = int(np.argmin(np.abs(lon - x)))
            v = data[j, i]
            if np.isfinite(v):
                ax.text(x, y, f"{v:.0f}", ha="center", va="center", fontsize=7.2, color="black",
                        path_effects=WHITE_HALO, zorder=8, clip_on=True, **_tr())


def _draw_raffiche(ax, fig, fl, area_id):
    lon, lat, g = _crop(fl["gust"], area_id)
    cmap, norm = _palette(GUST_ANCHORS, GUST_LEVELS)
    cf = _cf(ax, lon, lat, np.clip(g * 3.6, 0, None), levels=GUST_LEVELS, cmap=cmap, norm=norm, extend="max", zorder=1)
    lon, lat, u = _crop(fl["u10"], area_id)
    _, _, v = _crop(fl["v10"], area_id)
    _arrows(ax, lon, lat, u, v, n=26, unit=True)
    ticks = [l for l in GUST_LEVELS if (l <= 100 and l % 10 == 0) or (100 < l <= 200 and l % 20 == 0) or l % 40 == 0]
    _colorbar(fig, cf, "Raffiche di vento [km/h]", ticks=ticks, extend="max")


def _draw_cape(ax, fig, fl, area_id):
    cmap, norm = _listed(CAPE_COLORS, CAPE_LEVELS)
    lon, lat, c = _crop(fl["cape"], area_id)
    cf = _cf(ax, lon, lat, np.clip(c, 0, None), levels=CAPE_LEVELS, cmap=cmap, norm=norm, extend="max", zorder=1)
    _colorbar(fig, cf, "CAPE [J/kg]", ticks=CAPE_LEVELS[::2] + [CAPE_LEVELS[-1]], extend="max")


def _draw_li(ax, fig, fl, area_id):
    cmap, norm = _listed(LI_COLORS, LI_LEVELS)
    lon, lat, li = _crop(fl["li"], area_id)
    cf = _cf(ax, lon, lat, li, levels=LI_LEVELS, cmap=cmap, norm=norm, extend="both", zorder=1)
    _colorbar(fig, cf, "Lifted Index [°C]", ticks=LI_LEVELS[::2])


def _draw_shear(ax, fig, fl, area_id):
    cmap, norm = _listed(SHEAR_COLORS, SHEAR_LEVELS)
    lon, lat, s = _crop(fl["shear"], area_id)
    cf = _cf(ax, lon, lat, s, levels=SHEAR_LEVELS, cmap=cmap, norm=norm, extend="max", zorder=1)
    lon, lat, u = _crop(fl["shu"], area_id)
    _, _, v = _crop(fl["shv"], area_id)
    _arrows(ax, lon, lat, u, v, n=20, scale=900, width=0.0022)
    _colorbar(fig, cf, "Shear ~0-6 km [m/s]", ticks=SHEAR_LEVELS, extend="max")


def _draw_srh(ax, fig, fl, area_id):
    cmap, norm = _listed(SRH_COLORS, SRH_LEVELS)
    lon, lat, h = _crop(fl["srh"], area_id)
    cf = _cf(ax, lon, lat, h, levels=SRH_LEVELS, cmap=cmap, norm=norm, extend="max", zorder=1)
    _colorbar(fig, cf, "SRH 0-3 km [m²/s²]", ticks=SRH_LEVELS, extend="max")


DRAW = {"z500": _draw_z500, "t850": _draw_t850, "anom": _draw_anom, "pcp": _draw_pcp, "t2m": _draw_t2m,
        "raffiche": _draw_raffiche, "cape": _draw_cape, "li": _draw_li, "shear": _draw_shear, "srh": _draw_srh}


def render_map(fields, model, map_id, area_id, run, step, out_path):
    fig, ax = _new_map(area_id)
    try:
        extra = DRAW[map_id](ax, fig, fields, area_id)
        _geo(ax, area_id)
        _title(fig, model, map_id, run, step)
        _footer(fig, model, extra)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor="white", dpi=110)
    finally:
        plt.close(fig)
    buf.seek(0)
    img = Image.open(buf).convert("RGB").quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    img.save(out_path, optimize=True)
