# -*- coding: utf-8 -*-
"""Goya (Corrientes). Pensiones no contributivas y voto al FdT por circuito electoral.

Baja el diseño del trabajo (departamentos dentro de cada provincia) a los circuitos de un departamento.
Es descriptivo: son 7 unidades comparables y la PNC de 2010 sale de la muestra del cuestionario ampliado.

PNC: misma definicion que el resto del repositorio. Personas de 18 a 59 anos que cobran solo una pension
  no contributiva (2010: p16 = 4; 2022: p21 = 4, "solo pension de otro tipo"), sin mujeres con 7 hijos o mas
  (2010: p37; 2022: p35) y sin quienes declaran un empleo registrado (2010: p34 o p35 = 1; 2022: descapor 1 o 2).
Circuitos: limites 2025 de github.com/tartagalensis/circuitos_electorales_AR (fuente: mapa electoral de la DINE),
  guardados en data/goya/circuitos_goya_2025.geojson. Los radios censales se reparten entre las construcciones
  detectadas por satelite (Overture Maps, 20 a 600 m2; data/goya/construcciones_goya.csv) y cada construccion cae
  en un circuito. Control: electores 2023 / poblacion 2022 da entre 0,66 y 0,87 en la ciudad.
Voto: escrutinios provisorios por mesa. 2007-2019 de PoliticaArgentina/data_warehouse (data/elecciones/
  arg_presi_gral{anio}.csv, igual que en el repositorio de PNC); 2023 de la DINE (data/goya/presidente_2023_goya_mesas.csv).
  FdT = Frente para la Victoria (2007-2015), Frente de Todos (2019), Union por la Patria (2023), sobre votos positivos.
Unidades comparables 2011-2023: en 2011 no existia el circuito 12C (sale del 12A) y el 13A cambio mucho de tamano,
  asi que se usan 12, 12A+12C, 12B, 13+13A, 14, 15 y 16.

Uso: python src/01_circuitos_pnc_voto.py, con data/censo_raw/ARG2010.zip y ARG2022.zip (pachadotdev/redatam-microdata 2.0.2).
Salidas: resultados/goya_circuitos_pnc_voto.csv, figuras/goya_circuitos_pnc_voto.png
"""
import os, zipfile
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(RAIZ, "data"); G = os.path.join(D, "goya"); RAW = os.path.join(D, "censo_raw")
DPTO = 18070
UNIDAD = {"00012": "12", "0012A": "12A+12C", "0012C": "12A+12C", "0012B": "12B", "00013": "13+13A", "0013A": "13+13A",
          "00014": "14", "00015": "15", "00016": "16"}
norm = lambda c: str(c).strip().zfill(5)


def leer(z, f, sep, cols):
    out = []
    for ch in pd.read_csv(z.open(f), sep=sep, usecols=cols, chunksize=3_000_000, dtype=str):
        out.append(ch.apply(lambda c: pd.to_numeric(c, errors="coerce")).fillna(-1).astype(np.int64))
    return pd.concat(out, ignore_index=True)


def hogar_radio(z, anio, sep):
    """Codigo de radio de cada hogar del departamento Goya (y factor de expansion en 2010)."""
    if anio == 2010:
        dp = leer(z, "dpto.csv", sep, ["dpto_ref_id", "dpto"]); fr = leer(z, "frac.csv", sep, ["frac_ref_id", "dpto_ref_id", "idfrac"])
        ra = leer(z, "radio.csv", sep, ["radio_ref_id", "frac_ref_id", "idradio"])
        ra = ra.merge(fr, on="frac_ref_id").merge(dp, on="dpto_ref_id")
        ra["cod"] = ra.dpto * 10000 + ra.idfrac * 100 + ra.idradio
        sg = leer(z, "seg.csv", sep, ["seg_ref_id", "radio_ref_id"]).merge(ra[["radio_ref_id", "cod"]], on="radio_ref_id")
        vi = leer(z, "vivienda.csv", sep, ["vivienda_ref_id", "seg_ref_id"]).merge(sg[["seg_ref_id", "cod"]], on="seg_ref_id")
        ho = leer(z, "hogar.csv", sep, ["hogar_ref_id", "vivienda_ref_id", "exph"])
    else:
        ra = leer(z, "radio.csv", sep, ["radio_ref_id", "redcoden"]).rename(columns={"redcoden": "cod"})
        vi = leer(z, "vivienda.csv", sep, ["vivienda_ref_id", "radio_ref_id"]).merge(ra, on="radio_ref_id")
        ho = leer(z, "hogar.csv", sep, ["hogar_ref_id", "vivienda_ref_id"]); ho["exph"] = 1
    vi = vi[vi.cod // 10000 == DPTO]
    return ho.merge(vi[["vivienda_ref_id", "cod"]], on="vivienda_ref_id")[["hogar_ref_id", "cod", "exph"]]


def pnc_por_radio(anio):
    sep = ";" if anio == 2010 else ","
    z = zipfile.ZipFile(os.path.join(RAW, f"ARG{anio}.zip"))
    H = hogar_radio(z, anio, sep); ids = set(H.hogar_ref_id)
    cols = (["hogar_ref_id", "p02", "p03", "p16", "p37", "p34", "p35", "p2513", "p2614", "p2715"] if anio == 2010
            else ["hogar_ref_id", "p02", "edad", "p21", "p35", "condact", "descapor"])
    P = pd.concat([c[c.hogar_ref_id.isin(ids)] for c in pd.read_csv(z.open("persona.csv"), sep=sep, usecols=cols, chunksize=3_000_000)])
    P = P.merge(H, on="hogar_ref_id")
    if anio == 2010:
        edad = P.p03; ocup = (P.p2513 == 1) | (P.p2614 == 1) | (P.p2715 == 1)
        reg = ocup & ((P.p34 == 1) | (P.p35 == 1)); solo = P.p16 == 4; madre7 = (P.p02 == 2) & P.p37.between(7, 99)
    else:
        edad = P.edad; reg = (P.condact == 1) & P.descapor.isin([1, 2]); solo = P.p21 == 4; madre7 = (P.p02 == 1) & P.p35.between(7, 99)
    a = edad.between(18, 59)
    w = P.exph
    return pd.DataFrame({"cod": P.cod, "pob": w, "p18_59": a * w, "pnc18_59": (a & solo & ~madre7 & ~reg) * w}).groupby("cod").sum()


def a_circuitos(cnt, radios, circ, casas):
    B = gpd.sjoin(casas, radios, predicate="within").drop(columns="index_right")
    B = gpd.sjoin(B, circ[["circuito", "geometry"]], predicate="within", how="left").drop(columns="index_right")
    B["w"] = 1 / B.groupby("cod").cod.transform("size")
    X = B.merge(cnt, left_on="cod", right_index=True)
    X[cnt.columns] = X[cnt.columns].mul(X.w, axis=0)
    return X.groupby("circuito")[list(cnt.columns)].sum()


def voto_fdt():
    PART = {2007: "0134", 2011: "0131", 2015: "0131", 2019: "00005"}
    filas = []
    for anio, k in PART.items():
        d = pd.read_csv(os.path.join(D, "elecciones", f"arg_presi_gral{anio}.csv"), dtype=str)
        d = d[(d.codprov == "05") & d.depto.str.upper().str.contains("GOYA")]
        vc = [c for c in d.columns if c not in ("codprov", "depto", "coddepto", "circuito", "mesa", "electores", "blancos", "nulos")]
        d[vc + ["electores"]] = d[vc + ["electores"]].apply(pd.to_numeric, errors="coerce").fillna(0)
        d["circuito"] = d.circuito.map(norm)
        t = d.groupby("circuito")[vc + ["electores"]].sum()
        filas.append(pd.DataFrame({"anio": anio, "fdt": t[k], "positivos": t[vc].sum(axis=1), "electores": t.electores}))
    v = pd.read_csv(os.path.join(G, "presidente_2023_goya_mesas.csv"), dtype=str); v["v"] = v.votos_cantidad.astype(int)
    v["circuito"] = v.circuito_id.map(norm)
    pos = v[v.votos_tipo == "POSITIVO"]
    t = pd.DataFrame({"anio": 2023, "fdt": pos[pos.agrupacion_nombre == "UNION POR LA PATRIA"].groupby("circuito").v.sum(),
                      "positivos": pos.groupby("circuito").v.sum(),
                      "electores": v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby("circuito").e.sum()})
    filas.append(t)
    return pd.concat(filas).rename_axis("circuito").reset_index()


if __name__ == "__main__":
    circ = gpd.read_file(os.path.join(G, "circuitos_goya_2025.geojson")).to_crs(22185)
    circ["circuito"] = circ.circuito.map(norm)
    casas = pd.read_csv(os.path.join(G, "construcciones_goya.csv"))
    casas = gpd.GeoDataFrame(casas, geometry=gpd.points_from_xy(casas.lon, casas.lat), crs=4326).to_crs(22185)
    out = {}
    for anio, shp, campo in [(2010, os.path.join(G, "radios2010_goya.geojson"), "cod"), (2022, os.path.join(G, "radios2022_goya.geojson"), "cod")]:
        r = gpd.read_file(shp).to_crs(22185)[["cod", "geometry"]]
        out[anio] = a_circuitos(pnc_por_radio(anio), r, circ, casas)
    v = voto_fdt()
    v["unidad"] = v.circuito.map(UNIDAD)
    V = v.groupby(["unidad", "anio"])[["fdt", "positivos", "electores"]].sum()
    V["fdt_pct"] = 100 * V.fdt / V.positivos
    V = V.fdt_pct.unstack("anio")
    T = pd.DataFrame(index=sorted(set(UNIDAD.values())))
    for anio in (2010, 2022):
        k = out[anio].assign(unidad=lambda d: d.index.map(UNIDAD)).groupby("unidad").sum()
        T[f"pnc_{anio}"] = 100 * k.pnc18_59 / k.p18_59
        T[f"pob_{anio}"] = k.pob
    T["dif_pnc"] = T.pnc_2022 - T.pnc_2010
    T = T.join(V.add_prefix("fdt_"))
    T["dif_fdt_2011_2023"] = T.fdt_2023 - T.fdt_2011
    T["dif_fdt_2019_2023"] = T.fdt_2023 - T.fdt_2019
    T["electores_2023"] = v[v.anio == 2023].groupby("unidad").electores.sum()
    T["electores_sobre_pob_2022"] = T.electores_2023 / T.pob_2022
    T = T.round(2)
    os.makedirs(G, exist_ok=True)
    T.rename_axis("unidad").to_csv(os.path.join(RAIZ, "resultados", "goya_circuitos_pnc_voto.csv"))
    w = T.electores_2023
    def corr_w(x, y):
        xm, ym = np.average(x, weights=w), np.average(y, weights=w)
        return np.sum(w * (x - xm) * (y - ym)) / np.sqrt(np.sum(w * (x - xm) ** 2) * np.sum(w * (y - ym) ** 2))
    b = np.polyfit(T.dif_pnc, T.dif_fdt_2011_2023, 1, w=np.sqrt(w))
    print(T.to_string())
    print("\ncorrelacion (ponderada por electores) cambio PNC 2010-2022 vs cambio voto FdT 2011-2023:", round(corr_w(T.dif_pnc, T.dif_fdt_2011_2023), 2),
          "| pendiente:", round(b[0], 2), "puntos de voto por punto de PNC")
    print("correlacion nivel PNC 2022 vs voto FdT 2023:", round(corr_w(T.pnc_2022, T.fdt_2023), 2))
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
    for a_, x, y, tx, ty in [(ax[0], "pnc_2022", "fdt_2023", "PNC 18-59, 2022 (%)", "Voto FdT/UxP 2023 (%)"),
                             (ax[1], "dif_pnc", "dif_fdt_2011_2023", "Cambio PNC 2010-2022 (puntos)", "Cambio voto FdT 2011-2023 (puntos)")]:
        a_.scatter(T[x], T[y], s=w / 60, color="#2b6ca3", alpha=.75, edgecolor="white")
        for u, r in T.iterrows():
            a_.annotate(u, (r[x], r[y]), xytext=(4, 4), textcoords="offset points", fontsize=8)
        a_.set_xlabel(tx); a_.set_ylabel(ty); a_.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Goya: pensiones no contributivas y voto al FdT por circuito (tamano = electores 2023)", fontsize=11)
    fig.text(0.01, 0.01, "Fuente: INDEC censos 2010 (muestra) y 2022; DINE escrutinios provisorios; circuitos: tartagalensis/circuitos_electorales_AR.", fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    fig.savefig(os.path.join(RAIZ, "figuras", "goya_circuitos_pnc_voto.png"), dpi=160)
