"""Datos: calidad, cargas, pruebas de hipótesis y latencia (lee los CSV que deja el notebook de la Entrega 4)."""
import altair as alt
import streamlit as st

from services import bases

st.set_page_config(page_title="Datos · Dos conteos", page_icon="📊", layout="wide")
st.title("📊 Datos")
st.caption("Resultados guardados por el notebook de la Entrega 4 en results/metrics/ y benchmarks/. "
           "Si falta un archivo, ejecute el paso que lo genera (o `make e4`).")


def tabla(nombre, titulo, paso, carpeta=bases.METRICAS):
    t = bases.leer_csv(nombre, carpeta)
    st.markdown(f"**{titulo}**")
    if t is None:
        st.info(f"Todavía no existe `{carpeta.name}/{nombre}` (paso {paso}).")
        return None
    st.dataframe(t, width="stretch", hide_index=True)
    st.download_button("Descargar CSV", t.to_csv(index=False).encode("utf-8"), file_name=nombre, key=nombre)
    return t


limpieza, cargas, pruebas, latencia = st.tabs(["Limpieza", "Cargas", "Pruebas de H1 y H2", "Latencia"])

with limpieza:
    st.markdown("Trece pasos de limpieza en Spark con **conciliación**: cada registro de *silver* termina en la "
                "tabla limpia o en cuarentena, con su motivo.")
    tabla("e4_bitacora_limpieza.csv", "Bitácora de la limpieza", "1 a 26")

with cargas:
    t = bases.leer_csv("e4_cargas_cassandra.csv")
    st.markdown("**Filas cargadas en Cassandra por tabla**")
    if t is None:
        st.info("Todavía no existe `metrics/e4_cargas_cassandra.csv` (pasos 18 y 21).")
    else:
        resumen = t.groupby("tabla", as_index=False)[["filas", "segundos"]].sum().sort_values("filas", ascending=False)
        st.altair_chart(alt.Chart(resumen).mark_bar(color="#1F4E9A").encode(
            x=alt.X("filas:Q", title="Filas"), y=alt.Y("tabla:N", sort="-x", title=None),
            tooltip=["tabla", alt.Tooltip("filas:Q", format=","), alt.Tooltip("segundos:Q", format=".1f")]),
            width="stretch")
        st.dataframe(resumen, width="stretch", hide_index=True)
    tabla("e4_verificacion_cassandra.csv", "Verificación de Cassandra contra gold (RF-17)", 21)

with pruebas:
    st.markdown("**H2:** las correcciones crecen de Presidencia a Cámara y de Cámara a Senado (prueba de Page "
                "dentro del puesto, intervalos por *bootstrap*).")
    tabla("e4_prueba_h2.csv", "Prueba de H2 (RF-12)", 24)
    st.markdown("**H1:** listas al Senado y candidatos presidenciales con base territorial compartida, y zonas de desvío.")
    tabla("e4_prueba_h1_afinidad.csv", "Afinidad con intervalos bootstrap y control de P2", 25)
    tabla("e4_prueba_h1_zonas.csv", "Desvíos por departamento (χ²)", 25)

with latencia:
    lat = bases.latencias()
    if lat is None:
        st.info("No hay archivos de `benchmarks/` en el formato del conector 3 (pasos 19, 23 y 26).")
    else:
        consultas = lat[~lat.motor.eq("Spark")] if "motor" in lat else lat
        st.markdown("**Latencia de las consultas** (RNF-01: p99 < 100 ms en Cassandra; RNF-02: p95 < 300 ms en MongoDB)")
        if len(consultas):
            base = alt.Chart(consultas.assign(consulta=consultas.consulta_id.str.slice(0, 60)))
            barras = base.mark_bar().encode(
                x=alt.X("p99_ms:Q", title="p99 (ms)"), y=alt.Y("consulta:N", sort="-x", title=None),
                color=alt.Color("motor:N", scale=alt.Scale(range=["#1F4E9A", "#C2102C", "#F2C230"]), title="Motor"),
                tooltip=["archivo", "motor", "consulta_id", alt.Tooltip("p50_ms:Q", format=".1f"),
                         alt.Tooltip("p95_ms:Q", format=".1f"), alt.Tooltip("p99_ms:Q", format=".1f"), "mediciones"])
            meta = alt.Chart(alt.Data(values=[{"x": 100}])).mark_rule(strokeDash=[6, 4], color="#14213D").encode(x="x:Q")
            st.altair_chart(barras + meta, width="stretch")
            st.caption("Línea discontinua: 100 ms (meta de RNF-01).")
        st.dataframe(lat.round(1), width="stretch", hide_index=True)
