#!/usr/bin/env bash
# ============================================================
# Solo MongoDB: instalación, usuarios y autenticación (en ese orden)
# Uso (desde la raíz del repositorio, con el .venv activado):
#   bash preparar_mongodb_local.sh
# ============================================================
set -uo pipefail
[ -f .env.local ] || { echo "Falta .env.local: ejecute primero preparar_bases.sh"; exit 1; }
set -a; source .env.local; set +a
CONF=conf/mongodb/mongod.conf

echo "== 1. Instalación"
brew tap mongodb/brew || { echo "Falló 'brew tap mongodb/brew' (revise el aviso del llavero o la conexión)"; exit 1; }
brew list mongodb-community@8.0 >/dev/null 2>&1 || brew install mongodb-community@8.0 || { echo "Falló la instalación de MongoDB"; exit 1; }
MONGOD="$(command -v mongod || echo "$(brew --prefix)/opt/mongodb-community@8.0/bin/mongod")"
[ -x "$MONGOD" ] || { echo "No se encuentra mongod después de instalar"; exit 1; }
"$MONGOD" --version | head -n 1

echo "== 2. Autenticación apagada para poder crear los usuarios"
python3 - "$CONF" <<'PY'
import sys
ruta = sys.argv[1]; texto = open(ruta).read()
texto = texto.replace("security:\n  authorization: enabled", "# security:\n#   authorization: enabled")
open(ruta, "w").write(texto)
PY
pkill -x mongod 2>/dev/null; sleep 2
mkdir -p data/mongodb
"$MONGOD" --config "$CONF" --fork || { echo "MongoDB no arrancó: revise data/mongodb/mongod.log"; exit 1; }
sleep 3

echo "== 3. Usuarios admin, cargador y lector"
python scripts/preparar_mongodb.py usuarios || echo "  (si dice que los usuarios ya existen, está bien)"

echo "== 4. Autenticación encendida y reinicio"
python3 - "$CONF" <<'PY'
import sys
ruta = sys.argv[1]; texto = open(ruta).read()
texto = texto.replace("# security:\n#   authorization: enabled", "security:\n  authorization: enabled")
open(ruta, "w").write(texto)
PY
pkill -x mongod; sleep 3
"$MONGOD" --config "$CONF" --fork || { echo "MongoDB no arrancó con autenticación: revise data/mongodb/mongod.log"; exit 1; }
sleep 3

echo "== 5. Prueba con el usuario cargador"
python - <<'PY'
import os
from pymongo import MongoClient
uri = f"mongodb://cargador:{os.environ['MONGO_CARGADOR_PASSWORD']}@127.0.0.1:27017/elecciones"
print("  MongoDB con usuario cargador:", MongoClient(uri, serverSelectionTimeoutMS=5000).elecciones.command("ping"))
PY
nc -z 127.0.0.1 27017 && echo "  MongoDB: encendido (27017)"
nc -z 127.0.0.1 9042  && echo "  Cassandra: encendida (9042)"
