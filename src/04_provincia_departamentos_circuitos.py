# -*- coding: utf-8 -*-
"""Provincia completa (por defecto Corrientes): voto presidencial al FdT 2007-2023 por departamento y por circuito,
y su relacion con el perfil censal.

1) Departamentos: voto al FdT 2007-2023 (data/votos_presidente_dpto_2007_2023.csv) y perfil censal 2010 y 2022 de cada
   departamento (data/provincias/<prov>/, del repositorio del censo). Correlaciones entre departamentos.
2) Circuitos: voto al FdT 2007-2019 (escrutinios por mesa, data/elecciones/) y 2023 si esta la descarga de la DINE
   (data/provincias/<prov>/presidente2023_generales_corrientes.csv). Los circuitos que no existen en todas las elecciones
   se agrupan con los de su mismo numero (por ejemplo 12, 12A, 12B y 12C) para que las unidades sean comparables.
3) Perfil censal 2022 de cada unidad: los radios se reparten entre circuitos por las construcciones (Overture) si estan,
   y si no por superficie.
Uso: PROV=18 python src/04_provincia_departamentos_circuitos.py
Salidas: resultados/provincias/<prov>/ y figuras/provincias/<prov>/
"""
import os, re, unicodedata
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROV = int(os.environ.get("PROV", 18))
CODPROV_DINE = {18: "05"}[PROV]
NOMPROV = {18: "Corrientes"}[PROV]
D = os.path.join("data", "provincias", str(PROV))
RES = os.path.join("resultados", "provincias", str(PROV)); FIG = os.path.join("figuras", "provincias", str(PROV))
for d_ in (RES, FIG):
    os.makedirs(d_, exist_ok=True)
ANIOS = [2007, 2011, 2015, 2019, 2023]
PART = {2007: "0134", 2011: "0131", 2015: "0131", 2019: "00005"}     # lista del FdT en cada archivo
norm = lambda c: str(c).strip().zfill(5)
llano = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()
pd.set_option("display.width", 250)

dep = pd.read_csv(os.path.join(D, "departamentos.csv"))
dep["clave"] = dep.departamento.map(llano)

# ===================================================================== 1) departamentos
V = pd.read_csv("data/votos_presidente_dpto_2007_2023.csv")
V = V[V.dpto // 1000 == PROV].merge(dep[["dpto", "departamento", "cabecera"]], on="dpto")
TV = V.set_index("departamento")[[f"fdt_{a}" for a in ANIOS]].rename(columns=lambda c: int(c[-4:]))
tot = {a: (V[f"fdt_{a}"] * V[f"positivos_{a}"]).sum() / V[f"positivos_{a}"].sum() for a in ANIOS}
TV.loc["Provincia"] = pd.Series(tot)
TV["cambio 2011-2023"] = TV[2023] - TV[2011]
TV = TV.round(1)
TV.to_csv(os.path.join(RES, "voto_fdt_departamentos.csv"))
print(TV.sort_values(2023, ascending=False).to_string())

# perfil censal por departamento (repositorio del censo)
W22 = pd.read_csv(os.path.join(D, "Wisconsin_departamentos_2022.csv"), index_col=0).T
W10 = pd.read_csv(os.path.join(D, "Wisconsin_departamentos_2010.csv"), index_col=0).T
S22 = pd.read_csv(os.path.join(D, "Social_departamentos_2022.csv"), index_col=0)
VARS = {"% hogares con NBI": W22.get("Hogares con NBI"), "% ocupados sin aportes": S22["% ocupados sin aportes"],
        "% sin obra social, prepaga ni plan": S22["% sin obra social, prepaga ni plan"],
        "% hogares con privacion convergente (IPMH)": S22["% hogares con privacion convergente (IPMH)"],
        "% hogares sin internet": S22["% hogares sin internet"],
        "% 18-59 con solo pension de otro tipo (censo)": S22["% 18-59 con solo pension de otro tipo (censo, subdeclara PNC)"],
        "% ocupados en Administracion publica": S22.get("% ocupados en Administracion publica (de los que declararon rama)"),
        "% ocupados en Agro": S22.get("% ocupados en Agro (de los que declararon rama)")}
for k in W22.columns:
    if k.startswith("% inactivos 18 a 64") or k.startswith("% poblacion 65") or "secundario" in k.lower():
        VARS[k] = W22[k]
X = pd.DataFrame({k: v for k, v in VARS.items() if v is not None})
X["poblacion 2022"] = dep.set_index("departamento").pob_dpto_2022
B = TV.drop(index="Provincia").join(X, how="inner")
cor = pd.DataFrame({"con FdT 2023": B[[c for c in X.columns if c != "poblacion 2022"]].corrwith(B[2023]),
                    "con FdT 2011": B[[c for c in X.columns if c != "poblacion 2022"]].corrwith(B[2011]),
                    "con cambio 2011-2023": B[[c for c in X.columns if c != "poblacion 2022"]].corrwith(B["cambio 2011-2023"])}).round(2)
print(f"\ncorrelaciones entre los {len(B)} departamentos:\n", cor.to_string())
B.round(1).to_csv(os.path.join(RES, "departamentos_voto_perfil.csv"))
cor.to_csv(os.path.join(RES, "departamentos_correlaciones.csv"))
# cambio de la NBI 2010-2022 contra cambio del voto
# cambio de la NBI 2010-2022 contra el cambio del voto 2011-2023
B["cambio NBI 2010-2022"] = W22["Hogares con NBI"] - W10["Hogares con NBI"]
print("correlacion cambio NBI 2010-2022 con cambio FdT 2011-2023:", round(B["cambio NBI 2010-2022"].corr(B["cambio 2011-2023"]), 2))

# mapa de departamentos
rad = gpd.read_file(os.environ.get("SHP2022", "data/cartografia/radios2022_v1.0.shp"))
rad["redcoden"] = pd.to_numeric(rad.LINK, errors="coerce"); rad = rad[rad.redcoden // 10_000_000 == PROV].to_crs(22185)
rad["dpto"] = rad.redcoden // 10000
DG = rad.dissolve("dpto").reset_index()[["dpto", "geometry"]].merge(dep[["dpto", "departamento"]], on="dpto")
DG = DG.merge(TV.reset_index().rename(columns={"index": "departamento"}), on="departamento")
DG.rename(columns=str).to_file(os.path.join(RES, "departamentos.gpkg"), driver="GPKG")
fig, ax = plt.subplots(1, 3, figsize=(16, 7))
for a_, (col, tit, cm, vmin, vmax) in zip(ax, [(2011, "FdT 2011", "RdBu_r", 30, 85), (2023, "UxP 2023", "RdBu_r", 30, 85),
                                               ("cambio 2011-2023", "Cambio 2011-2023 (puntos)", "PuOr", -45, 5)]):
    DG.plot(column=col, cmap=cm, vmin=vmin, vmax=vmax, edgecolor="black", linewidth=.5, ax=a_, legend=True,
            legend_kwds={"shrink": .5})
    for _, r in DG.iterrows():
        q = r.geometry.representative_point()
        a_.text(q.x, q.y, f"{r[col]:.0f}", fontsize=6.5, ha="center", va="center")
    a_.set_title(tit); a_.set_axis_off()
fig.suptitle(f"{NOMPROV}: voto presidencial al FdT por departamento (% de votos positivos)", fontsize=13)
fig.text(.01, .01, "Fuente: DINE, escrutinios provisorios por mesa.", fontsize=7, color="#555")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "mapa_departamentos_fdt.png"), dpi=150); plt.close(fig)

# ===================================================================== 2) circuitos
C = []
for a, k in PART.items():
    f = f"data/elecciones/arg_presi_gral{a}.csv"
    if not os.path.exists(f):
        print("falta", f); continue
    e = pd.read_csv(f, dtype=str); e = e[e.codprov == CODPROV_DINE]
    vc = [c for c in e.columns if c not in ("codprov", "depto", "coddepto", "circuito", "mesa", "electores", "blancos", "nulos")]
    e[vc + ["electores"]] = e[vc + ["electores"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    e["circuito"] = e.circuito.map(norm); e["clave"] = e.depto.map(llano)
    t = e.groupby(["clave", "circuito"])[vc + ["electores"]].sum()
    C.append(pd.DataFrame({"anio": a, "fdt": t[k], "positivos": t[vc].sum(axis=1), "electores": t.electores}))
f23 = os.path.join(D, "presidente2023_generales_corrientes.csv")
if os.path.exists(f23):
    v = pd.read_csv(f23, dtype=str); v["v"] = v.votos_cantidad.astype(int); v["circuito"] = v.circuito_id.map(norm)
    v["clave"] = v.seccion_nombre.map(llano)
    pos = v[v.votos_tipo == "POSITIVO"]
    C.append(pd.DataFrame({"anio": 2023,
                           "fdt": pos[pos.agrupacion_nombre == "UNION POR LA PATRIA"].groupby(["clave", "circuito"]).v.sum(),
                           "positivos": pos.groupby(["clave", "circuito"]).v.sum(),
                           "electores": v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby(["clave", "circuito"]).e.sum()}))
C = pd.concat(C).reset_index().merge(dep[["clave", "dpto", "departamento"]], on="clave", how="left")
assert C.dpto.notna().all(), C[C.dpto.isna()].clave.unique()
anios_c = sorted(C.anio.unique())

# unidades comparables: un circuito que falta en alguna eleccion se junta con los de su mismo numero
C["base"] = C.circuito.map(lambda c: str(int(re.sub(r"\D", "", c) or 0)))
pres = C.groupby(["dpto", "circuito"]).anio.nunique()
incompleto = pres[pres < len(anios_c)].reset_index()
malas = set(zip(incompleto.dpto, incompleto.circuito.map(lambda c: str(int(re.sub(r"\D", "", c) or 0)))))
C["unidad"] = [f"{b}*" if (d, b) in malas else c.lstrip("0") for d, c, b in zip(C.dpto, C.circuito, C.base)]
# municipios con unidades definidas a mano en config.py (Goya: 12, 12A+12C, 12B, 13+13A...)
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import MUNICIPIOS
for m in MUNICIPIOS.values():
    if m.get("prov") == PROV and m.get("unidades"):
        k = C.dpto == m["dpto"]
        C.loc[k, "unidad"] = C.loc[k, "circuito"].map(m["unidades"]).fillna(C.loc[k, "circuito"].str.lstrip("0"))
U = C.groupby(["dpto", "departamento", "unidad", "anio"])[["fdt", "positivos", "electores"]].sum()
U["fdt_pct"] = 100 * U.fdt / U.positivos
TU = U.fdt_pct.unstack("anio").round(1)
TU["electores"] = U.electores.unstack("anio")[max(anios_c)]
TU.loc[TU.electores < 200, [a for a in anios_c]] = np.nan     # circuitos de pocas decenas de electores: no se informan
TU.to_csv(os.path.join(RES, "voto_fdt_circuitos.csv"))
mapa_unidad = C.drop_duplicates(["dpto", "circuito"])[["dpto", "circuito", "unidad"]]
mapa_unidad.to_csv(os.path.join(RES, "circuitos_unidades.csv"), index=False)
print(f"\ncircuitos: {C.circuito.nunique()} | unidades comparables: {len(TU)} | elecciones: {anios_c}")

# ===================================================================== 3) perfil censal 2022 por unidad
ci = gpd.read_file(os.environ.get("CIRCUITOS", os.path.join(D, "circuitos_2025.geojson"))).to_crs(22185)
ci["circuito"] = ci.circuito.map(norm)
dine_dpto = C.drop_duplicates("clave")[["clave", "dpto"]]
# coddepto de la DINE (001 Capital, 002 Goya...) -> departamento INDEC, por los circuitos que comparten
cod = ci.merge(mapa_unidad, on="circuito").groupby("coddepto").dpto.agg(lambda s: s.mode().iloc[0])
ci["dpto"] = ci.coddepto.map(cod)
ci = ci.merge(mapa_unidad, on=["dpto", "circuito"], how="left")
ci["unidad"] = ci.unidad.fillna(ci.circuito.str.lstrip("0"))
UG = ci.dissolve(["dpto", "unidad"]).reset_index()[["dpto", "unidad", "geometry"]]
cen = pd.read_csv(os.path.join(D, "social_radios2022.csv")).rename(columns={"radio": "redcoden"})
W = pd.read_csv(os.path.join(D, "censo2022_radios_wisconsin.csv")).rename(columns={"radio": "redcoden"})
cen = cen.merge(W, on="redcoden", how="left", suffixes=("", "_w"))
cnt = [c for c in cen.columns if c != "redcoden" and pd.api.types.is_numeric_dtype(cen[c])]
rg = rad[["redcoden", "geometry"]].merge(cen, on="redcoden")
edif = os.path.join(D, "construcciones_corrientes.csv.gz")
if os.path.exists(edif):     # peso de cada pedazo: construcciones (20 a 600 m2) que caen en el
    b = pd.read_csv(edif); b = b[b.m2.between(20, 600)]
    b = gpd.GeoDataFrame(b, geometry=gpd.points_from_xy(b.lon, b.lat), crs=4326).to_crs(22185)
    b = gpd.sjoin(b, rg[["redcoden", "geometry"]], predicate="within").drop(columns="index_right")
    b = gpd.sjoin(b, UG, predicate="within").drop(columns="index_right")
    w = b.groupby(["redcoden", "dpto", "unidad"]).size().rename("n").reset_index()
    METODO = "construcciones"
else:                         # sin construcciones: por superficie
    w = gpd.overlay(rg[["redcoden", "geometry"]], UG, how="intersection")
    w["n"] = w.geometry.area; w = pd.DataFrame(w.drop(columns="geometry"))
    METODO = "superficie"
w["w"] = w.n / w.groupby("redcoden").n.transform("sum")
K = w.merge(cen, on="redcoden")
K[cnt] = K[cnt].mul(K.w, axis=0)
K = K.groupby(["dpto", "unidad"])[cnt].sum()
pc = lambda a, b: 100 * K[a] / K[b].replace(0, np.nan)
P = pd.DataFrame({"poblacion 2022": K.pob, "% hogares con NBI": pc("h_nbi", "hogares"),
                  "% ocupados sin aportes": pc("ocup_informal", "ocupados"),
                  "% inactivos 18-64": pc("inac18_64", "p18_64"), "% sin cobertura de salud": pc("sin_cobertura", "pob"),
                  "% 20-29 con secundario completo o mas": pc("sec20_29", "p20_29"),
                  "% hogares con privacion convergente": pc("h_ipmh_conv", "hogares"),
                  "% hogares sin internet": pc("h_sin_internet", "hogares"),
                  "% 18-59 con solo pension de otro tipo (censo)": pc("p18_59_solo_otra_pension", "p18_59")})
T = TU.join(P.rename_axis(["dpto", "unidad"]), on=["dpto", "unidad"]) if False else TU.reset_index().merge(P.reset_index(), on=["dpto", "unidad"], how="left")
T["electores / poblacion"] = T.electores / T["poblacion 2022"]
T.round(2).to_csv(os.path.join(RES, "circuitos_voto_perfil.csv"), index=False)
ult = max(anios_c)
ok = T[(T["electores / poblacion"].between(0.4, 1.2))]
cor_c = pd.DataFrame({f"con FdT {ult}": ok[P.columns[1:]].corrwith(ok[ult]),
                      "con FdT 2011": ok[P.columns[1:]].corrwith(ok[2011])}).round(2)
print(f"\nperfil por {METODO}; correlaciones entre {len(ok)} unidades con electores/poblacion entre 0,4 y 1,2:\n", cor_c.to_string())
cor_c.to_csv(os.path.join(RES, "circuitos_correlaciones.csv"))

# mapa de circuitos de la provincia
UG = UG.merge(T, on=["dpto", "unidad"], how="left")
UG.rename(columns=str).to_file(os.path.join(RES, "circuitos_unidades.gpkg"), driver="GPKG")
fig, ax = plt.subplots(1, 2, figsize=(15, 8))
for a_, col in zip(ax, [2011, ult]):
    UG.plot(column=col, cmap="RdBu_r", vmin=25, vmax=90, edgecolor="#555", linewidth=.25, ax=a_, legend=True,
            legend_kwds={"shrink": .5, "label": "% votos positivos"}, missing_kwds={"color": "#ddd"})
    DG.boundary.plot(ax=a_, color="black", linewidth=.8)
    a_.set_title(f"FdT {col}" if col != 2023 else "UxP 2023"); a_.set_axis_off()
fig.suptitle(f"{NOMPROV}: voto presidencial al FdT por circuito electoral", fontsize=13)
fig.text(.01, .01, "Circuitos: tartagalensis/circuitos_electorales_AR (2025). Votos: DINE y PoliticaArgentina, escrutinios provisorios.",
         fontsize=7, color="#555")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "mapa_circuitos_fdt.png"), dpi=150); plt.close(fig)
