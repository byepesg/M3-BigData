# ============================================================
# Estilo común de las figuras del proyecto
#   - Paleta categórica validada (ranuras 1-3 para mapas y dispersiones: validan "todos contra todos")
#   - Rampas secuenciales de un solo tono (claro -> oscuro) y divergente azul <-> rojo con punto medio gris
#   - Formato numérico en español (separador de miles con espacio, coma decimal)
# ============================================================
from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb

# ---- Superficie y tinta (modo claro) -------------------------------------------------------------
SUPERFICIE = "#ffffff"
TINTA = "#191919"           # texto principal
TINTA_2 = "#666666"         # ejes, leyendas, subtítulos
REJILLA = "#e7e7e7"
EJE = "#c2c2c2"
SIN_DATO = "#e4e4e4"        # municipios sin dato: gris neutro, nunca un color de serie

# ---- Categórica (orden fijo; nunca se cicla) ------------------------------------------------------
AZUL, NARANJA, AQUA, AMARILLO, MAGENTA, VERDE, VIOLETA, ROJO = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
OTROS = "#9c9c9c"

# ---- Secuencial azul (pasos 100 a 700) y naranja (derivada de la ranura 2) --------------------------
AZULES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
NARANJAS = ["#fde4d6", "#fbc3a4", "#f89d6f", "#f47230", "#d55a1a", "#a8420e", "#7a2f08"]

# ---- Divergente azul <-> rojo con punto medio gris -------------------------------------------------
DIV_AZUL = ["#0e3d7e", "#1757ac", "#2370cd", "#6aabf1", "#cce3fd"]
DIV_ROJO = ["#fbd0d0", "#f59a9b", "#ec4647", "#b92d2e", "#841c1d"]
MEDIO = "#efefef"

CMAP_AZUL = LinearSegmentedColormap.from_list("secuencial_azul", AZULES)
CMAP_NARANJA = LinearSegmentedColormap.from_list("secuencial_naranja", NARANJAS)
# Polaridad: valores positivos -> azul, negativos -> rojo (rojo oscuro en el extremo negativo)
CMAP_DIV = LinearSegmentedColormap.from_list(
    "divergente", [DIV_ROJO[4], DIV_ROJO[2], DIV_ROJO[1], DIV_ROJO[0], MEDIO, DIV_AZUL[4], DIV_AZUL[3], DIV_AZUL[2], DIV_AZUL[0]])

# Carpeta de salida de las figuras (la del proyecto)
RAIZ = Path(__file__).resolve().parents[1]
FIGURAS = RAIZ / "results" / "figures"


def aplicar_estilo() -> None:
    """Parámetros globales de matplotlib: marcas finas, rejilla recesiva, tipografía sans del sistema."""
    mpl.rcParams.update({
        "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE, "savefig.facecolor": SUPERFICIE,
        "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 10, "text.color": TINTA, "axes.labelcolor": TINTA_2, "axes.titlecolor": TINTA,
        "xtick.color": TINTA_2, "ytick.color": TINTA_2, "axes.edgecolor": EJE,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8,
        "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.7, "grid.linestyle": "-",
        "axes.axisbelow": True, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "legend.fontsize": 9, "figure.dpi": 110, "savefig.dpi": 200,
        "lines.linewidth": 2, "axes.unicode_minus": False,
    })


# ---- Formato en español ---------------------------------------------------------------------------
def miles(x, dec: int = 0) -> str:
    """12 345 678 (con espacio fino) y coma decimal."""
    s = f"{x:,.{dec}f}".replace(",", "\u202f").replace(".", ",")
    return s


def dec(x, n: int = 1, signo: bool = False) -> str:
    """Número con coma decimal (y signo menos tipográfico)."""
    s = f"{x:+.{n}f}" if signo else f"{x:.{n}f}"
    return s.replace("-", "\u2212").replace(".", ",")


def pct(x, dec: int = 1) -> str:
    return f"{100 * x:.{dec}f}".replace(".", ",") + " %"


def abreviar(x: float) -> str:
    """1 234 -> 1,2 mil; 3 400 000 -> 3,4 M (para etiquetas cortas)."""
    a = abs(x)
    if a >= 1e6:
        return f"{x / 1e6:.1f}".replace(".", ",") + " M"
    if a >= 1e3:
        return f"{x / 1e3:.1f}".replace(".", ",") + " mil"
    return f"{x:.0f}"


# ---- Utilidades de composición ---------------------------------------------------------------------
def titulo(fig, texto: str, subtitulo: str | None = None, x: float = 0.01, y: float = 0.985) -> float:
    """Título que dice la conclusión (no el nombre del gráfico) y subtítulo con el contexto.
    Ambos se parten en líneas según el ancho de la figura, para que no la ensanchen."""
    import textwrap
    ancho = fig.get_figwidth()
    t_lineas = textwrap.wrap(texto, max(20, int(ancho * 8.2)))
    fig.text(x, y, "\n".join(t_lineas), ha="left", va="top", fontsize=15, fontweight="bold", color=TINTA, linespacing=1.15)
    if subtitulo:
        alto = fig.get_figheight()
        dy = (len(t_lineas) * 0.30 + 0.12) / alto           # pulgadas de título -> fracción de la figura
        s_lineas = textwrap.wrap(subtitulo, max(30, int(ancho * 12.5)))
        fig.text(x, y - dy, "\n".join(s_lineas), ha="left", va="top", fontsize=10, color=TINTA_2, linespacing=1.3)
        return y - dy - len(s_lineas) * 0.19 / alto
    return y - (len(t_lineas) * 0.30 + 0.12) / fig.get_figheight()


def fuente(fig, texto: str = "Fuente: Registraduría Nacional del Estado Civil (2026) y DANE; procesamiento del proyecto.",
           x: float = 0.01, y: float = 0.008) -> None:
    fig.text(x, y, texto, ha="left", va="bottom", fontsize=7.5, color=TINTA_2)


def limpiar_ejes(ax, rejilla: str | None = "y") -> None:
    ax.grid(False)
    if rejilla:
        ax.grid(True, axis=rejilla)
    ax.tick_params(length=0)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(EJE)


def guardar(fig, nombre: str, carpeta: Path | None = None) -> Path:
    """Guarda la figura en results/figures/<nombre>.png (200 dpi)."""
    carpeta = carpeta or FIGURAS
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{nombre}.png"
    fig.savefig(ruta, bbox_inches="tight", pad_inches=0.25)
    return ruta


def aclarar(color: str, f: float = 0.55) -> str:
    """Mezcla un color con la superficie (para tonos de apoyo)."""
    r, g, b = to_rgb(color)
    return mpl.colors.to_hex((r + (1 - r) * f, g + (1 - g) * f, b + (1 - b) * f))
