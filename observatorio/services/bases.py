"""Servicios de consulta del observatorio (conector 2).

Todas las páginas leen de aquí: MongoDB (detalle de puesto y búsqueda), Cassandra (consultas por territorio)
y los CSV de resultados (results/metrics y benchmarks). Las contraseñas salen de .env y solo se usan
los usuarios `lector`, que no pueden escribir.
"""
import os
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = next(p for p in Path(__file__).resolve().parents if (p / "README.md").exists() and (p / "data").is_dir())
METRICAS = RAIZ / "results" / "metrics"
BENCHMARKS = RAIZ / "benchmarks"

# Corporación -> llave de la elección en Cassandra y en los documentos de MongoDB
ELECCION_CASSANDRA = {"SENADO": "CONGRESO_2026", "CAMARA": "CONGRESO_2026", "PRESIDENCIA": "PRESIDENCIA_2026_V1"}
ELECCION_MONGO = {"SENADO": "SENADO_2026", "CAMARA": "CAMARA_2026", "PRESIDENCIA": "PRESIDENCIA_2026_V1"}
NOMBRE = {"SENADO": "Senado", "CAMARA": "Cámara", "PRESIDENCIA": "Presidencia (1.ª vuelta)",
          "SENADO_2026": "Senado", "CAMARA_2026": "Cámara", "PRESIDENCIA_2026_V1": "Presidencia (1.ª vuelta)"}
CORPORACION_DE = {v: k for k, v in ELECCION_MONGO.items()}


def _cargar_env():
    """Lee .env (o .env.local) de la raíz sin pisar variables que ya existan."""
    for nombre in (".env", ".env.local"):
        ruta = RAIZ / nombre
        if ruta.exists():
            for linea in ruta.read_text().splitlines():
                if "=" in linea and not linea.lstrip().startswith("#"):
                    clave, valor = linea.split("=", 1)
                    os.environ.setdefault(clave.strip(), valor.split(" #")[0].strip())
            return ruta
    return None


RUTA_ENV = _cargar_env()
HOST = os.environ.get("BASES_HOST", "127.0.0.1")


# ----------------------------------------------------------------------------- conexiones
@st.cache_resource(show_spinner=False)
def mongo():
    from pymongo import MongoClient
    clave = os.environ.get("MONGO_LECTOR_PASSWORD")
    if not clave:
        raise RuntimeError("Falta MONGO_LECTOR_PASSWORD en .env")
    cliente = MongoClient(f"mongodb://lector:{clave}@{HOST}:27017/elecciones", serverSelectionTimeoutMS=3000)
    cliente.admin.command("ping")
    return cliente[os.environ.get("MONGO_DB", "elecciones")]


@st.cache_resource(show_spinner=False)
def cassandra():
    from cassandra import ConsistencyLevel
    from cassandra.auth import PlainTextAuthProvider
    from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile
    from cassandra.query import dict_factory
    clave = os.environ.get("CASSANDRA_LECTOR_PASSWORD")
    if not clave:
        raise RuntimeError("Falta CASSANDRA_LECTOR_PASSWORD en .env")
    perfil = ExecutionProfile(row_factory=dict_factory, consistency_level=ConsistencyLevel.ONE, request_timeout=30)
    cluster = Cluster([HOST], auth_provider=PlainTextAuthProvider("lector", clave),
                      execution_profiles={EXEC_PROFILE_DEFAULT: perfil}, connect_timeout=5)
    return cluster.connect(os.environ.get("CASSANDRA_KEYSPACE", "elecciones"))


_preparadas = {}


def cql(sentencia, *valores):
    """Ejecuta una sentencia CQL preparada y devuelve un DataFrame."""
    sesion = cassandra()
    if sentencia not in _preparadas:
        _preparadas[sentencia] = sesion.prepare(sentencia)
    return pd.DataFrame(list(sesion.execute(_preparadas[sentencia], valores)))


def estado():
    """Disponibilidad de cada base: (bool, mensaje)."""
    salida = {}
    for nombre, f in (("MongoDB", mongo), ("Cassandra", cassandra)):
        try:
            f()
            salida[nombre] = (True, "conectada")
        except Exception as e:  # se muestra en la página; la app sigue con lo que haya
            salida[nombre] = (False, str(e).splitlines()[0][:160])
    return salida


def requiere(base):
    """Detiene la página con un aviso claro si la base no responde."""
    ok, mensaje = estado()[base]
    if not ok:
        st.error(f"{base} no responde: {mensaje}")
        st.info("Encienda las bases (README › Encender las bases en cada sesión) y recargue la página.")
        st.stop()


# ----------------------------------------------------------------------------- MongoDB
@st.cache_data(ttl=3600, show_spinner=False)
def conteo_puestos():
    return mongo().puestos.count_documents({})


@st.cache_data(ttl=3600, show_spinner=False)
def departamentos_mongo():
    return sorted(d for d in mongo().puestos.distinct("departamento") if d)


@st.cache_data(ttl=3600, show_spinner=False)
def municipios(departamento):
    return sorted(m for m in mongo().puestos.distinct("municipio", {"departamento": departamento}) if m)


@st.cache_data(ttl=3600, show_spinner=False)
def puestos(departamento, municipio):
    filas = mongo().puestos.find({"departamento": departamento, "municipio": municipio}, {"nombre": 1}).sort("nombre", 1)
    return pd.DataFrame([dict(puesto_id=d["_id"], nombre=d.get("nombre", "")) for d in filas])


@st.cache_data(ttl=3600, show_spinner=False)
def puesto(puesto_id):
    return mongo().puestos.find_one({"_id": puesto_id})


@st.cache_data(ttl=3600, show_spinner=False)
def buscar(texto, limite=200):
    """Búsqueda por nombre de candidato (índice de texto: sin tildes ni mayúsculas, palabras completas)."""
    filas = mongo().puestos.find({"$text": {"$search": texto}},
                                 {"nombre": 1, "municipio": 1, "departamento": 1}).limit(limite)
    return pd.DataFrame([dict(puesto_id=d["_id"], puesto=d.get("nombre"), municipio=d.get("municipio"),
                              departamento=d.get("departamento")) for d in filas])


def opciones_del_documento(doc, clave):
    """Filas (opción, lista, preconteo, escrutinio) de una elección dentro de un documento de puesto."""
    filas = []
    for o in doc.get("elecciones", {}).get(clave, {}).get("opciones", []):
        for c in o.get("candidatos") or []:
            filas.append(dict(opcion=c.get("nombre"), lista=o.get("nombre"), preconteo=c.get("preconteo", 0),
                              escrutinio=c.get("escrutinio", 0)))
        if o.get("voto_lista"):
            filas.append(dict(opcion="(solo por la lista)", lista=o.get("nombre"), **o["voto_lista"]))
        if o.get("votos"):
            filas.append(dict(opcion=o.get("nombre"), lista="", **o["votos"]))
    t = pd.DataFrame(filas, columns=["opcion", "lista", "preconteo", "escrutinio"])
    if len(t):
        t["diferencia"] = t.escrutinio - t.preconteo
        t = t.sort_values("escrutinio", ascending=False, ignore_index=True)
    return t


@st.cache_data(ttl=None, show_spinner="Leyendo los nombres de las listas…", persist="disk")
def listas(corporacion):
    """partido_id -> nombre de la lista, según los documentos de MongoDB."""
    k = f"elecciones.{ELECCION_MONGO[corporacion]}.opciones"
    tuberia = [{"$project": {"o": f"${k}"}}, {"$unwind": "$o"},
               {"$group": {"_id": "$o.partido_id", "nombre": {"$first": "$o.nombre"}}}]
    return {d["_id"]: d["nombre"] for d in mongo().puestos.aggregate(tuberia, allowDiskUse=True) if d["_id"]}


@st.cache_data(ttl=None, show_spinner="Leyendo los nombres de los candidatos…", persist="disk")
def candidatos(corporacion, partido_id=None):
    """candidato_id -> nombre; para el Senado, solo los de una lista (partido_id)."""
    k = f"elecciones.{ELECCION_MONGO[corporacion]}.opciones"
    tuberia = [{"$project": {"o": f"${k}"}}, {"$unwind": "$o"}]
    if partido_id:
        tuberia.append({"$match": {"o.partido_id": partido_id}})
    tuberia += [{"$unwind": "$o.candidatos"},
                {"$group": {"_id": {"p": "$o.partido_id", "c": "$o.candidatos.candidato_id"},
                            "nombre": {"$first": "$o.candidatos.nombre"}}}]
    return {(d["_id"]["p"], d["_id"]["c"]): d["nombre"] for d in mongo().puestos.aggregate(tuberia, allowDiskUse=True)}


# ----------------------------------------------------------------------------- Cassandra
@st.cache_data(ttl=None, show_spinner="Leyendo las opciones disponibles en Cassandra…", persist="disk")
def opciones_q1(corporacion):
    """opcion_id disponibles en votos_opcion_municipio para una corporación (circ-partido-candidato)."""
    t = cql("SELECT DISTINCT eleccion, corporacion, opcion_id FROM votos_opcion_municipio")
    if t.empty:
        return pd.DataFrame(columns=["opcion_id", "partido_id", "candidato_id"])
    t = t[(t.corporacion == corporacion) & (t.eleccion == ELECCION_CASSANDRA[corporacion])].copy()
    partes = t.opcion_id.str.split("-")
    t["partido_id"], t["candidato_id"] = partes.str[-2], partes.str[-1]
    return t[["opcion_id", "partido_id", "candidato_id"]].sort_values("opcion_id", ignore_index=True)


@st.cache_data(ttl=3600, show_spinner=False)
def votos_municipio(corporacion, opcion_id):
    return cql("SELECT * FROM votos_opcion_municipio WHERE eleccion=? AND corporacion=? AND opcion_id=?",
               ELECCION_CASSANDRA[corporacion], corporacion, opcion_id)


@st.cache_data(ttl=3600, show_spinner=False)
def departamentos_cassandra(corporacion):
    t = cql("SELECT DISTINCT corporacion, departamento FROM correcciones_depto")
    return sorted(t[t.corporacion == corporacion].departamento) if len(t) else []


@st.cache_data(ttl=3600, show_spinner=False)
def correcciones(corporacion, departamento, n=100):
    return cql(f"SELECT * FROM correcciones_depto WHERE corporacion=? AND departamento=? LIMIT {int(n)}",
               corporacion, departamento)


@st.cache_data(ttl=3600, show_spinner=False)
def listas_afinidad():
    t = cql("SELECT DISTINCT ambito, lista_id FROM afinidad_lista")
    return sorted(t[t.ambito == "NACIONAL"].lista_id) if len(t) else []


@st.cache_data(ttl=3600, show_spinner=False)
def afinidad(lista_id, ambito="NACIONAL"):
    return cql("SELECT * FROM afinidad_lista WHERE ambito=? AND lista_id=?", ambito, lista_id)


@st.cache_data(ttl=3600, show_spinner=False)
def candidatos_presidenciales():
    """candidato_id -> nombre, desde la tabla de afinidad (la misma fuente que los desvíos)."""
    ids = listas_afinidad()
    if not ids:
        return {}
    t = afinidad(ids[0])
    return dict(zip(t.candidato_id, t.nombre_candidato))


@st.cache_data(ttl=3600, show_spinner=False)
def desvios(candidato_id, departamento, n=100):
    return cql(f"SELECT * FROM desvios_candidato_depto WHERE candidato_id=? AND departamento=? LIMIT {int(n)}",
               candidato_id, departamento)


@st.cache_data(ttl=3600, show_spinner=False)
def mesas_puesto(puesto_id, corporacion="SENADO"):
    return cql("SELECT * FROM resultados_mesa_puesto WHERE eleccion=? AND corporacion=? AND puesto_id=?",
               ELECCION_CASSANDRA[corporacion], corporacion, puesto_id)


# ----------------------------------------------------------------------------- archivos de resultados
def leer_csv(nombre, carpeta=METRICAS):
    ruta = carpeta / nombre
    return pd.read_csv(ruta) if ruta.exists() else None


def latencias():
    """Percentiles por pieza, motor y consulta de todos los CSV de benchmarks/ en formato del conector 3."""
    partes = []
    for ruta in sorted(BENCHMARKS.glob("*.csv")):
        try:
            t = pd.read_csv(ruta)
        except Exception:
            continue
        if {"motor", "consulta_id", "latencia_ms"} <= set(t.columns):
            partes.append(t.assign(archivo=ruta.name))
    if not partes:
        return None
    t = pd.concat(partes, ignore_index=True)
    t["latencia_ms"] = pd.to_numeric(t.latencia_ms, errors="coerce")
    llave = [c for c in ["archivo", "pieza", "motor", "consulta_id"] if c in t.columns]
    return (t.groupby(llave).latencia_ms
            .agg(mediciones="count", p50_ms=lambda s: s.quantile(0.50), p95_ms=lambda s: s.quantile(0.95),
                 p99_ms=lambda s: s.quantile(0.99))
            .reset_index())
