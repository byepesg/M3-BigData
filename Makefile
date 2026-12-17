# ============================================================
# Dos conteos — reconstrucción reproducible (RNF-06 de la Entrega 1)
#
#   make all        descarga a bronze y silver (E3) -> limpieza, gold, bases y pruebas (E4)
#   make e3 | e4    una sola entrega
#   make bases      instala y enciende MongoDB y Cassandra (macOS o WSL2)
#   make consultas  consultas de referencia desde la terminal
#   make latencia   latencia de Cassandra fuera del notebook (RNF-01), con Spark apagado
#   make verificar  revisa lo que hace falta antes de make all
#
# Las contraseñas y parámetros salen de .env (no se sube a Git). En Windows, todo se corre dentro de WSL2
# (si falta make: sudo apt install make).
# ============================================================
SHELL := /bin/bash
.DEFAULT_GOAL := ayuda

VENV    ?= .venv
PYTHON  ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
JUPYTER ?= $(PYTHON) -m jupyter

NB_E3 := notebooks/Entrega03/M3U4_fase_3_Entendimiento_de_los_datos.ipynb
NB_E4 := notebooks/Entrega04/M3U5_fase_4_Preparacion_de_los_datos.ipynb

# Ejecuta el notebook en su carpeta y guarda las salidas en el mismo archivo (sin límite de tiempo por celda)
EJECUTAR = $(JUPYTER) nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1

ES_WSL := $(shell grep -qi microsoft /proc/version 2>/dev/null && echo si)

.PHONY: ayuda all e3 e4 bases consultas latencia verificar limpiar-derivados

ayuda:
	@grep -E '^#   make' Makefile | sed 's/^#   //'

all: verificar e3 e4
	@echo "Listo: silver, limpieza, gold, MongoDB, Cassandra y benchmarks reconstruidos desde data/raw"

e3:
	@echo "== Entrega 3: bronze -> silver ($(NB_E3))"
	$(EJECUTAR) "$(NB_E3)"

e4:
	@echo "== Entrega 4: limpieza, gold, cargas, pruebas de H1 y H2 ($(NB_E4))"
	$(EJECUTAR) "$(NB_E4)"

bases:
ifeq ($(ES_WSL),si)
	bash preparar_bases_wsl2.sh
else
	bash preparar_bases.sh
endif

consultas:
	$(PYTHON) consultas_bases.py

latencia:
	$(PYTHON) scripts/medir_latencia.py --consultas 1000 --concurrencia 50 --procesos 4

verificar:
	@ok=1; \
	test -f .env || { echo "Falta .env: ejecute make bases (o copie .env.example)"; ok=0; }; \
	$(PYTHON) -c "import pyspark, pymongo, cassandra, scipy, yaml" 2>/dev/null \
	  || { echo "Faltan paquetes: $(PYTHON) -m pip install -r requirements.txt"; ok=0; }; \
	(exec 3<>/dev/tcp/127.0.0.1/27017) 2>/dev/null || { echo "MongoDB está apagado: make bases (el paso 20 lo necesita)"; ok=0; }; \
	(exec 3<>/dev/tcp/127.0.0.1/9042) 2>/dev/null || { echo "Cassandra está apagada: make bases (el paso 20 la necesita)"; ok=0; }; \
	[ $$ok = 1 ] && echo "Verificación: lista para make all" || exit 1

# Borra lo que se reconstruye (silver, limpieza y gold); nunca toca data/raw
limpiar-derivados:
	@read -p "Se borrarán data/interim y data/processed (data/raw no se toca). ¿Seguir? [s/N] " r; [ "$$r" = s ]
	find data/interim data/processed -mindepth 1 ! -name .gitkeep -delete
