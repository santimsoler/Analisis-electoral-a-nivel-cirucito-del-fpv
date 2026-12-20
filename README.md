# Goya: voto, pensiones no contributivas y perfil social por circuito electoral

Lic. Santiago Martínez Soler

Cruza el voto presidencial con los censos 2010 y 2022 en el departamento Goya (Corrientes), por circuito electoral, y usa aprendizaje automático sobre los 503 departamentos del país para ver de qué depende el voto al FdT. FdT: Frente para la Victoria (2007-2015), Frente de Todos (2019) y Unión por la Patria (2023).

## Contenido

| Script | Qué hace |
|---|---|
| `src/01_circuitos_pnc_voto.py` | Pensiones no contributivas (censos 2010 y 2022) y voto al FdT 2007-2023 por circuito |
| `src/02_perfil_circuitos_voto_2023.py` | Perfil censal 2022 de cada circuito y voto 2023 (generales y balotaje), con mapa |
| `src/03_ml_voto_fdt_departamentos.py` | Aprendizaje automático (XGBoost y valores SHAP) del voto al FdT por departamento |

**Datos.** Los insumos chicos están en `data/`. Los microdatos de los censos (`data/censo_raw/ARG2010.zip` y `ARG2022.zip`, de [pachadotdev/redatam-microdata](https://github.com/pachadotdev/redatam-microdata), release 2.0.2) y los escrutinios 2007-2019 por mesa (`data/elecciones/arg_presi_gral{anio}.csv`, de [PoliticaArgentina/data_warehouse](https://github.com/PoliticaArgentina/data_warehouse)) se bajan aparte. `data/base_departamentos.dta` es la base del repositorio [PNC-efectos-sobre-empleo-y-electorales](https://github.com/santimsoler/PNC-efectos-sobre-empleo-y-electorales).

## Método

- **Circuitos:** límites 2025 de [tartagalensis/circuitos_electorales_AR](https://github.com/tartagalensis/circuitos_electorales_AR) (mapa electoral de la DINE).
- **Del radio al circuito:** cada radio censal se reparte entre las construcciones detectadas por satélite (Overture Maps, de 20 a 600 m²) y cada construcción cae en un circuito.
- **Control:** los electores son entre el 66% y el 80% de la población en los circuitos de la ciudad. En los rurales el ajuste es peor: 13A da 3,2 y 13 y 15 dan 0,5.
- **Por qué circuito y no escuela:** dentro de un circuito las mesas se reparten por orden alfabético del padrón, no por domicilio. Todas las escuelas de un circuito votan casi igual.
- **PNC:** personas de 18 a 59 años que cobran solo una pensión no contributiva, sin madres de 7 hijos ni quienes tienen empleo registrado, igual que en el repositorio de PNC. El censo las subdeclara; sirve para comparar zonas, no para contar beneficiarios.

## Resultados

**1. Perfil social y voto 2023 (balotaje, 9 circuitos).** El voto a Unión por la Patria va de 37,5% en el circuito 12 (centro) a 80,6% en el 13 (rural). Correlación con:

| Variable | Correlación |
|---|---|
| Jóvenes de 20 a 29 con secundario completo o más | −0,96 |
| Hogares con privación convergente | +0,87 |
| Ocupados sin aportes | +0,85 |
| Hogares sin internet | +0,85 |
| Hogares con NBI | +0,78 |
| Sin cobertura de salud | +0,68 |
| Inactivos de 18 a 64 | +0,67 |

**2. Pensiones no contributivas y voto (7 unidades comparables entre 2011 y 2023).**
- Por nivel, donde hay más PNC se vota más al FdT (correlación 0,94), pero es la misma geografía de pobreza y ruralidad.
- Por cambio, el FdT cayó en todos los circuitos entre 2011 y 2023, y cayó menos donde más crecieron las PNC (correlación 0,60). Lo explican dos circuitos rurales y no aparece entre 2019 y 2023.
- Con siete unidades no se separa de lo rural.

**3. De qué depende el voto al FdT (503 departamentos).** R² fuera de muestra:

| Modelo | Boosting | Lineal |
|---|---|---|
| A. Nivel 2023, con la provincia | 0,80 | 0,80 |
| B. Nivel 2023 dentro de cada provincia | 0,28 | 0,37 |
| C. Cambio 2011-2023 dentro de cada provincia | −0,19 | −0,11 |

- **Lo que más pesa es la provincia.** Entre las variables sociales, el voto es mayor donde hay más PNC, más NBI y más empleo público, y donde hay menos secundario completo y menos empleo registrado.
- **Dentro de cada provincia, el NBI pesa el doble que las PNC.** Le siguen el empleo registrado (en contra), el empleo público y la educación (en contra). El modelo lineal predice mejor que el boosting: no hay no linealidades que agreguen información.
- **El cambio entre 2011 y 2023 no se puede predecir** con estas variables (R² negativo fuera de muestra). La caída del FdT fue general y no siguió el perfil social de cada departamento.
- **Goya** vota 5,6 puntos más al FdT que el promedio de Corrientes. En el modelo B, lo que más empuja hacia arriba son las PNC (+2,2 puntos); su NBI, más bajo que el de los departamentos vecinos, empuja hacia abajo (−1,5).

Son asociaciones, no efectos causales.

![Circuitos](figuras/goya_mapa_circuitos_voto_2023.png)
![PNC y voto](figuras/goya_circuitos_pnc_voto.png)
![Modelo B](figuras/ml_B_nivel_2023_dentro_provincia.png)
