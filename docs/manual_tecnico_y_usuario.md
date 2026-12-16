# Manual técnico y de usuario

**Proyecto:** *Dos conteos, dos elecciones* — Plataforma de *big data* para analizar la concordancia del conteo y la correspondencia territorial del voto en Colombia 2026
**Curso:** Big Data · Maestría en Ingeniería de Sistemas y Computación · Universidad Nacional de Colombia
**Equipo:** Alejandra Jaramillo Mejía · Santiago Chaparro Suzunaga · Brayan Sebastián Yepes García
**Repositorio:** `github.com/byepesg/M3-BigData`

---

## Contenido

1. [Guía rápida para revisar las entregas](#1-guía-rápida-para-revisar-las-entregas)
2. [Estructura del repositorio](#2-estructura-del-repositorio)
3. [Manual de usuario](#3-manual-de-usuario)
4. [Manual técnico](#4-manual-técnico)
5. [Problemas frecuentes](#5-problemas-frecuentes)
6. [Cómo empaquetar el proyecto para entregarlo](#6-cómo-empaquetar-el-proyecto-para-entregarlo)

---

## 1. Guía rápida para revisar las entregas

**No hace falta instalar nada para revisar las entregas.** Los notebooks se guardan con sus resultados ya ejecutados: tablas, salidas de verificación y diagramas.

| Entrega | Notebook | Qué contiene |
|---|---|---|
| 1 · Entendimiento del negocio | `notebooks/Entrega01/M3U2_fase_1_Entendimiento_del_negocio-Entrega1.ipynb` | Problema, beneficiarios, preguntas P1–P3, hipótesis H1–H3, objetivos OE1–OE7, plan, arquitectura (ADR-01 a ADR-08), requisitos RF/RNF, restricciones y escalabilidad |
| 2 · Definición e implementación de las tecnologías | `notebooks/Entrega02/M3U3_fase_2_Tecnologias.ipynb` | Selección y justificación de tecnologías, proceso de instalación con *scripts*, problemas encontrados, requisitos del sistema, configuración, rendimiento y diagramas (versiones, despliegue, puertos, ruta de selección) |
| 3 · Entendimiento de los datos | `notebooks/Entrega03/M3U4_fase_3_Entendimiento_de_los_datos.ipynb` | Exploración y descripción de los datos; ingesta a *bronze* con SHA-256, correspondencia Registraduría → DANE y carga a *silver* con Spark |
| 4 · Preparación de los datos | `notebooks/Entrega04/M3U5_fase_4_Preparacion_de_los_datos.ipynb` | Calidad de los datos (1.1), limpieza en 13 pasos con conciliación (2.1–2.2), *gold* por puesto, carga en MongoDB y Cassandra y primera medición de latencia (2.3) |

**Para abrirlos:** VS Code (con la extensión Jupyter), JupyterLab o Jupyter Notebook. Conviene abrir el notebook **desde su carpeta**, con la estructura del repositorio intacta: algunas imágenes se cargan con rutas relativas, como `img/arquitectura_tecnologias.png`.

> **Si se abre en Google Colab:** el texto, el código y las salidas se ven bien, pero las imágenes enlazadas con rutas relativas no aparecen, porque Colab no sube la carpeta `img/`. Los diagramas generados por código sí se ven, porque están guardados dentro del notebook.

---

## 2. Estructura del repositorio

```
M3-BigData/
├── README.md                         Presentación del proyecto
├── requirements.txt                  Dependencias directas de Python (Python 3.11)
├── requirements.lock                 Versiones exactas de todas las librerías instaladas
│
├── notebooks/                        Entregables del curso (un notebook por entrega)
│   ├── Entrega01/
│   │   └── M3U2_fase_1_Entendimiento_del_negocio-Entrega1.ipynb  (incluye el diagrama C4)
│   └── Entrega02/
│       ├── M3U3_fase_2_Tecnologias.ipynb
│       ├── img/arquitectura_tecnologias.png
│       ├── versiones_iconos.png      Matriz de compatibilidad de versiones
│       ├── despliegue_iconos.png     Vista de despliegue (C4)
│       ├── puertos_iconos.png        Puertos y comunicaciones
│       ├── seleccion_tecnologias.png Ruta de selección de tecnologías
│       ├── conf/                     Configuración de cada herramienta
│       │   ├── __init__.py
│       │   ├── spark_session.py
│       │   ├── cassandra/
│       │   │   ├── cassandra-overrides.yaml
│       │   │   └── esquema.cql
│       │   ├── mongodb/mongod.conf
│       │   └── streamlit/config.toml
│       ├── scripts/                  Instalación y preparación de servicios
│       │   ├── instalar_macos.sh
│       │   ├── instalar_wsl2.sh
│       │   └── preparar_mongodb.py
│       └── data/mongodb/             Archivos de MongoDB (local, no se versiona)
│
├── data/                             Datos del proyecto (no se versionan)
│   ├── raw/congreso_2026/            Archivos originales de la Registraduría
│   ├── interim/                      Datos limpios e integrados
│   ├── processed/                    Resultados agregados
│   └── external/geo/                 Tablas de referencia (DIVIPOLA del DANE)
│
├── observatorio/                     Dashboard en Streamlit
│   ├── app.py                        Punto de entrada
│   ├── pages/entrega_1.py … entrega_5.py
│   ├── services/data_loader.py       Carga de datos para las páginas
│   └── assets/                       Recursos estáticos
│
├── results/                          Salidas del análisis
│   ├── figures/
│   ├── metrics/
│   └── tables/
│
├── docs/                             Documentación
│   ├── manual_tecnico_y_usuario.md   Este manual
│   ├── architecture/
│   ├── data_dictionary/
│   └── entregas/
│
└── scripts/                          Scripts del pipeline (próximas entregas)
```

### Qué hay en cada carpeta

| Carpeta o archivo | Contenido | Estado actual | ¿Está en Git? |
|---|---|---|---|
| `notebooks/` | Un notebook por entrega del curso, con sus imágenes | Entregas 1 y 2 completas | Sí |
| `notebooks/Entrega02/conf/` | Configuración de Spark, Cassandra, MongoDB y Streamlit | Completa | Sí |
| `notebooks/Entrega02/scripts/` | *Scripts* de instalación (macOS y WSL2) y de preparación de MongoDB | Completos | Sí |
| `data/` | Datos crudos e intermedios (~10 GB) | Estructura creada; los datos se descargan en cada equipo | No (demasiado grandes) |
| `observatorio/` | Dashboard en Streamlit, con una página por entrega | Esqueleto: archivos creados y vacíos; se implementa en las entregas 3 a 5 | Sí |
| `results/` | Figuras, métricas y tablas que producen los análisis | Vacía; se llena en las entregas 3 a 5 | Sí |
| `docs/` | Manual, arquitectura, diccionario de datos y documentos de entregas | Manual disponible | Sí |
| `scripts/` (raíz) | *Scripts* del *pipeline* (ingesta, ETL, carga) | Vacía; se llena en las entregas 3 a 5 | Sí |
| `requirements.txt` / `.lock` | Dependencias de Python | Completos | Sí |
| `.venv/` | Entorno virtual de cada integrante | Local | No |

### Equivalencia entre las capas de datos y las carpetas

Los notebooks describen la arquitectura con las capas *medallion* de la entrega 1. En el repositorio, esas capas corresponden a estas carpetas:

| Capa (entrega 1) | Carpeta | Contenido |
|---|---|---|
| ***bronze*** | `data/raw/` | Archivos originales de la Registraduría, sin modificar, más su manifiesto con SHA-256 |
| ***silver*** | `data/interim/` | Datos limpios e integrados a nivel de mesa (`resultados_mesa`) |
| ***gold*** | `data/processed/` | Resultados por puesto: comparables, afinidad, desvíos y correcciones |
| Referencias | `data/external/` | DIVIPOLA del DANE y otras tablas de referencia |

---

## 3. Manual de usuario

### 3.1. Requisitos del equipo

| Recurso | Mínimo |
|---|---|
| Sistema operativo | macOS, Linux o Windows 10/11 **con WSL2** (Ubuntu) |
| RAM | 16 GB (en Windows, 12 GB asignados a WSL2) |
| Núcleos | 4 (se recomiendan 8) |
| Disco libre | 50 GB en SSD |
| Red | Solo para instalar y descargar los datos |

> **Windows:** todo el proyecto se instala y se ejecuta **dentro de WSL2**, no en Windows. Cassandra no tiene soporte para Windows desde la versión 4.0, y Spark necesita utilidades adicionales de Hadoop para escribir Parquet en Windows. Antes de instalar:
> 1. `wsl --install -d Ubuntu` en PowerShell.
> 2. Crear `C:\Users\<usuario>\.wslconfig` con `memory=12GB` y ejecutar `wsl --shutdown`.
> 3. Clonar el repositorio **dentro de Ubuntu**, en `~/M3-BigData` (no en `/mnt/c/...`).
> 4. Abrir el proyecto en VS Code con **WSL: Connect to WSL**.

### 3.2. Instalación

Desde la raíz del repositorio, en la terminal:

```bash
# macOS
bash notebooks/Entrega02/scripts/instalar_macos.sh

# Ubuntu o WSL2
bash notebooks/Entrega02/scripts/instalar_wsl2.sh
```

Cada *script* instala, en este orden:
1. Java 17, Python 3.11, Graphviz y Git.
2. MongoDB 8.0 y Cassandra 5.0.
3. Configura `JAVA_HOME`.
4. Crea el entorno virtual `.venv` e instala `requirements.txt`.
5. Genera `requirements.lock`.
6. Registra el *kernel* de Jupyter.

El detalle de cada paso está en el notebook de la entrega 2, sección 2.

**Después de instalar:**
1. Cerrar VS Code por completo (en macOS, Cmd+Q) y volver a abrirlo.
2. En el notebook: **Select Kernel → M3-BigData (Python 3.11)**.
3. Ejecutar las celdas de **verificación de los requisitos** del notebook de la entrega 2. Todas las filas deben salir en `OK`.

### 3.3. Variables de entorno (`.env`)

Las contraseñas no se guardan en el repositorio. Cada integrante tiene un archivo `.env` en la raíz, que **no se sube a Git** (está en `.gitignore`). Lo más fácil es dejar que lo creen `preparar_bases.sh` o `preparar_bases_wsl2.sh` (sección 3.4), con contraseñas aleatorias. A mano, se copia `.env.example` y se completa:

```bash
# Cassandra
CASSANDRA_HOST=127.0.0.1
CASSANDRA_USER=cargador
CASSANDRA_PASSWORD=<contraseña de cargador>
CASSANDRA_LECTOR_PASSWORD=<contraseña de lector>

# MongoDB
MONGO_ADMIN_PASSWORD=<contraseña de admin>
MONGO_CARGADOR_PASSWORD=<contraseña de cargador>
MONGO_LECTOR_PASSWORD=<contraseña de lector>
MONGO_URI_CARGA=mongodb://cargador:<contraseña>@127.0.0.1:27017/elecciones

# Datos
DATA_DIR=data
```

Para cargarlas en la terminal: `set -a; source .env; set +a`.

### 3.4. Preparar las bases de datos (una sola vez)

**Forma rápida (recomendada).** Desde la raíz del repositorio, con el `.venv` activado:

```bash
bash preparar_bases.sh          # macOS
bash preparar_bases_wsl2.sh     # Windows, dentro de WSL2
```

El *script* instala MongoDB y Cassandra si faltan, aplica `cassandra-overrides.yaml`, crea el *keyspace*, los usuarios y las seis tablas, crea los usuarios de MongoDB **antes** de activar su autenticación y genera `.env`. Si en macOS falla la instalación de MongoDB, ejecute `brew trust mongodb/brew` y luego `bash preparar_mongodb_local.sh`.

**Forma manual** (lo mismo, paso a paso). Desde la Entrega 4, la configuración que se usa es la de `conf/` en la raíz del repositorio (`notebooks/Entrega02/conf/` es la copia histórica de esa entrega).

**Cassandra**

1. Copiar las líneas de `conf/cassandra/cassandra-overrides.yaml` sobre el `cassandra.yaml` del equipo:
   - macOS: `$(brew --prefix)/etc/cassandra/cassandra.yaml`
   - Ubuntu o WSL2: `/etc/cassandra/cassandra.yaml`
2. En `cassandra-env.sh`, definir **juntas** `MAX_HEAP_SIZE="3G"` y `HEAP_NEWSIZE="600M"`.
3. Encender Cassandra:
   - macOS: `brew services start cassandra`
   - Ubuntu o WSL2: `sudo service cassandra start`
4. Reemplazar las contraseñas `cambiar-…` de `esquema.cql` y ejecutarlo:
   ```bash
   cqlsh -u cassandra -p cassandra -f conf/cassandra/esquema.cql
   ```
5. Cambiar la contraseña del superusuario `cassandra`.

**MongoDB** (desde la raíz del repositorio)

1. Encender MongoDB **sin** autenticación (la primera vez, crear la carpeta de datos, porque `mongod` no la crea):
   ```bash
   mkdir -p data/mongodb
   mongod --config conf/mongodb/mongod.conf --fork
   ```
2. Crear los usuarios:
   ```bash
   python scripts/preparar_mongodb.py usuarios
   ```
3. Activar la autenticación: quitar el comentario de `security.authorization: enabled` en `mongod.conf` y reiniciar MongoDB.
4. Después de cargar la colección `puestos`, crear los índices:
   ```bash
   python scripts/preparar_mongodb.py indices
   ```

### 3.5. Encender solo lo que se necesita

Con 16 GB no caben todos los servicios a la vez. Se encienden según la fase de trabajo:

| Fase | Encender | Apagar |
|---|---|---|
| ETL (*bronze* → *silver* → *gold*) | Solo Spark (desde el notebook) | Cassandra, MongoDB, Streamlit |
| Carga (*gold* → NoSQL) | Spark (4 GB), Cassandra y MongoDB | Streamlit |
| Consulta y pruebas de carga | Cassandra, MongoDB y Streamlit | Spark |

Para apagar los servicios:
- Cassandra: `brew services stop cassandra` (macOS) o `sudo service cassandra stop` (Ubuntu o WSL2).
- MongoDB: `pkill -x mongod`. La señal que envía `pkill` (SIGTERM) hace que MongoDB se apague de forma ordenada.

### 3.6. Usar Spark en un notebook

Todo el equipo crea la sesión de Spark con la misma función:

```python
from conf.spark_session import crear_sesion

spark = crear_sesion(nucleos=4, memoria="6g")   # ETL
# spark = crear_sesion(nucleos=4, memoria="4g") # carga (Cassandra y MongoDB encendidos)
```

- Para las pruebas de escalabilidad de P3 se cambia solo `nucleos` (1, 2, 4, 8), después de `spark.stop()`.
- La memoria solo se aplica al crear la **primera** sesión; para cambiarla hay que reiniciar el *kernel*.
- La interfaz de Spark se abre en `http://localhost:4040`.

### 3.7. Abrir el dashboard

Desde la raíz del repositorio:

```bash
mkdir -p .streamlit
cp notebooks/Entrega02/conf/streamlit/config.toml .streamlit/config.toml
streamlit run observatorio/app.py
```

> **Estado en la entrega 2:** `observatorio/app.py` y las páginas `pages/entrega_*.py` están creados pero vacíos; el dashboard se implementa en las entregas 3 a 5. Por ahora el comando abre una página en blanco, lo que sirve para comprobar que Streamlit y su configuración funcionan.

Cuando esté implementado, el dashboard se abrirá en `http://localhost:8501`, con una página por entrega del curso. Streamlit lee la configuración de `.streamlit/config.toml` en la carpeta desde donde se ejecuta el comando. En WSL2, el navegador de Windows abre la misma dirección sin configuración adicional.

---

## 4. Manual técnico

### 4.1. Arquitectura

Es un sistema analítico de **solo lectura** con dos partes (entrega 1, ADR-01 y ADR-07):

1. **Procesamiento por lotes en capas *medallion*:** Spark lee los archivos de la Registraduría (*bronze*), los limpia e integra (*silver*) y calcula los resultados por puesto (*gold*). Todo se guarda en Parquet, que es la fuente de verdad.
2. **Capa de consulta políglota:**
   - **MongoDB** sirve el detalle de un puesto y la búsqueda de candidatos por nombre (OE5).
   - **Cassandra** sirve las consultas fijas por territorio con p99 < 100 ms (OE6).
   - **DuckDB** es la línea base de una sola máquina para responder P3.

El trabajo se divide en tres piezas, unidas por contratos de datos (conectores):

| Pieza | Responsable | Tecnologías | Pregunta |
|---|---|---|---|
| 1 · Plataforma de datos | Alejandra Jaramillo Mejía | Spark, Parquet, DuckDB | P3 |
| 2 · Concordancia del conteo | Santiago Chaparro Suzunaga | Spark + MongoDB | P2 |
| 3 · Correspondencia del voto | Brayan Sebastián Yepes García | Spark + Cassandra | P1 |

### 4.2. Versiones

Las versiones no se eligieron por separado. El conector de Cassandra solo tiene versión publicada para Spark 3.5, y eso fija las demás:

| Componente | Versión | Motivo |
|---|---|---|
| Apache Spark (PySpark) | 3.5.8 | Lo exige `spark-cassandra-connector` 3.5.1 |
| spark-cassandra-connector | 3.5.1 (`_2.12`) | Última versión publicada; soporta Cassandra 5.0 |
| mongo-spark-connector | 10.5.0 (`_2.12`) | Rama 10.x, compatible con Spark 3.5 |
| OpenJDK | 17 | Versión LTS más reciente que admiten Spark 3.5 y Cassandra 5.0 |
| Python | 3.11 | Rango soportado por PySpark 3.5 |
| Apache Cassandra | 5.0.x | Versión estable |
| MongoDB Community | 8.0 | Versión con soporte de largo plazo |
| Demás librerías | `requirements.lock` | Congeladas con `pip freeze` |

### 4.3. Archivos de configuración

Desde la Entrega 4 están en `conf/`, en la raíz del repositorio: es la carpeta que usan el notebook de la Entrega 4 (`from conf.spark_session import crear_sesion`) y los *scripts* `preparar_bases*.sh`. `notebooks/Entrega02/conf/` es la copia que escribió el notebook de la Entrega 2 con `%%writefile`; la única diferencia es que en la raíz `mongod.conf` ya tiene la autenticación activa.

| Archivo | Qué configura | Valores principales |
|---|---|---|
| `spark_session.py` | Sesión de Spark del proyecto | `local[n]`, memoria del *driver*, conectores, AQE, ZSTD, usuario `cargador` |
| `cassandra/cassandra-overrides.yaml` | Cambios sobre el `cassandra.yaml` por defecto | Solo `127.0.0.1`, autenticación con roles, tiempos de espera |
| `cassandra/esquema.cql` | *Keyspace* `elecciones`, roles `cargador` y `lector`, 6 tablas de consulta | Factor de replicación 1; una tabla por consulta |
| `mongodb/mongod.conf` | Servidor MongoDB | Caché de 2 GB, solo `127.0.0.1`, registro de consultas lentas |
| `streamlit/config.toml` | Dashboard | Puerto 8501, solo `127.0.0.1`, sin estadísticas de uso |
| `../scripts/preparar_mongodb.py` | Usuarios e índices de MongoDB | `admin`, `cargador`, `lector`; índices territorial, de texto y *multikey* |

### 4.4. Puertos

Todos los servicios escuchan **solo en `127.0.0.1`**.

| Puerto | Servicio | Uso |
|---|---|---|
| 8501 | Streamlit | Dashboard |
| 4040 | Spark UI | Monitoreo del ETL |
| 9042 | Cassandra (CQL) | Carga con `cargador`, consulta con `lector` |
| 7199 | Cassandra (JMX) | `nodetool` |
| 27017 | MongoDB | Carga con `cargador`, consulta con `lector` |
| 443 / 22 (salida) | Registraduría, Maven Central, PyPI / GitHub | Descargas y `git` |

### 4.5. Seguridad

- Los datos son públicos (Ley 1712 de 2014) y agregados por mesa: no hay datos personales de votantes.
- Spark escribe con el rol `cargador`; el dashboard lee con el rol `lector`, que solo puede consultar (RNF-07).
- Las contraseñas viven en `.env`, fuera de Git.
- Los servicios no aceptan conexiones desde fuera del equipo.

---

## 5. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| La verificación muestra Python 3.12 o 3.13 | El notebook usa otro *kernel* | **Select Kernel → M3-BigData (Python 3.11)**; confirmar con `import sys; print(sys.executable)` |
| `java -version` muestra 21 | `JAVA_HOME` no apunta a JDK 17 | Revisar `~/.zshrc` (macOS) o `~/.bashrc` (Ubuntu) y reiniciar VS Code |
| `pip install` falla con `numpy==2.5.5` o `ipython==9.19.1` | `requirements.txt` generado con Python 3.12 | Usar el `requirements.txt` del repositorio (solo dependencias directas) |
| Los diagramas no se generan (`Falta Graphviz`) | Falta el programa Graphviz | `brew install graphviz` o `sudo apt install graphviz` |
| Una imagen del notebook no aparece | El notebook se abrió fuera de su carpeta, o en Colab | Abrirlo desde `notebooks/Entrega0X/` con la estructura intacta |
| `git push` rechazado (`non-fast-forward`) | Otro integrante subió cambios | `git pull --rebase origin main` y volver a hacer `push` |
| `git pull` dice `no tracking information` | La rama no tiene rama remota asociada | `git branch --set-upstream-to=origin/main main` |
| Cassandra no arranca después de cambiar la memoria | Solo se definió una de las dos variables de memoria | Definir **juntas** `MAX_HEAP_SIZE` y `HEAP_NEWSIZE` |
| No se pueden crear los usuarios de MongoDB | La autenticación se activó antes de crearlos | Comentar `security.authorization`, reiniciar, crear usuarios y volver a activarla |
| El equipo se pone lento durante el ETL | Varios servicios encendidos a la vez | Seguir la tabla de fases de la sección 3.5 |

---

## 6. Cómo empaquetar el proyecto para entregarlo

### 6.1. No comprimir la carpeta completa

Si se comprime la carpeta tal como está en el disco, el zip incluye cosas que **no deben entregarse**:

| Carpeta | Por qué no | Tamaño aproximado |
|---|---|---|
| `.venv/` | Entorno virtual de un equipo; no sirve en otro computador | Cientos de MB (PySpark solo ocupa ~300 MB) |
| `.git/` | Historial interno de Git | Variable |
| `data/raw/` y demás datos | Datos de la Registraduría; se descargan con el *pipeline* | Hasta ~10 GB |
| `data/mongodb/` (y `notebooks/Entrega02/data/mongodb/`) | Archivos internos de MongoDB | Variable |
| `__pycache__/`, `.DS_Store`, `.ipynb_checkpoints/` | Archivos temporales del sistema y de Python | Pequeños, pero ensucian la entrega |
| `.env` | **Contraseñas** | — |

### 6.2. Generar el zip solo con lo versionado

Git puede crear el zip directamente con los archivos del último *commit*, sin el entorno, los datos ni los secretos (siempre que estén en `.gitignore`):

```bash
# 1) Confirmar que todo está guardado en Git
git status
git add -A
git commit -m "Entrega 2"

# 2) Crear el zip con los archivos del último commit
git archive --format=zip --prefix=M3-BigData/ -o ../M3-BigData-Entrega2.zip HEAD

# 3) Revisar qué quedó dentro y cuánto pesa
unzip -l ../M3-BigData-Entrega2.zip
ls -lh ../M3-BigData-Entrega2.zip
```

Antes de crear el zip, conviene revisar que `.gitignore` incluya al menos estas líneas:

```
.venv/
.env
__pycache__/
.ipynb_checkpoints/
.DS_Store
notebooks/Entrega02/data/
data/mongodb/
notebooks/*/data/
```

**Carpetas vacías:** Git no guarda carpetas vacías, así que `results/`, `docs/architecture/`, `scripts/` y similares no aparecerán en el zip. Para que el profesor vea la estructura completa, se puede crear un archivo vacío `.gitkeep` en cada una:

```bash
for d in results/figures results/metrics results/tables docs/architecture docs/data_dictionary docs/entregas scripts observatorio/assets data/raw data/interim data/processed data/external; do
  mkdir -p "$d" && touch "$d/.gitkeep"
done
```

Para que las carpetas de `data/` aparezcan sin sus datos, `.gitignore` debe excluir el contenido pero conservar los `.gitkeep`:

```
data/raw/*
!data/raw/congreso_2026/
data/raw/congreso_2026/*
!data/raw/congreso_2026/.gitkeep
data/interim/*
!data/interim/.gitkeep
data/processed/*
!data/processed/.gitkeep
```

### 6.3. Qué encontrará el profesor al abrir el zip

```
M3-BigData/
├── README.md                          ← empezar aquí
├── .env.example                       plantilla de variables de entorno
├── docs/manual_tecnico_y_usuario.md   ← este manual
├── notebooks/
│   ├── Entrega01/   notebook (con el diagrama de arquitectura)
│   └── Entrega02/   notebook + diagramas + conf/ + scripts/
├── observatorio/    esqueleto del dashboard (entregas 3 a 5)
├── requirements.txt
└── requirements.lock
```

- **Sin instalar nada:** puede leer los dos notebooks completos, con sus tablas, diagramas y salidas ya ejecutadas, y revisar los archivos de configuración y los *scripts*.
- **Para ejecutar el proyecto:** sigue la sección 3 de este manual. En Windows, necesita WSL2.
- **Los datos no vienen en el zip:** son ~10 GB de archivos públicos de la Registraduría. La entrega 1 documenta las URL de descarga, y el *pipeline* los descarga y verifica con SHA-256.
