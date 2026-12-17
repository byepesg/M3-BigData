#!/usr/bin/env bash
# ============================================================
# Prepara MongoDB y Cassandra en Windows (WSL2 con Ubuntu), para los pasos 17 a 19 de la Entrega 4
# Uso (dentro de WSL2, desde la raíz del repositorio, con el .venv activado):
#   bash preparar_bases_wsl2.sh
# Pide la contraseña de Ubuntu (sudo) para instalar y configurar.
# ============================================================
set -uo pipefail
[ -f README.md ] && [ -d notebooks ] || { echo "Ejecute este script desde la raíz del repositorio (M3-BigData)"; exit 1; }
command -v python >/dev/null && python -c 'import sys; sys.exit(0 if sys.version_info[:2] <= (3, 13) else 1)' \
  || { echo "Active primero el entorno Linux (source .venv/bin/activate): se necesita 'python' 3.13 o menor (cqlsh no funciona con 3.14)"; exit 1; }
parar_mongod() { pkill -x mongod 2>/dev/null; for i in $(seq 1 30); do pgrep -x mongod >/dev/null || return 0; sleep 1; done; pkill -9 -x mongod; sleep 2; }
abierto() { timeout 2 bash -c "</dev/tcp/127.0.0.1/$1" 2>/dev/null; }

echo; echo "== 1. Archivos de configuración de la Entrega 2"
[ -f conf/spark_session.py ] || cp -R notebooks/Entrega02/conf .
[ -f scripts/preparar_mongodb.py ] || cp notebooks/Entrega02/scripts/preparar_mongodb.py scripts/
ls conf conf/cassandra conf/mongodb scripts/preparar_mongodb.py || { echo "Faltan archivos de configuración"; exit 1; }

echo; echo "== 2. Instalación de MongoDB 8.0 y Cassandra 5.0 (repositorios oficiales, como en la Entrega 2)"
if ! command -v mongod >/dev/null || ! command -v cassandra >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y curl gnupg lsb-release openjdk-17-jdk
  # MongoDB aún no publica paquetes para Ubuntu 26.04 (resolute): se usa el repositorio de 24.04 (noble)
  MONGO_SUITE=$(lsb_release -cs); [ "$MONGO_SUITE" = "resolute" ] && MONGO_SUITE=noble
  curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | sudo gpg --dearmor --yes -o /usr/share/keyrings/mongodb-server-8.0.gpg
  echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu $MONGO_SUITE/mongodb-org/8.0 multiverse" \
    | sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list
  if [ ! -f /etc/apt/sources.list.d/cassandra.sources.list ]; then
    sudo mkdir -p /etc/apt/keyrings
    sudo curl -fsSL -o /etc/apt/keyrings/apache-cassandra.asc https://downloads.apache.org/cassandra/KEYS
    echo "deb [signed-by=/etc/apt/keyrings/apache-cassandra.asc] https://debian.cassandra.apache.org 50x main" \
      | sudo tee /etc/apt/sources.list.d/cassandra.sources.list
  fi
  sudo apt-get update
  sudo apt-get install -y mongodb-org cassandra || { echo "Falló la instalación con apt"; exit 1; }
fi
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64; export PATH="$JAVA_HOME/bin:$PATH"
command -v mongod >/dev/null || { echo "No se encuentra mongod después de instalar"; exit 1; }
mongod --version | head -n 1
cassandra -v

echo; echo "== 3. Contraseñas en .env (fuera de Git)"
[ -f .env ] || { [ -f .env.local ] && mv .env.local .env && echo "Se renombró .env.local -> .env"; }
if [ ! -f .env ]; then
  gen() { openssl rand -hex 12; }
  CARGADOR_MONGO=$(gen)
  cat > .env <<FIN
# Generado por preparar_bases. No se sube a Git (.gitignore).
CASSANDRA_HOST=127.0.0.1
CASSANDRA_USER=cargador
CASSANDRA_PASSWORD=$(gen)
CASSANDRA_LECTOR_PASSWORD=$(gen)
MONGO_ADMIN_PASSWORD=$(gen)
MONGO_CARGADOR_PASSWORD=$CARGADOR_MONGO
MONGO_LECTOR_PASSWORD=$(gen)
MONGO_URI_CARGA=mongodb://cargador:$CARGADOR_MONGO@127.0.0.1:27017/elecciones
DATA_DIR=data
SPARK_NUCLEOS=4
SPARK_MEMORIA=4g
CASSANDRA_DEPTOS_MESA=01,16
FIN
  echo "Creado .env con contraseñas aleatorias"
else
  echo ".env ya existe: se reutiliza"
fi
grep -qx ".env" .gitignore 2>/dev/null || echo ".env" >> .gitignore
set -a; source .env; set +a

echo; echo "== 4. Cassandra: usuarios con contraseña (cassandra-overrides.yaml) y esquema"
YAML=/etc/cassandra/cassandra.yaml
[ -f "$YAML.original" ] || sudo cp "$YAML" "$YAML.original"
sudo python3 - "$YAML" <<'PY'
import re, sys
ruta = sys.argv[1]; texto = open(ruta).read()
valores = {"authenticator": "PasswordAuthenticator", "authorizer": "CassandraAuthorizer", "role_manager": "CassandraRoleManager"}
for clave, valor in valores.items():
    texto, n = re.subn(rf"(?m)^{clave}:[ \t]*\S.*$", f"{clave}: {valor}", texto)
    if n == 0:
        texto, n = re.subn(rf"(?m)^({clave}:[ \t]*\n[ \t]+class_name[ \t]*:[ \t]*)\S.*$", rf"\g<1>{valor}", texto)
    print(f"  {clave}: {'cambiado a ' + valor if n else 'NO ENCONTRADO (revisar a mano)'}")
open(ruta, "w").write(texto)
PY
sudo service cassandra restart || sudo service cassandra start
echo "Esperando a que Cassandra arranque (hasta 3 minutos)..."
for i in $(seq 1 36); do abierto 9042 && break; sleep 5; done
abierto 9042 || { echo "Cassandra no arrancó: revise /var/log/cassandra/system.log"; exit 1; }
sed -e "s/cambiar-cargador/$CASSANDRA_PASSWORD/" -e "s/cambiar-lector/$CASSANDRA_LECTOR_PASSWORD/" \
    conf/cassandra/esquema.cql > /tmp/esquema_local.cql
for i in 1 2 3 4 5 6; do
  cqlsh -u cassandra -p cassandra -f /tmp/esquema_local.cql && break
  echo "  Cassandra todavía se está iniciando; reintento en 10 s"; sleep 10
done
rm -f /tmp/esquema_local.cql
echo "Tablas en el keyspace elecciones:"
cqlsh -u cargador -p "$CASSANDRA_PASSWORD" -k elecciones -e "DESCRIBE TABLES"

echo; echo "== 5. MongoDB: usuarios primero, autenticación después"
CONF=conf/mongodb/mongod.conf
sudo service mongod stop 2>/dev/null || true          # el servicio del paquete no se usa: se arranca con la configuración del proyecto
parar_mongod
python3 - "$CONF" <<'PY'
import sys
ruta = sys.argv[1]; texto = open(ruta).read()
open(ruta, "w").write(texto.replace("security:\n  authorization: enabled", "# security:\n#   authorization: enabled"))
PY
mkdir -p data/mongodb
mongod --config "$CONF" --fork || { echo "MongoDB no arrancó: revise data/mongodb/mongod.log"; exit 1; }
sleep 3
python scripts/preparar_mongodb.py usuarios || echo "  (si dice que los usuarios ya existen, está bien)"
python3 - "$CONF" <<'PY'
import sys
ruta = sys.argv[1]; texto = open(ruta).read()
open(ruta, "w").write(texto.replace("# security:\n#   authorization: enabled", "security:\n  authorization: enabled"))
PY
parar_mongod
mongod --config "$CONF" --fork || { echo "MongoDB no arrancó con autenticación: revise data/mongodb/mongod.log"; exit 1; }
sleep 3
python - <<'PY'
import os
from pymongo import MongoClient
uri = f"mongodb://cargador:{os.environ['MONGO_CARGADOR_PASSWORD']}@127.0.0.1:27017/elecciones"
print("  MongoDB con usuario cargador:", MongoClient(uri, serverSelectionTimeoutMS=5000).elecciones.command("ping"))
PY

echo; echo "== 6. Resumen"
abierto 27017 && echo "  MongoDB:   encendido (27017)" || echo "  MongoDB:   APAGADO"
abierto 9042  && echo "  Cassandra: encendida (9042)"  || echo "  Cassandra: APAGADA"
echo
echo "Para abrir el notebook con las contraseñas y 4 GB para Spark (VS Code conectado a WSL):"
echo "  set -a; source .env; set +a"
echo "Después de reiniciar Windows o WSL, vuelva a encender las bases:"
echo "  sudo service cassandra start; mongod --config conf/mongodb/mongod.conf --fork"
