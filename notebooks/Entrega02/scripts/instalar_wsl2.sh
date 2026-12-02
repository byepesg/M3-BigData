#!/usr/bin/env bash
# ============================================================
# Instalación del entorno en Ubuntu (WSL2 en Windows, o Linux)
# Requisitos previos: repositorio en ~/M3-BigData (RS-W3) y .wslconfig con 12 GB (RS-W2)
# Ejecutar desde la raíz del repositorio:
#   bash notebooks/Entrega02/scripts/instalar_wsl2.sh
# ============================================================
set -euo pipefail

# 1) Herramientas del sistema
sudo apt-get update
sudo apt-get install -y software-properties-common curl gnupg lsb-release \
                        openjdk-17-jdk graphviz git

# Python 3.11 (Ubuntu 22.04 trae 3.10 y 24.04 trae 3.12) desde deadsnakes
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev

# 2) MongoDB 8.0 (repositorio oficial)
curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | \
  sudo gpg --dearmor --yes -o /usr/share/keyrings/mongodb-server-8.0.gpg
echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/ubuntu $(lsb_release -cs)/mongodb-org/8.0 multiverse" | \
  sudo tee /etc/apt/sources.list.d/mongodb-org-8.0.list

# 3) Cassandra 5.0 (repositorio oficial, rama 50x)
sudo mkdir -p /etc/apt/keyrings
sudo curl -fsSL -o /etc/apt/keyrings/apache-cassandra.asc https://downloads.apache.org/cassandra/KEYS
echo "deb [signed-by=/etc/apt/keyrings/apache-cassandra.asc] https://debian.cassandra.apache.org 50x main" | \
  sudo tee /etc/apt/sources.list.d/cassandra.sources.list

sudo apt-get update
sudo apt-get install -y mongodb-org cassandra

# 4) JAVA_HOME -> JDK 17
JDK17=/usr/lib/jvm/java-17-openjdk-amd64
if ! grep -q "java-17-openjdk" ~/.bashrc; then
  echo "export JAVA_HOME=$JDK17" >> ~/.bashrc
  echo 'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.bashrc
fi
export JAVA_HOME="$JDK17"
export PATH="$JAVA_HOME/bin:$PATH"

# 5) Entorno virtual, librerías, versiones congeladas y kernel de Jupyter
python3.11 -m venv --clear .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip freeze > requirements.lock
python -m ipykernel install --user --name m3-bigdata --display-name "M3-BigData (Python 3.11)"

# 6) Verificación
python --version
java -version
dot -V
mongod --version | head -n 1
cassandra -v
echo "Listo. En VS Code (conectado a WSL) elija el kernel 'M3-BigData (Python 3.11)'."
