"""Puestos: detalle de un puesto en las dos elecciones y los dos conteos (MongoDB, Q2)."""
import streamlit as st

from services import bases

st.set_page_config(page_title="Puestos · Dos conteos", page_icon="🏫", layout="wide")
st.title("🏫 Puestos")
bases.requiere("MongoDB")

modo = st.radio("Cómo encontrar el puesto", ["Por territorio", "Por nombre de candidato"], horizontal=True)
puesto_id = None

if modo == "Por territorio":
    c1, c2, c3 = st.columns([1, 1, 2])
    deps = bases.departamentos_mongo()
    dep = c1.selectbox("Departamento", deps, index=deps.index("BOGOTA D.C.") if "BOGOTA D.C." in deps else 0)
    muns = bases.municipios(dep)
    mun = c2.selectbox("Municipio", muns)
    lista = bases.puestos(dep, mun)
    if lista.empty:
        st.info("Ese municipio no tiene puestos cargados.")
    else:
        etiquetas = dict(zip(lista.puesto_id, lista.nombre))
        puesto_id = c3.selectbox("Puesto", list(etiquetas), format_func=lambda p: f"{etiquetas[p]} ({p})")
else:
    texto = st.text_input("Apellido o nombre completo del candidato", placeholder="por ejemplo: perez")
    st.caption("Sin distinguir tildes ni mayúsculas. Escriba palabras completas: «PERE» no encuentra «Pérez».")
    if texto.strip():
        r = bases.buscar(texto.strip())
        if r.empty:
            st.warning("Ningún puesto tiene un candidato con ese nombre.")
        else:
            st.caption(f"{len(r)} puestos (máximo 200). Elija uno:")
            etiquetas = {f.puesto_id: f"{f.puesto} · {f.municipio} ({f.departamento})" for f in r.itertuples()}
            puesto_id = st.selectbox("Puesto", list(etiquetas), format_func=etiquetas.get)

if puesto_id:
    doc = bases.puesto(puesto_id)
    if not doc:
        st.error(f"No existe el puesto {puesto_id}.")
        st.stop()
    st.divider()
    st.subheader(doc.get("nombre", puesto_id))
    st.caption(f"{doc.get('municipio')} ({doc.get('departamento')}) · puesto {puesto_id} · DANE {doc.get('divipola_dane') or '—'} · "
               + ("comparable entre elecciones (P1)" if doc.get("comparable") else "no comparable entre elecciones"))

    claves = [k for k in ("SENADO_2026", "CAMARA_2026", "PRESIDENCIA_2026_V1") if k in doc.get("elecciones", {})]
    for pestaña, clave in zip(st.tabs([bases.NOMBRE[k] for k in claves]), claves):
        with pestaña:
            e = doc["elecciones"][clave]
            corr = (doc.get("correcciones") or {}).get(bases.CORPORACION_DE[clave])
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Potencial", f"{e.get('potencial', 0):,}".replace(",", " "))
            m2.metric("Votantes", f"{e.get('votantes', 0):,}".replace(",", " "))
            m3.metric("Mesas", e.get("n_mesas", "—"))
            m4.metric("Corrección relativa", f"{corr:.2%}" if isinstance(corr, (int, float)) else "—",
                      help="Suma de los cambios entre preconteo y escrutinio sobre los votos válidos del puesto (paso 15).")
            t = bases.opciones_del_documento(doc, clave)
            if t.empty:
                st.info("Sin opciones registradas para esta elección.")
                continue
            cambian = int((t.diferencia != 0).sum())
            st.caption(f"{len(t)} opciones · {cambian} cambian entre preconteo y escrutinio")
            solo_cambios = st.toggle("Ver solo las opciones que cambian", key=f"cambios_{clave}")
            vista = t[t.diferencia != 0] if solo_cambios else t
            st.dataframe(vista.rename(columns={"opcion": "Opción", "lista": "Lista", "preconteo": "Preconteo",
                                               "escrutinio": "Escrutinio", "diferencia": "Escrutinio − preconteo"}),
                         width="stretch", hide_index=True, height=min(560, 38 + 35 * len(vista)))

    with st.expander("Senado mesa por mesa (Cassandra)"):
        ok, mensaje = bases.estado()["Cassandra"]
        if not ok:
            st.info(f"Cassandra no responde: {mensaje}")
        else:
            m = bases.mesas_puesto(puesto_id)
            if m.empty:
                st.info("Sin filas para este puesto en resultados_mesa_puesto.")
            else:
                tabla = m.pivot_table(index="mesa", columns="conteo", values="votos", aggfunc="sum").reset_index()
                if {"PRECONTEO", "ESCRUTINIO"} <= set(tabla.columns):
                    tabla["diferencia"] = tabla.ESCRUTINIO - tabla.PRECONTEO
                st.dataframe(tabla, width="stretch", hide_index=True)
