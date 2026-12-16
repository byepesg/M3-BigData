"""
Consultas de referencia a MongoDB y Cassandra (Q1, Q2 y Q3 de la Entrega 1).

Funciona en macOS, Linux y Windows (dentro de WSL2). Requisitos:
  - las dos bases encendidas y cargadas (notebook de la Entrega 4, pasos 17 y 18);
  - .env.local en la raíz del repositorio (lo crea preparar_bases.sh / preparar_bases_wsl2.sh);
  - el .venv del proyecto activado (pymongo y cassandra-driver).

Uso, desde la raíz del repositorio:
  python consultas_bases.py                         # todas las consultas, valores por defecto
  python consultas_bases.py --solo mongo            # solo MongoDB (o: --solo cassandra)
  python consultas_bases.py --departamento "BOGOTA D.C." --puesto 16-001-01-01 --candidato 002
  python consultas_bases.py --medir 200             # además mide la latencia (200 repeticiones por consulta)
"""
import argparse, os, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_colwidth", 45)

# --------------------------------------------------------------------------- argumentos
p = argparse.ArgumentParser(description="Consultas Q1–Q3 a MongoDB y Cassandra")
p.add_argument("--solo", choices=["mongo", "cassandra"], help="consultar una sola base")
p.add_argument("--departamento", default="ANTIOQUIA", help="nombre como en el DIVIPOL, en mayúsculas (por defecto ANTIOQUIA)")
p.add_argument("--corporacion", default="SENADO", choices=["SENADO", "CAMARA", "PRESIDENCIA"])
p.add_argument("--puesto", default="01-001-01-01", help="puesto_id dep-mun-zona-puesto (por defecto 01-001-01-01)")
p.add_argument("--candidato", default="001", help="código del candidato presidencial (001 = Iván Cepeda)")
p.add_argument("--lista", default="03063", help="código de la lista al Senado (03063 = Pacto Histórico)")
p.add_argument("--buscar", default="cepeda", help="texto para la búsqueda de candidatos por nombre")
p.add_argument("--opcion", help="opcion_id para Q1 en Cassandra (circ-partido-candidato); si se omite, se arma con MongoDB")
p.add_argument("--medir", type=int, default=0, help="repeticiones para medir la latencia (0 = no medir)")
a = p.parse_args()

# --------------------------------------------------------------------------- .env.local
raiz = next((d for d in [Path.cwd(), *Path.cwd().parents] if (d / "README.md").exists() and (d / "data").is_dir()), None)
if raiz is None:
    sys.exit("Ejecute el script desde el repositorio M3-BigData")
env = raiz / ".env.local"
if not env.exists():
    sys.exit(f"No existe {env}: ejecute primero preparar_bases.sh (macOS) o preparar_bases_wsl2.sh (Windows/WSL2)")
for linea in env.read_text().splitlines():
    if "=" in linea and not linea.lstrip().startswith("#"):
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

def titulo(texto):
    print("\n" + "=" * 100 + f"\n{texto}\n" + "=" * 100)

tiempos = []
def medir(motor, consulta, funcion):
    """Ejecuta una vez y muestra el resultado; con --medir, repite y guarda la latencia."""
    resultado = funcion()
    if a.medir:
        for _ in range(min(20, a.medir)):        # calentamiento: no se mide
            funcion()
        ms = []
        for _ in range(a.medir):
            t0 = time.perf_counter(); funcion(); ms.append((time.perf_counter() - t0) * 1000)
        tiempos.append(dict(motor=motor, consulta=consulta, repeticiones=a.medir, p50_ms=np.percentile(ms, 50),
                            p95_ms=np.percentile(ms, 95), p99_ms=np.percentile(ms, 99)))
    return resultado

# =========================================================================== MongoDB
if a.solo in (None, "mongo"):
    from pymongo import MongoClient
    uri = f"mongodb://lector:{os.environ['MONGO_LECTOR_PASSWORD']}@127.0.0.1:27017/elecciones"
    db = MongoClient(uri, serverSelectionTimeoutMS=5000).elecciones
    print(f"MongoDB: {db.puestos.count_documents({}):,} documentos en elecciones.puestos")
    ES = {"locale": "es", "strength": 1}                  # sin distinguir tildes ni mayúsculas

    # Q2 · detalle de un puesto en las dos elecciones
    titulo(f"MongoDB · Q2 · Detalle del puesto {a.puesto}")
    doc = medir("MongoDB", "Q2 detalle de un puesto", lambda: db.puestos.find_one({"_id": a.puesto}))
    if not doc:
        print("No existe ese puesto")
    else:
        print(f"{doc['nombre']} · {doc['municipio']} ({doc['departamento']}) · DANE {doc.get('divipola_dane')}")
        print("Comparable:", doc.get("comparable"), "| Correcciones:", doc.get("correcciones"))
        for eleccion, e in doc["elecciones"].items():
            filas = []
            for o in e["opciones"]:
                if o.get("candidatos"):
                    filas += [dict(opcion=c.get("nombre"), lista=o.get("nombre"), preconteo=c["preconteo"], escrutinio=c["escrutinio"])
                              for c in o["candidatos"]]
                if o.get("voto_lista"):
                    filas.append(dict(opcion="(solo lista)", lista=o.get("nombre"), **o["voto_lista"]))
                if o.get("votos"):
                    filas.append(dict(opcion=o.get("nombre"), lista="", **o["votos"]))
            t = pd.DataFrame(filas).sort_values("escrutinio", ascending=False).head(8)
            print(f"\n{eleccion}: potencial {e.get('potencial')}, votantes {e.get('votantes')}, mesas {e.get('n_mesas')} — 8 opciones con más votos")
            print(t.to_string(index=False))

    # Q1 · votos de un candidato por municipio
    clave_p = "elecciones.PRESIDENCIA_2026_V1.opciones"
    titulo(f"MongoDB · Q1 · Votos del candidato presidencial {a.candidato} por municipio (10 municipios con más votos)")
    tuberia = [{"$unwind": f"${clave_p}"}, {"$unwind": f"${clave_p}.candidatos"},
               {"$match": {f"{clave_p}.candidatos.candidato_id": a.candidato}},
               {"$group": {"_id": {"departamento": "$departamento", "municipio": "$municipio"},
                           "nombre": {"$first": f"${clave_p}.candidatos.nombre"},
                           "escrutinio": {"$sum": f"${clave_p}.candidatos.escrutinio"},
                           "preconteo": {"$sum": f"${clave_p}.candidatos.preconteo"}}},
               {"$sort": {"escrutinio": -1}}, {"$limit": 10}]
    r = medir("MongoDB", "Q1 votos de una opción por municipio", lambda: list(db.puestos.aggregate(tuberia)))
    print(pd.DataFrame([{**x["_id"], "candidato": x["nombre"], "preconteo": x["preconteo"], "escrutinio": x["escrutinio"]} for x in r]).to_string(index=False))

    # Q3 · 100 puestos con mayor corrección en un departamento
    titulo(f"MongoDB · Q3 · Puestos con mayor corrección ({a.corporacion}) en {a.departamento} (primeros 10 de 100)")
    campo = f"correcciones.{a.corporacion}"
    r = medir("MongoDB", "Q3 100 puestos con mayor corrección",
              lambda: list(db.puestos.find({"departamento": a.departamento, campo: {"$ne": None}},
                                           {"nombre": 1, "municipio": 1, campo: 1}).collation(ES).sort(campo, -1).limit(100)))
    print(pd.DataFrame([dict(puesto=x["_id"], nombre=x["nombre"], municipio=x["municipio"],
                             correccion_relativa=x["correcciones"][a.corporacion]) for x in r[:10]]).to_string(index=False))

    # Búsqueda de candidatos por nombre (índice de texto, RF-15)
    titulo(f"MongoDB · Búsqueda por nombre: «{a.buscar}» (5 puestos)")
    r = db.puestos.find({"$text": {"$search": a.buscar}}, {"nombre": 1, "municipio": 1, "departamento": 1}).limit(5)
    print(pd.DataFrame(list(r)).to_string(index=False))

# =========================================================================== Cassandra
if a.solo in (None, "cassandra"):
    from cassandra.cluster import Cluster
    from cassandra.auth import PlainTextAuthProvider
    from cassandra import ConsistencyLevel
    from cassandra.query import SimpleStatement
    cluster = Cluster(["127.0.0.1"], auth_provider=PlainTextAuthProvider("lector", os.environ["CASSANDRA_LECTOR_PASSWORD"]))
    cs = cluster.connect("elecciones")
    cs.default_consistency_level = ConsistencyLevel.ONE   # Entrega 2: lectura con consistencia ONE
    def cql(sentencia, *valores):
        return pd.DataFrame(list(cs.execute(cs.prepare(sentencia), valores)))
    print("\nCassandra: conectada al keyspace elecciones")

    # Q1 · votos de una opción por municipio (una sola partición)
    opcion = a.opcion
    if opcion is None and a.solo is None and doc:        # el código de partido del candidato sale del documento de MongoDB
        partido = next((o["partido_id"] for o in doc["elecciones"]["PRESIDENCIA_2026_V1"]["opciones"]
                        for c in o.get("candidatos", []) if c["candidato_id"] == a.candidato), None)
        opcion = f"0-{partido}-{a.candidato}" if partido else None
    if opcion is None:
        print("\n(Q1 en Cassandra necesita el opcion_id: ejecute sin --solo cassandra o páselo con --opcion 0-<partido>-<candidato>)")
    else:
        titulo(f"Cassandra · Q1 · Votos de la opción {opcion} por municipio (10 municipios con más votos)")
        t = medir("Cassandra", "Q1 votos de una opción por municipio",
                  lambda: cql("SELECT * FROM votos_opcion_municipio WHERE eleccion=? AND corporacion=? AND opcion_id=?",
                              "PRESIDENCIA_2026_V1", "PRESIDENCIA", opcion))
        print(t.sort_values("votos", ascending=False).head(10)[["departamento", "municipio", "divipola", "votos", "participacion"]].to_string(index=False))

    # Q2 · resultados de un puesto, mesa por mesa (Senado)
    titulo(f"Cassandra · Q2 · Puesto {a.puesto}, mesa por mesa (Senado): votos por mesa y conteo")
    t = medir("Cassandra", "Q2 resultados de un puesto por mesa",
              lambda: cql("SELECT * FROM resultados_mesa_puesto WHERE eleccion=? AND corporacion=? AND puesto_id=?",
                          "CONGRESO_2026", "SENADO", a.puesto))
    if t.empty:
        print("Sin filas: las tablas de mesa solo tienen los departamentos cargados (CASSANDRA_DEPTOS_MESA)")
    else:
        print(t.pivot_table(index="mesa", columns="conteo", values="votos", aggfunc="sum").head(10).to_string())

    # Q3 · 100 puestos con mayor corrección (orden ya guardado en disco)
    titulo(f"Cassandra · Q3 · Puestos con mayor corrección ({a.corporacion}) en {a.departamento} (primeros 10 de 100)")
    t = medir("Cassandra", "Q3 100 puestos con mayor corrección",
              lambda: cql("SELECT * FROM correcciones_depto WHERE corporacion=? AND departamento=? LIMIT 100",
                          a.corporacion, a.departamento))
    print(t.head(10)[["nombre_puesto", "municipio", "correccion_relativa", "puesto_id"]].to_string(index=False))

    # Q3 (P1) · puestos con mayor desvío de un candidato en un departamento
    titulo(f"Cassandra · Q3 · Puestos con mayor desvío del candidato {a.candidato} en {a.departamento} (primeros 10)")
    t = cql("SELECT * FROM desvios_candidato_depto WHERE candidato_id=? AND departamento=? LIMIT 100", a.candidato, a.departamento)
    print(t.head(10)[["nombre_puesto", "municipio", "residuo", "puesto_id"]].to_string(index=False))

    # Afinidad · candidatos más afines a una lista al Senado
    titulo(f"Cassandra · Candidatos más afines a la lista {a.lista} (nivel nacional)")
    t = cql("SELECT * FROM afinidad_lista WHERE ambito=? AND lista_id=?", "NACIONAL", a.lista)
    print(t[["nombre_candidato", "afinidad", "n_puestos"]].to_string(index=False))

    # Valores disponibles, para saber qué escribir en los parámetros
    titulo("Cassandra · Departamentos disponibles en correcciones_depto")
    t = pd.DataFrame(list(cs.execute(SimpleStatement("SELECT DISTINCT corporacion, departamento FROM correcciones_depto"))))
    print(", ".join(sorted(t[t.corporacion == a.corporacion].departamento)))
    cluster.shutdown()

# =========================================================================== latencia
if tiempos:
    titulo(f"Latencia (secuencial, {a.medir} repeticiones por consulta, tras 20 de calentamiento)")
    lat = pd.DataFrame(tiempos)
    print(lat.round(2).to_string(index=False))
    destino = raiz / "benchmarks" / "consultas_bases.csv"
    destino.parent.mkdir(exist_ok=True)
    lat.assign(fecha=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), equipo=os.uname().nodename if hasattr(os, "uname") else "") \
       .to_csv(destino, mode="a", header=not destino.exists(), index=False)
    print(f"\nGuardado en {destino.relative_to(raiz)}")