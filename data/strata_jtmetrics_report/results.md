# Caracterización de la muestra JTMetrics

Generado: 2026-11-24 12:59:01

- Muestra: 2.312 paquetes en 6 tramos de Fan-In (6 tramos, con pico); población: 680.373 paquetes
- Datos: `data/strata_jtmetrics_characterization` y `data/strata_jtmetrics_sample/package_metrics.csv`
- Métricas: 32 métricas de JTMetrics por paquete

## 1. Métricas por tramo

Valores sin ponderar. Las cajas van de Q1 a Q3, la línea es la mediana y los bigotes llegan hasta el dato más lejano dentro de 1,5 veces el rango intercuartílico. Las métricas con valores sobre 100 se grafican en escala logarítmica.

### Volumen

#### Cantidad de archivos

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 6 (2 a 18,2) | 7 (3 a 21,5) | 6 (2 a 26,2) | 6 (2 a 26) | 5 (2 a 22) | 5 (2 a 25) |
| Promedio (DE) | 59,8 (390) | 40,5 (244) | 47,2 (165) | 50,9 (171) | 88,3 (376) | 109 (592) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Cantidad de archivos](figures/section_1/n_files.png)

#### Líneas de código totales

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 579 (145 a 2.328) | 487 (138 a 1.916) | 620 (161 a 3.078) | 529 (114 a 2.554) | 624 (119 a 3.010) | 767 (181 a 4.002) |
| Promedio (DE) | 7.643 (37.040) | 3.548 (13.251) | 6.369 (27.653) | 8.968 (36.112) | 12.348 (65.919) | 15.549 (61.182) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas de código totales](figures/section_1/loc.png)

#### Líneas por archivo (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 63,9 (31,3 a 157) | 60,5 (25,2 a 139) | 68,4 (29,0 a 154) | 66,1 (28,6 a 135) | 69,3 (33,8 a 170) | 100 (49,9 a 211) |
| Promedio (DE) | 664 (5.165) | 166 (510) | 524 (4.099) | 488 (2.666) | 406 (2.176) | 840 (9.436) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas por archivo (media del paquete)](figures/section_1/loc_file_mean.png)

#### Líneas del archivo más largo

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 192 (69,5 a 658) | 172 (67,5 a 488) | 242 (80,5 a 635) | 188 (67,5 a 577) | 241 (76 a 993) | 342 (113 a 996) |
| Promedio (DE) | 2.157 (10.757) | 993 (3.074) | 2.870 (23.628) | 2.578 (12.351) | 2.479 (9.881) | 4.675 (26.524) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Líneas del archivo más largo](figures/section_1/loc_file_max.png)

#### Cantidad de funciones

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 11 (1 a 57,5) | 11 (2 a 47) | 12,5 (2 a 66,5) | 11 (2 a 60) | 15 (3 a 83,8) | 15 (4 a 92) |
| Promedio (DE) | 187 (856) | 90,9 (308) | 155 (711) | 206 (887) | 266 (1.297) | 256 (1.015) |
| % en 0 | 18,0 % | 15,8 % | 12,6 % | 15,0 % | 9,0 % | 7,4 % |

![Cantidad de funciones](figures/section_1/n_functions.png)

#### Cantidad de clases

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 3,25) | 0 (0 a 3,50) | 0 (0 a 3,25) | 0 (0 a 3,75) | 0 (0 a 3) | 0 (0 a 3) |
| Promedio (DE) | 14,9 (121) | 9,62 (31,4) | 13,9 (50,2) | 15,0 (50,8) | 25,7 (114) | 25,4 (111) |
| % en 0 | 58,2 % | 59,4 % | 56,6 % | 62,4 % | 63,7 % | 62,5 % |

![Cantidad de clases](figures/section_1/n_classes.png)

#### Cantidad de métodos

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 8,25) | 0 (0 a 7) | 0 (0 a 12) | 0 (0 a 8) | 0 (0 a 9) | 0 (0 a 13) |
| Promedio (DE) | 46,0 (227) | 28,6 (103) | 58,1 (255) | 59,8 (308) | 129 (1.134) | 99,9 (469) |
| % en 0 | 64,0 % | 66,2 % | 61,4 % | 67,1 % | 69,1 % | 67,4 % |

![Cantidad de métodos](figures/section_1/n_methods.png)

#### Largo de las funciones (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 12 (5,76 a 17,7) | 10,4 (5,60 a 16,4) | 10,4 (5,76 a 17,3) | 12,6 (7,74 a 19,9) | 12,5 (8,50 a 18,9) | 13,6 (8,34 a 20,7) |
| Promedio (DE) | 17,7 (53,2) | 16,2 (61,5) | 14,4 (22,1) | 20,2 (69,8) | 15,1 (10,8) | 16,8 (15,6) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de las funciones (media del paquete)](figures/section_1/func_length_mean.png)

#### Largo de las funciones (mediana del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 7 (3 a 11) | 7 (3 a 10,1) | 7 (3 a 10,9) | 8 (4 a 11) | 7,50 (4 a 12) | 7,50 (5 a 11,5) |
| Promedio (DE) | 10,8 (33,5) | 11,5 (61,3) | 9,41 (20,8) | 14,5 (69,8) | 9,66 (8,81) | 10,0 (12,4) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de las funciones (mediana del paquete)](figures/section_1/func_length_median.png)

#### Largo de la función más larga

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 40 (15 a 124) | 36 (15 a 85,2) | 42 (14 a 105) | 47 (19 a 118) | 50 (21 a 120) | 60 (21 a 154) |
| Promedio (DE) | 187 (960) | 123 (467) | 160 (902) | 145 (392) | 134 (233) | 257 (1.248) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Largo de la función más larga](figures/section_1/func_length_max.png)

#### Parámetros por función (media del paquete)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 1,48 (1,02 a 1,80) | 1,42 (1 a 1,84) | 1,34 (1 a 1,70) | 1,44 (1,03 a 1,75) | 1,43 (1 a 1,81) | 1,50 (1,11 a 1,79) |
| Promedio (DE) | 1,49 (0,61) | 1,49 (0,67) | 1,40 (0,56) | 1,48 (0,66) | 1,50 (0,71) | 1,51 (0,63) |
| % en 0 | 2,4 % | 2,4 % | 2,3 % | 2,4 % | 1,2 % | 1,5 % |

![Parámetros por función (media del paquete)](figures/section_1/params_mean.png)

#### Parámetros de la función con más parámetros

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 3 (2 a 5) | 3 (2 a 4) | 3 (2 a 4) | 3 (2 a 5) | 3 (2 a 5) | 3 (2 a 5) |
| Promedio (DE) | 4,10 (4,64) | 3,51 (2,29) | 3,58 (2,63) | 3,91 (2,96) | 4,03 (3,27) | 3,97 (2,78) |
| % en 0 | 2,4 % | 2,4 % | 2,3 % | 2,4 % | 1,2 % | 1,5 % |

![Parámetros de la función con más parámetros](figures/section_1/params_max.png)

### Acoplamiento entre archivos

#### Importaciones internas totales

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 1 (0 a 10,2) | 2 (0 a 13,5) | 2 (0 a 19) | 2 (0 a 15) | 1 (0 a 15) | 2 (0 a 22) |
| Promedio (DE) | 62,1 (396) | 38,1 (255) | 63,4 (286) | 56,1 (214) | 153 (835) | 146 (775) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![Importaciones internas totales](figures/section_1/file_edges.png)

#### Importaciones internas por archivo

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0,26 (0 a 0,73) | 0,27 (0 a 0,72) | 0,33 (0 a 0,80) | 0,40 (0 a 0,71) | 0,25 (0 a 0,80) | 0,33 (0 a 1,00) |
| Promedio (DE) | 0,47 (0,64) | 0,45 (0,55) | 0,52 (0,67) | 0,50 (0,62) | 0,52 (0,74) | 0,60 (0,73) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![Importaciones internas por archivo](figures/section_1/edges_per_file.png)

#### Densidad de importaciones

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 345 | 355 | 347 | 333 | 306 | 311 |
| Mediana (Q1 a Q3) | 0,02 (0 a 0,07) | 0,02 (0 a 0,07) | 0,02 (0 a 0,07) | 0,02 (0 a 0,08) | 0,01 (0 a 0,06) | 0,02 (0 a 0,08) |
| Promedio (DE) | 0,07 (0,13) | 0,06 (0,10) | 0,06 (0,11) | 0,08 (0,14) | 0,07 (0,13) | 0,07 (0,11) |
| % en 0 | 33,9 % | 32,4 % | 30,8 % | 28,2 % | 33,7 % | 29,6 % |

![Densidad de importaciones](figures/section_1/density.png)

#### % de archivos conectados

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 36,7 (0 a 75) | 40 (0 a 67,5) | 45,6 (0 a 75,2) | 47,6 (0 a 76,7) | 32,9 (0 a 79,7) | 47,3 (0 a 85,7) |
| Promedio (DE) | 39,4 (38,9) | 38,2 (36,4) | 41,6 (38,5) | 42,9 (38,5) | 39,4 (40,3) | 44,0 (40,5) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![% de archivos conectados](figures/section_1/coupled_files_pct.png)

#### Importaciones recibidas por el archivo más importado

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 1 (0 a 3) | 1 (0 a 4) | 1 (0 a 4) | 1 (0 a 4) | 1 (0 a 4) | 1 (0 a 4) |
| Promedio (DE) | 7,70 (56,5) | 5,31 (29,3) | 7,43 (29,3) | 10,3 (55,6) | 15,1 (73,8) | 19,6 (127) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![Importaciones recibidas por el archivo más importado](figures/section_1/max_fan_in.png)

#### Importaciones hechas por el archivo que más importa

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 1 (0 a 3) | 1 (0 a 4) | 1 (0 a 4,25) | 1 (0 a 4) | 1 (0 a 3,75) | 1 (0 a 5) |
| Promedio (DE) | 16,2 (184) | 3,58 (9,17) | 5,93 (16,8) | 5,79 (25,0) | 11,5 (58,6) | 13,9 (90,6) |
| % en 0 | 43,0 % | 39,8 % | 39,4 % | 38,1 % | 44,5 % | 40,0 % |

![Importaciones hechas por el archivo que más importa](figures/section_1/max_fan_out.png)

#### Grupos de archivos desconectados

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 3 (2 a 10) | 4 (2 a 12) | 4 (2 a 11) | 3 (1 a 11) | 3 (1 a 10,8) | 3 (2 a 7) |
| Promedio (DE) | 27,6 (198) | 18,6 (97,1) | 18,6 (66,7) | 21,5 (82,9) | 33,1 (211) | 42,4 (277) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Grupos de archivos desconectados](figures/section_1/components.png)

#### % de archivos en el grupo más grande

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 50 (33,3 a 90,9) | 50 (30,8 a 78,1) | 50 (31,2 a 82,8) | 50 (33,3 a 100) | 50 (33,3 a 100) | 51,0 (37,5 a 99,5) |
| Promedio (DE) | 56,1 (31,8) | 52,9 (30,3) | 55,1 (30,5) | 58,1 (31,1) | 59,4 (32,6) | 62,6 (29,9) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![% de archivos en el grupo más grande](figures/section_1/largest_component_pct.png)

#### % de archivos en ciclos de importación

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0) |
| Promedio (DE) | 1,12 (6,51) | 0,54 (3,13) | 1,09 (4,91) | 0,41 (2,16) | 0,62 (3,61) | 0,73 (4,18) |
| % en 0 | 93,2 % | 94,5 % | 91,9 % | 93,8 % | 94,0 % | 92,6 % |

![% de archivos en ciclos de importación](figures/section_1/cyclic_files_pct.png)

### Inestabilidad

#### Inestabilidad media

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 238 | 248 | 249 | 246 | 206 | 219 |
| Mediana (Q1 a Q3) | 0,50 (0,49 a 0,61) | 0,50 (0,46 a 0,62) | 0,50 (0,45 a 0,62) | 0,50 (0,47 a 0,66) | 0,50 (0,43 a 0,65) | 0,50 (0,43 a 0,60) |
| Promedio (DE) | 0,54 (0,16) | 0,54 (0,15) | 0,54 (0,16) | 0,55 (0,17) | 0,53 (0,17) | 0,52 (0,14) |
| % en 0 | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % |

![Inestabilidad media](figures/section_1/instability_mean.png)

#### % de archivos estables

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 238 | 248 | 249 | 246 | 206 | 219 |
| Mediana (Q1 a Q3) | 33,3 (22,2 a 50) | 33,3 (25 a 50) | 33,3 (23,3 a 50) | 33,3 (20 a 50) | 33,3 (20,9 a 50) | 33,3 (20,0 a 50) |
| Promedio (DE) | 34,9 (19,3) | 34,8 (16,2) | 35,2 (18,6) | 35,4 (19,8) | 35,5 (19,5) | 35,2 (18,5) |
| % en 0 | 7,1 % | 4,8 % | 5,2 % | 4,5 % | 1,5 % | 1,4 % |

![% de archivos estables](figures/section_1/stable_pct.png)

#### % de archivos inestables

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 238 | 248 | 249 | 246 | 206 | 219 |
| Mediana (Q1 a Q3) | 44,1 (29,4 a 50) | 43,8 (30,2 a 50) | 42,1 (28,6 a 50) | 48,9 (27,3 a 56,4) | 40 (25 a 50) | 39,1 (21,1 a 50) |
| Promedio (DE) | 42,3 (21,0) | 42,9 (20,5) | 41,7 (20,4) | 43,8 (22,6) | 40,1 (22,4) | 36,8 (20,2) |
| % en 0 | 0,4 % | 0,0 % | 0,8 % | 0,0 % | 1,0 % | 0,9 % |

![% de archivos inestables](figures/section_1/unstable_pct.png)

### Centralidad

#### Centralidad del archivo más central

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 400 | 399 | 396 | 386 | 366 | 365 |
| Mediana (Q1 a Q3) | 0,08 (0 a 0,21) | 0,08 (0 a 0,18) | 0,08 (0 a 0,20) | 0,08 (0 a 0,21) | 0,06 (0 a 0,19) | 0,09 (0 a 0,24) |
| Promedio (DE) | 0,13 (0,16) | 0,12 (0,15) | 0,12 (0,15) | 0,14 (0,16) | 0,13 (0,16) | 0,14 (0,16) |
| % en 0 | 40,5 % | 37,8 % | 37,1 % | 36,3 % | 43,7 % | 40,0 % |

![Centralidad del archivo más central](figures/section_1/centrality_max.png)

### Funciones y clases (secundarias)

#### Llamadas recibidas por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 0,04 (0 a 0,28) | 0,04 (0 a 0,31) | 0,07 (0 a 0,31) | 0,06 (0 a 0,31) | 0,09 (0 a 0,36) | 0,11 (0 a 0,31) |
| Promedio (DE) | 0,22 (0,41) | 0,22 (0,44) | 0,24 (0,47) | 0,23 (0,40) | 0,25 (0,40) | 0,23 (0,33) |
| % en 0 | 43,9 % | 44,0 % | 41,9 % | 40,9 % | 35,7 % | 36,4 % |

![Llamadas recibidas por función (media)](figures/section_1/func_fan_in_mean.png)

#### Llamadas hechas por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 0,25 (0,05 a 0,50) | 0,26 (0,08 a 0,50) | 0,30 (0,07 a 0,50) | 0,32 (0,11 a 0,55) | 0,29 (0,08 a 0,50) | 0,30 (0,12 a 0,50) |
| Promedio (DE) | 0,37 (0,44) | 0,38 (0,47) | 0,40 (0,49) | 0,40 (0,42) | 0,39 (0,41) | 0,38 (0,35) |
| % en 0 | 13,7 % | 12,2 % | 13,6 % | 11,3 % | 12,9 % | 8,3 % |

![Llamadas hechas por función (media)](figures/section_1/func_fan_out_mean.png)

#### Puntaje de dependencia por función (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 0,33 (0,07 a 0,83) | 0,33 (0,10 a 0,82) | 0,40 (0,08 a 0,79) | 0,41 (0,14 a 0,91) | 0,42 (0,12 a 0,95) | 0,42 (0,17 a 0,86) |
| Promedio (DE) | 0,59 (0,82) | 0,60 (0,88) | 0,64 (0,94) | 0,63 (0,79) | 0,64 (0,78) | 0,61 (0,64) |
| % en 0 | 13,7 % | 12,2 % | 13,6 % | 11,3 % | 12,9 % | 8,3 % |

![Puntaje de dependencia por función (media)](figures/section_1/func_dep_score_mean.png)

#### % de funciones conectadas

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 328 | 336 | 346 | 328 | 333 | 338 |
| Mediana (Q1 a Q3) | 25 (4,97 a 45,3) | 25 (7,55 a 49,2) | 25,9 (7,74 a 49,8) | 28,0 (11,1 a 50) | 25 (6,48 a 50) | 25,7 (11,2 a 50) |
| Promedio (DE) | 30,5 (28,9) | 31,3 (28,0) | 31,4 (27,7) | 33,4 (28,4) | 32,7 (29,4) | 32,7 (27,9) |
| % en 0 | 13,7 % | 12,2 % | 13,6 % | 11,3 % | 12,9 % | 8,3 % |

![% de funciones conectadas](figures/section_1/func_coupled_pct.png)

#### Llamadas recibidas por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 172 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0) | 0 (0 a 0,04) | 0 (0 a 0,10) | 0 (0 a 0,19) | 0 (0 a 0,20) |
| Promedio (DE) | 0,14 (0,35) | 0,30 (1,25) | 0,29 (0,86) | 0,23 (0,63) | 0,25 (0,69) | 0,37 (1,04) |
| % en 0 | 77,8 % | 75,3 % | 71,5 % | 66,9 % | 63,2 % | 65,0 % |

![Llamadas recibidas por clase (media)](figures/section_1/class_fan_in_mean.png)

#### Llamadas hechas por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 172 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0,01) | 0 (0 a 0,08) | 0 (0 a 0,11) | 0 (0 a 0,19) | 0 (0 a 0,31) |
| Promedio (DE) | 0,15 (0,36) | 0,31 (1,25) | 0,30 (0,86) | 0,24 (0,63) | 0,26 (0,70) | 0,39 (1,04) |
| % en 0 | 76,6 % | 74,7 % | 69,8 % | 66,9 % | 62,4 % | 61,3 % |

![Llamadas hechas por clase (media)](figures/section_1/class_fan_out_mean.png)

#### Puntaje de dependencia por clase (media)

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| n | 167 | 162 | 172 | 145 | 133 | 137 |
| Mediana (Q1 a Q3) | 0 (0 a 0) | 0 (0 a 0,02) | 0 (0 a 0,15) | 0 (0 a 0,23) | 0 (0 a 0,38) | 0 (0 a 0,50) |
| Promedio (DE) | 0,29 (0,70) | 0,60 (2,50) | 0,59 (1,73) | 0,46 (1,25) | 0,51 (1,39) | 0,76 (2,08) |
| % en 0 | 76,6 % | 74,7 % | 69,8 % | 66,9 % | 62,4 % | 61,3 % |

![Puntaje de dependencia por clase (media)](figures/section_1/class_dep_score_mean.png)

## 2. Paquete típico de cada tramo

Medianas y porcentajes de cada tramo, sin ponderar.

| | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|
| Archivos (mediana) | 6 | 7 | 6 | 6 | 5 | 5 |
| Líneas de código (mediana) | 579 | 487 | 620 | 529 | 624 | 767 |
| Líneas por archivo (mediana) | 63,9 | 60,5 | 68,4 | 66,1 | 69,3 | 100 |
| Con funciones (%) | 82,0 % | 84,2 % | 87,4 % | 85,0 % | 91,0 % | 92,6 % |
| Funciones (mediana) | 11 | 11 | 12,5 | 11 | 15 | 15 |
| Largo de las funciones en líneas (mediana) | 7 | 7 | 7 | 8 | 7,50 | 7,50 |
| Parámetros por función (mediana) | 1,48 | 1,42 | 1,34 | 1,44 | 1,43 | 1,50 |
| Usa clases (%) | 41,8 % | 40,6 % | 43,4 % | 37,6 % | 36,3 % | 37,5 % |
| Con importaciones internas (%) | 57,0 % | 60,2 % | 60,6 % | 61,9 % | 55,5 % | 60,0 % |
| Importaciones internas por archivo (mediana) | 0,26 | 0,27 | 0,33 | 0,40 | 0,25 | 0,33 |
| Con ciclos de importación (%) | 6,8 % | 5,5 % | 8,1 % | 6,2 % | 6,0 % | 7,4 % |
| Inestabilidad media (mediana) | 0,50 | 0,50 | 0,50 | 0,50 | 0,50 | 0,50 |
| Centralidad del archivo más central (mediana) | 0,08 | 0,08 | 0,08 | 0,08 | 0,06 | 0,09 |
| Un solo archivo (%) | 13,8 % | 11,0 % | 12,4 % | 13,7 % | 16,4 % | 14,8 % |
| 35 líneas o menos (%) | 10,0 % | 8,5 % | 8,6 % | 13,0 % | 10,7 % | 7,1 % |
| 1 función o menos (%) | 27,2 % | 21,6 % | 20,7 % | 23,3 % | 18,0 % | 15,6 % |

**T1 (Fan-In 1 a 3, 400 paquetes).** El paquete típico tiene 6 archivos y 579 líneas de código, con 63,9 líneas por archivo. El 82,0 % tiene funciones; la mediana es de 11 funciones, y sus funciones miden 7 líneas. El 41,8 % usa clases, el 57,0 % tiene importaciones internas y el 6,8 % tiene ciclos de importación. El 13,8 % tiene un solo archivo, el 10,0 % tiene 35 líneas o menos y el 27,2 % tiene 1 función o menos.

**T2 (Fan-In 4 a 12, 399 paquetes).** El paquete típico tiene 7 archivos y 487 líneas de código, con 60,5 líneas por archivo. El 84,2 % tiene funciones; la mediana es de 11 funciones, y sus funciones miden 7 líneas. El 40,6 % usa clases, el 60,2 % tiene importaciones internas y el 5,5 % tiene ciclos de importación. El 11,0 % tiene un solo archivo, el 8,5 % tiene 35 líneas o menos y el 21,6 % tiene 1 función o menos.

**T3 (Fan-In 13 a 49, 396 paquetes).** El paquete típico tiene 6 archivos y 620 líneas de código, con 68,4 líneas por archivo. El 87,4 % tiene funciones; la mediana es de 12,5 funciones, y sus funciones miden 7 líneas. El 43,4 % usa clases, el 60,6 % tiene importaciones internas y el 8,1 % tiene ciclos de importación. El 12,4 % tiene un solo archivo, el 8,6 % tiene 35 líneas o menos y el 20,7 % tiene 1 función o menos.

**T4 (Fan-In 50 a 163, 386 paquetes).** El paquete típico tiene 6 archivos y 529 líneas de código, con 66,1 líneas por archivo. El 85,0 % tiene funciones; la mediana es de 11 funciones, y sus funciones miden 8 líneas. El 37,6 % usa clases, el 61,9 % tiene importaciones internas y el 6,2 % tiene ciclos de importación. El 13,7 % tiene un solo archivo, el 13,0 % tiene 35 líneas o menos y el 23,3 % tiene 1 función o menos.

**T5 (Fan-In 164 a 453, 366 paquetes).** El paquete típico tiene 5 archivos y 624 líneas de código, con 69,3 líneas por archivo. El 91,0 % tiene funciones; la mediana es de 15 funciones, y sus funciones miden 7,50 líneas. El 36,3 % usa clases, el 55,5 % tiene importaciones internas y el 6,0 % tiene ciclos de importación. El 16,4 % tiene un solo archivo, el 10,7 % tiene 35 líneas o menos y el 18,0 % tiene 1 función o menos.

**T6 (Fan-In 454 o más, 365 paquetes).** El paquete típico tiene 5 archivos y 767 líneas de código, con 100 líneas por archivo. El 92,6 % tiene funciones; la mediana es de 15 funciones, y sus funciones miden 7,50 líneas. El 37,5 % usa clases, el 60,0 % tiene importaciones internas y el 7,4 % tiene ciclos de importación. El 14,8 % tiene un solo archivo, el 7,1 % tiene 35 líneas o menos y el 15,6 % tiene 1 función o menos.

## 3. Paquete típico de la muestra

Solo se usan las métricas y condiciones que no cambian entre tramos. Una métrica no cambia si la prueba de Kruskal-Wallis entre los 6 tramos no es significativa (α = 0,05) después de la corrección de Bonferroni por las 32 métricas. Para las condiciones se usa chi-cuadrado, corregido por las 7 condiciones. Como referencia se muestra ε² (parte de la variación que explica el tramo, de 0 a 1) y la V de Cramér.

Los valores están ponderados por el peso de cada tramo en la población (N_h / n_h), que es el estimador estándar en un muestreo estratificado (Cochran, 1977, cap. 5); las medianas y cuartiles se calculan con la distribución ponderada (Francisco y Fuller, 1991).

No cambian entre tramos 27 de 32 métricas y 5 de 7 condiciones.

### Descripción

El paquete típico de la muestra:

- Cantidad de archivos: 6 (Q1 a Q3: 2 a 20)
- Líneas de código totales: 563 (Q1 a Q3: 142 a 2.227)
- Cantidad de funciones: 11 (Q1 a Q3: 1 a 57)
- Largo de las funciones (mediana del paquete): 7 (Q1 a Q3: 3 a 11)
- Parámetros por función (media del paquete): 1,45 (Q1 a Q3: 1 a 1,81)
- Usa clases: 41,5 % de los paquetes
- Con importaciones internas: 57,8 % de los paquetes
- Importaciones internas por archivo: 0,27 (Q1 a Q3: 0 a 0,73)
- Con ciclos de importación: 6,6 % de los paquetes
- Inestabilidad media: 0,50 (Q1 a Q3: 0,48 a 0,61)
- Centralidad del archivo más central: 0,08 (Q1 a Q3: 0 a 0,20)
- Un solo archivo: 13,3 % de los paquetes
- 35 líneas o menos: 9,7 % de los paquetes

### Métricas que no cambian entre tramos

| Métrica | Mediana | Q1 a Q3 | Promedio (DE) | ε² |
|---|---|---|---|---|
| Cantidad de archivos | 6 | 2 a 20 | 56,3 (360) | 0,002 |
| Líneas de código totales | 563 | 142 a 2.227 | 7.015 (34.343) | 0,005 |
| Cantidad de funciones | 11 | 1 a 57 | 171 (791) | 0,007 |
| Cantidad de clases | 0 | 0 a 3 | 14,2 (108) | 0,001 |
| Cantidad de métodos | 0 | 0 a 8 | 44,8 (234) | 0,002 |
| Largo de las funciones (mediana del paquete) | 7 | 3 a 11 | 10,9 (39,5) | 0,009 |
| Parámetros por función (media del paquete) | 1,45 | 1 a 1,81 | 1,48 (0,62) | 0,003 |
| Parámetros de la función con más parámetros | 3 | 2 a 5 | 3,97 (4,20) | 0,004 |
| Importaciones internas totales | 1 | 0 a 13 | 59,3 (377) | 0,002 |
| Importaciones internas por archivo | 0,27 | 0 a 0,73 | 0,47 (0,63) | 0,003 |
| Densidad de importaciones | 0,02 | 0 a 0,07 | 0,07 (0,12) | 0,002 |
| % de archivos conectados | 37,5 | 0 a 75 | 39,4 (38,4) | 0,003 |
| Importaciones recibidas por el archivo más importado | 1 | 0 a 3 | 7,45 (52,7) | 0,002 |
| Importaciones hechas por el archivo que más importa | 1 | 0 a 3 | 13,5 (160) | 0,002 |
| Grupos de archivos desconectados | 4 | 2 a 10 | 25,7 (180) | 0,005 |
| % de archivos en ciclos de importación | 0 | 0 a 0 | 1,01 (5,93) | 0,001 |
| Inestabilidad media | 0,50 | 0,48 a 0,61 | 0,54 (0,16) | 0,003 |
| % de archivos estables | 33,3 | 22,2 a 50 | 34,9 (18,8) | 0,000 |
| % de archivos inestables | 43,9 | 29,2 a 50 | 42,3 (20,9) | 0,010 |
| Centralidad del archivo más central | 0,08 | 0 a 0,20 | 0,13 (0,16) | 0,002 |
| Llamadas recibidas por función (media) | 0,04 | 0 a 0,29 | 0,22 (0,42) | 0,004 |
| Llamadas hechas por función (media) | 0,26 | 0,06 a 0,50 | 0,38 (0,44) | 0,002 |
| Puntaje de dependencia por función (media) | 0,33 | 0,08 a 0,84 | 0,60 (0,83) | 0,003 |
| % de funciones conectadas | 25 | 6,06 a 46,8 | 30,8 (28,6) | 0,002 |
| Llamadas recibidas por clase (media) | 0 | 0 a 0 | 0,18 (0,63) | 0,012 |
| Llamadas hechas por clase (media) | 0 | 0 a 0 | 0,18 (0,63) | 0,014 |
| Puntaje de dependencia por clase (media) | 0 | 0 a 0 | 0,36 (1,26) | 0,013 |

### Condiciones que no cambian entre tramos

| Condición | % de paquetes | V de Cramér |
|---|---|---|
| Un solo archivo | 13,3 % | 0,049 |
| Con importaciones internas | 57,8 % | 0,045 |
| Usa clases | 41,5 % | 0,052 |
| Con ciclos de importación | 6,6 % | 0,035 |
| 35 líneas o menos | 9,7 % | 0,063 |

## 4. Paquetes triviales y micropaquetes

| Definición | Fuente | Criterio original | Cómo se aplicó | Reportado en el paper |
|---|---|---|---|---|
| Paquete trivial | Abdalkareem et al. (2017) | ≤ 35 líneas de código y complejidad ciclomática ≤ 10 | 35 líneas o menos; JTMetrics no mide complejidad ciclomática | 16,8 % de los paquetes de la red de dependencias (Chowdhury et al., 2022) |
| Micropaquete | Kula et al. (2017) | ≤ 1 función en el archivo de entrada del paquete | 1 función o menos; se cuentan las funciones de todo el paquete, sin identificar el archivo de entrada | Hasta 47 % de los paquetes analizados (Kula et al., 2017) |

| Condición | Total (ponderado) | T1 (1 a 3) | T2 (4 a 12) | T3 (13 a 49) | T4 (50 a 163) | T5 (164 a 453) | T6 (454 o más) |
|---|---|---|---|---|---|---|---|
| 35 líneas o menos | 9,7 % | 10,0 % | 8,5 % | 8,6 % | 13,0 % | 10,7 % | 7,1 % |
| 1 función o menos | 25,8 % | 27,2 % | 21,6 % | 20,7 % | 23,3 % | 18,0 % | 15,6 % |

Umbrales usados: 35 líneas y 1 función.

![Definiciones](figures/section_4.png)

## Referencias

- Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial packages? An empirical case study on npm. ESEC/FSE 2017.
- Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.
- Cochran, W. G. (1977). Sampling Techniques (3rd ed.), cap. 5. Wiley.
- Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. The Annals of Statistics, 19(1), 454-469.
- Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study of the npm JavaScript ecosystem. arXiv:1709.04638.
