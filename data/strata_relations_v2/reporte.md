# Relaciones por tramo de Fan-In, v2 (exploratorio)

**Exploratorio: relaciones por tramo con la versión final de tu compañera (commit 8d2c652): su población (`fan_in_external` > 0, sacada de `population_with_families.parquet`) y sus cortes de `strata.csv` (6 tramos, con pico), fijos.** Lo de ella se leyó de `Ecosistema-npm-revision` sin modificarlo ni correr sus scripts. No se lee `data/fanin_population/`, y la versión anterior (`data/strata_relations/`) no se toca.

Las lecturas de abajo son las de la versión anterior, fijadas antes de su primera corrida; solo cambian los cortes.

## Lecturas fijadas antes de correr

**Exploratorio: no cambia los tramos ni la muestra.** Los cortes son los de `strata.csv` ("6 tramos, con pico":
1, 4, 19, 70, 207 y 502), fijos. Ningún criterio usa un corte convencional de tamaño de efecto: cada uno se apoya en el
intervalo del 95% o en variables de referencia medidas en estos mismos datos.

- **L-B, entre tramos.** Para cada variable, épsilon² de Kruskal-Wallis (H/(n−1)) con intervalo del 95% (bootstrap
  estratificado por tramo, 1.000 réplicas, semilla 20261123). Se compara con **Versiones** y con **Dependientes de
  desarrollo**, con el intervalo de la diferencia de épsilon² en las mismas réplicas: "se separa más que …" si queda
  entero sobre 0, "menos que …" si queda entero bajo 0, "igual que …" si contiene el 0. Las referencias son, en G3
  limpio (x3), la variable del perfil que más se asocia sin ser otra forma de uso (ρ 0,227) y la que más se asocia de
  todas (0,412).
- **L-C, tendencia.** ρ de la variable con el número de tramo (1 a 6), con intervalo por el mismo bootstrap: "sube con
  el tramo" o "baja con el tramo" si el intervalo excluye el 0; si no, "sin tendencia". Se marca, como dato, si las
  medianas no son monótonas.
- **L-D, dentro de los tramos** (con el Fan-In y con el Fan-Out). ρ de Spearman en cada tramo con intervalo de
  Bonett-Wright, y el ρ combinado de los 6 tramos (promedio de z de Fisher) calculado de dos formas: ponderado por
  n − 3, y con los tramos pesando igual. Con el ρ de la población (todos los tramos juntos):
  - "se mantiene dentro de los tramos": el combinado excluye el 0 con el mismo signo que la población, que también
    lo excluye;
  - "la relación es entre tramos": la población excluye el 0 y el combinado no;
  - "cambia de signo dentro de los tramos": los dos excluyen el 0 con signos opuestos;
  - "aparece solo dentro de los tramos": el combinado excluye el 0 y la población no;
  - "sin relación": ninguno excluye el 0.
  La lectura vale solo si las dos formas del combinado coinciden; si no, **"depende del peso de los tramos"**. El
  rango restringido de cada tramo achica ρ, así que los tamaños no se comparan entre tramos; el signo y el intervalo
  sí. Como medida de cuánto achica la restricción por sí sola se informa el cociente combinado / población de
  Dependientes de desarrollo.
- **L-A, alineación.** Una columna de alineación **importa** si cambia alguna lectura L-B, L-C o L-D respecto de la
  columna anterior. Que un valor quede fuera del intervalo de la columna anterior se informa solo como dato.
- **Muestra de JTMetrics.** Un paquete de la muestra que con una columna queda con Fan-In 0 o en otro tramo está fuera
  del diseño de esa columna y necesitaría reemplazo. Es un criterio de diseño, no estadístico.

## Qué cambia respecto de la versión anterior

| | Versión anterior (`data/strata_relations/`, con su 3e35e2c) | Esta versión (con su 8d2c652) |
|---|---|---|
| Población | G1 con Fan-In del registro > 0 (680.373), de `fanin_population.parquet` | `fan_in_external` > 0 (402.326), de `population_with_families.parquet` |
| Cortes | 1, 4, 13, 50, 164 y 454 | 1, 4, 19, 70, 207 y 502 |
| Reproducción | `within_strata_spearman.csv` y `between_strata.csv` | Los mismos, más `descriptives.csv` |
| (a) | Fan-In limpio (dependientes en A, con la familia) | Fan-In externo contado solo en A: `f − misma_familia` de x3 con familias |
| (b) | Sin los usados solo por su autor (G3) o por su familia o su autor (P2, G1) | Sin los **internos**: fuera de su familia, solo los usa su propia cuenta |
| (c) | Sin los marcados por v1, sobre (b) | Igual |
| Generador | Uno compartido en G3 (y la fila de dato de P2 y G1) | Uno por población y columna, de la misma semilla |

**"Interno" y "externo".** Como su Fan-In ya no cuenta el uso por la familia, la agrupación se mide con los
dependientes de A que están fuera de la familia del paquete: **interno** si todos son de su propia cuenta
(`solo_familia_o_autor` = sí con externo en A ≥ 1, o sea `otros` = 0 y `no_se_sabe` = 0); **externo** si al menos uno
es de otra cuenta (`otros` ≥ 1); **no se sabe** si ninguno es de otra cuenta observada pero alguno no tiene cuenta
observable; y **externo en A = 0** si ningún paquete de A fuera de su familia lo usa (dato). En la versión anterior,
"interno" incluía el uso por la familia.

## 1. Reproducción de sus tablas

Con su población (402.326 paquetes), sus cortes y sus variables: `within_strata_spearman.csv` con diferencia máxima 1.9e-16; `between_strata.csv` con 3.4e-13; `descriptives.csv` con 2.0e-16 relativa (mismas filas, mismos n y mismas celdas vacías). El H calculado por tabla (el que usa el bootstrap) difiere del de scipy en 3.4e-13 relativo.

## 2. Alineación

| Población | Columna | Paquetes | Salen respecto de la anterior | Cambian de tramo |
|---|---|---|---|---|
| G3 | base (la suya: Fan-In externo) | 300.348 | — | — |
| G3 | (a) Fan-In externo contado solo en A | 295.069 | 5.279 | 2.717 |
| G3 | (b) sin los internos | 143.023 | 152.046 | 0 |
| G3 | (c) sin los marcados por v1 | 135.204 | 7.819 | 0 |
| P2 | base (la suya: Fan-In externo) | 101.978 | — | — |
| P2 | (a) Fan-In externo contado solo en A | 99.181 | 2.797 | 832 |
| P2 | (b) sin los internos | 58.763 | 40.418 | 0 |
| P2 | (c) sin los marcados por v1 | 58.525 | 238 | 0 |
| G1 | base (la suya: Fan-In externo) | 402.326 | — | — |
| G1 | (a) Fan-In externo contado solo en A | 394.250 | 8.076 | 3.549 |
| G1 | (b) sin los internos | 201.786 | 192.464 | 0 |
| G1 | (c) sin los marcados por v1 | 193.729 | 8.057 | 0 |

Ningún paquete sube de tramo. En 1 paquete(s) el externo en A supera a `fan_in_external` sin cambiar de tramo (ver `data/strata_external_a/revision_05/reporte.md`). La matriz tramo × tramo está en `alineacion_matriz.csv`.

**L-A: ¿la columna cambia alguna lectura?**

| Población | Paso | Importa | Lecturas que cambian | Variables con épsilon² fuera del intervalo anterior (dato) |
|---|---|---|---|---|
| G3 | base → a | **sí** | 2 | 6 |
| G3 | a → b | **sí** | 1 | 8 |
| G3 | b → c | **sí** | 3 | 7 |
| P2 | base → a | no | 0 | 1 |
| P2 | a → b | **sí** | 3 | 7 |
| P2 | b → c | no | 0 | 0 |
| G1 | base → a | no | 0 | 5 |
| G1 | a → b | **sí** | 2 | 8 |
| G1 | b → c | **sí** | 5 | 7 |

El detalle de qué lectura cambia está en `lectura_alineacion.csv` y al final de este reporte.

## 3. Su muestra de JTMetrics con cada columna

| Tramo | Muestra | Familia | Externo en A = 0, con (a) | Bajan de tramo, con (a) | Salen con (b), internos | Salen con (c), marcados |
|---|---|---|---|---|---|---|
| 1 a 3 | 400 | 92 | 13 | 0 | 232 | 2 |
| 4 a 18 | 398 | 88 | 1 | 5 | 78 | 32 |
| 19 a 69 | 392 | 86 | 4 | 28 | 16 | 8 |
| 70 a 206 | 378 | 80 | 5 | 20 | 3 | 14 |
| 207 a 501 | 356 | 59 | 2 | 27 | 0 | 2 |
| 502 o más | 360 | 40 | 0 | 21 | 1 | 5 |

Cada paquete cuenta en la primera columna que lo saca. Totales: sigue en su tramo: 1.765; (b) interno: 330; (c) marcado por v1: 63; (a) baja al tramo 2: 31; (a) externo en A 0: 25; (a) baja al tramo 3: 24; (a) baja al tramo 1: 20; (a) baja al tramo 4: 18; (a) baja al tramo 5: 8.

**Grupos de uso por tramo** (todos los paquetes de su muestra, en su tramo; los lee `sample_use_author_v2.py`):

| Tramo | Externo | Interno | No se sabe | Externo en A = 0 (dato) |
|---|---|---|---|---|
| 1 a 3 | 154 | 232 | 1 | 13 |
| 4 a 18 | 318 | 79 | 0 | 1 |
| 19 a 69 | 369 | 17 | 2 | 4 |
| 70 a 206 | 370 | 3 | 0 | 5 |
| 207 a 501 | 354 | 0 | 0 | 2 |
| 502 o más | 358 | 1 | 1 | 0 |
| **Total** | **1.923** | **332** | **4** | **25** |

La lista completa, con el grupo y el motivo, está en `muestra_alineacion.csv`.

## 4. Composición de los tramos (G3)

| Columna | Tramo | Paquetes | Internos | Marca directa | Marca propagada | S1 / S2 / S3 / S4 / S5 sobre P99 | Creados en 2024 |
|---|---|---|---|---|---|---|---|
| base (la suya: Fan-In externo) | 1 a 3 | 220.484 | 63,4% | 1,2% | 0,1% | 0,5% / 1,0% / 0,0% / 0,0% / 1,6% | 9,9% |
| base (la suya: Fan-In externo) | 4 a 18 | 55.389 | 20,1% | 10,8% | 0,1% | 11,5% / 0,9% / 0,0% / 0,6% / 0,0% | 16,9% |
| base (la suya: Fan-In externo) | 19 a 69 | 13.719 | 6,8% | 6,2% | 0,2% | 5,3% / 3,2% / 4,7% / 4,4% / 0,0% | 15,6% |
| base (la suya: Fan-In externo) | 70 a 206 | 5.164 | 1,5% | 7,4% | 1,2% | 4,2% / 1,1% / 5,9% / 7,6% / 0,0% | 18,6% |
| base (la suya: Fan-In externo) | 207 a 501 | 2.586 | 1,4% | 9,7% | 0,2% | 1,8% / 6,4% / 10,2% / 1,8% / 0,0% | 22,1% |
| base (la suya: Fan-In externo) | 502 o más | 3.006 | 1,2% | 5,1% | 0,2% | 3,3% / 1,8% / 8,4% / 1,4% / 0,0% | 20,0% |
| (a) Fan-In externo contado solo en A | 1 a 3 | 217.127 | 64,6% | 1,2% | 0,1% | 0,5% / 1,0% / 0,0% / 0,0% / 1,6% | 10,1% |
| (a) Fan-In externo contado solo en A | 4 a 18 | 54.941 | 19,9% | 11,2% | 0,1% | 12,0% / 1,1% / 0,0% / 0,6% / 0,0% | 17,6% |
| (a) Fan-In externo contado solo en A | 19 a 69 | 12.991 | 6,3% | 5,5% | 0,2% | 3,3% / 2,2% / 5,3% / 4,6% / 0,0% | 12,4% |
| (a) Fan-In externo contado solo en A | 70 a 206 | 4.859 | 1,3% | 7,4% | 0,2% | 4,0% / 1,0% / 6,0% / 8,1% / 0,0% | 15,6% |
| (a) Fan-In externo contado solo en A | 207 a 501 | 2.388 | 1,5% | 10,5% | 0,2% | 1,8% / 7,1% / 9,9% / 1,5% / 0,0% | 16,9% |
| (a) Fan-In externo contado solo en A | 502 o más | 2.763 | 0,8% | 5,2% | 0,2% | 3,3% / 1,5% / 9,0% / 1,3% / 0,0% | 14,9% |
| (b) sin los internos | 1 a 3 | 76.942 | 0,0% | 0,6% | 0,0% | 0,5% / 1,7% / 0,0% / 0,0% / 0,7% | 7,1% |
| (b) sin los internos | 4 a 18 | 44.026 | 0,0% | 13,6% | 0,1% | 14,2% / 1,1% / 0,0% / 0,4% / 0,0% | 19,1% |
| (b) sin los internos | 19 a 69 | 12.169 | 0,0% | 4,4% | 0,2% | 2,3% / 2,1% / 3,8% / 3,1% / 0,0% | 11,1% |
| (b) sin los internos | 70 a 206 | 4.794 | 0,0% | 7,0% | 0,2% | 3,8% / 1,0% / 5,4% / 7,9% / 0,0% | 15,1% |
| (b) sin los internos | 207 a 501 | 2.352 | 0,0% | 9,5% | 0,2% | 1,3% / 7,2% / 9,1% / 0,7% / 0,0% | 15,7% |
| (b) sin los internos | 502 o más | 2.740 | 0,0% | 4,9% | 0,2% | 3,3% / 1,5% / 8,5% / 1,3% / 0,0% | 14,2% |
| (c) sin los marcados por v1 | 1 a 3 | 76.407 | 0,0% | 0,0% | 0,0% | 0,3% / 1,7% / 0,0% / 0,0% / 0,3% | 6,5% |
| (c) sin los marcados por v1 | 4 a 18 | 38.010 | 0,0% | 0,0% | 0,0% | 1,2% / 0,8% / 0,0% / 0,4% / 0,0% | 6,4% |
| (c) sin los marcados por v1 | 19 a 69 | 11.614 | 0,0% | 0,0% | 0,0% | 0,3% / 0,6% / 1,3% / 0,6% / 0,0% | 7,1% |
| (c) sin los marcados por v1 | 70 a 206 | 4.449 | 0,0% | 0,0% | 0,0% | 0,4% / 0,2% / 2,3% / 3,2% / 0,0% | 8,6% |
| (c) sin los marcados por v1 | 207 a 501 | 2.125 | 0,0% | 0,0% | 0,0% | 0,4% / 0,9% / 2,0% / 0,5% / 0,0% | 7,2% |
| (c) sin los marcados por v1 | 502 o más | 2.599 | 0,0% | 0,0% | 0,0% | 0,5% / 0,5% / 4,8% / 0,8% / 0,0% | 9,6% |

**P2 y G1: cuántos internos tiene cada tramo.** Con el tramo de la columna (a); los paquetes que quedan con (b), con su tramo de (b):

| Población | Tramo | Paquetes en (a) | Internos | Quedan en (b) | Marcados por v1, en (b) | Creados en 2024, en (b) |
|---|---|---|---|---|---|---|
| P2 | 1 a 3 | 73.715 | 51,6% | 35.709 | 0,2% | 10,7% |
| P2 | 4 a 18 | 17.819 | 12,4% | 15.612 | 0,9% | 9,8% |
| P2 | 19 a 69 | 4.950 | 3,6% | 4.773 | 0,3% | 8,1% |
| P2 | 70 a 206 | 1.582 | 1,1% | 1.565 | 0,0% | 6,4% |
| P2 | 207 a 501 | 594 | 1,5% | 585 | 0,0% | 6,7% |
| P2 | 502 o más | 521 | 0,4% | 519 | 0,0% | 6,4% |
| G1 | 1 a 3 | 290.842 | 61,3% | 112.651 | 0,5% | 8,2% |
| G1 | 4 a 18 | 72.760 | 18,0% | 59.638 | 10,3% | 16,7% |
| G1 | 19 a 69 | 17.941 | 5,6% | 16.942 | 3,4% | 10,3% |
| G1 | 70 a 206 | 6.441 | 1,3% | 6.359 | 5,4% | 12,9% |
| G1 | 207 a 501 | 2.982 | 1,5% | 2.937 | 7,7% | 13,9% |
| G1 | 502 o más | 3.284 | 0,8% | 3.259 | 4,3% | 12,9% |

El resto de la composición de P2 y G1 está en `composicion.csv` (la columna `pct_interno`).

## 5. Entre tramos (G3)

![épsilon² entre tramos](epsilon2_entre_tramos.png)

![Cajas por tramo](cajas_por_tramo.png)

| Columna | Variable | épsilon² × 100 [IC 95%] | ρ con el tramo [IC 95%] | L-B frente a Versiones | L-B frente a Dep. de desarrollo | L-C | Medianas monótonas |
|---|---|---|---|---|---|---|---|
| base (la suya: Fan-In externo) | Versiones | 3,80 [3,66; 3,94] | 0,187 [0,183; 0,190] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In externo) | Mantenedores | 3,73 [3,57; 3,90] | 0,177 [0,173; 0,181] | igual que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In externo) | Edad (años) | 1,97 [1,87; 2,06] | 0,128 [0,124; 0,131] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In externo) | En GitHub | 2,38 [2,30; 2,45] | 0,142 [0,139; 0,145] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In externo) | Palabras clave | 1,26 [1,18; 1,35] | 0,103 [0,100; 0,107] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| base (la suya: Fan-In externo) | Dependencias de desarrollo | 1,31 [1,23; 1,39] | 0,114 [0,110; 0,117] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| base (la suya: Fan-In externo) | Dependientes de desarrollo | 22,53 [22,24; 22,86] | 0,426 [0,423; 0,430] | más que Versiones | referencia | sube con el tramo | sí |
| base (la suya: Fan-In externo) | Fan-Out | 0,53 [0,48; 0,58] | 0,062 [0,058; 0,066] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (a) Fan-In externo contado solo en A | Versiones | 4,37 [4,22; 4,51] | 0,194 [0,191; 0,198] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | Mantenedores | 4,01 [3,83; 4,20] | 0,180 [0,176; 0,184] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | Edad (años) | 2,40 [2,29; 2,51] | 0,135 [0,131; 0,138] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | En GitHub | 2,27 [2,20; 2,34] | 0,138 [0,135; 0,141] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (a) Fan-In externo contado solo en A | Palabras clave | 1,20 [1,13; 1,29] | 0,102 [0,098; 0,105] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | Dependencias de desarrollo | 1,39 [1,30; 1,47] | 0,117 [0,113; 0,120] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | Dependientes de desarrollo | 23,61 [23,27; 23,96] | 0,430 [0,426; 0,433] | más que Versiones | referencia | sube con el tramo | sí |
| (a) Fan-In externo contado solo en A | Fan-Out | 0,59 [0,54; 0,65] | 0,060 [0,056; 0,064] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los internos | Versiones | 4,54 [4,35; 4,75] | 0,181 [0,176; 0,186] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los internos | Mantenedores | 2,28 [2,11; 2,48] | 0,129 [0,124; 0,135] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los internos | Edad (años) | 1,73 [1,61; 1,88] | 0,078 [0,072; 0,083] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los internos | En GitHub | 1,75 [1,68; 1,83] | 0,097 [0,092; 0,101] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los internos | Palabras clave | 0,51 [0,44; 0,60] | 0,049 [0,044; 0,054] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los internos | Dependencias de desarrollo | 0,86 [0,77; 0,96] | 0,089 [0,084; 0,094] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los internos | Dependientes de desarrollo | 24,51 [24,07; 24,95] | 0,440 [0,435; 0,444] | más que Versiones | referencia | sube con el tramo | sí |
| (b) sin los internos | Fan-Out | 1,42 [1,31; 1,56] | 0,082 [0,077; 0,087] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (c) sin los marcados por v1 | Versiones | 7,26 [6,99; 7,53] | 0,263 [0,258; 0,268] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Mantenedores | 2,86 [2,66; 3,07] | 0,157 [0,151; 0,162] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Edad (años) | 2,70 [2,53; 2,88] | 0,154 [0,149; 0,159] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | En GitHub | 2,38 [2,25; 2,51] | 0,154 [0,149; 0,158] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Palabras clave | 0,79 [0,69; 0,89] | 0,086 [0,080; 0,091] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Dependencias de desarrollo | 0,82 [0,74; 0,92] | 0,086 [0,081; 0,092] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Dependientes de desarrollo | 28,67 [28,24; 29,14] | 0,490 [0,486; 0,495] | más que Versiones | referencia | sube con el tramo | sí |
| (c) sin los marcados por v1 | Fan-Out | 0,04 [0,03; 0,07] | 0,018 [0,012; 0,023] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |

## 6. Dentro de los tramos (G3)

![ρ dentro de los tramos](rho_dentro_de_tramos.png)

El tamaño de cada ρ, con su intervalo del 95% (Bonett-Wright), va al lado de la lectura L-D: "se mantiene dentro de los tramos" dice que el intervalo excluye el 0, no que la relación sea grande.

| Columna | Eje | Variable | ρ población [IC] | ρ combinado (n − 3) [IC] | ρ combinado (igual) [IC] | L-D |
|---|---|---|---|---|---|---|
| base (la suya: Fan-In externo) | Fan-In | Versiones | 0,222 [0,218; 0,225] | 0,110 [0,106; 0,113] | 0,047 [0,037; 0,058] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Mantenedores | 0,182 [0,178; 0,185] | 0,067 [0,064; 0,071] | 0,037 [0,027; 0,048] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Edad (años) | 0,152 [0,148; 0,156] | 0,071 [0,068; 0,075] | 0,033 [0,023; 0,044] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | En GitHub | 0,156 [0,153; 0,160] | 0,057 [0,054; 0,061] | 0,039 [0,029; 0,050] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Palabras clave | 0,114 [0,110; 0,117] | 0,046 [0,043; 0,050] | 0,023 [0,013; 0,034] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Dependencias de desarrollo | 0,125 [0,121; 0,128] | 0,060 [0,056; 0,064] | 0,039 [0,029; 0,050] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Dependientes de desarrollo | 0,409 [0,405; 0,412] | 0,138 [0,134; 0,141] | 0,158 [0,148; 0,169] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-In | Fan-Out | 0,055 [0,052; 0,059] | 0,021 [0,017; 0,024] | 0,019 [0,008; 0,029] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Versiones | 0,124 [0,121; 0,128] | 0,134 [0,131; 0,138] | 0,062 [0,052; 0,072] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Mantenedores | 0,089 [0,085; 0,092] | 0,086 [0,082; 0,090] | 0,081 [0,070; 0,091] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Edad (años) | -0,106 [-0,110; -0,103] | -0,107 [-0,110; -0,103] | -0,213 [-0,223; -0,203] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | En GitHub | -0,013 [-0,016; -0,009] | -0,024 [-0,028; -0,021] | -0,035 [-0,046; -0,025] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Palabras clave | -0,068 [-0,071; -0,064] | -0,071 [-0,075; -0,068] | -0,097 [-0,108; -0,087] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Dependencias de desarrollo | 0,189 [0,186; 0,193] | 0,185 [0,182; 0,189] | 0,119 [0,108; 0,129] | se mantiene dentro de los tramos |
| base (la suya: Fan-In externo) | Fan-Out | Dependientes de desarrollo | -0,012 [-0,016; -0,009] | -0,009 [-0,013; -0,005] | -0,062 [-0,072; -0,052] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Versiones | 0,227 [0,224; 0,231] | 0,110 [0,106; 0,113] | 0,045 [0,034; 0,055] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Mantenedores | 0,184 [0,181; 0,188] | 0,068 [0,064; 0,071] | 0,035 [0,024; 0,046] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Edad (años) | 0,156 [0,152; 0,159] | 0,068 [0,065; 0,072] | 0,023 [0,013; 0,034] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | En GitHub | 0,154 [0,151; 0,158] | 0,059 [0,055; 0,063] | 0,041 [0,030; 0,052] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Palabras clave | 0,113 [0,109; 0,117] | 0,046 [0,043; 0,050] | 0,009 [-0,001; 0,020] | depende del peso de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Dependencias de desarrollo | 0,127 [0,123; 0,130] | 0,059 [0,055; 0,062] | 0,023 [0,012; 0,034] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Dependientes de desarrollo | 0,412 [0,409; 0,415] | 0,140 [0,137; 0,144] | 0,162 [0,152; 0,173] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-In | Fan-Out | 0,055 [0,051; 0,058] | 0,021 [0,017; 0,024] | 0,013 [0,002; 0,024] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Versiones | 0,124 [0,120; 0,127] | 0,134 [0,130; 0,137] | 0,098 [0,087; 0,108] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Mantenedores | 0,089 [0,086; 0,093] | 0,087 [0,084; 0,091] | 0,097 [0,086; 0,108] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Edad (años) | -0,107 [-0,110; -0,103] | -0,107 [-0,111; -0,103] | -0,202 [-0,212; -0,191] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | En GitHub | -0,015 [-0,019; -0,012] | -0,025 [-0,029; -0,022] | -0,025 [-0,036; -0,014] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Palabras clave | -0,071 [-0,074; -0,067] | -0,074 [-0,077; -0,070] | -0,097 [-0,108; -0,087] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Dependencias de desarrollo | 0,188 [0,184; 0,191] | 0,184 [0,181; 0,188] | 0,135 [0,125; 0,146] | se mantiene dentro de los tramos |
| (a) Fan-In externo contado solo en A | Fan-Out | Dependientes de desarrollo | -0,013 [-0,017; -0,010] | -0,008 [-0,012; -0,004] | -0,038 [-0,049; -0,027] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Versiones | 0,188 [0,183; 0,193] | 0,053 [0,048; 0,059] | 0,036 [0,025; 0,047] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Mantenedores | 0,131 [0,126; 0,136] | 0,032 [0,027; 0,037] | 0,023 [0,012; 0,034] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Edad (años) | 0,080 [0,075; 0,085] | 0,015 [0,010; 0,021] | 0,011 [-0,000; 0,022] | depende del peso de los tramos |
| (b) sin los internos | Fan-In | En GitHub | 0,100 [0,095; 0,105] | 0,022 [0,017; 0,027] | 0,031 [0,020; 0,042] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Palabras clave | 0,048 [0,043; 0,053] | 0,007 [0,001; 0,012] | -0,002 [-0,013; 0,009] | depende del peso de los tramos |
| (b) sin los internos | Fan-In | Dependencias de desarrollo | 0,096 [0,091; 0,101] | 0,041 [0,036; 0,046] | 0,017 [0,007; 0,028] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Dependientes de desarrollo | 0,438 [0,434; 0,443] | 0,126 [0,121; 0,131] | 0,155 [0,144; 0,166] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-In | Fan-Out | 0,089 [0,084; 0,095] | 0,042 [0,037; 0,048] | 0,016 [0,005; 0,027] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Versiones | 0,099 [0,094; 0,104] | 0,117 [0,112; 0,122] | 0,116 [0,105; 0,127] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Mantenedores | 0,112 [0,107; 0,118] | 0,112 [0,107; 0,117] | 0,116 [0,105; 0,126] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Edad (años) | -0,180 [-0,185; -0,175] | -0,178 [-0,183; -0,172] | -0,202 [-0,213; -0,192] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | En GitHub | -0,088 [-0,093; -0,083] | -0,088 [-0,093; -0,083] | -0,036 [-0,046; -0,025] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Palabras clave | -0,093 [-0,098; -0,087] | -0,092 [-0,097; -0,087] | -0,091 [-0,102; -0,080] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Dependencias de desarrollo | 0,181 [0,176; 0,186] | 0,176 [0,171; 0,181] | 0,143 [0,132; 0,154] | se mantiene dentro de los tramos |
| (b) sin los internos | Fan-Out | Dependientes de desarrollo | -0,027 [-0,032; -0,021] | -0,024 [-0,029; -0,019] | -0,026 [-0,037; -0,015] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Versiones | 0,275 [0,270; 0,280] | 0,096 [0,090; 0,101] | 0,086 [0,075; 0,097] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Mantenedores | 0,160 [0,154; 0,165] | 0,047 [0,042; 0,052] | 0,046 [0,034; 0,057] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Edad (años) | 0,161 [0,155; 0,166] | 0,055 [0,050; 0,060] | 0,061 [0,050; 0,072] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | En GitHub | 0,165 [0,159; 0,170] | 0,057 [0,052; 0,062] | 0,046 [0,034; 0,057] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Palabras clave | 0,086 [0,081; 0,091] | 0,024 [0,019; 0,029] | 0,024 [0,013; 0,035] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Dependencias de desarrollo | 0,089 [0,084; 0,095] | 0,031 [0,026; 0,036] | 0,033 [0,022; 0,045] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Dependientes de desarrollo | 0,487 [0,482; 0,491] | 0,152 [0,147; 0,158] | 0,211 [0,200; 0,222] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Fan-Out | 0,019 [0,014; 0,025] | 0,003 [-0,002; 0,008] | -0,003 [-0,014; 0,008] | la relación es entre tramos |
| (c) sin los marcados por v1 | Fan-Out | Versiones | 0,244 [0,239; 0,249] | 0,256 [0,251; 0,261] | 0,252 [0,242; 0,263] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Mantenedores | 0,167 [0,162; 0,173] | 0,168 [0,163; 0,173] | 0,178 [0,166; 0,189] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Edad (años) | -0,069 [-0,075; -0,064] | -0,070 [-0,076; -0,065] | -0,113 [-0,124; -0,102] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | En GitHub | 0,007 [0,002; 0,012] | 0,006 [0,000; 0,011] | 0,019 [0,007; 0,030] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Palabras clave | -0,038 [-0,043; -0,033] | -0,039 [-0,044; -0,034] | -0,047 [-0,059; -0,036] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Dependencias de desarrollo | 0,172 [0,167; 0,177] | 0,172 [0,167; 0,177] | 0,164 [0,153; 0,175] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Dependientes de desarrollo | 0,033 [0,028; 0,039] | 0,047 [0,042; 0,053] | 0,059 [0,048; 0,071] | se mantiene dentro de los tramos |

Cuánto achica la restricción de rango por sí sola (cociente combinado / población de Dependientes de desarrollo con el Fan-In): base 0,34; a 0,34; b 0,29; c 0,31. Los ρ de cada tramo, con su intervalo, están en `dentro_de_tramos.csv`.

## 7. P2 y G1 (lecturas)

| Población | Columna | Variable | épsilon² × 100 | L-B Versiones | L-B Dep. desarrollo | L-C | L-D Fan-In | L-D Fan-Out |
|---|---|---|---|---|---|---|---|---|
| P2 | base (la suya: Fan-In externo) | Versiones | 8,38 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In externo) | Mantenedores | 4,57 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In externo) | Edad (años) | 3,88 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In externo) | En GitHub | 2,55 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | base (la suya: Fan-In externo) | Palabras clave | 0,42 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | depende del peso de los tramos |
| P2 | base (la suya: Fan-In externo) | Dependencias de desarrollo | 0,29 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In externo) | Dependientes de desarrollo | 24,98 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In externo) | Fan-Out | 0,23 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (a) Fan-In externo contado solo en A | Versiones | 8,78 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Mantenedores | 4,62 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Edad (años) | 4,00 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In externo contado solo en A | En GitHub | 2,57 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Palabras clave | 0,36 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Dependencias de desarrollo | 0,27 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Dependientes de desarrollo | 25,09 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In externo contado solo en A | Fan-Out | 0,24 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (b) sin los internos | Versiones | 6,47 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los internos | Mantenedores | 0,76 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los internos | Edad (años) | 2,57 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (b) sin los internos | En GitHub | 2,37 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (b) sin los internos | Palabras clave | 0,20 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | depende del peso de los tramos |
| P2 | (b) sin los internos | Dependencias de desarrollo | 0,05 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los internos | Dependientes de desarrollo | 27,66 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los internos | Fan-Out | 0,22 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | la relación es entre tramos | — |
| P2 | (c) sin los marcados por v1 | Versiones | 6,50 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Mantenedores | 0,75 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Edad (años) | 2,64 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | En GitHub | 2,36 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | Palabras clave | 0,20 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | Dependencias de desarrollo | 0,05 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Dependientes de desarrollo | 27,91 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Fan-Out | 0,21 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | la relación es entre tramos | — |
| G1 | base (la suya: Fan-In externo) | Versiones | 4,21 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | Mantenedores | 3,13 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | Edad (años) | 1,86 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | En GitHub | 2,39 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | Palabras clave | 0,99 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | Dependencias de desarrollo | 0,99 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In externo) | Dependientes de desarrollo | 22,65 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | base (la suya: Fan-In externo) | Fan-Out | 0,41 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (a) Fan-In externo contado solo en A | Versiones | 4,72 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Mantenedores | 3,34 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Edad (años) | 2,13 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | En GitHub | 2,31 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Palabras clave | 0,93 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Dependencias de desarrollo | 1,03 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Dependientes de desarrollo | 23,49 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (a) Fan-In externo contado solo en A | Fan-Out | 0,45 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (b) sin los internos | Versiones | 3,50 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | Mantenedores | 0,86 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | Edad (años) | 1,65 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | En GitHub | 1,77 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | Palabras clave | 0,43 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | Dependencias de desarrollo | 0,55 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los internos | Dependientes de desarrollo | 24,72 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (b) sin los internos | Fan-Out | 0,84 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (c) sin los marcados por v1 | Versiones | 5,37 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Mantenedores | 1,17 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Edad (años) | 2,59 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | En GitHub | 2,44 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (c) sin los marcados por v1 | Palabras clave | 0,64 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Dependencias de desarrollo | 0,52 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Dependientes de desarrollo | 28,06 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Fan-Out | 0,05 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | la relación es entre tramos | — |

## 8. Qué lectura cambia en cada paso de la alineación

- **G3, base → a:** L-B Mantenedores n_versions: igual que Versiones → menos que Versiones; L-D Palabras clave Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos

- **G3, a → b:** L-D Edad (años) Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos

- **G3, b → c:** L-D Edad (años) Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Palabras clave Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Fan-Out Fan-In: se mantiene dentro de los tramos → la relación es entre tramos

- **P2, base → a:** ninguna

- **P2, a → b:** L-D Mantenedores Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Fan-Out Fan-In: depende del peso de los tramos → la relación es entre tramos; L-D Edad (años) Fan-Out: se mantiene dentro de los tramos → depende del peso de los tramos

- **P2, b → c:** ninguna

- **G1, base → a:** ninguna

- **G1, a → b:** L-D Mantenedores Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Palabras clave Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos

- **G1, b → c:** L-D Mantenedores Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Palabras clave Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Fan-Out Fan-In: se mantiene dentro de los tramos → la relación es entre tramos; L-D En GitHub Fan-Out: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Dependientes de desarrollo Fan-Out: depende del peso de los tramos → se mantiene dentro de los tramos

## Lo que no se pudo calcular

- Intervalos que consideren que los paquetes de una misma cuenta se parecen: los de dentro de los tramos suponen paquetes independientes.
- El grupo de uso de los dependientes sin cuenta observable (0,3% de las aristas): quedan como "no se sabe".
- Las métricas de JTMetrics fuera de su muestra.

## Límites

- El Fan-Out es el de `population_with_families` (`fan_out`), como en su 10.
- `fan_in_external` cuenta dependientes de todo el registro; el externo en A, solo los de A. La diferencia, por tramo, es la sensibilidad AA.4 (`data/strata_external_a/`).
- épsilon² se calcula con rangos; en una variable binaria (GitHub) no es comparable con la V de Cramér de ella.
- Dentro de un tramo el rango de Fan-In es angosto, y ρ se achica (restricción de rango).

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Lo de tu compañera se lee en el commit esperado | ok | 8d2c652 (esperado 8d2c652) |
| Los cortes de strata.csv coinciden con su run_metadata.json | ok | 1, 4, 19, 70, 207, 502 |
| Las uniones con x3, x3 con familias y las señales no duplican filas | ok | 402.326 filas |
| Su población (fan_in_external > 0 en population_with_families): por tramo, los n de strata.csv | ok | 402.326 paquetes: 296.427, 73.499, 18.827, 6.830, 3.197, 3.546 |
| Reproduce within_strata_spearman.csv (fan_in_external) | ok | diferencia máxima 1.9e-16; 402.326 paquetes |
| Reproduce between_strata.csv (H, épsilon², V y ρ con tramo) | ok | diferencia máxima 3.4e-13 |
| El H por tabla de este análisis es igual al de scipy en sus datos | ok | diferencia relativa máxima 3.4e-13 |
| Reproduce descriptives.csv (mismas filas, mismos n y celdas vacías, valores) | ok | filas iguales; n iguales; diferencia relativa máxima 2.0e-16 |
| x3 con familias: todo paquete con externo en A ≥ 1 está en su población (fan_in_external > 0) | ok | 0 fuera |
| En P1 con externo en A ≥ 1: está en x3, y solo_familia_o_autor = solo_mismo_autor (vacíos incluidos) | ok | 295.069 paquetes |
| G3: la columna a está contenida en la base | ok |  |
| G3: la columna b está contenida en la a | ok |  |
| G3: la columna c está contenida en la b | ok |  |
| P2: la columna a está contenida en la base | ok |  |
| P2: la columna b está contenida en la a | ok |  |
| P2: la columna c está contenida en la b | ok |  |
| G1: la columna a está contenida en la base | ok |  |
| G1: la columna b está contenida en la a | ok |  |
| G1: la columna c está contenida en la b | ok |  |
| Alineación: cada columna = la anterior − las que salen + las que entran | ok |  |
| Ningún paquete sube de tramo en ninguna columna | ok | 0 suben |
| G1, base → (a): por tramo, los que salen y los que bajan son los de la sensibilidad AA.4 | ok | salen 8.076, bajan 3.549 |
| Muestra: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv) | ok | 2.284 paquetes; 0 recuperados |
| Muestra: todos sus paquetes están en su población | ok | 2.284 |
| Muestra: su fan_in_external es el de population_with_families, y su tramo el que dan sus cortes | ok |  |
| Muestra: su columna familia es scope_size ≥ 2 | ok |  |
| Muestra: externo en A y su tramo, paquete por paquete, iguales a la sensibilidad AA.4 | ok | 2.284 paquetes |
| Muestra: los grupos suman la muestra en cada tramo | ok |  |
| Los gráficos existen | ok | cajas_por_tramo.png, rho_dentro_de_tramos.png, epsilon2_entre_tramos.png |
