"""Configurazione della pipeline delle mappe."""

# Regione scaricata (lat/lon): tutto l'emisfero nord
REGION = dict(lat_min=-5.0, lat_max=90.0, lon_min=-180.0, lon_max=180.0)


def _steps(last):
    """Ogni 6 ore fino a +120h, poi ogni 12 ore fino a `last`."""
    return list(range(0, 121, 6)) + list(range(132, last + 1, 12))


MODELS = {
    "gfs":   {"label": "GFS",   "org": "NOAA",  "res": "0.25°",              "steps": _steps(384)},
    "ecmwf": {"label": "ECMWF", "org": "ECMWF", "res": "0.25°",              "steps": _steps(360)},
    "icon":  {"label": "ICON",  "org": "DWD",   "res": "13 km (globale)",    "steps": _steps(180)},
}

# Aree disegnate: estensione [lon_min, lon_max, lat_min, lat_max] e centro della proiezione
# (per l'emisfero lat_min è il parallelo che tocca i lati del quadrato)
AREAS = {
    "it": {"label": "Italia", "extent": [5.0, 20.5, 35.5, 47.8], "center": (12.5, 42.0)},
    "eu": {"label": "Europa", "extent": [-30.0, 45.0, 30.0, 72.0], "center": (8.0, 52.0)},
    "am": {"label": "Nord America", "extent": [-135.0, -55.0, 15.0, 60.0], "center": (-95.0, 40.0)},
    "nh": {"label": "Emisfero N", "extent": [-180.0, 180.0, 30.0, 90.0], "center": (10.0, 90.0)},
}

LIMITED = ["it", "eu", "am"]   # mappe dei temporali: niente emisfero

# Mappe disponibili e campi necessari (titolo in stile "variabile [unità]")
MAPS = {
    "z500":     {"label": "Z500 [dam] + MSLP [hPa]",          "short": "500 hPa",  "needs": ["z500", "mslp"]},
    "t850":     {"label": "T850 [°C]",                         "short": "T 850",    "needs": ["t850"]},
    "anom":     {"label": "Anomalia T850 [°C] vs 1991-2020",   "short": "Anomalia", "needs": ["t850anom"]},
    "pcp":      {"label": "Pioggia 6 h [mm] + MSLP [hPa]",     "short": "Pioggia",  "needs": ["mslp", "tp6"]},
    "t2m":      {"label": "Temperatura 2 m [°C]",              "short": "Temp. 2 m", "needs": ["t2m"]},
    "raffiche": {"label": "Raffiche [km/h] + direzione vento 10 m", "short": "Raffiche", "needs": ["gust", "u10", "v10"]},
    "cape":     {"label": "CAPE [J/kg]",                       "short": "CAPE",     "needs": ["cape"], "areas": LIMITED},
    "li":       {"label": "Lifted Index [°C]",                 "short": "Lifted",   "needs": ["li"], "areas": LIMITED},
    "shear":    {"label": "Wind Shear 10 m-500 hPa (~0-6 km) [m/s]", "short": "Shear", "needs": ["shear", "shu", "shv"], "areas": LIMITED},
    "srh":      {"label": "Elicità SRH 0-3 km [m²/s²]",        "short": "Elicità",  "needs": ["srh"], "areas": LIMITED},
}

CREDITS = {
    "gfs": "Fonte dati: NOAA / Global Forecast System",
    "ecmwf": "Contiene dati ECMWF modificati, © ECMWF, CC BY 4.0",
    "icon": "Fonte dati: Deutscher Wetterdienst (DWD), ICON; dati modificati, CC BY 4.0",
}
CLIMA_CREDIT = "Climatologia: NCEP/NCAR Reanalysis 1 (1991-2020), NOAA PSL, Boulder, Colorado, USA, https://psl.noaa.gov"
