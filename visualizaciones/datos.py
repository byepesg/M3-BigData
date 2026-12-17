# ============================================================
# Lectura y agregación de los datos que alimentan las figuras
#   - Lee los parquet de data/interim y data/processed con DuckDB (sin cargar los ~23 millones de filas en memoria)
#   - Devuelve DataFrames pequeños, ya agregados por municipio o departamento
#
# Código territorial para los mapas
#   La correspondencia Registraduría -> DANE del pipeline deja 1 010 puestos no consulares sin código DANE
#   (Cali, Cartagena, Cúcuta, Tumaco...) y asigna a San Andrés y Providencia códigos de otros municipios.
#   Aquí se corrige SOLO para dibujar, con data/external/geo/correspondencia_recuperada.csv (33 filas revisadas).
#   El pipeline no se modifica: para corregirlo en origen hay que completar el YAML de excepciones (ver README).
# ============================================================
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import duckdb
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"
RECUPERADA = DATA / "external" / "geo" / "correspondencia_recuperada.csv"
ALIAS_POLIGONO = {"27493": "27086"}      # Nuevo Belén de Bajirá (código vigente) -> Belén de Bajirá (código del polígono)
CANDIDATOS_CLAVE = {"001": "Iván Cepeda", "004": "Abelardo de la Espriella"}


def _parquet(ruta: str) -> str:
    p = DATA / ruta
    patron = p.as_posix() if p.suffix == ".parquet" else (p / "**" / "*.parquet").as_posix()
    return f"read_parquet('{patron}', hive_partitioning=true)"


@lru_cache(maxsize=1)
def _con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("PRAGMA threads=2; PRAGMA memory_limit='3GB'")
    con.register("puestos_geo", puestos_geo())
    return con


def q(sql: str) -> pd.DataFrame:
    """Consulta SQL con DuckDB; `puestos_geo` ya está registrada."""
    return _con().execute(sql).df()


def P(ruta: str) -> str:
    """Expresión FROM para un parquet del proyecto (p. ej. P('processed/puestos'))."""
    return _parquet(ruta)


# ---------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def puestos_geo() -> pd.DataFrame:
    """Un renglón por puesto con su código DIVIPOLA corregido para los mapas (`divipola`) y su departamento."""
    p = pd.read_parquet(DATA / "processed" / "puestos")
    rec = pd.read_csv(RECUPERADA, dtype=str)[["dep", "mun", "divipola", "metodo"]]
    p = p.merge(rec, on=["dep", "mun"], how="left")
    p["divipola_origen"] = p["divipola_dane"]
    p["divipola"] = p["divipola"].fillna(p["divipola_dane"]).replace(ALIAS_POLIGONO)
    p["recuperado"] = p["metodo"].notna()
    p["cod_dep"] = p["divipola"].str[:2]
    return p[["puesto_id", "dep", "mun", "zona", "puesto", "consulado", "divipola", "cod_dep", "divipola_origen",
              "recuperado", "departamento", "municipio", "nombre_puesto"]]


def _cod(nivel: str) -> str:
    if nivel not in ("mun", "dep"):
        raise ValueError("nivel debe ser 'mun' o 'dep'")
    return "g.divipola" if nivel == "mun" else "g.cod_dep"


# ---------------------------------------------------------------------------------------------------
# Datos para los mapas
# ---------------------------------------------------------------------------------------------------
def participacion(nivel: str = "mun") -> pd.DataFrame:
    """Participación del escrutinio (votos / potencial) por territorio y corporación, sin consulados ni atípicos de regla."""
    cod = _cod(nivel)
    return q(f"""
        select {cod} as cod, a.corporacion,
               sum(a.votos)::double / nullif(sum(a.potencial), 0) as participacion,
               sum(a.votos) as votos, sum(a.potencial) as potencial, count(*) as puestos
        from {P('interim/participacion_puesto')} a
        join puestos_geo g using (dep, mun, zona, puesto)
        where a.conteo = 'ESCRUTINIO' and not a.consulado and coalesce(a.atipico_regla, '') = ''
          and g.divipola is not null
        group by 1, 2""")


def votos_presidencia(nivel: str = "mun") -> pd.DataFrame:
    """Votos válidos de la primera vuelta (escrutinio) por territorio: total y por candidato."""
    cod = _cod(nivel)
    return q(f"""
        select {cod} as cod, r.candidato, sum(r.votos) as votos
        from {P('processed/resultados_puesto')} r
        join puestos_geo g using (puesto_id)
        where r.corporacion = 'PRESIDENCIA' and r.conteo = 'ESCRUTINIO' and r.es_voto_valido
          and not g.consulado and g.divipola is not null
        group by 1, 2""")


def nombres_candidatos() -> dict[str, str]:
    d = q(f"select candidato_id, nombre from {P('processed/opciones')} where corporacion = 'PRESIDENCIA' and tipo_opcion = 'CANDIDATO'")
    return dict(zip(d.candidato_id, d.nombre))


def desvios(nivel: str = "mun") -> pd.DataFrame:
    """Residuo medio (observado - esperado desde el Senado) por territorio y candidato presidencial."""
    cod = _cod(nivel)
    return q(f"""
        select {cod} as cod, d.candidato_id, avg(d.residuo) as residuo, avg(d.observado) as observado,
               avg(d.esperado) as esperado, count(*) as puestos
        from {P('processed/desvios_puesto')} d
        join puestos_geo g using (puesto_id)
        where g.divipola is not null
        group by 1, 2""")


def correcciones(nivel: str = "mun") -> pd.DataFrame:
    """Corrección preconteo -> escrutinio por territorio y corporación (votos corregidos / votos válidos)."""
    cod = _cod(nivel)
    return q(f"""
        select {cod} as cod, c.corporacion, sum(c.correccion_absoluta) as corregidos, sum(c.votos_validos) as validos,
               sum(c.correccion_absoluta)::double / nullif(sum(c.votos_validos), 0) as correccion_relativa,
               avg(c.hubo_correccion::int) as puestos_con_correccion, count(*) as puestos
        from {P('processed/correcciones_puesto')} c
        join puestos_geo g using (puesto_id)
        where g.divipola is not null
        group by 1, 2""")


def cobertura(nivel: str = "mun") -> pd.DataFrame:
    """Puestos del DIVIPOL por territorio, cuántos son aptos para P1 y cuántos se recuperaron por nombre."""
    cod = _cod(nivel)
    return q(f"""
        select {cod} as cod, count(*) as puestos, sum(c.apto_p1::int) as aptos_p1,
               sum(g.recuperado::int) as recuperados,
               sum(c.apto_p1::int)::double / count(*) as pct_apto
        from puestos_geo g
        join {P('interim/puestos_referencia')} c using (dep, mun, zona, puesto)
        where not g.consulado and g.divipola is not null
        group by 1""")


def puestos_sin_codigo() -> pd.DataFrame:
    """Puestos no consulares que siguen sin código tras la corrección (cobertura de los mapas)."""
    return q("select departamento, municipio, count(*) as puestos from puestos_geo where divipola is null and not consulado group by 1, 2 order by 3 desc")


def listas_referencia() -> dict[str, str]:
    """Lista del Senado usada como referencia en el desvío de cada candidato (la más afín a nivel nacional)."""
    d = q(f"""
        select distinct d.candidato_id, a.nombre_lista
        from {P('processed/desvios_puesto')} d
        join {P('processed/afinidad_lista_candidato')} a
          on a.lista_id = d.lista_referencia and a.candidato_id = d.candidato_id and a.ambito = 'NACIONAL'""")
    return dict(zip(d.candidato_id, d.nombre_lista))
