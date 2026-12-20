# -*- coding: utf-8 -*-
"""Goya: perfil censal 2022 de cada circuito electoral (limites reales 2025) y voto presidencial 2023.

Dentro de un circuito las mesas se reparten por orden alfabetico del padron, no por domicilio: la unidad
geografica valida para cruzar voto y censo es el circuito, no la escuela.
Insumos: data/goya/circuitos_goya_2025.geojson, radios2022_goya.geojson, construcciones_goya.csv,
censo2022_radios_goya.csv (conteos por radio del censo 2022) y presidente_2023_goya_mesas.csv; balotaje opcional
en data/goya/balotaje_2023_goya_mesas.csv.
Salidas: resultados/goya_circuitos_perfil_voto_2023.csv, figuras/goya_mapa_circuitos_voto_2023.png
"""
import os
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.join(RAIZ, "data", "goya")
norm = lambda c: str(c).strip().zfill(5)
circ = gpd.read_file(os.path.join(G, "circuitos_goya_2025.geojson")).to_crs(22185); circ["circuito"] = circ.circuito.map(norm)
rad = gpd.read_file(os.path.join(G, "radios2022_goya.geojson")).to_crs(22185)[["cod", "geometry"]]
cen = pd.read_csv(os.path.join(G, "censo2022_radios_goya.csv")).set_index("cod")
casas = pd.read_csv(os.path.join(G, "construcciones_goya.csv"))
casas = gpd.GeoDataFrame(casas, geometry=gpd.points_from_xy(casas.lon, casas.lat), crs=4326).to_crs(22185)
B = gpd.sjoin(casas, rad, predicate="within").drop(columns="index_right")
B = gpd.sjoin(B, circ[["circuito", "geometry"]], predicate="within", how="left").drop(columns="index_right")
B["w"] = 1 / B.groupby("cod").cod.transform("size")
X = B.merge(cen, left_on="cod", right_index=True)
X[cen.columns] = X[cen.columns].mul(X.w, axis=0)
K = X.groupby("circuito")[list(cen.columns)].sum()
P = pd.DataFrame({
    "poblacion 2022": K.pob, "% hogares con NBI": 100 * K.h_nbi / K.hogares,
    "% ocupados sin aportes": 100 * K.ocup_informal / K.ocupados, "% inactivos 18-64": 100 * K.inac18_64 / K.p18_64,
    "% sin cobertura de salud": 100 * K.sin_cobertura / K.pob, "% 20-29 con secundario completo o mas": 100 * K.sec20_29 / K.p20_29,
    "% 65 y mas": 100 * K.p65m / K.pob, "% hogares con privacion convergente": 100 * K.h_ipmh_conv / K.hogares,
    "% hogares sin internet": 100 * K.h_sin_internet / K.hogares})


def voto(arch, etq):
    v = pd.read_csv(arch, dtype=str); v["v"] = v.votos_cantidad.astype(int); v["circuito"] = v.circuito_id.map(norm)
    pos = v[v.votos_tipo == "POSITIVO"].pivot_table(index="circuito", columns="agrupacion_nombre", values="v", aggfunc="sum").fillna(0)
    o = pd.DataFrame({f"{etq}: UxP %": 100 * pos["UNION POR LA PATRIA"] / pos.sum(axis=1),
                      f"{etq}: LLA %": 100 * pos["LA LIBERTAD AVANZA"] / pos.sum(axis=1)})
    if "JUNTOS POR EL CAMBIO" in pos:
        o[f"{etq}: JxC %"] = 100 * pos["JUNTOS POR EL CAMBIO"] / pos.sum(axis=1)
    o["electores 2023"] = v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby("circuito").e.sum()
    return o


V = voto(os.path.join(G, "presidente_2023_goya_mesas.csv"), "Generales 2023")
bal = os.path.join(G, "balotaje_2023_goya_mesas.csv")
if os.path.exists(bal):
    V = V.join(voto(bal, "Balotaje 2023").drop(columns="electores 2023"))
T = V.join(P)
T["electores / poblacion"] = T["electores 2023"] / T["poblacion 2022"]
T = T.round(1)
w = T["electores 2023"]
y = T["Balotaje 2023: UxP %"] if "Balotaje 2023: UxP %" in T else T["Generales 2023: UxP %"]
cor = pd.Series({c: np.corrcoef(T[c], y)[0, 1] for c in P.columns if c != "poblacion 2022"}).round(2)
print(T.to_string()); print("\ncorrelacion entre los 9 circuitos con el voto a UxP:\n", cor.to_string())
os.makedirs(os.path.join(RAIZ, "resultados"), exist_ok=True)
T.to_csv(os.path.join(RAIZ, "resultados", "goya_circuitos_perfil_voto_2023.csv"))
cor.to_csv(os.path.join(RAIZ, "resultados", "goya_circuitos_correlaciones_2023.csv"), header=["correlacion con UxP"])

# mapa: circuitos coloreados por el voto a UxP (ciudad y departamento)
C = circ.merge(T.reset_index().rename(columns={"index": "circuito"}), on="circuito")
col = "Balotaje 2023: UxP %" if "Balotaje 2023: UxP %" in C else "Generales 2023: UxP %"
fig, ax = plt.subplots(1, 2, figsize=(13, 7.5))
for a_, zoom in [(ax[0], False), (ax[1], True)]:
    C.plot(column=col, cmap="RdBu_r", vmin=20, vmax=85, edgecolor="black", linewidth=0.8, ax=a_, legend=not zoom,
           legend_kwds={"label": f"{col}", "shrink": 0.6})
    if zoom:
        b = C[C.circuito.str.contains("12")].total_bounds; m = 600
        a_.set_xlim(b[0] - m, b[2] + m); a_.set_ylim(b[1] - m, b[3] + m)
    for _, r in C.iterrows():
        q = r.geometry.representative_point()
        if (not zoom and not r.circuito.startswith("0012") and r.circuito != "00012") or (zoom and ("12" in r.circuito)):
            a_.text(q.x, q.y, f"{r.circuito.lstrip('0')}\n{r[col]:.0f}%", ha="center", fontsize=9, fontweight="bold",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    a_.set_axis_off()
ax[0].set_title("Departamento Goya"); ax[1].set_title("Ciudad de Goya (circuitos 12, 12A, 12B y 12C)")
fig.text(0.01, 0.01, "Circuitos: tartagalensis/circuitos_electorales_AR (2025). Votos: DINE, escrutinio provisorio.", fontsize=7, color="#555")
fig.tight_layout(); fig.savefig(os.path.join(RAIZ, "figuras", "goya_mapa_circuitos_voto_2023.png"), dpi=150)
