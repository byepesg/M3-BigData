"""Observatorio «Dos conteos, dos elecciones» — página de inicio.

Ejecutar desde la raíz del repositorio, con el .venv activo y las bases encendidas:
    streamlit run observatorio/app.py
"""
import streamlit as st

from services import bases

st.set_page_config(page_title="Dos conteos, dos elecciones", page_icon="🗳️", layout="wide")

st.title("Dos conteos, dos elecciones")
st.markdown("**Concordancia del conteo y correspondencia territorial del voto en Colombia 2026** · "
            "Proyecto aplicado del módulo de Big Data (M3), Universidad Nacional de Colombia")

st.markdown("""
El mismo electorado votó dos veces en 2026: Congreso (8 de marzo) y Presidencia en primera vuelta (31 de mayo).
De cada elección hay dos conteos mesa a mesa: el **preconteo** de los jurados y el **escrutinio** oficial.
Este observatorio consulta los resultados ya calculados en MongoDB y Cassandra.
""")

# Estado de las bases
estado = bases.estado()
c1, c2, c3 = st.columns(3)
for col, base in zip((c1, c2), ("MongoDB", "Cassandra")):
    ok, mensaje = estado[base]
    col.metric(base, "Conectada" if ok else "Sin conexión")
    if not ok:
        col.caption(mensaje)
if estado["MongoDB"][0]:
    c3.metric("Puestos en MongoDB", f"{bases.conteo_puestos():,}".replace(",", " "))
if bases.RUTA_ENV is None:
    st.warning("No se encontró .env en la raíz del repositorio: ejecute `make bases` (o preparar_bases.sh).")

st.divider()
st.subheader("Páginas")
a, b, c = st.columns(3)
with a:
    st.markdown("#### 📊 Datos")
    st.write("Limpieza y conciliación, cargas en las bases, pruebas de H1 y H2 y latencia de las consultas.")
    st.page_link("pages/1_Datos.py", label="Abrir Datos")
with b:
    st.markdown("#### 🏫 Puestos")
    st.write("Busque un puesto o un candidato y compare preconteo y escrutinio en las dos elecciones (MongoDB).")
    st.page_link("pages/2_Puestos.py", label="Abrir Puestos")
with c:
    st.markdown("#### 🗺️ Territorio")
    st.write("Votos por municipio, correcciones por departamento, afinidad lista–candidato y desvíos (Cassandra).")
    st.page_link("pages/3_Territorio.py", label="Abrir Territorio")

st.divider()
st.caption("Datos: Registraduría Nacional del Estado Civil y DANE. El observatorio describe patrones: no califica "
           "ninguna diferencia como fraude ni valora a partidos o candidatos. La afinidad es una asociación entre "
           "puestos, no entre personas (falacia ecológica).")
