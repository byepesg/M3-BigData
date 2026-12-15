# ============================================================
# SparkSession del proyecto (CF-01 a CF-06)
# Uso:  from conf.spark_session import crear_sesion
#       spark = crear_sesion(nucleos=4, memoria="6g")
# ============================================================
import os
from pathlib import Path
from pyspark.sql import SparkSession

PAQUETES = ",".join([
    "com.datastax.spark:spark-cassandra-connector_2.12:3.5.1",   # Spark 3.5 + Cassandra 5.0
    "org.mongodb.spark:mongo-spark-connector_2.12:10.5.0",       # rama 10.x = Spark 3.2-3.5
])

def crear_sesion(nucleos: int = 4, memoria: str = "6g", app: str = "dos-conteos") -> SparkSession:
    # memoria: '6g' en la fase de ETL, '4g' en la fase de carga (Cassandra y MongoDB encendidos)
    tmp = Path(os.getenv("DATA_DIR", "data")) / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    return (
        SparkSession.builder
        .appName(app)
        .master(f"local[{nucleos}]")                                # CF-01 / RNF-11
        .config("spark.driver.memory", memoria)                     # CF-02 (antes de la 1.a sesión)
        .config("spark.local.dir", str(tmp))                        # CF-04: shuffle y spill en el SSD
        .config("spark.jars.packages", PAQUETES)                    # CF-03
        # --- Rendimiento (ver OP-01 a OP-05) ---
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
        .config("spark.sql.shuffle.partitions", str(max(8, 4 * nucleos)))
        .config("spark.sql.parquet.compression.codec", "zstd")      # CF-05
        .config("spark.sql.session.timeZone", "UTC")
        # --- Cassandra ---
        .config("spark.sql.extensions", "com.datastax.spark.connector.CassandraSparkExtensions")
        .config("spark.cassandra.connection.host", os.getenv("CASSANDRA_HOST", "127.0.0.1"))
        .config("spark.cassandra.auth.username", os.getenv("CASSANDRA_USER", "cargador"))
        .config("spark.cassandra.auth.password", os.getenv("CASSANDRA_PASSWORD", ""))
        .config("spark.cassandra.output.consistency.level", "LOCAL_ONE")
        .config("spark.cassandra.output.concurrent.writes", "5")
        .config("spark.cassandra.output.throughputMBPerSec", "20")   # protege el portátil (OP-07)
        # --- MongoDB ---
        .config("spark.mongodb.write.connection.uri", os.getenv("MONGO_URI_CARGA", "mongodb://127.0.0.1:27017"))
        .config("spark.mongodb.write.database", "elecciones")
        .getOrCreate()
    )
