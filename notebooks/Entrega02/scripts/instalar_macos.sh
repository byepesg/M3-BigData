#!/usr/bin/env bash
# ============================================================
# Instalación del entorno en macOS (Homebrew)
# Ejecutar desde la raíz del repositorio:
#   bash notebooks/Entrega02/scripts/instalar_macos.sh
# ============================================================
set -euo pipefail

# 1) Herramientas del sistema y servicios
brew install python@3.11 openjdk@17 graphviz git
brew tap mongodb/brew
brew install mongodb-community@8.0
brew install cassandra                       # la fórmula usa OpenJDK 17

# 2) JAVA_HOME -> JDK 17 (openjdk@17 es keg-only y no reemplaza otras versiones)
JDK17="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
if ! grep -q "openjdk@17" ~/.zshrc 2>/dev/null; then
  echo "export JAVA_HOME=\"$JDK17\"" >> ~/.zshrc
  echo 'export PATH="$JAVA_HOME/bin:$PATH"' >> ~/.zshrc
fi
export JAVA_HOME="$JDK17"
export PATH="$JAVA_HOME/bin:$PATH"

# 3) Entorno virtual con Python 3.11 (--clear elimina un .venv anterior)
"$(brew --prefix python@3.11)/bin/python3.11" -m venv --clear .venv
source .venv/bin/activate

# 4) Librerías, versiones congeladas y kernel de Jupyter
pip install --upgrade pip
pip install -r requirements.txt
pip freeze > requirements.lock
python -m ipykernel install --user --name m3-bigdata --display-name "M3-BigData (Python 3.11)"

# 5) Verificación
python --version
java -version
dot -V
mongod --version | head -n 1
cassandra -v
echo "Listo. Reinicie VS Code y elija el kernel 'M3-BigData (Python 3.11)'."
