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

> Los datos crudos no se versionan en el repositorio por su tamaño. La carpeta `data/raw/` se llena con los scripts de descarga (ver [Uso](#uso)).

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
├── data/
│   ├── raw/             # Archivos originales descargados (capa bronze, no versionados)
│   ├── interim/         # Datos intermedios del ETL (capa silver)
│   ├── processed/       # Datos curados y resultados de análisis (capa gold)
│   └── external/        # Datos de apoyo (p. ej. geo/)
├── docs/
│   ├── manual_tecnico_y_usuario.md  # Manual técnico y de usuario
│   ├── architecture/    # Documentación de arquitectura
│   ├── data_dictionary/ # Diccionario de datos
│   └── entregas/        # Documentos de cada entrega
├── notebooks/
│   ├── Entrega01/       # Entrega 1: entendimiento del negocio y arquitectura
│   └── Entrega02/       # Entrega 2: tecnologías, instalación y configuración
│       ├── conf/        # Configuración como código (Spark, Cassandra, MongoDB, Streamlit)
│       ├── scripts/     # instalar_macos.sh, instalar_wsl2.sh, preparar_mongodb.py
│       └── img/         # Diagramas de la entrega
├── observatorio/        # Dashboard en Streamlit (esqueleto; se implementa en las entregas 3 a 5)
│   ├── app.py           # Punto de entrada del dashboard
│   ├── pages/           # Una página por entrega
│   ├── services/        # Servicios de consulta a MongoDB y Cassandra
│   └── assets/          # Recursos estáticos
├── results/
│   ├── figures/         # Gráficos generados
│   ├── metrics/         # Métricas y mediciones de rendimiento
│   └── tables/          # Tablas de resultados
├── scripts/             # Scripts de descarga, ETL y carga (entregas 3 a 5)
├── requirements.txt     # Dependencias directas de Python
├── requirements.lock    # Versiones exactas probadas (pip freeze, Python 3.11)
├── .env.example         # Plantilla de variables de entorno (copiar a .env)
└── .python-version      # Versión de Python del proyecto (3.11)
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

### Variables de entorno

```bash
cp .env.example .env      # y reemplazar las contraseñas <...>
set -a; source .env; set +a
```

El archivo `.env` no se sube a Git.

### Servicios de bases de datos

```bash
# Cassandra
brew services start cassandra            # macOS
sudo service cassandra start             # Ubuntu / WSL2

# MongoDB (igual en los dos sistemas), con la configuración del proyecto
cd notebooks/Entrega02
mkdir -p data/mongodb                    # mongod no crea la carpeta de datos
mongod --config conf/mongodb/mongod.conf --fork
cd ../..
```

Con 16 GB de RAM no conviene tener todo encendido a la vez; el manual explica qué servicio encender en cada fase.

---

## Uso

### Notebooks

1. Active el entorno virtual: `source .venv/bin/activate`.
2. Abra el notebook de la entrega correspondiente en `notebooks/` con el *kernel* **M3-BigData (Python 3.11)**.
3. Los notebooks se entregan ya ejecutados; para regenerar los diagramas, ejecute las celdas en orden.

### Dashboard

```bash
mkdir -p .streamlit
cp notebooks/Entrega02/conf/streamlit/config.toml .streamlit/config.toml
streamlit run observatorio/app.py
```

El dashboard se abre en `http://localhost:8501`. En la Entrega 2 los archivos de `observatorio/` son un esqueleto vacío; el dashboard se implementa en las entregas 3 a 5.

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
| Entregas siguientes | Datos, análisis, dashboard e informe final | ⏳ En curso |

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
- **Asistencia de IA:** el equipo usó Claude (Anthropic) como apoyo en la estructuración y redacción de la propuesta, en el diseño de la arquitectura y en la documentación de la instalación y configuración. Las decisiones, los análisis y la validación del contenido son responsabilidad del equipo.

