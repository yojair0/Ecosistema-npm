# Caracterización de la muestra JTMetrics: Fan-In > 0

Generado: 2026-11-27 16:26:14

- Muestra: 2.312 paquetes en 6 tramos de Fan-In (6 tramos, con pico); población: 680.373 paquetes
- Datos: `data/sample_characterization` y `data/sample_jtmetrics/package_metrics.csv`
- Métricas: 24 métricas de JTMetrics por paquete

## 1. Métricas por tramo

Valores sin ponderar. Las cajas van de Q1 a Q3, la línea es la mediana y los bigotes llegan hasta el dato más lejano dentro de 1,5 veces el rango intercuartílico. Las métricas con valores sobre 100 se grafican en escala logarítmica.

### Volumen

#### Cantidad de archivos

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 6 (2 a 18) | 7 (3 a 21,5) | 6 (2 a 26,2) | 6 (2 a 26) | 5 (2 a 22) | 5 (2 a 25) |
| Promedio (DE) | 59,6 (390) | 40,4 (244) | 47,0 (165) | 50,8 (171) | 88,0 (376) | 109 (592) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Cantidad de archivos](figures/metrics/n_files.png)

#### Líneas de código totales

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 579 (145 a 2.328) | 487 (138 a 1.916) | 620 (161 a 3.078) | 529 (114 a 2.554) | 624 (119 a 3.010) | 767 (181 a 4.002) |
| Promedio (DE) | 7.642 (37.040) | 3.534 (13.235) | 6.306 (27.604) | 8.867 (35.927) | 12.345 (65.917) | 15.545 (61.164) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas de código totales](figures/metrics/loc.png)

#### Líneas por archivo (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 64,5 (31,3 a 159) | 63,2 (25,3 a 140) | 68,7 (29,3 a 159) | 66,4 (28,6 a 137) | 70,3 (33,8 a 172) | 101 (49,9 a 211) |
| Promedio (DE) | 758 (6.535) | 179 (608) | 546 (4.117) | 499 (2.712) | 423 (2.185) | 852 (9.442) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas por archivo (media del paquete)](figures/metrics/loc_file_mean.png)

#### Líneas del archivo más largo

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 192 (69,5 a 658) | 172 (67,5 a 488) | 242 (80,5 a 635) | 188 (67,5 a 577) | 241 (76 a 993) | 342 (113 a 996) |
| Promedio (DE) | 2.157 (10.757) | 993 (3.074) | 2.835 (23.611) | 2.566 (12.351) | 2.479 (9.881) | 4.675 (26.524) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas del archivo más largo](figures/metrics/loc_file_max.png)

#### Cantidad de funciones

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 10 (1 a 52) | 11 (2 a 46) | 12 (2 a 64) | 9 (2 a 58,5) | 14 (2 a 75,8) | 15 (4 a 76) |
| Promedio (DE) | 177 (808) | 82,2 (286) | 144 (696) | 182 (742) | 235 (1.231) | 230 (888) |
| % en 0 | 18,0 % | 16,3 % | 13,1 % | 15,0 % | 9,3 % | 7,4 % |

![Cantidad de funciones](figures/metrics/n_functions.png)

#### Cantidad de clases

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 3,25) | 0 (0 a 3) | 0 (0 a 3,25) | 0 (0 a 3,75) | 0 (0 a 3) | 0 (0 a 3) |
| Promedio (DE) | 14,9 (121) | 9,60 (31,4) | 13,8 (50,0) | 14,8 (49,9) | 25,7 (114) | 24,8 (108) |
| % en 0 | 58,2 % | 59,4 % | 57,1 % | 62,4 % | 63,7 % | 62,5 % |

![Cantidad de clases](figures/metrics/n_classes.png)

#### Largo de las funciones (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 12,5 (6 a 18,2) | 10,6 (6 a 16,7) | 11,4 (6,34 a 18,0) | 13,3 (8 a 20,5) | 12,7 (9 a 19,4) | 13,8 (8,80 a 21,0) |
| Promedio (DE) | 18,1 (53,2) | 16,5 (61,7) | 15,1 (22,5) | 20,8 (69,8) | 15,8 (11,7) | 17,3 (15,7) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de las funciones (media del paquete)](figures/metrics/func_length_mean.png)

#### Largo de las funciones (mediana del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 7 (3 a 11) | 7 (4 a 10,5) | 7 (4 a 11) | 8 (5 a 12) | 9 (5 a 12,1) | 8 (5 a 12) |
| Promedio (DE) | 11,1 (33,4) | 11,8 (61,4) | 9,96 (20,9) | 15,1 (69,8) | 10,2 (8,64) | 10,4 (12,4) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de las funciones (mediana del paquete)](figures/metrics/func_length_median.png)

#### Largo de la función más larga

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 40 (15 a 124) | 36,5 (15 a 85,8) | 42,5 (14,8 a 105) | 47 (19 a 118) | 50,5 (21 a 122) | 60 (21 a 154) |
| Promedio (DE) | 187 (960) | 124 (468) | 161 (905) | 145 (392) | 134 (233) | 257 (1.248) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de la función más larga](figures/metrics/func_length_max.png)

#### Parámetros por función (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 1,46 (1 a 1,82) | 1,41 (1 a 1,83) | 1,33 (1 a 1,69) | 1,44 (1,06 a 1,77) | 1,42 (1 a 1,80) | 1,50 (1,11 a 1,79) |
| Promedio (DE) | 1,48 (0,61) | 1,48 (0,67) | 1,40 (0,57) | 1,49 (0,66) | 1,49 (0,72) | 1,51 (0,63) |
| % en 0 | 2,4 % | 2,4 % | 2,3 % | 2,4 % | 1,2 % | 1,5 % |

![Parámetros por función (media del paquete)](figures/metrics/params_mean.png)

### Acoplamiento entre archivos

#### Importaciones internas por archivo

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0,27 (0 a 0,73) | 0,28 (0 a 0,72) | 0,33 (0 a 0,80) | 0,40 (0 a 0,71) | 0,25 (0 a 0,80) | 0,33 (0 a 1,00) |
| Promedio (DE) | 0,47 (0,64) | 0,46 (0,56) | 0,52 (0,67) | 0,50 (0,62) | 0,52 (0,74) | 0,61 (0,74) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![Importaciones internas por archivo](figures/metrics/edges_per_file.png)

#### % de archivos conectados

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 37,5 (0 a 75) | 40 (0 a 67,5) | 44,6 (0 a 76,5) | 48,2 (0 a 76,9) | 33,3 (0 a 80) | 47,3 (0 a 85,7) |
| Promedio (DE) | 39,6 (38,9) | 38,3 (36,5) | 41,8 (38,8) | 43,1 (38,6) | 39,6 (40,4) | 44,2 (40,7) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![% de archivos conectados](figures/metrics/coupled_files_pct.png)

#### Grupos de archivos desconectados

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 3 (2 a 10) | 4 (2 a 12) | 4 (2 a 11) | 3 (1 a 10,8) | 3 (1 a 10) | 3 (1 a 7) |
| Promedio (DE) | 27,4 (198) | 18,5 (97,0) | 18,5 (66,7) | 21,4 (82,7) | 32,8 (211) | 42,2 (277) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Grupos de archivos desconectados](figures/metrics/components.png)

#### % de archivos en ciclos de importación

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) |
| Promedio (DE) | 1,12 (6,51) | 0,54 (3,14) | 1,09 (4,91) | 0,41 (2,16) | 0,62 (3,61) | 0,73 (4,18) |
| % en 0 | 93,2 % | 94,5 % | 91,9 % | 93,8 % | 94,0 % | 92,6 % |

![% de archivos en ciclos de importación](figures/metrics/cyclic_files_pct.png)

#### Densidad de importaciones

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 343 | 354 | 345 | 333 | 302 | 311 |
| Mediana (Q1 a Q3) | 0,02 (0 a 0,07) | 0,02 (0 a 0,07) | 0,02 (0 a 0,07) | 0,02 (0 a 0,08) | 0,01 (0 a 0,06) | 0,02 (0 a 0,08) |
| Promedio (DE) | 0,07 (0,13) | 0,06 (0,10) | 0,06 (0,11) | 0,08 (0,14) | 0,07 (0,13) | 0,07 (0,11) |
| % en 0 | 33,5 % | 32,2 % | 30,4 % | 28,2 % | 32,8 % | 29,6 % |

![Densidad de importaciones](figures/metrics/density.png)

### Inestabilidad

#### Inestabilidad media

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 238 | 248 | 249 | 246 | 206 | 219 |
| Mediana (Q1 a Q3) | 0,50 (0,49 a 0,61) | 0,50 (0,47 a 0,62) | 0,50 (0,47 a 0,62) | 0,50 (0,47 a 0,66) | 0,50 (0,43 a 0,65) | 0,50 (0,44 a 0,60) |
| Promedio (DE) | 0,54 (0,16) | 0,55 (0,15) | 0,54 (0,16) | 0,55 (0,17) | 0,53 (0,17) | 0,52 (0,14) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Inestabilidad media](figures/metrics/instability_mean.png)

### Centralidad

#### Centralidad de los archivos (mediana del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 0,06) | 0 (0 a 0,05) | 0 (0 a 0,04) | 0,00 (0 a 0,05) | 0 (0 a 0,03) | 0 (0 a 0,05) |
| Promedio (DE) | 0,06 (0,12) | 0,05 (0,11) | 0,05 (0,11) | 0,06 (0,13) | 0,05 (0,11) | 0,05 (0,10) |
| % en 0 | 53,2 % | 54,1 % | 50,8 % | 49,5 % | 55,7 % | 50,7 % |

![Centralidad de los archivos (mediana del paquete)](figures/metrics/centrality_median.png)

### Funciones y clases (secundarias)

#### Llamadas recibidas por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 0,03 (0 a 0,28) | 0,04 (0 a 0,29) | 0,07 (0 a 0,31) | 0,05 (0 a 0,31) | 0,08 (0 a 0,37) | 0,09 (0 a 0,33) |
| Promedio (DE) | 0,22 (0,41) | 0,22 (0,44) | 0,23 (0,42) | 0,23 (0,40) | 0,25 (0,39) | 0,23 (0,33) |
| % en 0 | 45,1 % | 44,3 % | 42,4 % | 42,7 % | 37,3 % | 37,6 % |

![Llamadas recibidas por función (media)](figures/metrics/func_fan_in_mean.png)

#### Llamadas hechas por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 0,25 (0,04 a 0,50) | 0,25 (0,08 a 0,50) | 0,30 (0,08 a 0,50) | 0,33 (0,11 a 0,56) | 0,28 (0,07 a 0,50) | 0,30 (0,12 a 0,50) |
| Promedio (DE) | 0,37 (0,44) | 0,38 (0,47) | 0,39 (0,45) | 0,40 (0,42) | 0,38 (0,41) | 0,38 (0,35) |
| % en 0 | 14,0 % | 12,3 % | 13,4 % | 11,3 % | 13,3 % | 8,3 % |

![Llamadas hechas por función (media)](figures/metrics/func_fan_out_mean.png)

#### Puntaje de dependencia por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 0,33 (0,06 a 0,83) | 0,33 (0,10 a 0,85) | 0,40 (0,09 a 0,79) | 0,41 (0,14 a 0,92) | 0,40 (0,10 a 0,95) | 0,42 (0,16 a 0,86) |
| Promedio (DE) | 0,59 (0,83) | 0,60 (0,89) | 0,62 (0,85) | 0,63 (0,79) | 0,63 (0,77) | 0,61 (0,64) |
| % en 0 | 14,0 % | 12,3 % | 13,4 % | 11,3 % | 13,3 % | 8,3 % |

![Puntaje de dependencia por función (media)](figures/metrics/func_dep_score_mean.png)

#### % de funciones conectadas

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 334 | 344 | 328 | 332 | 338 |
| Mediana (Q1 a Q3) | 25 (4,44 a 45,8) | 25 (6,97 a 49,7) | 26,5 (8,28 a 50) | 28,5 (11,1 a 50) | 25,7 (6,67 a 50) | 25,3 (11,2 a 50) |
| Promedio (DE) | 30,6 (29,0) | 31,3 (28,3) | 31,7 (27,8) | 33,5 (28,5) | 32,8 (29,8) | 32,8 (27,9) |
| % en 0 | 14,0 % | 12,3 % | 13,4 % | 11,3 % | 13,3 % | 8,3 % |

![% de funciones conectadas](figures/metrics/func_coupled_pct.png)

#### Llamadas recibidas por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 170 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0,04) | 0 (0 a 0,10) | 0 (0 a 0,19) | 0 (0 a 0,20) |
| Promedio (DE) | 0,14 (0,35) | 0,30 (1,25) | 0,29 (0,87) | 0,23 (0,62) | 0,22 (0,62) | 0,39 (1,06) |
| % en 0 | 77,2 % | 75,9 % | 71,8 % | 66,9 % | 63,2 % | 65,0 % |

![Llamadas recibidas por clase (media)](figures/metrics/class_fan_in_mean.png)

#### Llamadas hechas por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 170 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0,07) | 0 (0 a 0,11) | 0 (0 a 0,20) | 0 (0 a 0,31) |
| Promedio (DE) | 0,15 (0,36) | 0,30 (1,25) | 0,30 (0,87) | 0,23 (0,62) | 0,24 (0,65) | 0,41 (1,06) |
| % en 0 | 76,0 % | 75,3 % | 70,6 % | 66,9 % | 62,4 % | 61,3 % |

![Llamadas hechas por clase (media)](figures/metrics/class_fan_out_mean.png)

#### Puntaje de dependencia por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 170 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0,13) | 0 (0 a 0,23) | 0 (0 a 0,40) | 0 (0 a 0,50) |
| Promedio (DE) | 0,29 (0,70) | 0,60 (2,50) | 0,59 (1,73) | 0,45 (1,22) | 0,46 (1,27) | 0,79 (2,12) |
| % en 0 | 76,0 % | 75,3 % | 70,6 % | 66,9 % | 62,4 % | 61,3 % |

![Puntaje de dependencia por clase (media)](figures/metrics/class_dep_score_mean.png)

## 2. Paquete típico de cada tramo

Medianas y porcentajes de cada tramo, sin ponderar.

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| Archivos (mediana) | 6 | 7 | 6 | 6 | 5 | 5 |
| Líneas de código (mediana) | 579 | 487 | 620 | 529 | 624 | 767 |
| Líneas por archivo (mediana) | 64,5 | 63,2 | 68,7 | 66,4 | 70,3 | 101 |
| Con funciones (%) | 82,0 % | 83,7 % | 86,9 % | 85,0 % | 90,7 % | 92,6 % |
| Funciones (mediana) | 10 | 11 | 12 | 9 | 14 | 15 |
| Largo de las funciones en líneas (mediana) | 7 | 7 | 7 | 8 | 9 | 8 |
| Parámetros por función (mediana) | 1,46 | 1,41 | 1,33 | 1,44 | 1,42 | 1,50 |
| Usa clases (%) | 41,8 % | 40,6 % | 42,9 % | 37,6 % | 36,3 % | 37,5 % |
| Con importaciones internas (%) | 57,0 % | 60,2 % | 60,6 % | 61,9 % | 55,5 % | 60,0 % |
| Importaciones internas por archivo (mediana) | 0,27 | 0,28 | 0,33 | 0,40 | 0,25 | 0,33 |
| Con ciclos de importación (%) | 6,8 % | 5,5 % | 8,1 % | 6,2 % | 6,0 % | 7,4 % |
| Inestabilidad media (mediana) | 0,50 | 0,50 | 0,50 | 0,50 | 0,50 | 0,50 |
| Centralidad de los archivos (mediana) | 0 | 0 | 0 | 0,00 | 0 | 0 |
| Un solo archivo (%) | 14,2 % | 11,3 % | 12,9 % | 13,7 % | 17,5 % | 14,8 % |
| 35 líneas o menos (%) | 10,0 % | 8,5 % | 8,6 % | 13,0 % | 10,9 % | 7,1 % |
| 1 función o menos (%) | 27,2 % | 22,1 % | 21,2 % | 23,3 % | 18,9 % | 15,6 % |

**T1 (Fan-In 1 a 3, 400 paquetes).** El paquete típico tiene 6 archivos y 579 líneas de código, con 64,5 líneas por archivo. El 82,0 % tiene funciones; la mediana es de 10 funciones, y sus funciones miden 7 líneas. El 41,8 % usa clases, el 57,0 % tiene importaciones internas y el 6,8 % tiene ciclos de importación. El 14,2 % tiene un solo archivo, el 10,0 % tiene 35 líneas o menos y el 27,2 % tiene 1 función o menos.

**T2 (Fan-In 4 a 12, 399 paquetes).** El paquete típico tiene 7 archivos y 487 líneas de código, con 63,2 líneas por archivo. El 83,7 % tiene funciones; la mediana es de 11 funciones, y sus funciones miden 7 líneas. El 40,6 % usa clases, el 60,2 % tiene importaciones internas y el 5,5 % tiene ciclos de importación. El 11,3 % tiene un solo archivo, el 8,5 % tiene 35 líneas o menos y el 22,1 % tiene 1 función o menos.

**T3 (Fan-In 13 a 49, 396 paquetes).** El paquete típico tiene 6 archivos y 620 líneas de código, con 68,7 líneas por archivo. El 86,9 % tiene funciones; la mediana es de 12 funciones, y sus funciones miden 7 líneas. El 42,9 % usa clases, el 60,6 % tiene importaciones internas y el 8,1 % tiene ciclos de importación. El 12,9 % tiene un solo archivo, el 8,6 % tiene 35 líneas o menos y el 21,2 % tiene 1 función o menos.

**T4 (Fan-In 50 a 163, 386 paquetes).** El paquete típico tiene 6 archivos y 529 líneas de código, con 66,4 líneas por archivo. El 85,0 % tiene funciones; la mediana es de 9 funciones, y sus funciones miden 8 líneas. El 37,6 % usa clases, el 61,9 % tiene importaciones internas y el 6,2 % tiene ciclos de importación. El 13,7 % tiene un solo archivo, el 13,0 % tiene 35 líneas o menos y el 23,3 % tiene 1 función o menos.

**T5 (Fan-In 164 a 453, 366 paquetes).** El paquete típico tiene 5 archivos y 624 líneas de código, con 70,3 líneas por archivo. El 90,7 % tiene funciones; la mediana es de 14 funciones, y sus funciones miden 9 líneas. El 36,3 % usa clases, el 55,5 % tiene importaciones internas y el 6,0 % tiene ciclos de importación. El 17,5 % tiene un solo archivo, el 10,9 % tiene 35 líneas o menos y el 18,9 % tiene 1 función o menos.

**T6 (Fan-In 454 o más, 365 paquetes).** El paquete típico tiene 5 archivos y 767 líneas de código, con 101 líneas por archivo. El 92,6 % tiene funciones; la mediana es de 15 funciones, y sus funciones miden 8 líneas. El 37,5 % usa clases, el 60,0 % tiene importaciones internas y el 7,4 % tiene ciclos de importación. El 14,8 % tiene un solo archivo, el 7,1 % tiene 35 líneas o menos y el 15,6 % tiene 1 función o menos.

## 3. Paquete típico de la muestra

Solo se usan las métricas y condiciones que no cambian entre tramos. Una métrica no cambia si la prueba de Kruskal-Wallis entre los 6 tramos no es significativa (α = 0,05) después de la corrección de Bonferroni por las 24 métricas. Para las condiciones se usa chi-cuadrado, corregido por las 7 condiciones. Como referencia se muestra ε² (parte de la variación que explica el tramo, de 0 a 1) y la V de Cramér.

Los valores están ponderados por el peso de cada tramo en la población (N_h / n_h), que es el estimador estándar en un muestreo estratificado (Cochran, 1977, cap. 5); las medianas y cuartiles se calculan con la distribución ponderada (Francisco y Fuller, 1991).

No cambian entre tramos 19 de 24 métricas y 5 de 7 condiciones.

### Descripción

El paquete típico de la muestra:

- Cantidad de archivos: 6 (Q1 a Q3: 2 a 20)
- Líneas de código totales: 563 (Q1 a Q3: 142 a 2.227)
- Cantidad de funciones: 10 (Q1 a Q3: 1 a 52)
- Parámetros por función (media del paquete): 1,44 (Q1 a Q3: 1 a 1,82)
- Usa clases: 41,5 % de los paquetes
- Con importaciones internas: 57,8 % de los paquetes
- Importaciones internas por archivo: 0,27 (Q1 a Q3: 0 a 0,73)
- Con ciclos de importación: 6,6 % de los paquetes
- Inestabilidad media: 0,50 (Q1 a Q3: 0,48 a 0,61)
- Centralidad de los archivos (mediana del paquete): 0 (Q1 a Q3: 0 a 0,05)
- Un solo archivo: 13,7 % de los paquetes
- 35 líneas o menos: 9,7 % de los paquetes

### Métricas que no cambian entre tramos

| Métrica | Mediana | Q1 a Q3 | Promedio (DE) | ε² |
|---|---|---|---|---|
| Cantidad de archivos | 6 | 2 a 20 | 56,2 (360) | 0,002 |
| Líneas de código totales | 563 | 142 a 2.227 | 7.007 (34.336) | 0,005 |
| Cantidad de funciones | 10 | 1 a 52 | 161 (746) | 0,007 |
| Cantidad de clases | 0 | 0 a 3 | 14,1 (108) | 0,001 |
| Parámetros por función (media del paquete) | 1,44 | 1 a 1,82 | 1,48 (0,62) | 0,003 |
| Importaciones internas por archivo | 0,27 | 0 a 0,73 | 0,47 (0,63) | 0,003 |
| % de archivos conectados | 37,9 | 0 a 75 | 39,6 (38,5) | 0,003 |
| Grupos de archivos desconectados | 3 | 2 a 10 | 25,5 (180) | 0,006 |
| % de archivos en ciclos de importación | 0 | 0 a 0 | 1,01 (5,93) | 0,001 |
| Densidad de importaciones | 0,02 | 0 a 0,07 | 0,07 (0,12) | 0,002 |
| Inestabilidad media | 0,50 | 0,48 a 0,61 | 0,54 (0,16) | 0,003 |
| Centralidad de los archivos (mediana del paquete) | 0 | 0 a 0,05 | 0,05 (0,12) | 0,002 |
| Llamadas recibidas por función (media) | 0,03 | 0 a 0,29 | 0,22 (0,42) | 0,004 |
| Llamadas hechas por función (media) | 0,26 | 0,06 a 0,50 | 0,38 (0,45) | 0,002 |
| Puntaje de dependencia por función (media) | 0,33 | 0,07 a 0,84 | 0,60 (0,83) | 0,003 |
| % de funciones conectadas | 25 | 5,68 a 47,4 | 30,8 (28,8) | 0,002 |
| Llamadas recibidas por clase (media) | 0 | 0 a 0 | 0,18 (0,63) | 0,012 |
| Llamadas hechas por clase (media) | 0 | 0 a 0 | 0,18 (0,63) | 0,014 |
| Puntaje de dependencia por clase (media) | 0 | 0 a 0 | 0,36 (1,26) | 0,014 |

### Condiciones que no cambian entre tramos

| Condición | % de paquetes | V de Cramér |
|---|---|---|
| Un solo archivo | 13,7 % | 0,054 |
| Con importaciones internas | 57,8 % | 0,045 |
| Usa clases | 41,5 % | 0,050 |
| Con ciclos de importación | 6,6 % | 0,035 |
| 35 líneas o menos | 9,7 % | 0,063 |

## 4. Paquetes triviales y micropaquetes

| Definición | Fuente | Criterio original | Cómo se aplicó | Reportado en el paper |
|---|---|---|---|---|
| Paquete trivial | Abdalkareem et al. (2017) | ≤ 35 líneas de código y complejidad ciclomática ≤ 10 | 35 líneas o menos; JTMetrics no mide complejidad ciclomática | 16,8 % de los paquetes de la red de dependencias (Chowdhury et al., 2022) |
| Micropaquete | Kula et al. (2017) | ≤ 1 función en el archivo de entrada del paquete | 1 función o menos; se cuentan las funciones de todo el paquete, sin identificar el archivo de entrada | Hasta 47 % de los paquetes analizados (Kula et al., 2017) |

| Condición | Total (ponderado) | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|---|
| 35 líneas o menos | 9,7 % | 10,0 % | 8,5 % | 8,6 % | 13,0 % | 10,9 % | 7,1 % |
| 1 función o menos | 25,9 % | 27,2 % | 22,1 % | 21,2 % | 23,3 % | 18,9 % | 15,6 % |

Umbrales usados: 35 líneas y 1 función.

![Definiciones](figures/definitions.png)

## Referencias

- Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial packages? An empirical case study on npm. ESEC/FSE 2017.
- Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.
- Cochran, W. G. (1977). Sampling Techniques (3rd ed.), cap. 5. Wiley.
- Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. The Annals of Statistics, 19(1), 454-469.
- Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study of the npm JavaScript ecosystem. arXiv:1709.04638.
