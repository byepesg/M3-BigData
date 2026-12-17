# ============================================================
# Geometrías de Colombia para los mapas coropléticos
#
# Fuentes (gist de John Guerra, derivadas de finiterank/mapa-colombia-js y del Marco Geoestadístico del DANE):
#   - data/external/geo/gist_colombia/colombia.geo.json            33 departamentos, EPSG:4326, código DANE de 2 dígitos
#   - data/external/geo/gist_municipios/colombia-municipios.json   1 122 municipios (TopoJSON), `id` = DIVIPOLA de 5 dígitos
#
# El TopoJSON de municipios NO viene en latitud/longitud: trae las coordenadas de una proyección de d3.
# Se reproyecta ajustando un polinomio de grado 2 entre los centroides de los 32 departamentos del TopoJSON
# (sin el archipiélago, que queda fuera de la escala) y los mismos departamentos del archivo en EPSG:4326.
# Verificado: error medio de los centroides departamentales 0,006° (< 1 km); 99,7 % de los municipios
# queda dentro de su departamento. Sirve para mapas; NO para calcular áreas ni distancias.
# ============================================================
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely import transform as _shp_transform

RAIZ = Path(__file__).resolve().parents[1]
GEO = RAIZ / "data" / "external" / "geo"
DEPTOS = GEO / "gist_colombia" / "colombia.geo.json"
MPIOS_TOPO = GEO / "gist_municipios" / "colombia-municipios.json"
MPIOS_CACHE = GEO / "municipios_colombia_4326.gpkg"          # derivado: se regenera si falta
NOMBRES_DEPTO = {"ARCHIPIELAGO DE SAN ANDRES PROVIDENCIA Y SANTA CATALINA": "SAN ANDRES Y PROVIDENCIA",
                 "SANTAFE DE BOGOTA DC": "BOGOTA D.C."}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z ]", "", s).strip()


def _terminos(xy: np.ndarray, grado: int = 2) -> np.ndarray:
    x, y = xy[:, 0], xy[:, 1]
    cols = [np.ones_like(x), x, y]
    if grado >= 2:
        cols += [x * x, x * y, y * y]
    return np.column_stack(cols)


def departamentos() -> gpd.GeoDataFrame:
    """33 departamentos en EPSG:4326 con `cod_dep` (DANE, 2 dígitos) y `departamento` (mayúsculas sin tildes)."""
    d = gpd.read_file(DEPTOS).rename(columns={"DPTO": "cod_dep", "NOMBRE_DPT": "departamento"})
    d["cod_dep"] = d["cod_dep"].astype(str).str.zfill(2)
    d["clave"] = d["departamento"].map(_norm)
    return d[["cod_dep", "departamento", "clave", "geometry"]].to_crs(4326)


def municipios(forzar: bool = False) -> gpd.GeoDataFrame:
    """1 122 municipios en EPSG:4326 con `divipola` (5 dígitos), `municipio` y `cod_dep`."""
    if MPIOS_CACHE.exists() and not forzar:
        return gpd.read_file(MPIOS_CACHE)

    dep = departamentos()
    topo_mun = gpd.read_file(MPIOS_TOPO, layer="mpios")
    topo_dep = gpd.read_file(MPIOS_TOPO, layer="depts")
    topo_dep["clave"] = topo_dep["dpt"].map(_norm)
    topo_mun["clave"] = topo_mun["dpt"].map(_norm)

    # puntos de control: centroides de cada departamento en el sistema deformado y en lon/lat
    a = topo_dep.dissolve("clave").reset_index()
    b = dep.dissolve("clave").reset_index()
    j = b.merge(a[["clave", "geometry"]], on="clave", suffixes=("_real", "_topo"))
    origen = np.array([[g.centroid.x, g.centroid.y] for g in j.geometry_topo])
    destino = np.array([[g.centroid.x, g.centroid.y] for g in j.geometry_real])
    sin_isla = ~j.clave.str.contains("ARCHIPIELAGO").values
    coef, *_ = np.linalg.lstsq(_terminos(origen[sin_isla]), destino[sin_isla], rcond=None)

    def reproyectar(g):
        return _shp_transform(g, lambda xy: _terminos(xy) @ coef)

    m = topo_mun.copy()
    m["geometry"] = m.geometry.map(reproyectar)
    m = m.set_crs(4326).rename(columns={"id": "divipola", "name": "municipio"})
    m["divipola"] = m["divipola"].astype(str).str.zfill(5)
    m["cod_dep"] = m["divipola"].str[:2]
    # algunos municipios (Timbiquí 19809, Ubalá 25839) vienen en dos piezas con el mismo código: se unen
    m = (m[["divipola", "municipio", "cod_dep", "geometry"]]
         .dissolve(by="divipola", aggfunc="first").reset_index())
    m.to_file(MPIOS_CACHE, driver="GPKG")
    return m


NOMBRES_DEP = {
    "05": "Antioquia", "08": "Atlántico", "11": "Bogotá D.C.", "13": "Bolívar", "15": "Boyacá", "17": "Caldas", "18": "Caquetá",
    "19": "Cauca", "20": "Cesar", "23": "Córdoba", "25": "Cundinamarca", "27": "Chocó", "41": "Huila", "44": "La Guajira",
    "47": "Magdalena", "50": "Meta", "52": "Nariño", "54": "Norte de Santander", "63": "Quindío", "66": "Risaralda",
    "68": "Santander", "70": "Sucre", "73": "Tolima", "76": "Valle del Cauca", "81": "Arauca", "85": "Casanare",
    "86": "Putumayo", "88": "San Andrés y Providencia", "91": "Amazonas", "94": "Guainía", "95": "Guaviare",
    "97": "Vaupés", "99": "Vichada"}


def nombre_depto(cod: str) -> str:
    """Nombre del departamento con tildes a partir del código DANE de 2 dígitos."""
    return NOMBRES_DEP.get(cod, cod)
