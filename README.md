# Dos conteos, dos elecciones.

**Plataforma de big data para analizar la concordancia del conteo y la correspondencia territorial del voto en Colombia 2026**

Proyecto aplicado del módulo de Big Data (M3) — Universidad Nacional de Colombia, Facultad de Ingeniería.

---

## Contenido

- [Descripción](#descripción)
- [Preguntas del proyecto](#preguntas-del-proyecto)
- [Datos](#datos)
- [Arquitectura](#arquitectura)
- [Organización en piezas](#organización-en-piezas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Instalación](#instalación)
- [Uso](#uso)
- [Paso a paso en Windows](#paso-a-paso-en-windows)
- [Estado del proyecto](#estado-del-proyecto)
- [Entregas y cronograma](#entregas-y-cronograma)
- [Alcance y consideraciones](#alcance-y-consideraciones)
- [Equipo](#equipo)
- [Créditos y fuentes](#créditos-y-fuentes)

---

## Descripción

En 2026 el mismo electorado colombiano votó dos veces en menos de tres meses: por el Congreso (8 de marzo) y por la Presidencia en primera vuelta (31 de mayo). De cada elección, la Registraduría Nacional del Estado Civil publica los resultados mesa a mesa en dos versiones: el **preconteo** de los jurados y el **escrutinio** oficial.

Estos datos son públicos, pero en la práctica son difíciles de usar:

- suman cerca de **10 GB y del orden de 180 millones de registros**;
- vienen en formatos técnicos (**ancho fijo y CSV**);
- usan llaves que no coinciden entre fuentes y códigos territoriales distintos a los del DANE.

Este proyecto construye una plataforma de big data que integra esos resultados a nivel de **puesto de votación**, los analiza con procesamiento distribuido y los ofrece para consulta mediante bases de datos NoSQL y un dashboard.

---

## Preguntas del proyecto

| | Pregunta | Hipótesis |
|---|---|---|
| **P1** | ¿En qué medida la distribución territorial del voto presidencial de 2026 corresponde a la del voto al Senado del mismo electorado, y en qué territorios se aparta? | **H1:** existen listas al Senado y candidatos presidenciales que comparten base territorial, y zonas donde el voto presidencial se aparta de lo que predice el voto al Senado. |
| **P2** | ¿Las correcciones entre el preconteo y el escrutinio aumentan con la complejidad del tarjetón, y en qué territorios se concentran? | **H2:** las correcciones son más frecuentes y más grandes cuanto más complejo es el tarjetón (Presidencia → Cámara → Senado con voto preferente). |
| **P3** | ¿Desde qué volumen de datos y para qué operaciones el procesamiento distribuido y el almacenamiento NoSQL superan a una solución de una sola máquina? | **H3:** con el volumen de 2026, una sola máquina es competitiva por lotes; el procesamiento distribuido gana a partir de cierto volumen, y el almacenamiento precalculado mantiene una latencia estable. |

Los resultados de P2 sirven además como control de calidad para P1: si las correcciones del conteo son pequeñas frente a los desvíos encontrados, esos desvíos no se deben a errores de conteo.

---

## Datos

| Fuente | Contenido | Uso |
|---|---|---|
| Registraduría Nacional del Estado Civil | Resultados mesa a mesa de preconteo y escrutinio: Senado, Cámara y primera vuelta presidencial 2026 | Fuente principal |
| Registraduría Nacional del Estado Civil | Archivos básicos: DIVIPOL, partidos y candidatos | Llaves, nombres y potencial de votantes |
| DANE | Codificación DIVIPOLA | Normalización de los códigos territoriales |

**Unidad de análisis: el puesto de votación.** Solo el 63,4 % de los puestos conserva el mismo número de mesas entre elecciones, mientras que el 99,8 % conserva el mismo nombre. Por eso la mesa no garantiza el mismo electorado y el puesto sí. Para P1 solo se usan puestos con electorado estable: cambio de potencial menor al 5 %, con corridas adicionales al 2 % y al 10 %.

> Los datos crudos no se versionan en el repositorio por su tamaño. La carpeta `data/raw/` se llena al ejecutar el notebook de la Entrega 3, que descarga los paquetes oficiales y verifica su SHA-256 (ver [Uso](#uso)).

---

## Arquitectura

Sistema analítico de solo lectura, con procesamiento por lotes en capas *medallion* y una capa de consulta políglota. Como los resultados de 2026 ya no cambian, todo el cálculo costoso se hace por adelantado y cada consulta lee un resultado ya calculado.

```mermaid
flowchart LR
    A["Registraduría<br/>DIVIPOL · DANE"] --> B["Ingesta<br/>Python"]
    B --> C[("Bronze<br/>archivos originales")]
    C --> D["Spark<br/>ETL"]
    D --> E[("Silver<br/>resultados por mesa")]
    E --> F["Spark<br/>análisis P1 · P2 · P3"]
    F --> G[("Gold<br/>puestos · afinidad<br/>desvíos · correcciones")]
    E -. línea base P3 .-> H["DuckDB"]
    G --> I[("MongoDB<br/>detalle de puesto<br/>búsqueda por texto")]
    G --> J[("Cassandra<br/>consultas fijas<br/>p99 < 100 ms")]
    I --> K["Servicios de consulta<br/>Python"]
    J --> K
    K --> L["Dashboard<br/>Streamlit"]
```

| Capa | Tecnología | Función |
|---|---|---|
| Almacenamiento curado | Parquet en disco local | Fuente de verdad, particionada por elección, corporación y departamento |
| Procesamiento distribuido | Apache Spark (PySpark) | ETL, agregación a puesto y análisis de P1, P2 y P3 |
| NoSQL documental | MongoDB | Un documento por puesto con las dos elecciones y los dos conteos; búsqueda de candidatos |
| NoSQL columnar | Apache Cassandra | Una tabla por consulta frecuente; mesas del Senado y tablas por territorio |
| Línea base | DuckDB | Comparación con una solución de una sola máquina (P3) |
| Presentación | Streamlit | Dashboard con tablas, gráficos y descarga de resultados |

El detalle de la arquitectura, las decisiones de diseño (ADR) y los requisitos según ISO/IEC/IEEE 29148, ISO/IEC 25010 e ISO/IEC 25012 están en el notebook de la [Entrega 1](notebooks/Entrega01/).

---

## Organización en piezas

El proyecto se divide en **tres piezas**, como bloques de lego. Cada pieza va de punta a punta: procesa sus datos, los guarda en su motor, responde sus consultas y aporta su página del dashboard. Las piezas encajan a través de **conectores**, que definen qué información pasa de una a otra.

| | Pieza 1 — Plataforma de datos | Pieza 2 — Concordancia del conteo | Pieza 3 — Correspondencia del voto |
|---|---|---|---|
| **Pregunta** | P3 | P2 | P1 |
| **Tecnología** | Spark, Parquet, DuckDB | Spark + MongoDB | Spark + Cassandra |
| **Produce** | Datos curados por mesa y por puesto; puestos comparables | Correcciones por puesto y corporación | Matriz de afinidad y desvíos por puesto |

| Conector | Entre | Qué se pasa |
|---|---|---|
| **1** — Datos curados | Pieza 1 → piezas 2 y 3 | Esquema Parquet + generador de datos de prueba |
| **1b** — Correcciones | Pieza 2 → Pieza 3 | Dataset `correcciones_puesto` |
| **2** — Dashboard | Cada pieza → dashboard | Módulo de servicios y página de Streamlit |
| **3** — Mediciones | Cada pieza → informe de P3 | Tiempos en un formato común de CSV |

---

## Estructura del repositorio

```
M3-BigData/
├── conf/                    # Configuración como código que usan la Entrega 4 y los scripts
│   ├── spark_session.py     #   sesión de Spark con los conectores de MongoDB y Cassandra
│   ├── cassandra/           #   esquema.cql (keyspace, usuarios, 6 tablas) y cassandra-overrides.yaml
│   ├── mongodb/             #   mongod.conf (autenticación activa)
│   └── streamlit/           #   config.toml
├── data/                    # No se versiona (solo la estructura de carpetas)
│   ├── raw/                 #   bronze: archivos originales de la Registraduría y del DANE
│   ├── interim/             #   silver (resultados_mesa) y tablas limpias de la Entrega 4
│   ├── processed/           #   gold: resultados por puesto, correcciones, afinidad y desvíos
│   ├── mongodb/             #   archivos internos de MongoDB
│   └── external/            #   datos de apoyo (p. ej. geo/)
├── docs/
│   └── manual_tecnico_y_usuario.md
├── layouts/                 # Diseños de los archivos de ancho fijo y excepciones Registraduría → DANE
├── notebooks/
│   ├── Entrega01/           # Entendimiento del negocio, arquitectura y requisitos
│   ├── Entrega02/           # Tecnologías, instalación y configuración
│   │   ├── conf/            #   copia histórica de la configuración (la vigente está en conf/)
│   │   └── scripts/         #   instalar_macos.sh, instalar_wsl2.sh, preparar_mongodb.py
│   ├── Entrega03/           # Entendimiento de los datos; ingesta a bronze y carga a silver
│   └── Entrega04/           # Calidad, limpieza, gold y carga en MongoDB y Cassandra
├── observatorio/            # Dashboard en Streamlit (esqueleto; pendiente)
├── benchmarks/              # Latencias medidas (formato del conector 3)
├── results/metrics/         # Tiempos de carga y bitácora de la limpieza
├── scripts/                 # preparar_mongodb.py (usuarios e índices)
├── preparar_bases.sh        # Instala y prepara MongoDB y Cassandra en macOS
├── preparar_bases_wsl2.sh   # Lo mismo en Windows (WSL2 / Ubuntu)
├── preparar_mongodb_local.sh# Solo MongoDB en macOS (si falla la parte de MongoDB del anterior)
├── consultas_bases.py       # Consultas Q1–Q3 de referencia a MongoDB y Cassandra
├── requirements.txt         # Dependencias directas de Python
├── requirements.lock        # Versiones exactas probadas (pip freeze, Python 3.11)
├── .env.example             # Plantilla de variables de entorno (el .env real no se versiona)
└── .python-version          # Versión de Python del proyecto (3.11)
```

---

## Instalación

La guía completa (requisitos, configuración, problemas frecuentes) está en el [manual técnico y de usuario](docs/manual_tecnico_y_usuario.md) y en la sección de instalación del notebook de la [Entrega 2](notebooks/Entrega02/).

### Versiones del proyecto

| Herramienta | Versión | Motivo |
|---|---|---|
| Python | 3.11 | Rango soportado por PySpark 3.5 |
| Java (OpenJDK) | 17 | Compatible con Spark 3.5 y Cassandra 5.0 |
| Apache Spark (PySpark) | 3.5.8 | El conector de Cassandra 3.5.1 solo soporta Spark 3.5 |
| MongoDB Community | 8.0 | |
| Apache Cassandra | 5.0.x | |
| Graphviz | — | Diagramas de los notebooks |

**Windows:** todo se instala y se ejecuta dentro de **WSL2 (Ubuntu)**, porque Cassandra no corre en Windows nativo. El repositorio se clona en el sistema de archivos de Linux (`~/M3-BigData`), no en `/mnt/c`.

### Instalación automática

```bash
git clone https://github.com/byepesg/M3-BigData.git
cd M3-BigData

# macOS (Homebrew)
bash notebooks/Entrega02/scripts/instalar_macos.sh

# Windows con WSL2 (Ubuntu)
bash notebooks/Entrega02/scripts/instalar_wsl2.sh
```

Los *scripts* instalan Java 17, Python 3.11, Graphviz, MongoDB 8.0 y Cassandra 5.0, crean el entorno `.venv`, instalan `requirements.txt` y registran el *kernel* **M3-BigData (Python 3.11)**.

Después: cerrar y abrir VS Code, elegir **Select Kernel → M3-BigData (Python 3.11)** y ejecutar las celdas de verificación del notebook de la Entrega 2.

### Bases de datos y variables de entorno (una sola vez)

```bash
source .venv/bin/activate
bash preparar_bases.sh          # macOS
bash preparar_bases_wsl2.sh     # Windows, dentro de WSL2
```

El *script* instala MongoDB y Cassandra si faltan, activa la autenticación de las dos, crea los usuarios (`cargador` escribe, `lector` solo lee), el *keyspace* `elecciones` con sus seis tablas y el archivo **`.env`** con contraseñas aleatorias. `.env` no se sube a Git; para ver una contraseña: `grep MONGO .env`.

En macOS, si Homebrew rechaza la fórmula de MongoDB por venir de un *tap* externo, ejecute `brew trust mongodb/brew` y luego `bash preparar_mongodb_local.sh`.

### Encender las bases en cada sesión

Desde la raíz del repositorio:

```bash
brew services start cassandra            # macOS (queda como servicio y arranca sola al iniciar sesión)
sudo service cassandra start             # WSL2 (hay que repetirlo después de reiniciar Windows)
mongod --config conf/mongodb/mongod.conf --fork      # los dos sistemas
```

Para apagarlas: `brew services stop cassandra` o `sudo service cassandra stop`, y `pkill -x mongod`. Con 16 GB de RAM no conviene tener todo encendido a la vez; el [manual](docs/manual_tecnico_y_usuario.md) explica qué encender en cada fase.

---

## Uso

### Ver los resultados (sin instalar nada)

Los notebooks se guardan **ya ejecutados**, con todas sus tablas y cifras. Para revisar una entrega basta con abrirlo en VS Code o en GitHub.

### Reproducir el *pipeline* completo

Con el entorno instalado, el *kernel* **M3-BigData (Python 3.11)** y las bases encendidas:

| Orden | Notebook | Qué hace | Tiempo aprox. |
|---|---|---|---|
| 1 | `notebooks/Entrega03/M3U4_fase_3_Entendimiento_de_los_datos.ipynb` | Descarga a *bronze* (SHA-256), correspondencia DANE y carga a *silver* con Spark | 20–30 min |
| 2 | `notebooks/Entrega04/M3U5_fase_4_Preparacion_de_los_datos.ipynb` | Limpieza (pasos 1–13), *gold* (14–16), carga en MongoDB y Cassandra (17–18) y latencia (19) | ~30 min |

En el notebook de la Entrega 4: **Restart** del *kernel*, ir a la celda `# Contraseñas y parámetros de .env` (inicio de la sección 2.2) y elegir **Run Below**. La sección 1.1 (DuckDB) es independiente y no hace falta para lo demás.

**Retomar sin repetir la limpieza.** Si el *kernel* se reinicia, basta con ejecutar las cuatro celdas de configuración de la sección 2.2 y luego **Run Below** desde la celda `if "limpios" not in globals():` del inicio de la sección 2.3: lee de `data/interim/` lo que ya quedó escrito.

**Parámetros** (en `.env`): `SPARK_MEMORIA` (6g con las bases apagadas, 4g con ellas encendidas) y `CASSANDRA_DEPTOS_MESA` (departamentos que se cargan en las tablas de mesa del Senado; vacío = todo el país).

### Consultar las bases

```bash
set -a; source .env; set +a
python consultas_bases.py                       # Q1, Q2 y Q3 en MongoDB y Cassandra
python consultas_bases.py --medir 200           # además mide la latencia -> benchmarks/consultas_bases.csv
mongosh "mongodb://lector:$MONGO_LECTOR_PASSWORD@127.0.0.1:27017/elecciones"
cqlsh -u lector -p "$CASSANDRA_LECTOR_PASSWORD" -k elecciones
```

En Cassandra solo se puede filtrar por la llave de cada tabla (`conf/cassandra/esquema.cql`): cada tabla responde una consulta concreta.

### Dashboard

```bash
mkdir -p .streamlit
cp conf/streamlit/config.toml .streamlit/config.toml
streamlit run observatorio/app.py
```

Se abre en `http://localhost:8501`. **Pendiente:** los archivos de `observatorio/` todavía son un esqueleto vacío.

---

## Paso a paso en Windows

Todo se hace **dentro de WSL2 (Ubuntu)**; Cassandra no corre en Windows nativo.

1. **WSL2** (una vez): en PowerShell como administrador, `wsl --install -d Ubuntu-24.04` y reiniciar. Crear `C:\Users\<usuario>\.wslconfig` con `[wsl2]` y `memory=12GB`, y ejecutar `wsl --shutdown`.
2. **VS Code:** instalar la extensión **WSL** y abrir la carpeta del repositorio desde Ubuntu (`code .` dentro de WSL).
3. **Clonar en Linux, no en `C:\`** (en `/mnt/c` todo es varias veces más lento):
   ```bash
   cd ~ && git clone https://github.com/byepesg/M3-BigData.git && cd M3-BigData
   ```
4. **Instalar el entorno:** `bash notebooks/Entrega02/scripts/instalar_wsl2.sh` y luego `source .venv/bin/activate`.
5. **Preparar las bases:** `bash preparar_bases_wsl2.sh` (pide la contraseña de Ubuntu para `sudo`).
6. **Generar los datos:** ejecutar los notebooks de las Entregas 3 y 4, en ese orden (ver [Uso](#uso)).
7. **Probar:** `python consultas_bases.py`.

**Cada vez que se reinicia Windows:**

```bash
cd ~/M3-BigData && source .venv/bin/activate
sudo service cassandra start; mongod --config conf/mongodb/mongod.conf --fork
```

---

## Entregas y cronograma

El proyecto dura **4 semanas**, del jueves 19 de noviembre al miércoles 16 de diciembre de 2026.

| Semana | Fechas | Hito |
|---|---|---|
| 1 | 19 – 25 nov | Entrega 1: entendimiento del negocio y arquitectura; conectores definidos |
| 2 | 26 nov – 2 dic | ETL completo; datos reales disponibles |
| 3 | 3 – 9 dic | Análisis con datos reales; integración de las tres piezas |
| 4 | 10 – 16 dic | Dashboard, mediciones de rendimiento, informes y entrega final |

| Entrega | Contenido | Estado |
|---|---|---|
| [Entrega 1](notebooks/Entrega01/) | Entendimiento del negocio, alcance, plan, arquitectura y requisitos | ✅ Entregada |
| [Entrega 2](notebooks/Entrega02/) | Selección y justificación de tecnologías, instalación, requisitos del sistema, configuración y rendimiento | ✅ Entregada |
| [Entrega 3](notebooks/Entrega03/) | Entendimiento de los datos; ingesta a *bronze* (SHA-256), correspondencia DANE y carga a *silver* | ✅ Entregada |
| [Entrega 4](notebooks/Entrega04/) | Calidad y limpieza de los datos (13 pasos con conciliación), *gold* por puesto y carga en MongoDB y Cassandra | ✅ Lista |
| Entregas siguientes | Pruebas de H1 y H2, estudio de P3, dashboard e informe final | ⏳ En curso |

---

## Estado del proyecto

| Componente | Estado | Dónde |
|---|---|---|
| Ingesta, *bronze* y *silver* | ✅ | Entrega 3 |
| Limpieza y conciliación | ✅ 193 772 539 registros, sin pérdidas | Entrega 4, pasos 1–13 |
| *Gold*: resultados por puesto, correcciones (P2), afinidad y desvíos (P1) | ✅ | Entrega 4, pasos 14–16 |
| MongoDB: un documento por puesto, con índices | ✅ 14 439 documentos | Entrega 4, paso 17 |
| Cassandra: seis tablas de consulta | 🟡 Tablas de mesa del Senado cargadas solo para algunos departamentos | Entrega 4, paso 18 |
| Latencia (RNF-01, RNF-02) | 🟡 MongoDB cumple; en Cassandra, Q3 cumple y Q1 está por repetir con calentamiento | Entrega 4, paso 19 |
| Códigos DANE de 31 municipios | 🟡 Pendientes en `layouts/correspondencia_dane_excepciones.yaml` | Entrega 4, paso 7 |
| Prueba de H1 (P1, Pieza 3) | ⏳ | `data/processed/afinidad_lista_candidato`, `desvios_puesto` |
| Prueba de H2 (P2, Pieza 2) | ⏳ | `data/processed/correcciones_puesto` |
| Estudio de P3 (Pieza 1): Q1–Q3 en Spark, DuckDB, MongoDB y Cassandra | ⏳ | `benchmarks/` |
| Dashboard en Streamlit (Datos, Puestos, Territorio) | ⏳ | `observatorio/` |

---

## Alcance y consideraciones

**Incluye:** Senado (circunscripción nacional), Cámara (solo para P2) y primera vuelta presidencial de 2026; preconteo y escrutinio; puestos de votación en Colombia.

**No incluye:** voto en el exterior, circunscripciones especiales, segunda vuelta, cálculo de curules, predicción electoral, API REST para terceros, mapas ni despliegue en la nube.

**Consideraciones metodológicas y éticas:**

- **Falacia ecológica.** Los datos están agregados por puesto. Que una lista y un candidato sean fuertes en los mismos lugares no significa que las mismas personas hayan votado por los dos.
- **Neutralidad.** El proyecto describe patrones con datos públicos. No califica ninguna diferencia como fraude ni valora a partidos o candidatos; evaluar irregularidades corresponde a las autoridades electorales.
- **Datos personales.** Solo se procesan resultados agregados por mesa, sin información individual de votantes (Ley 1581 de 2012).

---

## Equipo

| Integrante | Documento |
|---|---|
| Alejandra Jaramillo Mejía | 1002652912 |
| Santiago Chaparro Suzunaga | 1002760592 |
| Brayan Sebastián Yepes García | 1015457884 |

**Profesor:** [Jorge E. Camargo, PhD](https://dis.unal.edu.co/~jecamargom/)
**Universidad Nacional de Colombia** — Facultad de Ingeniería

---

## Créditos y fuentes

- **Datos:** Registraduría Nacional del Estado Civil y DANE. Información pública reutilizada conforme a la Ley 1712 de 2014 (transparencia y acceso a la información pública).
- **Asistencia de IA:** el equipo usó Claude (Anthropic) como apoyo en la estructuración y redacción de la propuesta, en el diseño de la arquitectura, en la documentación de la instalación y configuración, y en la escritura de código de la preparación de los datos y de la carga en MongoDB y Cassandra (Entrega 4). Las decisiones, los análisis y la validación del contenido son responsabilidad del equipo.

