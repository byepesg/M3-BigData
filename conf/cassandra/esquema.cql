-- ============================================================
-- Keyspace, roles y tablas de consulta (C6 de la entrega 1)
-- Ejecutar una vez:  cqlsh -u cassandra -p cassandra -f conf/cassandra/esquema.cql
-- Luego cambiar la contraseña del superusuario por defecto.
-- ============================================================

-- CF-07: un nodo, factor 1 (en producción: NetworkTopologyStrategy, factor 3)
CREATE KEYSPACE IF NOT EXISTS elecciones
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

-- CF-09 / RNF-07: el pipeline escribe con 'cargador'; el dashboard lee con 'lector'
CREATE ROLE IF NOT EXISTS cargador WITH PASSWORD = 'cambiar-cargador' AND LOGIN = true;
CREATE ROLE IF NOT EXISTS lector   WITH PASSWORD = 'cambiar-lector'   AND LOGIN = true;
GRANT MODIFY ON KEYSPACE elecciones TO cargador;
GRANT SELECT ON KEYSPACE elecciones TO cargador;
GRANT SELECT ON KEYSPACE elecciones TO lector;

USE elecciones;

-- Resultados de un puesto, mesa por mesa (Senado)
CREATE TABLE IF NOT EXISTS resultados_mesa_puesto (
  eleccion text, corporacion text, puesto_id text,
  mesa int, opcion_id text, conteo text,
  votos int,
  PRIMARY KEY ((eleccion, corporacion, puesto_id), mesa, opcion_id, conteo)
);

-- Votos de una opción en las mesas de un municipio (Senado)
CREATE TABLE IF NOT EXISTS votos_opcion_mesa (
  eleccion text, corporacion text, opcion_id text, divipola text,
  puesto_id text, mesa int,
  votos_preconteo int, votos_escrutinio int,
  PRIMARY KEY ((eleccion, corporacion, opcion_id, divipola), puesto_id, mesa)
);

-- Votos de una opción por municipio
CREATE TABLE IF NOT EXISTS votos_opcion_municipio (
  eleccion text, corporacion text, opcion_id text, divipola text,
  municipio text, departamento text, votos int, participacion double,
  PRIMARY KEY ((eleccion, corporacion, opcion_id), divipola)
);

-- Puestos con mayor corrección (orden descendente ya en disco)
CREATE TABLE IF NOT EXISTS correcciones_depto (
  corporacion text, departamento text,
  correccion_relativa double, puesto_id text,
  nombre_puesto text, municipio text,
  PRIMARY KEY ((corporacion, departamento), correccion_relativa, puesto_id)
) WITH CLUSTERING ORDER BY (correccion_relativa DESC, puesto_id ASC);

-- Candidatos más afines a una lista
CREATE TABLE IF NOT EXISTS afinidad_lista (
  ambito text, lista_id text,
  afinidad double, candidato_id text,
  nombre_candidato text, n_puestos int,
  PRIMARY KEY ((ambito, lista_id), afinidad, candidato_id)
) WITH CLUSTERING ORDER BY (afinidad DESC, candidato_id ASC);

-- Puestos con mayor desvío de un candidato
CREATE TABLE IF NOT EXISTS desvios_candidato_depto (
  candidato_id text, departamento text,
  residuo double, puesto_id text,
  nombre_puesto text, municipio text,
  PRIMARY KEY ((candidato_id, departamento), residuo, puesto_id)
) WITH CLUSTERING ORDER BY (residuo DESC, puesto_id ASC);
