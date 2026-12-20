# -*- coding: utf-8 -*-
"""Voto presidencial al FdT 2007-2023 en cuatro niveles: pais, provincia, departamento y circuitos del municipio.

FdT = Frente para la Victoria (2007, 2011, 2015), Frente de Todos (2019) y Union por la Patria (2023), sobre votos positivos.
- Pais, provincias y departamentos: data/votos_presidente_dpto_2007_2023.csv (escrutinios provisorios por mesa
  agregados por departamento, del repositorio santimsoler/PNC-efectos-sobre-empleo-y-electorales).
- Circuitos del municipio: escrutinios por mesa 2007-2019 de PoliticaArgentina/data_warehouse
  (data/elecciones/arg_presi_gral{anio}.csv, no incluidos por tamano) y 2023 de la DINE (data/<municipio>/presidente_2023_*.csv).
Uso: MUNICIPIO=goya python src/01_voto_fdt_niveles.py
Salidas: resultados/voto_fdt_pais_provincias.csv, resultados/<municipio>/voto_fdt_circuitos.csv, figuras/<municipio>/voto_fdt_niveles.png
"""
import os, sys, glob
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import M, DATA, RES, FIG, MUNICIPIO

ANIOS = [2007, 2011, 2015, 2019, 2023]
PROV = {2: "CABA", 6: "Buenos Aires", 10: "Catamarca", 14: "Cordoba", 18: "Corrientes", 22: "Chaco", 26: "Chubut", 30: "Entre Rios",
        34: "Formosa", 38: "Jujuy", 42: "La Pampa", 46: "La Rioja", 50: "Mendoza", 54: "Misiones", 58: "Neuquen", 62: "Rio Negro",
        66: "Salta", 70: "San Juan", 74: "San Luis", 78: "Santa Cruz", 82: "Santa Fe", 86: "Santiago del Estero", 90: "Tucuman",
        94: "Tierra del Fuego"}
norm = lambda c: str(c).strip().zfill(5)

# ---------------------------------------------------------------- pais, provincias y departamento
d = pd.read_csv("data/votos_presidente_dpto_2007_2023.csv")
d["prov"] = d.dpto // 1000
filas = []
for a in ANIOS:
    x = d.dropna(subset=[f"fdt_{a}", f"positivos_{a}"])
    votos = x[f"fdt_{a}"] / 100 * x[f"positivos_{a}"]
    filas.append({"nivel": "Pais", "nombre": "Argentina", "anio": a, "fdt_pct": 100 * votos.sum() / x[f"positivos_{a}"].sum()})
    for p, g in x.assign(v=votos).groupby("prov"):
        filas.append({"nivel": "Provincia", "nombre": PROV.get(p, p), "anio": a, "fdt_pct": 100 * g.v.sum() / g[f"positivos_{a}"].sum()})
    g = x[x.dpto == M["dpto"]]
    if len(g):
        filas.append({"nivel": "Departamento", "nombre": M["nombre"], "anio": a, "fdt_pct": float(g[f"fdt_{a}"].iloc[0])})
N = pd.DataFrame(filas)
N.pivot_table(index=["nivel", "nombre"], columns="anio", values="fdt_pct").round(1).to_csv("resultados/voto_fdt_pais_provincias.csv")

# ---------------------------------------------------------------- circuitos del municipio
PART = {2007: "0134", 2011: "0131", 2015: "0131", 2019: "00005"}   # codigo de lista del FdT en cada archivo
C = []
for a, k in PART.items():
    f = f"data/elecciones/arg_presi_gral{a}.csv"
    if not os.path.exists(f):
        print("falta", f); continue
    e = pd.read_csv(f, dtype=str)
    e = e[(e.codprov == M["codprov_dine"]) & e.depto.str.upper().str.contains(M["depto_dine"])]
    vc = [c for c in e.columns if c not in ("codprov", "depto", "coddepto", "circuito", "mesa", "electores", "blancos", "nulos")]
    e[vc + ["electores"]] = e[vc + ["electores"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    e["circuito"] = e.circuito.map(norm)
    t = e.groupby("circuito")[vc + ["electores"]].sum()
    C.append(pd.DataFrame({"anio": a, "fdt": t[k], "positivos": t[vc].sum(axis=1), "electores": t.electores}))
for f in glob.glob(os.path.join(DATA, "presidente_2023_*mesas.csv")):
    v = pd.read_csv(f, dtype=str); v["v"] = v.votos_cantidad.astype(int); v["circuito"] = v.circuito_id.map(norm)
    pos = v[v.votos_tipo == "POSITIVO"]
    C.append(pd.DataFrame({"anio": 2023, "fdt": pos[pos.agrupacion_nombre == "UNION POR LA PATRIA"].groupby("circuito").v.sum(),
                           "positivos": pos.groupby("circuito").v.sum(),
                           "electores": v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby("circuito").e.sum()}))
C = pd.concat(C).rename_axis("circuito").reset_index()
C["unidad"] = C.circuito.map(M["unidades"]).fillna(C.circuito)
U = C.groupby(["unidad", "anio"])[["fdt", "positivos", "electores"]].sum()
U["fdt_pct"] = 100 * U.fdt / U.positivos
T = U.fdt_pct.unstack("anio").round(1)
T["cambio 2011-2023"] = T[2023] - T[2011]
T["electores 2023"] = U.xs(2023, level="anio").electores
T.to_csv(os.path.join(RES, "voto_fdt_circuitos.csv"))
print(N.pivot_table(index=["nivel", "nombre"], columns="anio", values="fdt_pct").round(1).loc[["Pais", "Departamento"]].to_string())
print(N[(N.nivel == "Provincia") & (N.nombre == M["provincia"])].set_index("anio").fdt_pct.round(1).to_string())
print(T.to_string())

# ---------------------------------------------------------------- grafico
fig, ax = plt.subplots(figsize=(9, 5))
for (niv, nom), g in N[(N.nivel != "Provincia") | (N.nombre == M["provincia"])].groupby(["nivel", "nombre"]):
    ax.plot(g.anio, g.fdt_pct, marker="o", lw=2.5, label=f"{nom} ({niv.lower()})")
for u, r in T.iterrows():
    ax.plot(ANIOS, [r.get(a) for a in ANIOS], color="grey", lw=0.8, alpha=0.6)
    ax.annotate(u, (2023, r[2023]), xytext=(4, 0), textcoords="offset points", fontsize=7, color="grey")
ax.set_xticks(ANIOS); ax.set_ylabel("% de votos positivos"); ax.spines[["top", "right"]].set_visible(False)
ax.set_title(f"Voto presidencial al FdT: pais, {M['provincia']}, {M['nombre']} y sus circuitos (gris)")
ax.legend(fontsize=8, frameon=False)
fig.text(0.01, 0.01, "Fuente: DINE, escrutinios provisorios por mesa.", fontsize=7, color="#555")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "voto_fdt_niveles.png"), dpi=150)
