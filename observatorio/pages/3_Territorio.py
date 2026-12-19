"""Territorio: consultas por municipio y departamento en Cassandra (Q1, Q3, afinidad y desvíos)."""
import altair as alt
import streamlit as st

from services import bases

st.set_page_config(page_title="Territorio · Dos conteos", page_icon="🗺️", layout="wide")
st.title("🗺️ Territorio")
bases.requiere("Cassandra")
hay_mongo = bases.estado()["MongoDB"][0]          # MongoDB solo pone los nombres de listas y candidatos

AZUL, ROJO, AMARILLO = "#1F4E9A", "#C2102C", "#F2C230"


def barras(df, x, y, titulo_x, color=AZUL, n=20, formato=","):
    top = df.nlargest(n, x)
    st.altair_chart(alt.Chart(top).mark_bar(color=color).encode(
        x=alt.X(f"{x}:Q", title=titulo_x), y=alt.Y(f"{y}:N", sort="-x", title=None),
        tooltip=[y, alt.Tooltip(f"{x}:Q", format=formato)]), width="stretch")


q1, q3, afin, desv = st.tabs(["Votos por municipio", "Correcciones por departamento", "Afinidad lista–candidato",
                              "Desvíos por departamento"])

# ----------------------------------------------------------------------------- Q1
with q1:
    st.markdown("**Q1 · ¿Dónde sacó sus votos una opción?** Una sola partición de `votos_opcion_municipio`.")
    c1, c2, c3 = st.columns([1, 2, 2])
    corp = c1.selectbox("Corporación", ["PRESIDENCIA", "SENADO"], format_func=bases.NOMBRE.get, key="q1_corp")
    disponibles = bases.opciones_q1(corp)
    if disponibles.empty:
        st.info("No hay opciones de esta corporación en Cassandra (paso 18).")
    else:
        if corp == "PRESIDENCIA":
            nombres = bases.candidatos("PRESIDENCIA") if hay_mongo else {}
            etiqueta = {f.opcion_id: nombres.get((f.partido_id, f.candidato_id), f"Candidato {f.candidato_id}")
                        for f in disponibles.itertuples()}
            opcion = c2.selectbox("Candidato", sorted(etiqueta, key=etiqueta.get), format_func=etiqueta.get)
        else:
            nombres_l = bases.listas("SENADO") if hay_mongo else {}
            partidos = sorted(disponibles.partido_id.unique(), key=lambda p: nombres_l.get(p, p))
            partido = c2.selectbox("Lista", partidos, format_func=lambda p: nombres_l.get(p, f"Lista {p}"))
            nombres_c = bases.candidatos("SENADO", partido) if hay_mongo else {}
            de_lista = disponibles[disponibles.partido_id == partido]
            etiqueta = {f.opcion_id: ("(solo por la lista)" if set(f.candidato_id) == {"0"}
                                      else nombres_c.get((f.partido_id, f.candidato_id), f"Candidato {f.candidato_id}"))
                        for f in de_lista.itertuples()}
            opcion = c3.selectbox("Candidato", list(etiqueta), format_func=etiqueta.get)
        t = bases.votos_municipio(corp, opcion)
        if t.empty:
            st.info("Sin filas para esa opción.")
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("Votos (escrutinio)", f"{int(t.votos.sum()):,}".replace(",", " "))
            m2.metric("Municipios con votos", f"{int((t.votos > 0).sum()):,}".replace(",", " "))
            m3.metric("Municipio con más votos", t.loc[t.votos.idxmax(), "municipio"])
            barras(t.assign(lugar=t.municipio + " (" + t.departamento + ")"), "votos", "lugar", "Votos", n=20)
            st.dataframe(t.sort_values("votos", ascending=False), width="stretch", hide_index=True)
            st.download_button("Descargar CSV", t.to_csv(index=False).encode("utf-8"), f"q1_{opcion}.csv")

# ----------------------------------------------------------------------------- Q3
with q3:
    st.markdown("**Q3 · ¿Dónde cambió más el conteo?** Los 100 puestos con mayor corrección relativa entre preconteo "
                "y escrutinio, ya ordenados en disco (`correcciones_depto`).")
    c1, c2 = st.columns(2)
    corp3 = c1.selectbox("Corporación", ["SENADO", "CAMARA", "PRESIDENCIA"], format_func=bases.NOMBRE.get, key="q3_corp")
    deps = bases.departamentos_cassandra(corp3)
    if not deps:
        st.info("No hay correcciones cargadas (paso 18).")
    else:
        dep3 = c2.selectbox("Departamento", deps, key="q3_dep")
        t = bases.correcciones(corp3, dep3)
        if t.empty:
            st.info("Sin puestos para ese departamento.")
        else:
            barras(t.assign(lugar=t.nombre_puesto + " · " + t.municipio), "correccion_relativa", "lugar",
                   "Corrección relativa", color=ROJO, formato=".2%")
            st.dataframe(t.style.format({"correccion_relativa": "{:.2%}"}), width="stretch", hide_index=True)
    st.caption("Una corrección grande indica dónde difieren los dos conteos, no por qué; no es indicio de fraude.")

# ----------------------------------------------------------------------------- Afinidad
with afin:
    st.markdown("**¿Qué candidatos presidenciales comparten territorio con una lista al Senado?** Correlación "
                "ponderada, puesto por puesto, entre el voto de la lista y el del candidato (puestos comparables).")
    ids = bases.listas_afinidad()
    if not ids:
        st.info("No hay afinidad cargada (paso 18).")
    else:
        nombres_l = bases.listas("SENADO") if hay_mongo else {}
        lista_id = st.selectbox("Lista al Senado", sorted(ids, key=lambda i: nombres_l.get(i, i)),
                                format_func=lambda i: nombres_l.get(i, f"Lista {i}"))
        t = bases.afinidad(lista_id).sort_values("afinidad", ascending=False)
        st.altair_chart(alt.Chart(t).mark_bar().encode(
            x=alt.X("afinidad:Q", title="Afinidad (−1 a 1)", scale=alt.Scale(domain=[-1, 1])),
            y=alt.Y("nombre_candidato:N", sort="-x", title=None),
            color=alt.condition("datum.afinidad >= 0", alt.value(AZUL), alt.value(ROJO)),
            tooltip=["nombre_candidato", alt.Tooltip("afinidad:Q", format=".3f"), "n_puestos"]), width="stretch")
        st.caption("Azul: más fuertes en los mismos puestos; rojo: fuertes en puestos distintos. Es una asociación entre "
                   "lugares, no entre personas (falacia ecológica).")
        st.dataframe(t, width="stretch", hide_index=True)

# ----------------------------------------------------------------------------- Desvíos
with desv:
    st.markdown("**¿Dónde se aparta el voto presidencial de lo que predice el voto al Senado?** Residuo estandarizado "
                "frente a la lista más afín; |residuo| > 2 es un desvío grande.")
    cands = bases.candidatos_presidenciales()
    deps = bases.departamentos_cassandra("SENADO")
    if not cands or not deps:
        st.info("No hay desvíos cargados (paso 18).")
    else:
        c1, c2 = st.columns(2)
        cand = c1.selectbox("Candidato", sorted(cands, key=cands.get), format_func=cands.get)
        dep4 = c2.selectbox("Departamento", deps, key="desv_dep")
        t = bases.desvios(cand, dep4)
        if t.empty:
            st.info("Sin desvíos para esa combinación.")
        else:
            grandes = int((t.residuo.abs() > 2).sum())
            st.metric("Puestos con |residuo| > 2 (de los 100 mostrados)", grandes)
            st.dataframe(t.style.format({"residuo": "{:+.2f}"}), width="stretch", hide_index=True)
