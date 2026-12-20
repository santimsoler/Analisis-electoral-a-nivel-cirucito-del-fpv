# -*- coding: utf-8 -*-
"""De que depende el voto al FdT: aprendizaje automatico con los 505 departamentos del pais.

FdT = Frente para la Victoria (2011), Union por la Patria (2023); porcentaje de votos positivos, presidente.
Base: data/base_departamentos.dta (repositorio santimsoler/PNC-efectos-sobre-empleo-y-electorales, censos 2001,
2010 y 2022 y escrutinios provisorios por mesa agregados por departamento).

Tres preguntas, tres modelos:
  A) nivel del voto 2023 con todas las variables, incluida la provincia;
  B) nivel del voto 2023 dentro de cada provincia (variables y voto restados de su promedio provincial):
     saca al gobernador, la historia partidaria provincial y todo lo que es comun a la provincia;
  C) cambio del voto 2011-2023 dentro de cada provincia.
Modelo: gradient boosting (XGBoost) contra una regresion lineal de referencia. Desempeno fuera de muestra:
en A, validacion cruzada al azar en 10 partes (la provincia es una variable); en B y C se deja afuera una
provincia entera por vez, asi el modelo no "recuerda" la provincia. Importancia: valores SHAP (cuanto mueve cada variable la prediccion de cada departamento).
Salidas: resultados/ml_*.csv y figuras/ml_*.png
"""
import os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shap, xgboost as xgb
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, KFold, cross_val_predict
from sklearn.metrics import r2_score

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = pd.read_stata(os.path.join(RAIZ, "data", "base_departamentos.dta"))
d = d.rename(columns=lambda c: c.replace("voto_k_", "fdt_"))
d["dif_fdt"] = d.fdt_2023 - d.fdt_2011
NOMBRES = {
    "pnc_2022": "Pensiones no contributivas 18-59, 2022 (%)", "d_pnc": "Aumento de las PNC 2010-2022 (puntos)",
    "formal_2022": "Ocupados registrados / poblacion 18-59, 2022 (%)", "informal_2022": "Ocupados no registrados, 2022 (%)",
    "ocup_2022": "Tasa de empleo 18-59, 2022 (%)", "nbi01": "Hogares con NBI, 2001 (%)", "edu01": "Adultos con secundario completo, 2001 (%)",
    "agro01": "Ocupados en el agro, 2001 (%)", "pub01": "Ocupados en el sector publico, 2001 (%)", "rural01": "Poblacion rural, 2001 (%)",
    "log_pob": "Poblacion (log)", "dif_sinpen": "Dificultad permanente sin pension, 2010 (%)", "d_formal": "Cambio del empleo registrado 2010-2022",
}
X_COLS = list(NOMBRES)
d = d.dropna(subset=X_COLS + ["fdt_2023", "fdt_2011"]).reset_index(drop=True)
print("departamentos:", len(d), "| provincias:", d.prov.nunique())
dentro = lambda s: s - s.groupby(d.prov).transform("mean")


def correr(nombre, y, X, grupos=None):
    # A (con provincia): validacion al azar en 10 partes, porque la provincia es una variable del modelo;
    # B y C (dentro de provincia): se deja afuera una provincia entera por vez
    gkf = GroupKFold(n_splits=min(10, grupos.nunique())) if grupos is not None else KFold(10, shuffle=True, random_state=1)
    mod = xgb.XGBRegressor(n_estimators=400, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8,
                           min_child_weight=5, reg_lambda=1.0, random_state=1)
    p_gb = cross_val_predict(mod, X, y, cv=gkf, groups=grupos)
    p_li = cross_val_predict(LinearRegression(), X, y, cv=gkf, groups=grupos)
    r = {"modelo": nombre, "R2 fuera de muestra (boosting)": r2_score(y, p_gb), "R2 fuera de muestra (lineal)": r2_score(y, p_li)}
    mod.fit(X, y)
    sv = shap.TreeExplainer(mod).shap_values(X)
    S = pd.DataFrame(sv, columns=X.columns)
    prov = [c for c in X.columns if c.startswith("prov_")]
    if prov:                                     # todas las provincias juntas como una sola variable
        S["Provincia (conjunto)"] = S[prov].sum(axis=1); S = S.drop(columns=prov)
    imp = S.abs().mean().sort_values(ascending=False)
    # signo: correlacion entre el valor de la variable y su efecto SHAP
    signo = pd.Series({c: np.sign(np.corrcoef(X[c], S[c])[0, 1]) if c in X else 0.0 for c in S.columns})
    tabla = pd.DataFrame({"importancia_shap_puntos": imp, "direccion": signo[imp.index].map({1.0: "+", -1.0: "-", 0.0: ""})})
    tabla.index = [NOMBRES.get(c, c) for c in tabla.index]
    tabla.round(3).to_csv(os.path.join(RAIZ, "resultados", f"ml_{nombre}.csv"))
    plt.figure()
    Xs = X.drop(columns=prov).rename(columns=NOMBRES)
    if prov:
        Xs["Provincia (conjunto)"] = np.nan
    shap.summary_plot(S.to_numpy(), Xs[S.rename(columns=NOMBRES).columns], show=False, max_display=12, plot_size=(9, 5.5))
    plt.title({"A_nivel_2023": "Voto al FdT 2023: nivel (incluye la provincia)",
               "B_nivel_2023_dentro_provincia": "Voto al FdT 2023 dentro de cada provincia",
               "C_cambio_2011_2023_dentro_provincia": "Cambio del voto al FdT 2011-2023 dentro de cada provincia"}[nombre], fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(RAIZ, "figuras", f"ml_{nombre}.png"), dpi=150); plt.close()
    print(f"\n== {nombre}: R2 boosting {r['R2 fuera de muestra (boosting)']:.2f} | lineal {r['R2 fuera de muestra (lineal)']:.2f}")
    print(tabla.head(8).round(2).to_string())
    return r


res = []
# A) nivel con la provincia como variable (one-hot); validacion: provincias enteras afuera
XA = pd.concat([d[X_COLS], pd.get_dummies(d.prov.astype(int), prefix="prov").astype(float)], axis=1)
res.append(correr("A_nivel_2023", d.fdt_2023, XA))
# B) nivel dentro de provincia
XB = d[X_COLS].apply(dentro)
res.append(correr("B_nivel_2023_dentro_provincia", dentro(d.fdt_2023), XB, d.prov))
# C) cambio 2011-2023 dentro de provincia
res.append(correr("C_cambio_2011_2023_dentro_provincia", dentro(d.dif_fdt), XB, d.prov))
pd.DataFrame(res).round(3).to_csv(os.path.join(RAIZ, "resultados", "ml_desempeno.csv"), index=False)
# El departamento del municipio en el modelo B: prediccion vs observado
mod = xgb.XGBRegressor(n_estimators=400, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, min_child_weight=5, random_state=1)
mod.fit(XB, dentro(d.fdt_2023))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import M, RES
i = d.index[d.dpto == M["dpto"]][0]
sv = shap.TreeExplainer(mod).shap_values(XB.iloc[[i]])[0]
g = pd.Series(sv, index=[NOMBRES[c] for c in XB.columns]).sort_values(key=np.abs, ascending=False)
print(f"\n{M['nombre']} (modelo B): voto observado", round(d.fdt_2023[i], 1), "| promedio provincial", round(d.fdt_2023[d.prov == M["prov"]].mean(), 1))
print(g.head(6).round(2).to_string())
g.round(3).to_csv(os.path.join(RES, "ml_contribuciones_departamento.csv"), header=["puntos (SHAP)"])
