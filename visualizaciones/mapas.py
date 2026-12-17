# ============================================================
# Mapas coropléticos (municipios y departamentos de Colombia)
#
# Reglas de diseño (guía dataviz del proyecto):
#   - magnitud: rampa de UN tono, claro -> oscuro; polaridad: azul <-> gris <-> rojo; identidad: tonos fijos por entidad
#   - sin dato: gris neutro (nunca un color de serie) y se dice cuántos territorios son
#   - el título dice la conclusión; el subtítulo, qué se mide y cómo
#   - las cifras de los títulos se calculan de los datos, no se escriben a mano
# ============================================================
from __future__ import annotations

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import CenteredNorm, Normalize, to_rgb
from matplotlib.patches import Patch

from . import datos, geo
from .estilo import (AZULES, CMAP_AZUL, CMAP_DIV, CMAP_NARANJA, NARANJAS, OTROS, SIN_DATO, SUPERFICIE, TINTA,
                     TINTA_2, aplicar_estilo, dec, fuente, guardar, miles, pct, titulo)

LIM_X = (-79.3, -66.7)          # sin el archipiélago de San Andrés (va en un recuadro)
LIM_Y = (-4.45, 12.85)
LIM_ISLA = ((-82.0, -81.15), (12.3, 13.65))
CIUDADES = {"Bogotá": (-74.07, 4.71), "Medellín": (-75.57, 6.25), "Cali": (-76.53, 3.45), "Barranquilla": (-74.78, 10.96),
            "Cartagena": (-75.51, 10.39), "Cúcuta": (-72.50, 7.89), "Bucaramanga": (-73.12, 7.12), "Pasto": (-77.28, 1.21),
            "Leticia": (-69.94, -4.21), "Quibdó": (-76.65, 5.69), "Villavicencio": (-73.63, 4.15)}
CEPEDA, ABELARDO = "001", "004"
COLOR_CAND = {CEPEDA: AZULES[4], ABELARDO: NARANJAS[3]}


# ---------------------------------------------------------------------------------------------------
# Piezas comunes
# ---------------------------------------------------------------------------------------------------
def _geom(nivel: str = "mun") -> gpd.GeoDataFrame:
    return geo.municipios() if nivel == "mun" else geo.departamentos().rename(columns={"cod_dep": "divipola"})


def _unir(gdf: gpd.GeoDataFrame, df: pd.DataFrame, cols: list[str]) -> gpd.GeoDataFrame:
    return gdf.merge(df[["cod", *cols]], left_on="divipola", right_on="cod", how="left")


def _norma(valores, centro: float | None = None, q=(2, 98), minimo_cero: bool = False):
    v = pd.Series(valores).dropna()
    if centro is not None:
        h = np.nanpercentile(np.abs(v - centro), q[1])
        return CenteredNorm(vcenter=centro, halfrange=h), "both"
    lo, hi = np.nanpercentile(v, q)
    if minimo_cero:
        lo = 0
    return Normalize(lo, hi), ("max" if minimo_cero else "both")


def _ciudades(ax, nombres=("Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena", "Cúcuta", "Leticia"), tam=7):
    for n in nombres:
        x, y = CIUDADES[n]
        ax.plot(x, y, "o", ms=2.6, color=TINTA, mec=SUPERFICIE, mew=0.6, zorder=6)
        ax.annotate(n, (x, y), xytext=(4, 2), textcoords="offset points", fontsize=tam, color=TINTA, zorder=7,
                    bbox=dict(boxstyle="round,pad=0.12", fc=SUPERFICIE, ec="none", alpha=0.7))


def _recuadro_isla(ax, gdf, col=None, cmap=None, norm=None, color=None):
    isla = ax.inset_axes([0.0, 0.0, 0.2, 0.19])
    gdf.plot(ax=isla, color=SIN_DATO, linewidth=0.2, edgecolor=SUPERFICIE)
    if color is not None:
        sel = gdf[color.notna()]
        sel.plot(ax=isla, color=color[color.notna()], linewidth=0.2, edgecolor=SUPERFICIE)
    else:
        gdf[gdf[col].notna()].plot(ax=isla, column=col, cmap=cmap, norm=norm, linewidth=0.2, edgecolor=SUPERFICIE)
    isla.set_xlim(*LIM_ISLA[0]); isla.set_ylim(*LIM_ISLA[1]); isla.set_aspect(1 / np.cos(np.deg2rad(12.9)))
    isla.set_xticks([]); isla.set_yticks([]); isla.set_xlabel(""); isla.set_ylabel(""); isla.grid(False)
    for s in isla.spines.values():
        s.set_visible(True); s.set_color("#c2c2c2"); s.set_linewidth(0.6)
    isla.text(0.04, 0.97, "San Andrés y Providencia", transform=isla.transAxes, fontsize=6, color=TINTA_2, va="top")


def _marco(ax):
    ax.set_xlim(*LIM_X); ax.set_ylim(*LIM_Y); ax.set_aspect(1 / np.cos(np.deg2rad(4.5)))
    ax.set_xlabel(""); ax.set_ylabel(""); ax.axis("off"); ax.set_anchor("N")


def _dibujar(ax, gdf: gpd.GeoDataFrame, col: str, cmap, norm, deptos: gpd.GeoDataFrame, ciudades: bool = True,
             sin_dato=SIN_DATO, borde: float = 0.06):
    """Capa base gris (sin dato) + polígonos con valor + contorno departamental + recuadro de San Andrés."""
    gdf.plot(ax=ax, color=sin_dato, linewidth=borde, edgecolor=SUPERFICIE)
    gdf[gdf[col].notna()].plot(ax=ax, column=col, cmap=cmap, norm=norm, linewidth=borde, edgecolor=SUPERFICIE)
    deptos.boundary.plot(ax=ax, linewidth=0.45, color="#2b2b2b", alpha=0.5)
    _marco(ax)
    if ciudades:
        _ciudades(ax)
    _recuadro_isla(ax, gdf, col=col, cmap=cmap, norm=norm)


def _lienzo(n: int, alto: float = 9.0):
    """Figura con n paneles de mapa; el ancho se calcula con la proporción de Colombia (~0,70 alto:ancho)."""
    ancho = n * 0.70 * alto * 0.78 + 0.9
    fig, axs = plt.subplots(1, n, figsize=(ancho, alto))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.19, wspace=0.03)
    return fig, (axs if n > 1 else [axs])


def _barra(fig, cmap, norm, etiqueta: str, extend: str = "neither", fmt=None, x0: float = 0.28, ancho: float = 0.44, y: float = 0.125):
    cax = fig.add_axes([x0, y, ancho, 0.014])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal", extend=extend)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=8, colors=TINTA_2)
    if fmt:
        cb.formatter = plt.FuncFormatter(lambda v, _: fmt(v)); cb.update_ticks()
    cb.set_label(etiqueta, fontsize=8.5, color=TINTA_2)
    return cb


def _ajustar(fig, y_inferior: float, hueco: float = 0.075) -> None:
    """Baja los mapas lo necesario para que no los pise el título (que puede ocupar 2-4 líneas)."""
    fig.subplots_adjust(top=min(0.9, y_inferior - hueco))


def _panel_titulo(ax, texto: str, sub: str | None = None):
    ax.annotate(texto, (0.0, 1.0), xycoords="axes fraction", xytext=(0, 17 if sub else 6), textcoords="offset points",
                fontsize=11.5, fontweight="bold", color=TINTA, va="bottom")
    if sub:
        ax.annotate(sub, (0.0, 1.0), xycoords="axes fraction", xytext=(0, 4), textcoords="offset points",
                    fontsize=8.5, color=TINTA_2, va="bottom")


def _nota_sin_dato(fig, n_sin: int, n_total: int, extra: str = "", x=0.01, y=0.03):
    import textwrap
    txt = (f"Gris: sin dato ({n_sin} de {n_total} municipios). No se dibujan 4 municipios nuevos sin polígono "
           f"(Norosí, Guachené, San José de Uré, Tuchín){('. ' + extra) if extra else ''}.")
    fig.text(x, y, "\n".join(textwrap.wrap(txt, max(50, int(fig.get_figwidth() * 15)))), fontsize=7.5, color=TINTA_2,
             ha="left", va="bottom", linespacing=1.2)


# ---------------------------------------------------------------------------------------------------
# 1. Participación del escrutinio: Senado y Presidencia
# ---------------------------------------------------------------------------------------------------
def mapa_participacion(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    d = datos.participacion("mun").pivot(index="cod", columns="corporacion", values="participacion")
    s = datos.participacion("dep").groupby("corporacion")[["votos", "potencial"]].sum(); nac = s.votos / s.potencial
    gdf = _unir(mun, d.reset_index().rename(columns={"cod": "cod"}), ["SENADO", "PRESIDENCIA"])
    norm, ext = _norma(np.r_[gdf.SENADO.dropna(), gdf.PRESIDENCIA.dropna()])

    fig, axs = _lienzo(2)
    for ax, col, nombre in zip(axs, ["SENADO", "PRESIDENCIA"], ["Senado (8 de marzo)", "Presidencia, 1.ª vuelta (31 de mayo)"]):
        _dibujar(ax, gdf, col, CMAP_AZUL, norm, dep)
        _panel_titulo(ax, nombre, f"Participación nacional: {pct(nac[col])}")
    _barra(fig, CMAP_AZUL, norm, "Votos del escrutinio / potencial de votantes del puesto", ext, lambda v: f"{v:.0%}")
    sen, prs = nac["SENADO"], nac["PRESIDENCIA"]
    n_sin = int(gdf.PRESIDENCIA.isna().sum())
    _ajustar(fig, titulo(fig, f"La primera vuelta presidencial movilizó {dec(abs(prs - sen) * 100)} puntos {'más' if prs > sen else 'menos'} que el Senado",
           "Participación por municipio, escrutinio, sin consulados ni puestos con participación mayor al 100 %. Misma escala en los dos mapas.", y=0.995))
    _nota_sin_dato(fig, n_sin, len(gdf))
    fuente(fig)
    return guardar(fig, "mapa_01_participacion") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 2. Cambio de participación Presidencia - Senado
# ---------------------------------------------------------------------------------------------------
def mapa_cambio_participacion(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    d = datos.participacion("mun").pivot(index="cod", columns="corporacion", values="participacion")
    d["dif"] = (d["PRESIDENCIA"] - d["SENADO"]) * 100
    gdf = _unir(mun, d.reset_index(), ["dif"])
    norm, ext = _norma(gdf["dif"], centro=0)
    mas = (gdf["dif"] > 0).sum() / gdf["dif"].notna().sum()
    top = gdf.nlargest(1, "dif").iloc[0]
    fig, (ax,) = _lienzo(1)
    _dibujar(ax, gdf, "dif", CMAP_DIV, norm, dep)
    _barra(fig, CMAP_DIV, norm, "Participación Presidencia − Senado (puntos porcentuales)", ext, lambda v: "0" if abs(v) < 1e-9 else dec(v, 0, True))
    _ajustar(fig, titulo(fig, f"En el {pct(mas, 0)} de los municipios votó más gente en la presidencial que en el Senado",
           f"Mayor aumento: {top['municipio'].title()} ({dec(top['dif'], 1, True)} puntos). Azul: más participación en Presidencia; rojo: más en el Senado.",
           y=0.995), 0.03)
    _nota_sin_dato(fig, int(gdf['dif'].isna().sum()), len(gdf))
    fuente(fig)
    return guardar(fig, "mapa_02_cambio_participacion") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 3. Quién ganó en cada municipio y con qué margen
# ---------------------------------------------------------------------------------------------------
def _votos_candidatos(nivel="mun") -> pd.DataFrame:
    v = datos.votos_presidencia(nivel).pivot_table(index="cod", columns="candidato", values="votos", aggfunc="sum", fill_value=0)
    total = v.sum(axis=1)
    return pd.DataFrame({"validos": total, "c001": v.get(CEPEDA, 0) / total, "c004": v.get(ABELARDO, 0) / total,
                         "v001": v.get(CEPEDA, 0), "v004": v.get(ABELARDO, 0),
                         "lider": v.idxmax(axis=1), "cuota_lider": v.max(axis=1) / total}).reset_index()


def _leyenda_ganador(fig, ramas):
    """Leyenda fuera del mapa: una fila por ganador, tres tonos = cuota del ganador."""
    lax = fig.add_axes([0.16, 0.115, 0.68, 0.085]); lax.axis("off"); lax.set_xlim(0, 1); lax.set_ylim(0, 1)
    lax.text(0.0, 0.93, "Cuota del ganador en los votos válidos del municipio", fontsize=8.5, color=TINTA_2, va="top")
    for i, (cand, etiqueta) in enumerate([(CEPEDA, "Iván Cepeda"), (ABELARDO, "Abelardo de la Espriella")]):
        y0 = 0.52 - i * 0.30
        lax.text(0.0, y0 + 0.07, etiqueta, fontsize=8.5, color=TINTA, va="center")
        for j, c in enumerate(ramas[cand]):
            lax.add_patch(plt.Rectangle((0.40 + j * 0.16, y0 - 0.05), 0.15, 0.24, color=c, lw=0))
    for j, tt in enumerate(["menos de 50 %", "50 a 65 %", "más de 65 %"]):
        lax.text(0.475 + j * 0.16, -0.14, tt, fontsize=7, color=TINTA_2, ha="center", va="top", clip_on=False)


def mapa_ganador(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    nom = datos.nombres_candidatos()
    v = _votos_candidatos("mun")
    v["ganador"] = np.where(v.lider.isin([CEPEDA, ABELARDO]), v.lider, "otro")
    v["cuota"] = v.cuota_lider
    cortes = [0.0, 0.50, 0.65, 1.01]                                      # tres intensidades por ganador
    ramas = {CEPEDA: [AZULES[1], AZULES[3], AZULES[5]], ABELARDO: [NARANJAS[1], NARANJAS[3], NARANJAS[5]], "otro": [OTROS] * 3}
    v["color"] = [ramas[g][min(2, max(0, np.searchsorted(cortes, c, side="right") - 1))] for g, c in zip(v.ganador, v.cuota)]
    gdf = mun.merge(v[["cod", "ganador", "cuota", "color", "validos", "v001", "v004"]], left_on="divipola", right_on="cod", how="left")

    fig, (ax,) = _lienzo(1, 9.4)
    fig.subplots_adjust(bottom=0.27)
    gdf.plot(ax=ax, color=SIN_DATO, linewidth=0.06, edgecolor=SUPERFICIE)
    gdf[gdf.color.notna()].plot(ax=ax, color=gdf[gdf.color.notna()].color, linewidth=0.06, edgecolor=SUPERFICIE)
    dep.boundary.plot(ax=ax, linewidth=0.45, color="#2b2b2b", alpha=0.5)
    _marco(ax); _ciudades(ax); _recuadro_isla(ax, gdf, color=gdf.color)

    _leyenda_ganador(fig, ramas)

    conta = v.ganador.value_counts()
    p_c = v.loc[v.ganador == CEPEDA, "validos"].sum() / v.validos.sum()
    p_a = v.loc[v.ganador == ABELARDO, "validos"].sum() / v.validos.sum()
    _ajustar(fig, titulo(fig, f"De la Espriella ganó en {conta.get(ABELARDO, 0)} municipios y Cepeda en {conta.get(CEPEDA, 0)}",
           f"Ganador por municipio, escrutinio de la 1.ª vuelta, sin consulados. Los municipios de De la Espriella suman el {pct(p_a, 0)} de los votos válidos "
           f"y los de Cepeda el {pct(p_c, 0)}.", y=0.995), 0.03)
    _nota_sin_dato(fig, int(gdf.color.isna().sum()), len(gdf))
    fuente(fig)
    return guardar(fig, "mapa_03_ganador_municipal") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 4. Cuota de cada candidato (dos ramas, dos mapas)
# ---------------------------------------------------------------------------------------------------
def mapa_voto_candidatos(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    v = _votos_candidatos("mun")
    gdf = mun.merge(v[["cod", "c001", "c004"]], left_on="divipola", right_on="cod", how="left")
    hi = float(np.nanpercentile(np.r_[gdf.c001.dropna(), gdf.c004.dropna()], 99))
    norm = Normalize(0, hi)
    fig, axs = _lienzo(2)
    nac = datos.votos_presidencia("dep").groupby("candidato").votos.sum(); tot = nac.sum()
    for ax, col, cmap, cand, nombre in [(axs[0], "c001", CMAP_AZUL, CEPEDA, "Iván Cepeda"), (axs[1], "c004", CMAP_NARANJA, ABELARDO, "Abelardo de la Espriella")]:
        _dibujar(ax, gdf, col, cmap, norm, dep)
        _panel_titulo(ax, nombre, f"{pct(nac[cand] / tot)} de los votos válidos en el país (sin consulados)")
    _barra(fig, CMAP_AZUL, norm, "Cuota de Cepeda en los votos válidos del municipio", "max", lambda x: f"{x:.0%}", x0=0.06, ancho=0.34)
    _barra(fig, CMAP_NARANJA, norm, "Cuota de De la Espriella en los votos válidos del municipio", "max", lambda x: f"{x:.0%}", x0=0.60, ancho=0.34)
    corr = gdf[["c001", "c004"]].corr().iloc[0, 1]
    forma = "casi como un espejo" if corr < -0.8 else ("de forma opuesta" if corr < -0.4 else "sin un patrón claramente opuesto")
    _ajustar(fig, titulo(fig, f"Los dos finalistas se reparten el territorio {forma}",
           f"Cuota de los votos válidos por municipio. Correlación entre los dos mapas: {dec(corr, 2)}. Misma escala (0 a {pct(hi, 0)}) para comparar.", y=0.995))
    _nota_sin_dato(fig, int(gdf.c001.isna().sum()), len(gdf))
    fuente(fig)
    return guardar(fig, "mapa_04_voto_candidatos") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 5. Desvíos Senado -> Presidencia (P1)
# ---------------------------------------------------------------------------------------------------
def mapa_desvios(min_puestos: int = 3, guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    d = datos.desvios("mun")
    d = d[d.puestos >= min_puestos]
    lista = datos.listas_referencia()
    nom = {CEPEDA: "Iván Cepeda", ABELARDO: "Abelardo de la Espriella"}
    todos = np.r_[d[d.candidato_id == CEPEDA].residuo, d[d.candidato_id == ABELARDO].residuo]
    norm, ext = _norma(todos, centro=0)
    fig, axs = _lienzo(2)
    for ax, cand in zip(axs, [CEPEDA, ABELARDO]):
        x = d[d.candidato_id == cand][["cod", "residuo"]]
        gdf = _unir(mun, x, ["residuo"])
        _dibujar(ax, gdf, "residuo", CMAP_DIV, norm, dep)
        _panel_titulo(ax, nom[cand], f"Esperado a partir de: {lista[cand].title()}")
    _barra(fig, CMAP_DIV, norm, "Desvío estandarizado medio del municipio (0 = lo que predice su lista afín del Senado)", ext,
           lambda v: "0" if abs(v) < 1e-9 else dec(v, 1, True))
    _ajustar(fig, titulo(fig, "Donde cada candidato rindió más (azul) o menos (rojo) de lo que su lista del Senado predecía",
           f"Residuo estandarizado por puesto (paso 16), promediado por municipio con al menos {min_puestos} puestos aptos para P1. "
           "El azul es voto presidencial por encima de lo esperado.", y=0.995))
    fuente(fig, "Fuente: Registraduría Nacional del Estado Civil (2026) y DANE; procesamiento del proyecto. Gris: municipios sin puestos aptos suficientes.")
    return guardar(fig, "mapa_05_desvios_senado_presidencia") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 6. Correcciones del conteo por corporación (P2 / H2)
# ---------------------------------------------------------------------------------------------------
def mapa_correcciones(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    c = datos.correcciones("mun")
    s = datos.correcciones("dep").groupby("corporacion")[["corregidos", "validos"]].sum(); nac = s.corregidos / s.validos
    todos = c.correccion_relativa
    norm = Normalize(0, float(np.nanpercentile(todos, 97)))
    orden = [("PRESIDENCIA", "Presidencia"), ("SENADO", "Senado"), ("CAMARA", "Cámara")]
    fig, axs = _lienzo(3, 8.6)
    for ax, (clave, nombre) in zip(axs, orden):
        gdf = _unir(mun, c[c.corporacion == clave], ["correccion_relativa"])
        _dibujar(ax, gdf, "correccion_relativa", CMAP_AZUL, norm, dep, ciudades=False, borde=0.04)
        _panel_titulo(ax, nombre, f"Nacional: {pct(nac[clave], 2)} de los votos válidos")
    _barra(fig, CMAP_AZUL, norm, "Votos corregidos entre preconteo y escrutinio / votos válidos", "max", lambda v: f"{v:.0%}")
    _ajustar(fig, titulo(fig, "El conteo se corrige mucho más en el Senado y la Cámara que en la Presidencia",
           "Corrección relativa por municipio (Σ|escrutinio − preconteo| / votos válidos, mesas aptas para P2). Misma escala en los tres mapas.", y=0.995))
    fuente(fig)
    return guardar(fig, "mapa_06_correcciones_conteo") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 7. Cobertura de P1: qué parte del país entra al análisis
# ---------------------------------------------------------------------------------------------------
def mapa_cobertura(guardar_png: bool = True):
    aplicar_estilo()
    mun, dep = _geom("mun"), geo.departamentos()
    c = datos.cobertura("mun")
    gdf = _unir(mun, c, ["pct_apto", "puestos", "aptos_p1", "recuperados"])
    norm = Normalize(0, 1)
    tot_p, tot_a = c.puestos.sum(), c.aptos_p1.sum()
    bajos = gdf[gdf.pct_apto < 0.5]
    fig, (ax,) = _lienzo(1, 9.4)
    _dibujar(ax, gdf, "pct_apto", CMAP_AZUL, norm, dep)
    _barra(fig, CMAP_AZUL, norm, "Puestos del municipio aptos para comparar Senado y Presidencia", "neither", lambda v: f"{v:.0%}")
    _ajustar(fig, titulo(fig, f"Solo {pct(tot_a / tot_p, 0)} de los puestos entra al análisis de P1; en {len(bajos)} municipios son menos de la mitad",
           f"{miles(tot_a)} de {miles(tot_p)} puestos no consulares cumplen los cinco criterios del paso 11.", y=0.995), 0.03)
    _nota_sin_dato(fig, int(gdf.pct_apto.isna().sum()), len(gdf))
    fuente(fig)
    return guardar(fig, "mapa_07_cobertura_p1") if guardar_png else fig


# ---------------------------------------------------------------------------------------------------
# 8. Departamentos: mapa + ranking (correcciones del Senado)
# ---------------------------------------------------------------------------------------------------
def mapa_departamentos_correcciones(guardar_png: bool = True, corporacion: str = "SENADO"):
    aplicar_estilo()
    dep = geo.departamentos()
    c = datos.correcciones("dep")
    c = c[c.corporacion == corporacion]
    gdf = dep.merge(c[["cod", "correccion_relativa"]], left_on="cod_dep", right_on="cod", how="left")
    gdf["nombre"] = gdf.cod_dep.map(geo.nombre_depto)
    norm = Normalize(0, float(gdf.correccion_relativa.max()))
    fig = plt.figure(figsize=(13.0, 8.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.85, 1.0], wspace=0.30, left=0.02, right=0.97, top=0.84, bottom=0.17)
    ax = fig.add_subplot(gs[0]); axb = fig.add_subplot(gs[1])
    gdf.plot(ax=ax, column="correccion_relativa", cmap=CMAP_AZUL, norm=norm, linewidth=0.5, edgecolor=SUPERFICIE)
    ax.set_xlim(-82.0, -66.7); ax.set_ylim(*LIM_Y); ax.set_aspect(1 / np.cos(np.deg2rad(4.5))); ax.axis("off"); ax.set_anchor("N")
    # etiquetas solo en los extremos (la tabla de barras lleva todos los valores)
    q_alto, q_bajo = gdf.correccion_relativa.nlargest(5).min(), gdf.correccion_relativa.nsmallest(3).max()
    pt = gdf.geometry.representative_point()
    for (x, y), v, n in zip(zip(pt.x, pt.y), gdf.correccion_relativa, gdf.nombre):
        if v >= q_alto or v <= q_bajo:
            ax.annotate(f"{n}\n{pct(v, 1)}", (x, y), ha="center", va="center", fontsize=7, color=TINTA, linespacing=1.0, zorder=5,
                        bbox=dict(boxstyle="round,pad=0.18", fc=SUPERFICIE, ec="none", alpha=0.82))
    _barra(fig, CMAP_AZUL, norm, "Votos corregidos / votos válidos", "neither", lambda v: f"{v:.0%}", x0=0.06, ancho=0.30, y=0.085)
    r = gdf.sort_values("correccion_relativa")
    y = np.arange(len(r))
    axb.barh(y, r.correccion_relativa, color=AZULES[4], height=0.62)
    axb.set_yticks(y); axb.set_yticklabels(r.nombre, fontsize=8.5); axb.tick_params(length=0)
    for yi, v in zip(y, r.correccion_relativa):
        axb.text(v + norm.vmax * 0.012, yi, pct(v, 1), va="center", fontsize=8, color=TINTA_2)
    axb.set_xlim(0, norm.vmax * 1.12); axb.xaxis.set_visible(False); axb.grid(False)
    for s in ("left", "bottom"):
        axb.spines[s].set_visible(False)
    nombre = {"SENADO": "el Senado", "CAMARA": "la Cámara", "PRESIDENCIA": "la Presidencia"}[corporacion]
    hi, lo = r.iloc[-1], r.iloc[0]
    titulo(fig, f"En {nombre}, {hi.nombre} corrige {dec(hi.correccion_relativa / lo.correccion_relativa, 0)} veces más votos que {lo.nombre}",
           "Corrección relativa por departamento entre el preconteo y el escrutinio (Σ|escrutinio − preconteo| / votos válidos).", y=0.985)
    fuente(fig)
    return guardar(fig, f"mapa_08_departamentos_correcciones_{corporacion.lower()}") if guardar_png else fig


def generar_mapas() -> list:
    return [f() for f in (mapa_participacion, mapa_cambio_participacion, mapa_ganador, mapa_voto_candidatos,
                          mapa_desvios, mapa_correcciones, mapa_cobertura, mapa_departamentos_correcciones)]
