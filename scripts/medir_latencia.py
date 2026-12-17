"""Latencia de Cassandra con N consultas concurrentes, fuera del kernel de Jupyter (RNF-01, paso 23).

Cada proceso abre su propia conexión y mantiene `concurrencia / procesos` peticiones asíncronas en vuelo.
Las filas llegan como tuplas (sin construir objetos por fila) y las primeras consultas de calentamiento no se cuentan.
Los resultados se agregan a benchmarks/pieza_3.csv en el formato del conector 3.

Uso:  python scripts/medir_latencia.py [--consultas 1000] [--concurrencia 50] [--procesos 4]
La última línea de la salida es un JSON con p50, p95 y p99 por consulta (la lee el notebook).
"""
import argparse
import json
import multiprocessing as mp
import os
import random
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CONSULTAS = {
    "Q1 votos de una opción por municipio (proceso aparte)":
        ("SELECT * FROM votos_opcion_municipio WHERE eleccion=? AND corporacion=? AND opcion_id=?",
         "SELECT DISTINCT eleccion, corporacion, opcion_id FROM votos_opcion_municipio", "votos_opcion_municipio"),
    "Q3 100 puestos con mayor corrección (proceso aparte)":
        ("SELECT * FROM correcciones_depto WHERE corporacion=? AND departamento=? LIMIT 100",
         "SELECT DISTINCT corporacion, departamento FROM correcciones_depto", "correcciones_depto"),
}


def cargar_env():
    """Lee .env (o .env.local) de la raíz sin pisar variables ya definidas."""
    for nombre in (".env", ".env.local"):
        ruta = RAIZ / nombre
        if ruta.exists():
            for linea in ruta.read_text().splitlines():
                if "=" in linea and not linea.lstrip().startswith("#"):
                    clave, valor = linea.split("=", 1)
                    os.environ.setdefault(clave.strip(), valor.split(" #")[0].strip())
            return


def sesion():
    from cassandra.auth import PlainTextAuthProvider
    from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile
    from cassandra import ConsistencyLevel
    from cassandra.query import tuple_factory
    usuario, clave = (("lector", os.environ["CASSANDRA_LECTOR_PASSWORD"]) if os.getenv("CASSANDRA_LECTOR_PASSWORD")
                      else (os.getenv("CASSANDRA_USER", "cargador"), os.getenv("CASSANDRA_PASSWORD", "")))
    perfil = ExecutionProfile(consistency_level=ConsistencyLevel.ONE, row_factory=tuple_factory, request_timeout=30)
    cluster = Cluster([os.getenv("CASSANDRA_HOST", "127.0.0.1")], auth_provider=PlainTextAuthProvider(usuario, clave),
                      execution_profiles={EXEC_PROFILE_DEFAULT: perfil})
    return cluster, cluster.connect(os.getenv("CASSANDRA_KEYSPACE", "elecciones"))


def trabajador(args):
    """Ejecuta las llaves con `en_vuelo` peticiones asíncronas simultáneas; devuelve las latencias en ms."""
    sentencia, llaves, en_vuelo, calentamiento = args
    cluster, s = sesion()
    q = s.prepare(sentencia)
    for k in llaves[:calentamiento]:
        s.execute(q, k)
    latencias, pendientes, lock, listo = [], iter(llaves[calentamiento:]), threading.Lock(), threading.Event()
    activos = [0]

    def lanzar():
        with lock:
            k = next(pendientes, None)
            if k is None:
                if activos[0] == 0:
                    listo.set()
                return
            activos[0] += 1
        t0 = time.perf_counter()
        f = s.execute_async(q, k)

        def fin(_filas, t0=t0):
            latencias.append((time.perf_counter() - t0) * 1000)
            with lock:
                activos[0] -= 1
            lanzar()

        def error(e, t0=t0):
            latencias.append(float("nan"))
            with lock:
                activos[0] -= 1
            lanzar()
        f.add_callbacks(fin, error)

    for _ in range(en_vuelo):
        lanzar()
    listo.wait(timeout=600)
    cluster.shutdown()
    return latencias


def percentil(v, p):
    v = sorted(x for x in v if x == x)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))] if v else float("nan")


def main():
    cargar_env()
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--consultas", type=int, default=1000)
    a.add_argument("--concurrencia", type=int, default=50)
    a.add_argument("--procesos", type=int, default=4)
    a.add_argument("--calentamiento", type=int, default=200)
    a.add_argument("--n-registros", type=int, default=-1, help="filas de la tabla de Q1 (para el conector 3)")
    a.add_argument("--salida", default=str(RAIZ / "benchmarks" / "pieza_3.csv"))
    o = a.parse_args()

    filas_tabla = {}
    cargas = RAIZ / "results" / "metrics" / "e4_cargas_cassandra.csv"
    if cargas.exists():
        import csv
        for r in csv.DictReader(cargas.open()):
            filas_tabla[r["tabla"]] = filas_tabla.get(r["tabla"], 0) + int(float(r["filas"]))
    if o.n_registros >= 0:
        filas_tabla["votos_opcion_municipio"] = o.n_registros

    cluster, s = sesion()
    resumen, filas_csv = [], []
    ahora = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
    for nombre, (sentencia, distintas, tabla) in CONSULTAS.items():
        particiones = [tuple(r) for r in s.execute(distintas)]
        rnd = random.Random(2026)
        llaves = [rnd.choice(particiones) for _ in range(o.consultas)]
        calent = [rnd.choice(particiones) for _ in range(max(1, o.calentamiento // o.procesos))]
        bloques = [llaves[i::o.procesos] for i in range(o.procesos)]
        en_vuelo = max(1, o.concurrencia // o.procesos)
        with mp.get_context("spawn").Pool(o.procesos) as pool:
            partes = pool.map(trabajador, [(sentencia, calent + b, en_vuelo, len(calent)) for b in bloques])
        lat = [x for p in partes for x in p]
        errores = sum(1 for x in lat if x != x)
        resumen.append(dict(consulta=nombre, consultas=len(lat) - errores, errores=errores, procesos=o.procesos,
                            p50_ms=percentil(lat, 50), p95_ms=percentil(lat, 95), p99_ms=percentil(lat, 99)))
        filas_csv += [("Pieza 3", "Cassandra", nombre, filas_tabla.get(tabla, -1), o.procesos, o.concurrencia, round(x, 3), ahora)
                      for x in lat if x == x]
        print(f"{nombre}: p50 {resumen[-1]['p50_ms']:.1f} ms, p95 {resumen[-1]['p95_ms']:.1f} ms, "
              f"p99 {resumen[-1]['p99_ms']:.1f} ms ({errores} errores)", flush=True)
    cluster.shutdown()

    salida = Path(o.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not salida.exists()
    with salida.open("a", encoding="utf-8") as f:
        if nuevo:
            f.write("pieza,motor,consulta_id,n_registros,nucleos,concurrencia,latencia_ms,timestamp\n")
        for fila in filas_csv:
            f.write(",".join(f'"{v}"' if isinstance(v, str) and "," in v else str(v) for v in fila) + "\n")
    print(json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    main()
