# Y1 v2: diagnóstico de las dos muestras finales de JTMetrics

**Exploratorio: caracteriza las dos muestras finales de JTMetrics según quién las usa y quién las publica; no cambia las muestras, sus pesos ni ninguna decisión.** Etapa y1: **no compara los grupos de uso en ninguna métrica**; eso es y2, con las lecturas congeladas. Muestras de la compañera del commit 8d2c652. La versión anterior (con su 3e35e2c) queda en `data/strata_sample_use/` y no se toca.

**Validez:** las dos muestras exigen código (el 25% de las líneas en `.js`, `.cjs` o `.ts`) **y que JTMetrics haya medido al menos un archivo**. "Sin Fan-In y con código" son paquetes con `fan_in_external` = 0 (así se sorteó su muestra) y con código.

**Grupos (nuevo significado).** Se miden con los dependientes de A que están **fuera de la familia** del paquete (externo en A = `f − misma_familia`, de x3 con familias): **interno** si todos son de su propia cuenta; **externo** si al menos uno es de otra cuenta; **no se sabe** si ninguno es de otra cuenta observada pero alguno no tiene cuenta observable; **externo en A = 0** si ningún paquete de A fuera de su familia lo usa (dato). En la versión anterior, "interno" incluía el uso por la familia.

## Cuentas

| Muestra | Paquetes | Con cuenta observada | Cobertura |
|---|---|---|---|
| Fan-In > 0 | 2.284 | 2.273 | 99,5% |
| sin Fan-In y con código | 400 | 278 | 69,5% |

Fuentes: acc_3c, acc_2c, acc_zero. **Falta la descarga v2 (`npm_user_v2`)**: la cobertura es parcial.

## 1. Composición por tramo y muestra sin Fan-In

| Tramo | Paquetes | Interno, sin familia | Interno, familia | Externo, sin familia | Externo, familia | Externo en A = 0 (dato) | No se sabe | Creados en 2024 | Marcados por v1 | Con MAL-ID |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 187 | 45 | 111 | 43 | 13 | 1 | 5,5% | 0,5% | 0,2% |
| 2 | 398 | 66 | 13 | 243 | 75 | 1 | 0 | 14,1% | 8,5% | 0,0% |
| 3 | 392 | 14 | 3 | 286 | 83 | 4 | 2 | 11,0% | 3,6% | 0,3% |
| 4 | 378 | 2 | 1 | 292 | 78 | 5 | 0 | 9,5% | 5,0% | 0,5% |
| 5 | 356 | 0 | 0 | 295 | 59 | 2 | 0 | 7,6% | 0,8% | 0,3% |
| 6 | 360 | 1 | 0 | 318 | 40 | 0 | 1 | 7,5% | 1,7% | 1,1% |
| **Total** | 2.284 | 270 | 62 | 1.545 | 378 | 25 | 4 | 9,2% | 3,4% | 0,4% |
| sin Fan-In | 400 |  |  |  |  |  |  | 15,2% | 0,8% | 1,2% |

Muestra sin Fan-In y con código: 400 paquetes; sin familia 282 y con familia 118; con MAL-ID por nombre 5; creados en 2024 61; marcados por v1 3 (marca directa 0, propagada 3). Todos están en A y tienen `fan_in_external` = 0 (verificado); 32 tienen `fan_in` > 0: solo los usa su familia (dato).

## 2. Paquetes de un solo archivo, por grupo y tramo

Las métricas de estructura se comparan solo en paquetes con 2 o más archivos. Es un conteo, no una comparación de métricas. `instability_mean` queda vacía cuando ningún archivo tiene importaciones (ver 3).

| Muestra | Tramo | Grupo | Paquetes | Un solo archivo | % | Inestabilidad vacía |
|---|---|---|---|---|---|---|
| Fan-In > 0 | 1 | externo (lo usa otra cuenta) | 154 | 33 | 21,4% | 59 |
| Fan-In > 0 | 1 | externo en A = 0 (dato) | 13 | 3 | 23,1% | 5 |
| Fan-In > 0 | 1 | interno (fuera de su familia, solo su cuenta) | 232 | 54 | 23,3% | 94 |
| Fan-In > 0 | 1 | no se sabe | 1 | 1 | 100,0% | 1 |
| Fan-In > 0 | 2 | externo (lo usa otra cuenta) | 318 | 57 | 17,9% | 102 |
| Fan-In > 0 | 2 | externo en A = 0 (dato) | 1 | 0 | 0,0% | 0 |
| Fan-In > 0 | 2 | interno (fuera de su familia, solo su cuenta) | 79 | 14 | 17,7% | 30 |
| Fan-In > 0 | 3 | externo (lo usa otra cuenta) | 369 | 99 | 26,8% | 153 |
| Fan-In > 0 | 3 | externo en A = 0 (dato) | 4 | 3 | 75,0% | 3 |
| Fan-In > 0 | 3 | interno (fuera de su familia, solo su cuenta) | 17 | 4 | 23,5% | 6 |
| Fan-In > 0 | 3 | no se sabe | 2 | 0 | 0,0% | 1 |
| Fan-In > 0 | 4 | externo (lo usa otra cuenta) | 370 | 88 | 23,8% | 147 |
| Fan-In > 0 | 4 | externo en A = 0 (dato) | 5 | 3 | 60,0% | 3 |
| Fan-In > 0 | 4 | interno (fuera de su familia, solo su cuenta) | 3 | 0 | 0,0% | 0 |
| Fan-In > 0 | 5 | externo (lo usa otra cuenta) | 354 | 99 | 28,0% | 162 |
| Fan-In > 0 | 5 | externo en A = 0 (dato) | 2 | 2 | 100,0% | 2 |
| Fan-In > 0 | 6 | externo (lo usa otra cuenta) | 358 | 114 | 31,8% | 162 |
| Fan-In > 0 | 6 | interno (fuera de su familia, solo su cuenta) | 1 | 1 | 100,0% | 1 |
| Fan-In > 0 | 6 | no se sabe | 1 | 0 | 0,0% | 0 |
| sin Fan-In y con código | 0 | sin Fan-In | 400 | 92 | 23,0% | 175 |

## 3. `instability_mean`

Código de la compañera, `jtmetrics/sample_metrics.py`, líneas 174 a 178 (commit 8d2c652, leído sin modificarlo):

```python
    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])
```

| Muestra | Tipo de paquete | Paquetes | Vacíos | P10 | Q1 | Mediana | Q3 | P90 | % exactamente 0,50 | % en 0 | % en 1 | Valor por defecto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.284 | 931 | 0,333 | 0,417 | 0,500 | 0,582 | 0,717 | 25,4% | 0,0% | 3,4% | — |
| Fan-In > 0 | un solo archivo | 575 | 558 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| Fan-In > 0 | 2 o más, sin importaciones internas | 402 | 373 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| Fan-In > 0 | 2 o más, con importaciones internas | 1.307 | 0 | 0,333 | 0,410 | 0,500 | 0,560 | 0,667 | 26,2% | 0,0% | 0,0% | no |
| sin Fan-In y con código | todos | 400 | 175 | 0,295 | 0,409 | 0,500 | 0,533 | 0,667 | 32,4% | 0,0% | 3,1% | — |
| sin Fan-In y con código | un solo archivo | 92 | 88 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| sin Fan-In y con código | 2 o más, sin importaciones internas | 90 | 87 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| sin Fan-In y con código | 2 o más, con importaciones internas | 218 | 0 | 0,292 | 0,401 | 0,500 | 0,503 | 0,667 | 33,5% | 0,0% | 0,0% | no |

**Criterio fijado en el plan (Y2.4): sí es un valor por defecto.** Fan-In > 0, un solo archivo: sin importaciones internas y aun así tiene valor; Fan-In > 0, 2 o más, sin importaciones internas: sin importaciones internas y aun así tiene valor; sin Fan-In y con código, un solo archivo: sin importaciones internas y aun así tiene valor; sin Fan-In y con código, 2 o más, sin importaciones internas: sin importaciones internas y aun así tiene valor.

## 4. `centrality_median`

Código de la compañera, `jtmetrics/sample_metrics.py`, líneas 179 a 181 (commit 8d2c652, leído sin modificarlo):

```python
    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)
```

| Muestra | Tipo de paquete | Paquetes | Vacíos | P10 | Q1 | Mediana | Q3 | P90 | % exactamente 0 | % en 0 | % en 1 | Valor por defecto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.284 | 0 | 0,000 | 0,000 | 0,007 | 0,100 | 0,250 | 47,0% | 47,0% | 0,0% | — |
| Fan-In > 0 | un solo archivo | 575 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 97,0% | 97,0% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| Fan-In > 0 | 2 o más, sin importaciones internas | 402 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 97,8% | 97,8% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| Fan-In > 0 | 2 o más, con importaciones internas | 1.307 | 0 | 0,001 | 0,021 | 0,071 | 0,214 | 0,500 | 9,4% | 9,4% | 0,0% | no |
| sin Fan-In y con código | todos | 400 | 0 | 0,000 | 0,000 | 0,000 | 0,100 | 0,250 | 50,2% | 50,2% | 0,0% | — |
| sin Fan-In y con código | un solo archivo | 92 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 95,7% | 95,7% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| sin Fan-In y con código | 2 o más, sin importaciones internas | 90 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 97,8% | 97,8% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| sin Fan-In y con código | 2 o más, con importaciones internas | 218 | 0 | 0,000 | 0,018 | 0,071 | 0,194 | 0,500 | 11,5% | 11,5% | 0,0% | no |

**Criterio fijado en el plan (Y2.4): sí es un valor por defecto.** Fan-In > 0, un solo archivo: más del 90% vale exactamente 0,00; Fan-In > 0, 2 o más, sin importaciones internas: más del 90% vale exactamente 0,00; sin Fan-In y con código, un solo archivo: más del 90% vale exactamente 0,00; sin Fan-In y con código, 2 o más, sin importaciones internas: más del 90% vale exactamente 0,00.

## Comparación con la versión anterior (criterio de valor por defecto)

| Métrica | Muestra | Tipo | Versión anterior | v2 |
|---|---|---|---|---|
| centrality_median | Fan-In > 0 | 2 o más, sin importaciones internas | más del 90% vale exactamente 0,00 | más del 90% vale exactamente 0,00 |
| centrality_median | Fan-In > 0 | un solo archivo | más del 90% vale exactamente 0,00 | más del 90% vale exactamente 0,00 |
| centrality_median | sin Fan-In y con código | 2 o más, sin importaciones internas | más del 90% vale exactamente 0,00 | más del 90% vale exactamente 0,00 |
| centrality_median | sin Fan-In y con código | un solo archivo | más del 90% vale exactamente 0,00 | más del 90% vale exactamente 0,00 |
| instability_mean | Fan-In > 0 | 2 o más, sin importaciones internas | sin importaciones internas y aun así tiene valor | sin importaciones internas y aun así tiene valor |
| instability_mean | Fan-In > 0 | un solo archivo | sin importaciones internas y aun así tiene valor | sin importaciones internas y aun así tiene valor |
| instability_mean | sin Fan-In y con código | 2 o más, sin importaciones internas | sin importaciones internas y aun así tiene valor | sin importaciones internas y aun así tiene valor |
| instability_mean | sin Fan-In y con código | un solo archivo | sin importaciones internas y aun así tiene valor | sin importaciones internas y aun así tiene valor |

**Da lo mismo que en la versión anterior**: quedan las decisiones de S2 (`instability_mean` solo con `edges_per_file` > 0, y 5 métricas, sin `centrality_median`).

## 5. `.d.ts` del tarball (no medidos)

Desde su 8d2c652 los `.d.ts` se borran antes de medir, así que JTMetrics no los cuenta: esto describe el tarball, no lo medido. Parte de los archivos: `dts_files` / `files_in_tarball`. Parte de las líneas: `lines_dts` / (`lines_supported` + `lines_dts`). Se verificó que `n_files` ≤ `files_in_tarball` − `dts_files` − `min_js_files` en todos los paquetes.

| Muestra | Tramo | Paquetes | Con .d.ts | % con .d.ts | Parte de archivos del tarball (mediana; con .d.ts) | Parte de archivos (agregada) | Parte de líneas (mediana; con .d.ts) | Parte de líneas (agregada) |
|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.284 | 1.133 | 49,6% | 0,0%; 20,0% | 17,0% | 0,0%; 18,4% | 26,6% |
| Fan-In > 0 | 1 | 400 | 167 | 41,8% | 0,0%; 20,0% | 19,7% | 0,0%; 15,6% | 49,5% |
| Fan-In > 0 | 2 | 398 | 167 | 42,0% | 0,0%; 23,3% | 15,4% | 0,0%; 20,0% | 26,1% |
| Fan-In > 0 | 3 | 392 | 203 | 51,8% | 2,5%; 20,0% | 19,0% | 0,9%; 17,5% | 15,7% |
| Fan-In > 0 | 4 | 378 | 214 | 56,6% | 5,9%; 20,0% | 24,9% | 3,3%; 17,7% | 22,7% |
| Fan-In > 0 | 5 | 356 | 188 | 52,8% | 2,8%; 20,0% | 6,0% | 0,7%; 19,3% | 15,8% |
| Fan-In > 0 | 6 | 360 | 194 | 53,9% | 6,4%; 20,0% | 29,9% | 2,5%; 19,2% | 21,9% |
| sin Fan-In y con código | todos | 400 | 181 | 45,2% | 0,0%; 22,3% | 13,9% | 0,0%; 17,6% | 9,4% |

## 6. Intentos del sorteo (dato)

Tasa de reemplazo: intentos inválidos que se consumieron antes de completar cada tramo, sobre n del tramo. `no_files_measured` es el criterio nuevo: JTMetrics no midió ningún archivo.

| Muestra | Tramo | Intentos | Inválidos | % inválidos | n | Inválidos consumidos | Tasa de reemplazo | download_error | low_coverage | no_code | no_files_measured | timeout | jtmetrics_error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | 1 | 512 | 44 | 8,6% | 400 | 42 | 10,5% | 1 | 18 | 24 | 1 | 0 | 0 |
| Fan-In > 0 | 2 | 509 | 36 | 7,1% | 398 | 35 | 8,8% | 0 | 13 | 21 | 2 | 0 | 0 |
| Fan-In > 0 | 3 | 501 | 35 | 7,0% | 392 | 29 | 7,4% | 0 | 20 | 13 | 0 | 2 | 0 |
| Fan-In > 0 | 4 | 483 | 34 | 7,0% | 378 | 29 | 7,7% | 0 | 24 | 9 | 0 | 0 | 1 |
| Fan-In > 0 | 5 | 455 | 86 | 18,9% | 356 | 85 | 23,9% | 0 | 47 | 38 | 0 | 0 | 1 |
| Fan-In > 0 | 6 | 460 | 59 | 12,8% | 360 | 50 | 13,9% | 0 | 46 | 13 | 0 | 0 | 0 |
| sin Fan-In y con código | 0 | 512 | 63 | 12,3% | 400 | 56 | 14,0% | 1 | 23 | 39 | 0 | 0 | 0 |

**MAL-ID y 2024 en los descartados y en los aceptados.**

| Muestra | Intentos | Paquetes | Con MAL-ID | Creados en 2024 | Motivos |
|---|---|---|---|---|---|
| Fan-In > 0 | descartados | 294 | 4 (1,4%) | 191 (65,0%) | low_coverage 168; no_code 118; no_files_measured 3; timeout 2; jtmetrics_error 2; download_error 1 |
| Fan-In > 0 | aceptados (en la muestra) | 2.284 | 9 (0,4%) | 211 (9,2%) |  |
| sin Fan-In y con código | descartados | 63 | 0 (0,0%) | 21 (33,3%) | no_code 39; low_coverage 23; download_error 1 |
| sin Fan-In y con código | aceptados (en la muestra) | 400 | 5 (1,2%) | 61 (15,2%) |  |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Lo de tu compañera se lee en el commit esperado | ok | 8d2c652 (esperado 8d2c652) |
| Fan-In > 0: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv) | ok | 2.284 paquetes; 0 recuperados |
| Fan-In > 0: todos los paquetes de la muestra tienen métricas | ok | 0 sin métricas |
| Fan-In > 0: n_files ≤ archivos del tarball − .d.ts − .min.js (los .d.ts no se miden) | ok | 2.284 de 2.284 |
| Fan-In > 0: todos tienen al menos un archivo medido | ok |  |
| sin Fan-In y con código: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv) | ok | 400 paquetes; 0 recuperados |
| sin Fan-In y con código: todos los paquetes de la muestra tienen métricas | ok | 0 sin métricas |
| sin Fan-In y con código: n_files ≤ archivos del tarball − .d.ts − .min.js (los .d.ts no se miden) | ok | 400 de 400 |
| sin Fan-In y con código: todos tienen al menos un archivo medido | ok |  |
| Fan-In > 0: todos en A, con su fan_in_external > 0 igual al de population_with_families | ok | 2.284 paquetes |
| Fan-In > 0: los mismos paquetes, tramo y orden que muestra_alineacion.csv (v2) | ok | 2.284 filas |
| Fan-In > 0: el grupo de uso coincide con muestra_alineacion.csv (v2) | ok | 2.284 de 2.284 |
| Sin Fan-In: todos en A y con fan_in_external = 0, en sample.csv y en population_with_families | ok | 400 en A; 400 y 400 con 0; 32 con fan_in > 0 (dato) |
| La composición suma el total de cada muestra | ok | 2.284 y 400 |
| Las partes de .d.ts están entre 0 y 1 | ok |  |
| Los intentos aceptados son exactamente los paquetes de cada muestra | ok |  |
| Y1 no compara grupos de uso en ninguna métrica | ok | inestabilidad, centralidad y .d.ts sin grupo |
