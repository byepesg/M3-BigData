"""Genera todas las figuras: python -m visualizaciones"""
from . import graficas, mapas

if __name__ == "__main__":
    for ruta in mapas.generar_mapas() + graficas.generar_graficas():
        print("listo:", ruta)
