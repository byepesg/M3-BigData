# ============================================================
# Usuarios e índices de MongoDB (CF-12, CF-13)
# 1) Con la autorización APAGADA:   python scripts/preparar_mongodb.py usuarios
# 2) Activar 'security.authorization' en mongod.conf y reiniciar mongod
# 3) Después de cargar 'puestos':   python scripts/preparar_mongodb.py indices
# ============================================================
import os, sys
from pymongo import MongoClient, ASCENDING, TEXT

DB = "elecciones"

def crear_usuarios():
    cliente = MongoClient("mongodb://127.0.0.1:27017")
    admin = cliente.admin
    admin.command("createUser", "admin", pwd=os.environ["MONGO_ADMIN_PASSWORD"],
                  roles=[{"role": "userAdminAnyDatabase", "db": "admin"}])
    cliente[DB].command("createUser", "cargador", pwd=os.environ["MONGO_CARGADOR_PASSWORD"],
                        roles=[{"role": "readWrite", "db": DB}])
    cliente[DB].command("createUser", "lector", pwd=os.environ["MONGO_LECTOR_PASSWORD"],
                        roles=[{"role": "read", "db": DB}])        # RNF-07
    print("Usuarios creados: admin, cargador, lector")

def crear_indices():
    uri = f"mongodb://cargador:{os.environ['MONGO_CARGADOR_PASSWORD']}@127.0.0.1:27017/{DB}"
    puestos = MongoClient(uri)[DB]["puestos"]

    # Búsqueda por territorio, insensible a tildes y mayúsculas (strength 1)
    puestos.create_index([("departamento", ASCENDING), ("municipio", ASCENDING)],
                         name="territorio_es", collation={"locale": "es", "strength": 1})

    # Búsqueda de candidatos por nombre. Solo se permite UN índice de texto por colección,
    # así que agrupa las rutas de las tres elecciones. Los índices de texto NO admiten
    # collation; la versión 3 ya ignora tildes y mayúsculas. 'none' evita raíces del español.
    puestos.create_index([
        ("elecciones.SENADO_2026.opciones.candidatos.nombre", TEXT),
        ("elecciones.CAMARA_2026.opciones.candidatos.nombre", TEXT),
        ("elecciones.PRESIDENCIA_2026_V1.opciones.candidatos.nombre", TEXT),
    ], name="texto_candidatos", default_language="none")

    # Multikey sobre los candidatos de cada puesto
    for eleccion in ["SENADO_2026", "CAMARA_2026", "PRESIDENCIA_2026_V1"]:
        puestos.create_index(f"elecciones.{eleccion}.opciones.candidatos.candidato_id",
                             name=f"candidato_{eleccion.lower()}")
    print(sorted(puestos.index_information()))

if __name__ == "__main__":
    {"usuarios": crear_usuarios, "indices": crear_indices}[sys.argv[1]]()
