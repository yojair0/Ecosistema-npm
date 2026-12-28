# Etapa 6: impacto de la regla — regla no adoptada (informativo)

**Regla no adoptada (informativo).** D1(b) no se cumple (lift 2,3, menor que 5), así que la regla v1 no se adopta (§10, D2). Las columnas "con la regla" describen qué pasaría si se excluyeran los marcados. H3, H4 y las correlaciones se informan igual (D3).

## Predicciones (H3 y H4)

| Hipótesis | Límite fijado | Recalculado | k | P(normal lo supera) | Sin la regla | Con los marcados excluidos (regla no adoptada) | ¿Queda en o bajo el límite? | Límite recalculado tras la regla (dato) |
|---|---|---|---|---|---|---|---|---|
| H3 | 1,156 | 1,1557 | 11 | 8,3% | 3,067 | 2,182 | no | 1,158 |
| H3 (hacia atrás) | 1,181 | 1,1813 | 11 | 8,3% | 3,306 | 2,350 | no | 1,191 |
| H4 | 1,010 | 1,0096 | 8 | 11,1% | 2,629 | 1,051 | no | 1,046 |
| H4 (mínimo 500) | 1,200 | 1,2004 | 13 | 7,1% | 2,629 | 1,051 | sí | 1,074 |

## Correlaciones de Spearman con el Fan-In (todos los paquetes de cada población)

| Variable | G3 sin regla | G3 sin marcados (no adoptada) | Diferencia | G1 sin regla | G1 sin marcados (no adoptada) |
|---|---|---|---|---|---|
| Versiones | 0,227 | 0,284 | 0,057 | 0,225 | 0,252 |
| Edad | 0,156 | 0,209 | 0,053 | 0,106 | 0,118 |
| Mantenedores | 0,184 | 0,203 | 0,018 | 0,137 | 0,147 |
| En GitHub | 0,154 | 0,185 | 0,031 | 0,122 | 0,132 |
| Palabras clave | 0,113 | 0,138 | 0,024 | 0,061 | 0,069 |
| Dependientes de desarrollo | 0,412 | 0,439 | 0,027 | 0,324 | 0,335 |
| Dependencias de desarrollo | 0,127 | 0,113 | -0,014 | 0,065 | 0,057 |
| Fan-Out | 0,055 | 0,003 | -0,052 | 0,056 | 0,030 |

La curva de cortes completa, con y sin la regla, está en `curvas_con_sin.csv`.

## Paquetes por tramo de Fan-In (G3)

| Tramos | Tramo | Sin la regla | Con la regla |
|---|---|---|---|
| configuración | 1 | 152.472 | 149.865 |
| configuración | 2 | 44.141 | 43.943 |
| configuración | 3–4 | 32.951 | 32.725 |
| configuración | 5–9 | 29.889 | 24.083 |
| configuración | 10–19 | 13.372 | 12.919 |
| configuración | 20–49 | 9.762 | 9.229 |
| configuración | 50–99 | 4.429 | 4.166 |
| configuración | 100–999 | 6.506 | 5.887 |
| configuración | 1000 o más | 1.547 | 1.434 |
| clásicos | 1–9 | 259.453 | 250.616 |
| clásicos | 10–99 | 27.563 | 26.314 |
| clásicos | 100–999 | 6.506 | 5.887 |
| clásicos | 1000 o más | 1.547 | 1.434 |

## Retención por año de creación (G3)

| Año | Sin la regla | Con la regla | Retención |
|---|---|---|---|
| 2010 | 78 | 78 | 100,0% |
| 2011 | 2.352 | 2.351 | 100,0% |
| 2012 | 5.147 | 5.147 | 100,0% |
| 2013 | 11.088 | 11.085 | 100,0% |
| 2014 | 18.904 | 18.880 | 99,9% |
| 2015 | 27.294 | 27.248 | 99,8% |
| 2016 | 31.054 | 30.963 | 99,7% |
| 2017 | 30.196 | 30.112 | 99,7% |
| 2018 | 25.890 | 25.723 | 99,4% |
| 2019 | 20.828 | 20.782 | 99,8% |
| 2020 | 18.429 | 18.316 | 99,4% |
| 2021 | 19.262 | 19.219 | 99,8% |
| 2022 | 15.074 | 15.038 | 99,8% |
| 2023 | 12.583 | 12.562 | 99,8% |
| 2024 | 34.720 | 24.662 | 71,0% |
| 2025 | 10.187 | 10.173 | 99,9% |
| 2026 | 11.983 | 11.912 | 99,4% |

## Sensibilidades

| Variante | G3 con la variante | r(2024) | r(9) |
|---|---|---|---|
| two_signals_p99_only | 293.017 | 2,912 | 2,605 |
| any_signal_p99 | 276.131 | 1,999 | 1,068 |
| no_propagation | 284.688 | 2,202 | 1,048 |
| reference_before_2023 | 284.152 | 2,181 | 1,051 |
| single_path_s1_min3 | 284.251 | 2,182 | 1,051 |

Un filtro se justifica con evidencia de artificialidad (etapa 4), nunca porque mejore una correlación.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| La curva de G3 sin regla reproduce g3_clean de curvas.csv | ok | 88 celdas comparadas de 88 |
| H3: el límite recalculado coincide con el fijado | ok | recalculado 1,1557, fijado 1,156 |
| H3: el rango de mínimos declarado coincide | ok | recalculado [79, 15074], declarado [79, 15074] |
| H3 (hacia atrás): el límite recalculado coincide con el fijado | ok | recalculado 1,1813, fijado 1,181 |
| H3 (hacia atrás): el rango de mínimos declarado coincide | ok | recalculado [1, 18429], declarado [1, 18429] |
| H4: el límite recalculado coincide con el fijado | ok | recalculado 1,0096, fijado 1,010 |
| H4: el rango de mínimos declarado coincide | ok | recalculado [930, 1222], declarado [930, 1222] |
| H4 (mínimo 500): el límite recalculado coincide con el fijado | ok | recalculado 1,2004, fijado 1,200 |
