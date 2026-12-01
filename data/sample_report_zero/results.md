# Caracterización de la muestra JTMetrics: Fan-In = 0

Generado: 2026-11-27 16:26:14

- Muestra: 400 paquetes con Fan-In = 0; población: 3.399.924 paquetes
- Datos: `data/sample_characterization_zero` y `data/sample_jtmetrics_zero/package_metrics.csv`
- Métricas: 24 métricas de JTMetrics por paquete

## 1. Métricas

Las cajas van de Q1 a Q3, la línea es la mediana y los bigotes llegan hasta el dato más lejano dentro de 1,5 veces el rango intercuartílico. Las métricas con valores sobre 100 se grafican en escala logarítmica.

### Volumen

#### Cantidad de archivos

| | Fan-In = 0 |
|---|---|
| n | 400 |
| Mediana (Q1 a Q3) | 5 (2 a 16) |
| Promedio (DE) | 43,0 (414) |
| % en 0 | 0,2 % |

![Cantidad de archivos](figures/metrics/n_files.png)

#### Líneas de código totales

| | Fan-In = 0 |
|---|---|
| n | 400 |
| Mediana (Q1 a Q3) | 364 (80 a 1.887) |
| Promedio (DE) | 5.505 (26.209) |
| % en 0 | 0,2 % |

![Líneas de código totales](figures/metrics/loc.png)

#### Líneas por archivo (media del paquete)

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 53,2 (23 a 135) |
| Promedio (DE) | 422 (1.876) |
| % en 0 | 0,0 % |

![Líneas por archivo (media del paquete)](figures/metrics/loc_file_mean.png)

#### Líneas del archivo más largo

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 144 (41 a 459) |
| Promedio (DE) | 2.569 (14.525) |
| % en 0 | 0,0 % |

![Líneas del archivo más largo](figures/metrics/loc_file_max.png)

#### Cantidad de funciones

| | Fan-In = 0 |
|---|---|
| n | 400 |
| Mediana (Q1 a Q3) | 8 (2 a 38) |
| Promedio (DE) | 162 (954) |
| % en 0 | 17,8 % |

![Cantidad de funciones](figures/metrics/n_functions.png)

#### Cantidad de clases

| | Fan-In = 0 |
|---|---|
| n | 400 |
| Mediana (Q1 a Q3) | 0 (0 a 2) |
| Promedio (DE) | 16,3 (206) |
| % en 0 | 64,8 % |

![Cantidad de clases](figures/metrics/n_classes.png)

#### Largo de las funciones (media del paquete)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 13,1 (6,26 a 20) |
| Promedio (DE) | 16,7 (22,8) |
| % en 0 | 0,0 % |

![Largo de las funciones (media del paquete)](figures/metrics/func_length_mean.png)

#### Largo de las funciones (mediana del paquete)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 8 (3 a 12) |
| Promedio (DE) | 10,1 (11,5) |
| % en 0 | 0,0 % |

![Largo de las funciones (mediana del paquete)](figures/metrics/func_length_median.png)

#### Largo de la función más larga

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 40 (14 a 114) |
| Promedio (DE) | 285 (2.176) |
| % en 0 | 0,0 % |

![Largo de la función más larga](figures/metrics/func_length_max.png)

#### Parámetros por función (media del paquete)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 1,23 (1 a 1,60) |
| Promedio (DE) | 1,25 (0,60) |
| % en 0 | 5,8 % |

![Parámetros por función (media del paquete)](figures/metrics/params_mean.png)

### Acoplamiento entre archivos

#### Importaciones internas por archivo

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 0,09 (0 a 0,57) |
| Promedio (DE) | 0,37 (0,52) |
| % en 0 | 47,6 % |

![Importaciones internas por archivo](figures/metrics/edges_per_file.png)

#### % de archivos conectados

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 16,7 (0 a 66,7) |
| Promedio (DE) | 33,7 (37,2) |
| % en 0 | 47,6 % |

![% de archivos conectados](figures/metrics/coupled_files_pct.png)

#### Grupos de archivos desconectados

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 3 (1 a 7) |
| Promedio (DE) | 22,7 (209) |
| % en 0 | 0,0 % |

![Grupos de archivos desconectados](figures/metrics/components.png)

#### % de archivos en ciclos de importación

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 0 (0 a 0) |
| Promedio (DE) | 0,41 (3,63) |
| % en 0 | 97,5 % |

![% de archivos en ciclos de importación](figures/metrics/cyclic_files_pct.png)

#### Densidad de importaciones

| | Fan-In = 0 |
|---|---|
| n | 325 |
| Mediana (Q1 a Q3) | 0,02 (0 a 0,07) |
| Promedio (DE) | 0,06 (0,11) |
| % en 0 | 35,7 % |

![Densidad de importaciones](figures/metrics/density.png)

### Inestabilidad

#### Inestabilidad media

| | Fan-In = 0 |
|---|---|
| n | 227 |
| Mediana (Q1 a Q3) | 0,50 (0,49 a 0,63) |
| Promedio (DE) | 0,56 (0,18) |
| % en 0 | 0,0 % |

![Inestabilidad media](figures/metrics/instability_mean.png)

### Centralidad

#### Centralidad de los archivos (mediana del paquete)

| | Fan-In = 0 |
|---|---|
| n | 399 |
| Mediana (Q1 a Q3) | 0 (0 a 0,05) |
| Promedio (DE) | 0,05 (0,10) |
| % en 0 | 58,6 % |

![Centralidad de los archivos (mediana del paquete)](figures/metrics/centrality_median.png)

### Funciones y clases (secundarias)

#### Llamadas recibidas por función (media)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 0,00 (0 a 0,27) |
| Promedio (DE) | 0,28 (0,91) |
| % en 0 | 48,3 % |

![Llamadas recibidas por función (media)](figures/metrics/func_fan_in_mean.png)

#### Llamadas hechas por función (media)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 0,25 (0,03 a 0,50) |
| Promedio (DE) | 0,43 (0,91) |
| % en 0 | 15,2 % |

![Llamadas hechas por función (media)](figures/metrics/func_fan_out_mean.png)

#### Puntaje de dependencia por función (media)

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 0,30 (0,04 a 0,85) |
| Promedio (DE) | 0,72 (1,82) |
| % en 0 | 15,2 % |

![Puntaje de dependencia por función (media)](figures/metrics/func_dep_score_mean.png)

#### % de funciones conectadas

| | Fan-In = 0 |
|---|---|
| n | 329 |
| Mediana (Q1 a Q3) | 23,5 (2,60 a 50) |
| Promedio (DE) | 31,3 (31,0) |
| % en 0 | 15,2 % |

![% de funciones conectadas](figures/metrics/func_coupled_pct.png)

#### Llamadas recibidas por clase (media)

| | Fan-In = 0 |
|---|---|
| n | 141 |
| Mediana (Q1 a Q3) | 0 (0 a 0) |
| Promedio (DE) | 0,35 (0,90) |
| % en 0 | 75,9 % |

![Llamadas recibidas por clase (media)](figures/metrics/class_fan_in_mean.png)

#### Llamadas hechas por clase (media)

| | Fan-In = 0 |
|---|---|
| n | 141 |
| Mediana (Q1 a Q3) | 0 (0 a 0,05) |
| Promedio (DE) | 0,36 (0,90) |
| % en 0 | 74,5 % |

![Llamadas hechas por clase (media)](figures/metrics/class_fan_out_mean.png)

#### Puntaje de dependencia por clase (media)

| | Fan-In = 0 |
|---|---|
| n | 141 |
| Mediana (Q1 a Q3) | 0 (0 a 0,05) |
| Promedio (DE) | 0,71 (1,79) |
| % en 0 | 74,5 % |

![Puntaje de dependencia por clase (media)](figures/metrics/class_dep_score_mean.png)

## 2. Paquete típico

Medianas y porcentajes de la muestra.

| | Fan-In = 0 |
|---|---|
| Archivos (mediana) | 5 |
| Líneas de código (mediana) | 364 |
| Líneas por archivo (mediana) | 53,2 |
| Con funciones (%) | 82,3 % |
| Funciones (mediana) | 8 |
| Largo de las funciones en líneas (mediana) | 8 |
| Parámetros por función (mediana) | 1,23 |
| Usa clases (%) | 35,3 % |
| Con importaciones internas (%) | 52,2 % |
| Importaciones internas por archivo (mediana) | 0,09 |
| Con ciclos de importación (%) | 2,5 % |
| Inestabilidad media (mediana) | 0,50 |
| Centralidad de los archivos (mediana) | 0 |
| Un solo archivo (%) | 18,5 % |
| 35 líneas o menos (%) | 16,0 % |
| 1 función o menos (%) | 23,3 % |

**Fan-In = 0 (400 paquetes).** El paquete típico tiene 5 archivos y 364 líneas de código, con 53,2 líneas por archivo. El 82,3 % tiene funciones; la mediana es de 8 funciones, y sus funciones miden 8 líneas. El 35,3 % usa clases, el 52,2 % tiene importaciones internas y el 2,5 % tiene ciclos de importación. El 18,5 % tiene un solo archivo, el 16,0 % tiene 35 líneas o menos y el 23,3 % tiene 1 función o menos.

## 3. Paquetes triviales y micropaquetes

| Definición | Fuente | Criterio original | Cómo se aplicó | Reportado en el paper |
|---|---|---|---|---|
| Paquete trivial | Abdalkareem et al. (2017) | ≤ 35 líneas de código y complejidad ciclomática ≤ 10 | 35 líneas o menos; JTMetrics no mide complejidad ciclomática | 16,8 % de los paquetes de la red de dependencias (Chowdhury et al., 2022) |
| Micropaquete | Kula et al. (2017) | ≤ 1 función en el archivo de entrada del paquete | 1 función o menos; se cuentan las funciones de todo el paquete, sin identificar el archivo de entrada | Hasta 47 % de los paquetes analizados (Kula et al., 2017) |

| Condición | Fan-In = 0 |
|---|---|
| 35 líneas o menos | 16,0 % |
| 1 función o menos | 23,3 % |

Umbrales usados: 35 líneas y 1 función.

![Definiciones](figures/definitions.png)

## Referencias

- Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial packages? An empirical case study on npm. ESEC/FSE 2017.
- Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.
- Cochran, W. G. (1977). Sampling Techniques (3rd ed.), cap. 5. Wiley.
- Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. The Annals of Statistics, 19(1), 454-469.
- Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study of the npm JavaScript ecosystem. arXiv:1709.04638.
