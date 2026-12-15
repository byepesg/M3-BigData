#!/usr/bin/env bash
# ============================================================
# Prepara MongoDB y Cassandra para los pasos 17 a 19 de la Entrega 4
# Uso (desde la raíz del repositorio, con el .venv activado):
#   bash preparar_bases.sh
# ============================================================
set -uo pipefail
[ -f README.md ] && [ -d notebooks ] || { echo "Ejecute este script desde la raíz del repositorio (M3-BigData)"; exit 1; }

echo; echo "== 1. Archivos de configuración de la Entrega 2"
[ -f conf/spark_session.py ] || cp -R notebooks/Entrega02/conf .
[ -f scripts/preparar_mongodb.py ] || cp notebooks/Entrega02/scripts/preparar_mongodb.py scripts/
ls conf conf/cassandra conf/mongodb scripts/preparar_mongodb.py || { echo "Faltan archivos de configuración"; exit 1; }

echo; echo "== 2. Instalación de MongoDB y Cassandra"
brew tap mongodb/brew
brew list mongodb-community@8.0 >/dev/null 2>&1 || brew install mongodb-community@8.0
brew list cassandra >/dev/null 2>&1 || brew install cassandra
mongod --version | head -n 1
cassandra -v

echo; echo "== 3. Contraseñas en .env.local (fuera de Git)"
if [ ! -f .env.local ]; then
  gen() { openssl rand -hex 12; }
  cat > .env.local <<FIN
MONGO_ADMIN_PASSWORD=$(gen)
MONGO_CARGADOR_PASSWORD=$(gen)
MONGO_LECTOR_PASSWORD=$(gen)
CASSANDRA_USER=cargador
CASSANDRA_PASSWORD=$(gen)
CASSANDRA_LECTOR_PASSWORD=$(gen)
SPARK_MEMORIA=4g
CASSANDRA_DEPTOS_MESA=01,16
FIN
  echo "Creado .env.local con contraseñas aleatorias"
else
  echo ".env.local ya existe: se reutiliza"
fi
grep -qx ".env.local" .gitignore 2>/dev/null || echo ".env.local" >> .gitignore
set -a; source .env.local; set +a

echo; echo "== 4. Cassandra: usuarios con contraseña (cassandra-overrides.yaml) y esquema"
YAML="$(brew --prefix)/etc/cassandra/cassandra.yaml"
[ -f "$YAML.original" ] || cp "$YAML" "$YAML.original"
python3 - "$YAML" <<'PY'
import re, sys
ruta = sys.argv[1]; texto = open(ruta).read()
valores = {"authenticator": "PasswordAuthenticator", "authorizer": "CassandraAuthorizer", "role_manager": "CassandraRoleManager"}
for clave, valor in valores.items():
    texto, n = re.subn(rf"(?m)^{clave}:[ \t]*\S.*$", f"{clave}: {valor}", texto)          # forma simple
    if n == 0:                                                                               # forma de bloque (class_name)
        texto, n = re.subn(rf"(?m)^({clave}:[ \t]*\n[ \t]+class_name[ \t]*:[ \t]*)\S.*$", rf"\g<1>{valor}", texto)
    print(f"  {clave}: {'cambiado a ' + valor if n else 'NO ENCONTRADO (revisar a mano)'}")
open(ruta, "w").write(texto)
PY
brew services restart cassandra
echo "Esperando a que Cassandra arranque (hasta 3 minutos)..."
for i in $(seq 1 36); do nc -z 127.0.0.1 9042 2>/dev/null && break; sleep 5; done
nc -z 127.0.0.1 9042 || { echo "Cassandra no arrancó: revise $(brew --prefix)/var/log/cassandra/system.log"; exit 1; }
sed -e "s/cambiar-cargador/$CASSANDRA_PASSWORD/" -e "s/cambiar-lector/$CASSANDRA_LECTOR_PASSWORD/" \
    conf/cassandra/esquema.cql > /tmp/esquema_local.cql
for i in 1 2 3 4 5 6; do
  cqlsh -u cassandra -p cassandra -f /tmp/esquema_local.cql && break
  echo "  Cassandra todavía se está iniciando; reintento en 10 s"; sleep 10
done
rm -f /tmp/esquema_local.cql
echo "Tablas en el keyspace elecciones:"
cqlsh -u cargador -p "$CASSANDRA_PASSWORD" -k elecciones -e "DESCRIBE TABLES"

echo; echo "== 5. MongoDB: arranque, usuarios y autenticación"
mkdir -p data/mongodb
pgrep -x mongod >/dev/null || mongod --config conf/mongodb/mongod.conf --fork
sleep 3
python scripts/preparar_mongodb.py usuarios || echo "  (si dice que los usuarios ya existen, está bien)"
python3 - <<'PY'
ruta = "conf/mongodb/mongod.conf"; texto = open(ruta).read()
texto = texto.replace("# security:\n#   authorization: enabled", "security:\n  authorization: enabled")
open(ruta, "w").write(texto)
PY
pkill -x mongod; sleep 3
mongod --config conf/mongodb/mongod.conf --fork
sleep 3
python - <<'PY'
import os
from pymongo import MongoClient
uri = f"mongodb://cargador:{os.environ['MONGO_CARGADOR_PASSWORD']}@127.0.0.1:27017/elecciones"
print("  MongoDB con usuario cargador:", MongoClient(uri, serverSelectionTimeoutMS=5000).elecciones.command("ping"))
PY

echo; echo "== 6. Resumen"
nc -z 127.0.0.1 27017 && echo "  MongoDB:   encendido (27017)" || echo "  MongoDB:   APAGADO"
nc -z 127.0.0.1 9042  && echo "  Cassandra: encendida (9042)"  || echo "  Cassandra: APAGADA"
echo
echo "Para abrir el notebook con las contraseñas y 4 GB para Spark:"
echo "  set -a; source .env.local; set +a; code ."
