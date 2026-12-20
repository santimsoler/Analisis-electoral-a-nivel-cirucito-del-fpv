# -*- coding: utf-8 -*-
"""Municipio a procesar (variable de entorno MUNICIPIO, por defecto goya). Para sumar otro, agregar su entrada
y poner sus insumos en data/<municipio>/."""
import os

MUNICIPIOS = {
    "goya": {
        "nombre": "Goya", "provincia": "Corrientes", "prov": 18, "dpto": 18070,
        "codprov_dine": "05", "depto_dine": "GOYA",       # como figuran en los escrutinios de la DINE
        # unidades comparables entre 2007 y 2023 (en 2011 no existia el 12C, que sale del 12A; el 13A cambio de tamano)
        "unidades": {"00012": "12", "0012A": "12A+12C", "0012C": "12A+12C", "0012B": "12B", "00013": "13+13A",
                     "0013A": "13+13A", "00014": "14", "00015": "15", "00016": "16"},
    },
}
MUNICIPIO = os.environ.get("MUNICIPIO", "goya")
M = MUNICIPIOS[MUNICIPIO]
DATA = os.path.join("data", MUNICIPIO)
RES = os.path.join("resultados", MUNICIPIO)
FIG = os.path.join("figuras", MUNICIPIO)
for d in (RES, FIG):
    os.makedirs(d, exist_ok=True)
