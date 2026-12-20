# Voto al FdT por circuito electoral, municipio, provincia y país

Lic. Santiago Martínez Soler

Voto presidencial al FdT entre 2007 y 2023 en cuatro niveles: país, provincias, departamentos y circuitos electorales de cada municipio. FdT: Frente para la Victoria (2007-2015), Frente de Todos (2019) y Unión por la Patria (2023). El voto de cada circuito se cruza con el perfil censal 2022 de su territorio. Un modelo de aprendizaje automático sobre los departamentos del país muestra de qué depende el voto. Empieza por **Goya (Corrientes)** y sigue con el resto de Corrientes.

El análisis de las pensiones no contributivas y el voto, también por circuito, está en el repositorio [PNC-efectos-sobre-empleo-y-electorales](https://github.com/santimsoler/PNC-efectos-sobre-empleo-y-electorales).

## Contenido

| Script | Qué hace |
|---|---|
| `src/01_voto_fdt_niveles.py` | Voto al FdT 2007-2023 en el país, cada provincia, el departamento y los circuitos del municipio |
| `src/02_perfil_circuitos_voto_2023.py` | Perfil censal 2022 de cada circuito y voto 2023 (generales y balotaje), con mapa |
| `src/03_ml_voto_fdt_departamentos.py` | Aprendizaje automático (XGBoost y valores SHAP) del voto al FdT en los departamentos del país |
| `src/config.py` | Datos de cada municipio; se elige con la variable de entorno `MUNICIPIO` (por defecto `goya`) |
| `colab/` | Celdas de Colab para bajar resultados por mesa y la ubicación de escuelas y mesas |

## Corrientes: departamentos y circuitos (`src/04_provincia_departamentos_circuitos.py`)

Los 25 departamentos y los 170 circuitos de la provincia, 2007-2023. Los circuitos que no existen en todas las elecciones se agrupan con los de su mismo número (marcados con `*`); en Goya se usan las unidades definidas a mano. Los de menos de 200 electores no se informan. El perfil censal 2022 de cada circuito se arma repartiendo los radios según dónde están las construcciones (Overture: 1,7 millones en la provincia).

- **Resultados:** `resultados/provincias/18/` (voto por departamento y circuito, perfil censal, correlaciones, capas GIS).
- **Mapas:** `figuras/provincias/18/` (departamentos 2011, 2023 y cambio; circuitos 2011 y 2023).

**Voto al FdT por departamento.** En 2023, UxP sacó entre 22% (San Cosme) y 58% (San Miguel); la provincia, 37,2%. Entre 2011 y 2023 cayó en todos los departamentos: menos en Sauce y Esquina (15 puntos) y más en Berón de Astrada (51) y San Cosme (46).

Correlación con el perfil censal 2022:

| Variable | 25 departamentos, UxP 2023 | 98 circuitos, UxP 2023 | 98 circuitos, FdT 2011 |
|---|---|---|---|
| Sin obra social, prepaga ni plan | +0,73 | +0,66 | +0,68 |
| Ocupados sin aportes | +0,56 | +0,60 | +0,71 |
| Hogares con privación convergente | +0,65 | +0,60 | +0,63 |
| 18 a 59 con solo una pensión no contributiva (censo) | | +0,61 | +0,57 |
| Jóvenes de 20 a 29 con secundario completo o más | −0,59 | −0,62 | −0,56 |
| Hogares con NBI | +0,49 | +0,45 | +0,47 |
| Ocupados en la administración pública | −0,64 | | |

Solo entran los circuitos con electores/población entre 0,4 y 1,2 (98 de 168), donde los domicilios del padrón corresponden a la población. En el resto, sobre todo rurales, hay mucha gente empadronada con un domicilio que no es donde vive.

## Datos

- **Votos por departamento:** `data/votos_presidente_dpto_2007_2023.csv`, del repositorio de PNC (escrutinios provisorios por mesa agregados por departamento).
- **Votos por mesa 2007-2019:** [PoliticaArgentina/data_warehouse](https://github.com/PoliticaArgentina/data_warehouse) (`data/elecciones/arg_presi_gral{anio}.csv`, no incluidos por tamaño). **2023:** DINE, en `data/<municipio>/`.
- **Circuitos:** límites 2025 de [tartagalensis/circuitos_electorales_AR](https://github.com/tartagalensis/circuitos_electorales_AR) (mapa electoral de la DINE).
- **Perfil censal:** conteos del censo 2022 por radio, del repositorio [An-lisis-Censo-2010-2022](https://github.com/santimsoler/An-lisis-Censo-2010-2022).
- **Del radio al circuito:** cada radio se reparte entre las construcciones detectadas por satélite (Overture Maps, de 20 a 600 m²) y cada construcción cae en un circuito.
- **Base departamental para el modelo:** `data/base_departamentos.dta`, del repositorio de PNC.

**Por qué circuito y no escuela:** dentro de un circuito las mesas se reparten por orden alfabético del padrón, no por domicilio. Todas las escuelas de un circuito votan casi igual.

## Resultados: Goya

**Voto al FdT (% de votos positivos)**

| | 2007 | 2011 | 2015 | 2019 | 2023 |
|---|---|---|---|---|---|
| País | 44,9 | 54,0 | 36,9 | 48,3 | 36,7 |
| Corrientes | 53,7 | 67,9 | 50,2 | 51,2 | 37,2 |
| Departamento Goya | 61,4 | 72,3 | 60,3 | 59,7 | 47,4 |
| Circuito 12 (centro) | 48,4 | 56,4 | 43,2 | 40,1 | 28,1 |
| Circuitos 12A y 12C | 59,5 | 70,9 | 56,0 | 55,0 | 43,5 |
| Circuito 12B | 69,7 | 82,2 | 70,4 | 70,0 | 56,4 |
| Circuitos rurales (13 a 16) | 59-73 | 76-84 | 68-80 | 64-77 | 46-64 |

**Perfil social y voto 2023 (balotaje, 9 circuitos).** El voto a Unión por la Patria va de 37,5% en el circuito 12 a 80,6% en el 13. Sus correlaciones con el perfil de cada circuito:

| Variable | Correlación |
|---|---|
| Jóvenes de 20 a 29 con secundario completo o más | −0,96 |
| Hogares con privación convergente | +0,87 |
| Ocupados sin aportes | +0,85 |
| Hogares sin internet | +0,85 |
| Hogares con NBI | +0,78 |
| Sin cobertura de salud | +0,68 |
| Inactivos de 18 a 64 | +0,67 |

Control de la asignación: en los circuitos de la ciudad, los electores son entre el 66% y el 80% de la población. En los rurales el ajuste es peor.

## Resultados: de qué depende el voto al FdT (503 departamentos)

| Modelo | R² fuera de muestra, boosting | Lineal |
|---|---|---|
| A. Nivel 2023, con la provincia | 0,80 | 0,80 |
| B. Nivel 2023 dentro de cada provincia | 0,28 | 0,37 |
| C. Cambio 2011-2023 dentro de cada provincia | −0,19 | −0,11 |

- **La provincia es lo que más pesa.**
- **Dentro de cada provincia, el NBI pesa el doble que las pensiones no contributivas.** Le siguen el empleo registrado (en contra), el empleo público y la educación (en contra).
- **El modelo lineal predice mejor que el boosting:** no hay no linealidades que agreguen información.
- **El cambio 2011-2023 no se puede predecir** con estas variables: la caída fue general y no siguió el perfil social de cada departamento.
- **Goya** vota 5,6 puntos más al FdT que el promedio de Corrientes. Lo empujan hacia arriba las PNC (+2,2 puntos) y hacia abajo un NBI más bajo que el de sus vecinos (−1,5).

Son asociaciones, no efectos causales.

![Niveles](figuras/goya/voto_fdt_niveles.png)
![Circuitos](figuras/goya/mapa_circuitos_voto_2023.png)
![Modelo B](figuras/ml_B_nivel_2023_dentro_provincia.png)
