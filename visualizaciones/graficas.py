# ============================================================
# Gráficas del proceso de preparación de los datos (Entrega 4)
#
# Cada función lee de los parquet/CSV que ya dejó el notebook, dibuja una figura y la guarda en results/figures/.
# El título dice la conclusión y sus cifras salen de los datos. Paleta y reglas: ver estilo.py.
# ============================================================
from __future__ import annotations

import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import CenteredNorm
from matplotlib.patches import Rectangle

from . import datos
from .datos import P, q
from .estilo import (AQUA, AZUL, AZULES, CMAP_AZUL, CMAP_DIV, EJE, NARANJA, OTROS, REJILLA, ROJO, SUPERFICIE, TINTA,
                     TINTA_2, abreviar, aplicar_estilo, dec, fuente, guardar, limpiar_ejes, miles, pct, titulo)

RAIZ = datos.RAIZ
COLOR_CORP = {"PRESIDENCIA": AZUL, "SENADO": NARANJA, "CAMARA": AQUA}
NOMBRE_CORP = {"PRESIDENCIA": "Presidencia", "SENADO": "Senado", "CAMARA": "Cámara"}
CAND = {"001": "Cepeda", "002": "López", "003": "Botero", "004": "De la Espriella", "005": "Lizcano", "006": "Uribe Londoño",
        "007": "Garvin", "008": "Barreras", "009": "Caicedo", "010": "Matamoros", "011": "Valencia", "012": "Fajardo", "013": "Murillo"}


def _cierre(fig, texto: str, sub: str | None, nombre: str, hueco: float = 0.05, pie: str | None = None):
    y = titulo(fig, texto, sub, y=0.995)
    fig.subplots_adjust(top=y - hueco, bottom=max(plt.rcParams['figure.subplot.bottom'], 0.17))
    fuente(fig, pie) if pie else fuente(fig)
    return guardar(fig, nombre)


def _etiqueta_barra(ax, x, y, texto, color=TINTA_2, dx=0.01, **kw):
    ax.text(x, y, texto, va="center", ha="left", fontsize=8.5, color=color, **kw)


# ---------------------------------------------------------------------------------------------------
# G1. Linaje de los datos: de 194 millones de filas a 14 mil puestos
# ---------------------------------------------------------------------------------------------------
def linaje_datos():
    aplicar_estilo()
    n = lambda ruta: int(q(f"select count(*) n from {P(ruta)}").n[0])
    etapas = [("Silver: resultados por mesa y opción", n("interim/resultados_mesa")),
              ("Resultados limpios", n("interim/resultados_limpios")),
              ("Gold: resultados por puesto y opción", n("processed/resultados_puesto")),
              ("Conteos pareados (preconteo y escrutinio)", n("interim/conteos_pareados")),
              ("Mesas con estado entre los dos conteos", n("interim/mesas")),
              ("Puestos de votación", n("processed/puestos"))]
    excl, cuar = n("interim/excluidos_limpieza"), n("interim/cuarentena")
    fig, ax = plt.subplots(figsize=(10.2, 5.6))
    y = np.arange(len(etapas))[::-1]
    for yi, (nom, v) in zip(y, etapas):
        ax.barh(yi, v, color=AZULES[4], height=0.58)
        ax.text(v * 1.18, yi, f"{miles(v)}", va="center", fontsize=9, color=TINTA)
    ax.set_xscale("log"); ax.set_xlim(5e3, 3e9)
    ax.set_yticks(y); ax.set_yticklabels([e[0] for e in etapas], fontsize=9.5, color=TINTA)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: abreviar(v)))
    limpiar_ejes(ax, "x"); ax.set_xlabel("Filas (escala logarítmica)", fontsize=9)
    ax.text(0.99, 0.04, f"En cuarentena: {miles(cuar)}   ·   Excluidos por la limpieza: {miles(excl)}", transform=ax.transAxes,
            ha="right", fontsize=9, color=TINTA, bbox=dict(boxstyle="round,pad=0.4", fc="#f3f3f3", ec="none"))
    silver, limp = etapas[0][1], etapas[1][1]
    return _cierre(fig, f"La limpieza no descartó ninguna fila: entraron {miles(silver)} y salieron {miles(limp)}"
                   if silver == limp + excl else f"La limpieza descartó {miles(silver - limp)} de {miles(silver)} filas",
                   "Filas de cada tabla del proceso (pasos 8, 12, 14 y 19). La escala es logarítmica: cada marca vale diez veces la anterior.",
                   "g01_linaje_de_los_datos")


# ---------------------------------------------------------------------------------------------------
# G2. Hallazgos de la limpieza (bitácora)
# ---------------------------------------------------------------------------------------------------
def hallazgos_limpieza():
    aplicar_estilo()
    b = pd.read_csv(RAIZ / "results" / "metrics" / "e4_bitacora_limpieza.csv")
    unidad = {6: "votos", 7: "filas", 9: "mesas", 10: "puestos", 11: "puestos", 12: "mesas"}
    b["valor"] = np.where(b.filas_afectadas > 0, b.filas_afectadas, b.votos_afectados)
    b["unidad"] = [unidad.get(p, "filas") if f > 0 else "votos" for p, f in zip(b.paso, b.filas_afectadas)]
    hay = b[b.valor > 0].sort_values("valor", ascending=True).reset_index(drop=True)
    sin = b[b.valor == 0]
    fig, ax = plt.subplots(figsize=(11.2, 5.6))
    for i, r in hay.iterrows():
        ax.hlines(i, 1, r.valor, color=AZULES[3], lw=2.2)
        ax.plot(r.valor, i, "o", ms=9, color=AZULES[4], mec=SUPERFICIE, mew=1.5, zorder=3)
        ax.text(r.valor * 1.35, i, f"{miles(r.valor)} {r.unidad}", va="center", fontsize=9.5, color=TINTA)
    ax.set_yticks(range(len(hay)))
    ax.set_yticklabels([f"Paso {r.paso} · " + "\n".join(textwrap.wrap(r.problema, 44)) for r in hay.itertuples()], fontsize=9)
    ax.set_xscale("log"); ax.set_xlim(1, 3e8); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: abreviar(v)))
    limpiar_ejes(ax, "x"); ax.set_xlabel("Registros marcados o tratados (escala logarítmica; la unidad va junto a cada cifra)", fontsize=9)
    ax.text(0.0, -0.17, "Sin hallazgos (0 registros) en los pasos " + ", ".join(str(int(p)) for p in sorted(set(sin.paso))) + ".",
            transform=ax.transAxes, fontsize=8.5, color=TINTA_2, va="top")
    top = hay.iloc[-1]
    tot = int(q(f"select count(*) n from {P('interim/resultados_limpios')}").n[0])
    return _cierre(fig, f"Lo que más pesa en la limpieza es el código DANE faltante: {pct(top.valor / tot)} de las filas",
                   "Bitácora de la limpieza (tabla 43). Nada se elimina: los casos dudosos se marcan y cada paso conserva su motivo.",
                   "g02_hallazgos_de_la_limpieza")


# ---------------------------------------------------------------------------------------------------
# G3. Código DANE: qué puestos quedaron sin código y cómo se recuperaron para los mapas
# ---------------------------------------------------------------------------------------------------
def codigo_dane():
    aplicar_estilo()
    g = datos.puestos_geo()
    ok = int(((g.divipola_origen.notna()) & ~g.recuperado & ~g.consulado).sum())
    rec = int((g.recuperado & g.divipola_origen.isna()).sum())
    mal = int((g.recuperado & g.divipola_origen.notna()).sum())
    con = int(g.consulado.sum())
    seg = [("Código DANE correcto", ok, AZULES[4]), ("Sin código: se asignó por nombre", rec, NARANJA),
           ("Código de otro municipio: se corrigió", mal, ROJO), ("Consulados (no aplica)", con, OTROS)]
    fig = plt.figure(figsize=(11.6, 6.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.55, 1.0], hspace=0.4, left=0.2, right=0.95, bottom=0.1)
    a1, a2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    tot = sum(s[1] for s in seg); x0 = 0
    for nom, v, c in seg:
        a1.barh(0, v, left=x0, color=c, height=0.5, edgecolor=SUPERFICIE, linewidth=2)
        x0 += v
    a1.text(tot * 0.4, 0, f"{miles(seg[0][1])} con código DANE correcto", ha="center", va="center", fontsize=9.5, color="white", fontweight="bold")
    # los tres segmentos pequeños se rotulan debajo, en filas, con su color
    for k, (nom, v, c) in enumerate(seg[1:]):
        yy = -0.45 - k * 0.38
        a1.add_patch(Rectangle((tot * 0.0, yy - 0.1), tot * 0.012, 0.2, color=c, clip_on=False))
        a1.text(tot * 0.02, yy, f"{miles(v)} · {nom}", va="center", fontsize=9, color=TINTA)
    a1.set_xlim(0, tot); a1.set_ylim(-1.5, 0.4); a1.axis("off")
    a1.set_title(f"{miles(tot)} puestos de votación", fontsize=10.5, loc="left")
    r = (g[g.recuperado & g.divipola_origen.isna()].groupby(["municipio", "departamento"]).size().reset_index(name="p")
         .sort_values("p", ascending=False).head(9).iloc[::-1])
    a2.barh(r.municipio.str.title(), r.p, color=NARANJA, height=0.62)
    for i, v in enumerate(r.p):
        a2.text(v + r.p.max() * 0.012, i, str(v), va="center", fontsize=9, color=TINTA_2)
    a2.set_xlim(0, r.p.max() * 1.1); a2.xaxis.set_visible(False); a2.grid(False)
    for s in ("bottom", "left"):
        a2.spines[s].set_visible(False)
    a2.tick_params(length=0, labelsize=9.5)
    a2.set_title("Municipios con más puestos sin código en la correspondencia del pipeline", fontsize=10.5, loc="left")
    top3 = ", ".join(r.municipio.str.title().iloc[::-1].head(3))
    fig.subplots_adjust(top=0.78)
    y = titulo(fig, f"{miles(rec)} puestos quedaron sin código DANE, entre ellos los de {top3}",
               "Para los mapas se asignó el código por nombre (33 municipios revisados a mano). El pipeline no se modificó: falta completar el YAML de excepciones.",
               y=0.995)
    fig.subplots_adjust(top=y - 0.07); fuente(fig)
    return guardar(fig, "g03_codigo_dane_faltante")


# ---------------------------------------------------------------------------------------------------
# G4. Participación por puesto y atípicos (paso 10)
# ---------------------------------------------------------------------------------------------------
def participacion_atipicos():
    aplicar_estilo()
    d = q(f"""select corporacion, participacion, coalesce(atipico_regla, '') <> '' as atipico
              from {P('interim/participacion_puesto')} where conteo = 'ESCRUTINIO' and not consulado and participacion is not null""")
    fig, axs = plt.subplots(1, 3, figsize=(13.4, 4.6), sharey=False)
    bins = np.linspace(0, 1.25, 63)
    for ax, k in zip(axs, ["PRESIDENCIA", "SENADO", "CAMARA"]):
        x = d[d.corporacion == k]
        dentro = x[x.participacion <= 1].participacion; fuera = x[x.participacion > 1].participacion
        ax.hist(dentro, bins=bins, color=COLOR_CORP[k], edgecolor=SUPERFICIE, linewidth=0.4)
        ax.hist(fuera, bins=bins, color=ROJO, edgecolor=SUPERFICIE, linewidth=0.4)
        ax.axvline(1, color=TINTA_2, lw=0.8)
        med = x.participacion.median()
        ax.axvline(med, color=TINTA, lw=1.2)
        ymax = ax.get_ylim()[1]
        ax.text(0.03, ymax * 0.95, f"mediana {pct(med, 1)}", fontsize=8.5, color=TINTA, va="top", ha="left", bbox=dict(boxstyle="round,pad=0.25", fc=SUPERFICIE, ec="none"))
        n_at = int(x.atipico.sum())
        ax.text(1.02, ymax * 0.55, f"{n_at} puestos\n> 100 %\n(marcados)", fontsize=8.5, color=ROJO, va="center", ha="left", fontweight="bold")
        ax.set_title(NOMBRE_CORP[k], fontsize=11, loc="left")
        ax.set_xlim(0, 1.25); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        limpiar_ejes(ax, "y"); ax.set_xlabel("Participación del puesto (votos / potencial)", fontsize=8.5)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: miles(v)))
    axs[0].set_ylabel("Puestos", fontsize=9)
    nn = d.groupby("corporacion").atipico.sum()
    return _cierre(fig, f"Solo entre {int(nn.min())} y {int(nn.max())} puestos por corporación superan el 100 % de participación; el resto se concentra alrededor del {pct(d.participacion.median(), 0)}",
                   "Distribución de la participación por puesto en el escrutinio, sin consulados. En rojo, los puestos con más votos que potencial: se marcan y se excluyen de P1, sin borrar sus votos.",
                   "g04_participacion_y_atipicos", hueco=0.07)


# ---------------------------------------------------------------------------------------------------
# G5. Mesas que solo tienen un conteo (paso 9)
# ---------------------------------------------------------------------------------------------------
def mesas_un_conteo():
    aplicar_estilo()
    d = q(f"select corporacion, estado, count(*) n from {P('interim/mesas')} group by all")
    tot = d.groupby("corporacion").n.sum()
    amb = d[d.estado == "AMBOS_CONTEOS"].set_index("corporacion").n
    estados = [("SIN_PRECONTEO", "Con votos solo en el escrutinio"), ("SIN_VOTOS", "Sin votos en ningún conteo")]
    fig, ax = plt.subplots(figsize=(10.4, 4.8))
    ancho, orden = 0.3, ["SENADO", "CAMARA"]
    y = np.arange(len(estados))[::-1]
    for j, k in enumerate(orden):
        v = [int(d[(d.corporacion == k) & (d.estado == e)].n.sum()) for e, _ in estados]
        pos = y + (0.5 - j) * ancho
        ax.barh(pos, v, height=ancho * 0.86, color=COLOR_CORP[k], label=NOMBRE_CORP[k])
        for p, vi in zip(pos, v):
            ax.text(vi + 8, p, str(vi), va="center", fontsize=8.5, color=TINTA)
    ax.set_yticks(y); ax.set_yticklabels([e[1] for e in estados], fontsize=9.5)
    limpiar_ejes(ax, "x"); ax.set_xlabel("Mesas", fontsize=9); ax.set_xlim(0, 700)
    ax.legend(loc="lower right", ncol=1, fontsize=9)
    sin = int(d[~d.estado.isin(["AMBOS_CONTEOS"])].n.sum()); total = int(tot.sum())
    return _cierre(fig, f"Solo {pct(sin / total, 2)} de las mesas no tiene los dos conteos: {miles(sin)} de {miles(total)}",
                   f"Mesas sin pareja entre preconteo y escrutinio. No se rellenan: se marcan como no aptas para P2. En Presidencia las {miles(int(amb['PRESIDENCIA']))} mesas tienen los dos conteos.",
                   "g05_mesas_en_un_solo_conteo")


# ---------------------------------------------------------------------------------------------------
# G6. Puestos aptos para P1: embudo y sensibilidad del umbral
# ---------------------------------------------------------------------------------------------------
def embudo_p1():
    aplicar_estilo()
    r = q(f"select * from {P('interim/puestos_referencia')}")
    crit = [("En ambos DIVIPOL con el mismo nombre", r.en_ambos_divipol & r.mismo_nombre),
            ("Potencial > 0 y variación < 5 %", r.cambio_potencial.abs() < 0.05),
            ("No es consulado", ~r.consulado),
            ("Votos en Senado y en Presidencia", r.votos_senado & r.votos_presidencia),
            ("Sin atípicos de regla", ~r.atipico_regla)]
    acum, filas = pd.Series(True, index=r.index), [("Puestos en algún DIVIPOL", len(r))]
    for nom, c in crit:
        acum &= c.fillna(False); filas.append((nom, int(acum.sum())))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.4, 5.2), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.38})
    y = np.arange(len(filas))[::-1]
    cols = [CMAP_AZUL(v) for v in np.linspace(0.32, 1.0, len(filas))]
    for yi, (nom, v), c in zip(y, filas, cols):
        a1.barh(yi, v, color=c, height=0.62)
        a1.text(v + 150, yi, f"{miles(v)}  ({pct(v / filas[0][1], 0)})", va="center", fontsize=9, color=TINTA)
    a1.set_yticks(y); a1.set_yticklabels([f[0] for f in filas], fontsize=9.5)
    a1.set_xlim(0, filas[0][1] * 1.28); a1.xaxis.set_visible(False); a1.grid(False)
    for s in ("bottom", "left"):
        a1.spines[s].set_visible(False)
    a1.tick_params(length=0)
    a1.set_title("Criterios acumulados (paso 11)", fontsize=10.5, loc="left")
    # panel B: cambio del potencial y umbrales
    x = r.cambio_potencial.dropna().clip(-0.4, 0.4)
    bins = np.linspace(-0.4, 0.4, 81)
    a2.hist(x, bins=bins, color=AZULES[3], edgecolor=SUPERFICIE, linewidth=0.3)
    for u, a in [(0.10, 0.10), (0.05, 0.22), (0.02, 0.40)]:
        a2.axvspan(-u, u, color=AZULES[4], alpha=a, lw=0)
        dentro = int((r.cambio_potencial.abs() < u).sum())
        a2.text(u, a2.get_ylim()[1] * (0.94 if u == 0.10 else 0.82 if u == 0.05 else 0.70), f" ±{u:.0%}: {miles(dentro)}", fontsize=8.5, color=TINTA, va="top", ha="left")
    a2.set_xlim(-0.4, 0.4); a2.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.0%}".replace("+0%", "0 %").replace("%", " %")))
    limpiar_ejes(a2, "y"); a2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: miles(v)))
    a2.set_xlabel("Cambio del potencial de votantes del puesto, de Senado a Presidencia", fontsize=8.5); a2.set_ylabel("Puestos", fontsize=9)
    a2.set_title("Cuántos puestos entran según el umbral de cambio del potencial", fontsize=10.5, loc="left")
    apto = filas[-1][1]
    return _cierre(fig, f"{miles(apto)} de {miles(filas[0][1])} puestos son comparables entre Senado y Presidencia ({pct(apto / filas[0][1], 0)})",
                   "El DIVIPOL cambia entre las dos elecciones. Un puesto es apto para P1 si cumple los cinco criterios, en este orden. Las franjas muestran la sensibilidad al umbral del criterio 2.",
                   "g06_embudo_de_puestos_para_p1", hueco=0.06)


# ---------------------------------------------------------------------------------------------------
# G7. Correcciones entre preconteo y escrutinio por corporación (P2 / H2)
# ---------------------------------------------------------------------------------------------------
def correcciones_por_corporacion():
    aplicar_estilo()
    c = q(f"select corporacion, correccion_relativa, hubo_correccion, mesas_cambio_atipico from {P('processed/correcciones_puesto')}")
    orden = ["PRESIDENCIA", "SENADO", "CAMARA"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.6, 4.8), gridspec_kw={"width_ratios": [0.8, 1.3], "wspace": 0.28})
    p = c.groupby("corporacion").hubo_correccion.mean().reindex(orden)
    a1.barh(range(3)[::-1], p.values, color=[COLOR_CORP[k] for k in orden], height=0.55)
    for i, v in zip(range(3)[::-1], p.values):
        a1.text(v + 0.015, i, pct(v, 0), va="center", fontsize=10, color=TINTA, fontweight="bold")
    a1.set_yticks(range(3)[::-1]); a1.set_yticklabels([NOMBRE_CORP[k] for k in orden], fontsize=10)
    a1.set_xlim(0, 1.0); a1.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    limpiar_ejes(a1, "x"); a1.set_title("Puestos donde el escrutinio cambió algún voto", fontsize=10.5, loc="left")
    meds = {}
    # ECDF de la corrección relativa (solo puestos con corrección), eje logarítmico
    for k in orden:
        x = np.sort(c[(c.corporacion == k) & c.hubo_correccion & (c.correccion_relativa > 0)].correccion_relativa.values)
        ecdf = np.arange(1, len(x) + 1) / len(x)
        a2.plot(x, ecdf, color=COLOR_CORP[k], lw=2.2)
        med = np.median(x); meds[k] = med
        a2.plot([med], [0.5], "o", color=COLOR_CORP[k], ms=7, mec=SUPERFICIE, mew=1.5, zorder=4)
    a2.text(meds["PRESIDENCIA"] * 0.75, 0.56, f"Presidencia\nmediana {pct(meds['PRESIDENCIA'], 2)}", color=TINTA, fontsize=9, ha="right", va="bottom")
    a2.text(meds["SENADO"] * 1.5, 0.44, f"Senado y Cámara (curvas casi iguales)\nmedianas {pct(meds['SENADO'], 2)} y {pct(meds['CAMARA'], 2)}", color=TINTA, fontsize=9, ha="left", va="top")
    a2.set_xscale("log"); a2.set_xlim(1e-4, 1.2); a2.axhline(0.5, color=EJE, lw=0.8)
    a2.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.2%}".replace(".", ",") if v < 0.01 else f"{v:.0%}"))
    a2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    limpiar_ejes(a2, "both"); a2.set_xlabel("Corrección relativa del puesto: Σ|escrutinio − preconteo| / votos válidos (escala logarítmica)", fontsize=8.5)
    a2.set_ylabel("Parte de los puestos con corrección", fontsize=9)
    a2.set_title("Cuánto se corrige, entre los puestos que cambian", fontsize=10.5, loc="left")
    return _cierre(fig, f"La Presidencia casi no se corrige ({pct(p['PRESIDENCIA'], 0)} de los puestos); el Senado y la Cámara sí ({pct(p['SENADO'], 0)} y {pct(p['CAMARA'], 0)})",
                   "Corrección entre el preconteo y el escrutinio por puesto (paso 15). Un tarjetón con muchas opciones se corrige con más frecuencia y en mayor magnitud: apoya H2.",
                   "g07_correcciones_por_corporacion", hueco=0.07)


# ---------------------------------------------------------------------------------------------------
# G8. Afinidad entre listas del Senado y candidatos presidenciales (paso 16)
# ---------------------------------------------------------------------------------------------------
def afinidad_heatmap():
    aplicar_estilo()
    a = q(f"select * from {P('processed/afinidad_lista_candidato')} where ambito = 'NACIONAL'")
    m = a.pivot_table(index="nombre_lista", columns="candidato_id", values="afinidad")
    votos = q(f"""select candidato, sum(votos) v from {P('processed/resultados_puesto')}
                  where corporacion = 'PRESIDENCIA' and conteo = 'ESCRUTINIO' and tipo_opcion = 'CANDIDATO' group by 1""").set_index("candidato").v
    cols = [c for c in votos.sort_values(ascending=False).index if c in m.columns]
    m = m[cols]
    m = m.loc[m.max(axis=1).sort_values(ascending=False).index]
    m = m.head(14)
    fig, ax = plt.subplots(figsize=(11.6, 7.2))
    norm = CenteredNorm(vcenter=0, halfrange=1.0)
    im = ax.pcolormesh(np.arange(m.shape[1] + 1), np.arange(m.shape[0] + 1), m.values[::-1], cmap=CMAP_DIV, norm=norm, edgecolors=SUPERFICIE, linewidth=1.5)
    ax.set_xticks(np.arange(m.shape[1]) + 0.5); ax.set_xticklabels([CAND[c] for c in cols], rotation=35, ha="right", fontsize=9.5)
    ax.set_yticks(np.arange(m.shape[0]) + 0.5); ax.set_yticklabels([n.title().replace("Del", "del") if len(n) < 40 else n.title()[:38] + "…" for n in m.index[::-1]], fontsize=9)
    ax.xaxis.tick_top(); ax.tick_params(length=0, labelbottom=False, labeltop=True); ax.xaxis.set_label_position("top")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.grid(False)
    for i, lista in enumerate(m.index[::-1]):
        for j, c in enumerate(cols):
            v = m.loc[lista, c]
            if abs(v) >= 0.5:
                ax.text(j + 0.5, i + 0.5, dec(v, 2), ha="center", va="center", fontsize=8.5, color="white" if abs(v) > 0.7 else TINTA, fontweight="bold")
    # contorno en la lista más afín de cada candidato (entre las que se muestran)
    for j, c in enumerate(cols):
        if m[c].max() < 0.3:
            continue
        i = list(m.index[::-1]).index(m[c].idxmax())
        ax.add_patch(Rectangle((j + 0.04, i + 0.04), 0.92, 0.92, fill=False, ec=TINTA, lw=1.4))
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.025, pad=0.03, shrink=0.5, aspect=35)
    cb.outline.set_visible(False); cb.ax.tick_params(length=0, labelsize=8, colors=TINTA_2); cb.ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: '0' if abs(v) < 1e-9 else dec(v, 2, True)))
    cb.set_label("Afinidad: correlación ponderada entre la cuota de la lista y la del candidato por puesto", fontsize=8.5, color=TINTA_2)
    mejor = a.loc[a.groupby("candidato_id").afinidad.idxmax()].set_index("candidato_id")
    best = mejor.loc[["001", "004"]]
    return _cierre(fig, f"Cepeda se parece al {best.loc['001', 'nombre_lista'].title()} ({dec(best.loc['001', 'afinidad'], 2)}) y se opone al Centro Democrático ({dec(m.loc[m.index[m.index.str.contains('CENTRO DEMOCR', case=False)][0], '001'], 2)})",
                   f"De la Espriella, al contrario, se parece al {best.loc['004', 'nombre_lista'].title()} ({dec(best.loc['004', 'afinidad'], 2)}). Afinidad nacional entre {m.shape[0]} listas del Senado y los candidatos presidenciales. "
                   "Azul: votan juntos en los mismos puestos; rojo: se excluyen. El recuadro marca la lista más afín de cada candidato (solo si supera 0,3).",
                   "g08_afinidad_senado_presidencia", hueco=0.1)


# ---------------------------------------------------------------------------------------------------
# G9. Desvíos de cada candidato respecto de su lista afín (paso 16)
# ---------------------------------------------------------------------------------------------------
def desvios_por_candidato():
    aplicar_estilo()
    d = q(f"select candidato_id, residuo from {P('processed/desvios_puesto')}")
    r = (d.assign(alto=d.residuo > 2, bajo=d.residuo < -2).groupby("candidato_id")
         .agg(alto=("alto", "mean"), bajo=("bajo", "mean"), n=("residuo", "size")).reset_index())
    r["nombre"] = r.candidato_id.map(CAND)
    r = r.sort_values("alto", ascending=True)
    fig, ax = plt.subplots(figsize=(10.8, 5.6))
    yy = np.arange(len(r))
    ax.barh(yy, r.alto, color=AZULES[4], height=0.6)
    ax.barh(yy, -r.bajo, color=ROJO, height=0.6)
    for yi, hi, lo in zip(yy, r.alto, r.bajo):
        ax.text(hi + 0.002, yi, pct(hi, 1), va="center", fontsize=8.5, color=TINTA_2)
        ax.text(-lo - 0.002, yi, pct(lo, 1), va="center", ha="right", fontsize=8.5, color=TINTA_2)
    ax.axvline(0, color=EJE, lw=1)
    ax.set_yticks(yy); ax.set_yticklabels(r.nombre, fontsize=9.5)
    lim = max(r.alto.max(), r.bajo.max()) * 1.25
    ax.set_xlim(-lim, lim); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{abs(v):.0%}"))
    limpiar_ejes(ax, "x"); ax.set_xlabel("Parte de los puestos aptos con desvío mayor a 2 desviaciones estándar", fontsize=9)
    ax.text(-lim * 0.98, len(r) - 0.35, "← por debajo de lo que predice su lista", fontsize=8.5, color=ROJO, ha="left", fontweight="bold")
    ax.text(lim * 0.98, len(r) - 0.35, "por encima →", fontsize=8.5, color=AZULES[4], ha="right", fontweight="bold")
    top = r.sort_values("alto").iloc[-1]
    return _cierre(fig, f"{top.nombre} rinde muy por encima de su lista afín en el {pct(top.alto, 1)} de los puestos",
                   f"Desvío estandarizado por puesto de cada candidato frente a su lista de referencia del Senado (RF-10), sobre {miles(int(r.n.iloc[0]))} puestos aptos. "
                   "Con una distribución normal se esperaría cerca de 2,3 % en cada lado.",
                   "g09_desvios_por_candidato", hueco=0.06)


# ---------------------------------------------------------------------------------------------------
# G10. Latencia de las consultas en las bases NoSQL (paso 19)
# ---------------------------------------------------------------------------------------------------
def latencia_consultas():
    aplicar_estilo()
    b = pd.concat([pd.read_csv(RAIZ / "benchmarks" / "pieza_2.csv"), pd.read_csv(RAIZ / "benchmarks" / "pieza_3.csv")])
    g = (b.groupby(["motor", "consulta_id"]).latencia_ms.agg(p5=lambda s: s.quantile(.05), p50="median", p95=lambda s: s.quantile(.95), n="size").reset_index())
    g = g.sort_values("p50", ascending=False).reset_index(drop=True)
    color = {"MongoDB": AZUL, "Cassandra": NARANJA}
    fig, ax = plt.subplots(figsize=(10.8, 4.0))
    for i, r in g.iterrows():
        yi = len(g) - 1 - i
        ax.hlines(yi, r.p5, r.p95, color=color[r.motor], lw=5, alpha=0.35, capstyle="round")
        ax.plot(r.p50, yi, "o", ms=11, color=color[r.motor], mec=SUPERFICIE, mew=2, zorder=3)
        ax.text(r.p95 * 1.12, yi, f"mediana {dec(r.p50, 1)} ms  ·  p95 {dec(r.p95, 1)} ms", va="center", fontsize=9, color=TINTA)
    ax.set_yticks(range(len(g))[::-1]); ax.set_yticklabels([f"{r.consulta_id}\n({r.motor})" for r in g.itertuples()], fontsize=9.5)
    ax.set_xscale("log"); ax.set_xlim(1.5, 800); ax.set_ylim(-0.6, len(g) - 0.4); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}"))
    limpiar_ejes(ax, "x"); ax.set_xlabel("Latencia por consulta, en milisegundos (escala logarítmica; la franja va del percentil 5 al 95)", fontsize=9)
    n = int(g.n.iloc[0])
    return _cierre(fig, f"Las tres consultas responden en menos de {int(np.ceil(g.p50.max()))} ms de mediana, con 50 consultas en paralelo",
                   f"{miles(n)} repeticiones de cada consulta, con concurrencia 50. Son consultas distintas en cada motor, así que esta figura no compara MongoDB con Cassandra: muestra la cola (p95) de cada una.",
                   "g10_latencia_de_consultas", hueco=0.06)


def generar_graficas() -> list:
    return [f() for f in (linaje_datos, hallazgos_limpieza, codigo_dane, participacion_atipicos, mesas_un_conteo,
                          embudo_p1, correcciones_por_corporacion, afinidad_heatmap, desvios_por_candidato, latencia_consultas)]
