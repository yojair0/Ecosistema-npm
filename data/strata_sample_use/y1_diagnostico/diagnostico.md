# Y2-1: diagnóstico de las dos muestras de JTMetrics

**Exploratorio: caracteriza las dos muestras de JTMetrics según quién las usa y quién las publica; no cambia las muestras, sus pesos ni ninguna decisión.** Etapa Y2-1: **no compara los grupos de uso en ninguna métrica**; eso es Y2-2, con las lecturas congeladas. Muestras de la compañera del commit 3e35e2c. "Sin Fan-In y con código": las dos muestras exigen código, así que el grupo sin Fan-In son paquetes con Fan-In 0 en el registro **y con código**.

## Cuentas

| Muestra | Paquetes | Con cuenta observada | Cobertura |
|---|---|---|---|
| Fan-In > 0 | 2.312 | 2.299 | 99,4% |
| sin Fan-In y con código | 400 | 400 | 100,0% |

## 1. Composición por tramo (ajuste 3) y muestra sin Fan-In (punto e)

| Tramo | Paquetes | Interno, sin familia | Interno, familia | Externo, sin familia | Externo, familia | Fan-In limpio 0 (dato) | No se sabe | Creados en 2024 | Marcados por v1 | Con MAL-ID |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 400 | 111 | 198 | 66 | 17 | 8 | 0 | 7,0% | 0,2% | 0,2% |
| 2 | 399 | 43 | 144 | 142 | 70 | 0 | 0 | 8,8% | 3,8% | 0,0% |
| 3 | 396 | 19 | 81 | 197 | 98 | 0 | 1 | 8,6% | 1,5% | 0,8% |
| 4 | 386 | 8 | 22 | 250 | 94 | 11 | 1 | 15,0% | 5,4% | 0,5% |
| 5 | 366 | 1 | 3 | 289 | 70 | 1 | 2 | 6,0% | 1,6% | 0,5% |
| 6 | 365 | 0 | 0 | 315 | 49 | 1 | 0 | 4,9% | 1,9% | 0,8% |
| sin Fan-In | 400 |  |  |  |  |  |  | 12,8% | 0,2% | 1,0% |

Muestra sin Fan-In y con código: 400 paquetes; sin familia 286 y con familia 114; con MAL-ID por nombre 4; creados en 2024 51; marcados por v1 1 (marca directa 0, propagada 1). Todos están en A y tienen Fan-In 0 en el registro (verificado).

## 2. Paquetes de un solo archivo, por grupo y tramo (ajuste 2)

Las 4 métricas de estructura se compararán solo en paquetes con 2 o más archivos. Es un conteo, no una comparación de métricas. `instability_mean` queda vacía cuando ningún archivo tiene importaciones (ver 3).

| Muestra | Tramo | Grupo | Paquetes | Un solo archivo | % | Inestabilidad vacía |
|---|---|---|---|---|---|---|
| Fan-In > 0 | 1 | usado por otros | 83 | 20 | 24,1% | 40 |
| Fan-In > 0 | 1 | Fan-In limpio 0 (dato) | 8 | 1 | 12,5% | 6 |
| Fan-In > 0 | 1 | solo su familia o su autor | 309 | 36 | 11,7% | 116 |
| Fan-In > 0 | 2 | usado por otros | 212 | 32 | 15,1% | 82 |
| Fan-In > 0 | 2 | solo su familia o su autor | 187 | 13 | 7,0% | 69 |
| Fan-In > 0 | 3 | usado por otros | 295 | 43 | 14,6% | 113 |
| Fan-In > 0 | 3 | solo su familia o su autor | 100 | 8 | 8,0% | 33 |
| Fan-In > 0 | 3 | no se sabe | 1 | 0 | 0,0% | 1 |
| Fan-In > 0 | 4 | usado por otros | 344 | 46 | 13,4% | 121 |
| Fan-In > 0 | 4 | Fan-In limpio 0 (dato) | 11 | 2 | 18,2% | 5 |
| Fan-In > 0 | 4 | solo su familia o su autor | 30 | 5 | 16,7% | 14 |
| Fan-In > 0 | 4 | no se sabe | 1 | 0 | 0,0% | 0 |
| Fan-In > 0 | 5 | usado por otros | 359 | 64 | 17,8% | 158 |
| Fan-In > 0 | 5 | Fan-In limpio 0 (dato) | 1 | 0 | 0,0% | 0 |
| Fan-In > 0 | 5 | solo su familia o su autor | 4 | 0 | 0,0% | 2 |
| Fan-In > 0 | 5 | no se sabe | 2 | 0 | 0,0% | 0 |
| Fan-In > 0 | 6 | usado por otros | 364 | 53 | 14,6% | 145 |
| Fan-In > 0 | 6 | Fan-In limpio 0 (dato) | 1 | 1 | 100,0% | 1 |
| sin Fan-In y con código | 0 | sin_fanin | 400 | 74 | 18,5% | 173 |

## 3. `instability_mean` (ajuste 4)

Código de la compañera, `jtmetrics/sample_metrics.py`, líneas 170 a 174 (commit 3e35e2c, leído sin modificarlo):

```python
    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])
```

| Muestra | Tipo de paquete | Paquetes | Vacíos | P10 | Q1 | Mediana | Q3 | P90 | % exactamente 0,50 | % en 0 | % en 1 | Valor por defecto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.312 | 906 | 0,333 | 0,463 | 0,500 | 0,625 | 0,720 | 21,6% | 0,0% | 2,6% | — |
| Fan-In > 0 | un solo archivo | 324 | 317 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| Fan-In > 0 | 2 o más, sin importaciones internas | 619 | 589 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| Fan-In > 0 | 2 o más, con importaciones internas | 1.369 | 0 | 0,333 | 0,458 | 0,500 | 0,614 | 0,693 | 22,1% | 0,0% | 0,0% | no |
| sin Fan-In y con código | todos | 400 | 173 | 0,333 | 0,492 | 0,500 | 0,629 | 0,798 | 24,7% | 0,0% | 7,9% | — |
| sin Fan-In y con código | un solo archivo | 74 | 72 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| sin Fan-In y con código | 2 o más, sin importaciones internas | 116 | 100 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,0% | 0,0% | 100,0% | sí: sin importaciones internas y aun así tiene valor |
| sin Fan-In y con código | 2 o más, con importaciones internas | 209 | 0 | 0,333 | 0,480 | 0,500 | 0,599 | 0,667 | 26,8% | 0,0% | 0,0% | no |

**Criterio fijado en el plan (Y2.4): sí es un valor por defecto.** Fan-In > 0, un solo archivo: sin importaciones internas y aun así tiene valor; Fan-In > 0, 2 o más, sin importaciones internas: sin importaciones internas y aun así tiene valor; sin Fan-In y con código, un solo archivo: sin importaciones internas y aun así tiene valor; sin Fan-In y con código, 2 o más, sin importaciones internas: sin importaciones internas y aun así tiene valor.

## 4. `centrality_median`

Código de la compañera, `jtmetrics/sample_metrics.py`, líneas 176 a 178 (commit 3e35e2c, leído sin modificarlo):

```python
    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)
```

| Muestra | Tipo de paquete | Paquetes | Vacíos | P10 | Q1 | Mediana | Q3 | P90 | % exactamente 0 | % en 0 | % en 1 | Valor por defecto |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.312 | 0 | 0,000 | 0,000 | 0,000 | 0,045 | 0,167 | 52,3% | 52,3% | 0,0% | — |
| Fan-In > 0 | un solo archivo | 324 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 97,8% | 97,8% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| Fan-In > 0 | 2 o más, sin importaciones internas | 619 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 98,4% | 98,4% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| Fan-In > 0 | 2 o más, con importaciones internas | 1.369 | 0 | 0,000 | 0,002 | 0,027 | 0,115 | 0,250 | 20,7% | 20,7% | 0,1% | no |
| sin Fan-In y con código | todos | 400 | 1 | 0,000 | 0,000 | 0,000 | 0,053 | 0,143 | 58,6% | 58,6% | 0,0% | — |
| sin Fan-In y con código | un solo archivo | 74 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 97,3% | 97,3% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| sin Fan-In y con código | 2 o más, sin importaciones internas | 116 | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 94,8% | 94,8% | 0,0% | sí: más del 90% vale exactamente 0,00 |
| sin Fan-In y con código | 2 o más, con importaciones internas | 209 | 0 | 0,000 | 0,000 | 0,036 | 0,095 | 0,250 | 24,9% | 24,9% | 0,0% | no |

**Criterio fijado en el plan (Y2.4): sí es un valor por defecto.** Fan-In > 0, un solo archivo: más del 90% vale exactamente 0,00; Fan-In > 0, 2 o más, sin importaciones internas: más del 90% vale exactamente 0,00; sin Fan-In y con código, un solo archivo: más del 90% vale exactamente 0,00; sin Fan-In y con código, 2 o más, sin importaciones internas: más del 90% vale exactamente 0,00.

Por el **ajuste 7**, fijado antes de este diagnóstico, `centrality_median` sale de las métricas principales y las lecturas globales pasan a 5 métricas (4 o más de 5, 2 o menos, 3).

## 5. Peso de los `.d.ts` (ajuste 5: solo muestras enteras y por tramo)

Parte de los archivos: `dts_files` / `n_files` (los archivos que leyó JTMetrics, que incluyen los `.d.ts`). Parte de las líneas: `lines_dts` / (`lines_supported` + `lines_dts`), las líneas que lee JTMetrics; desde el commit e46728a los `.min.js` se ignoran, así que no entran en el denominador.

| Muestra | Tramo | Paquetes | Con .d.ts | % con .d.ts | Parte de archivos (mediana; con .d.ts) | Parte de archivos (agregada) | Parte de líneas (mediana; con .d.ts) | Parte de líneas (agregada) |
|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | todos | 2.312 | 1.309 | 56,6% | 24,9%; 50,0% | 40,3% | 4,4%; 19,7% | 19,0% |
| Fan-In > 0 | 1 | 400 | 205 | 51,2% | 10,3%; 50,0% | 39,9% | 2,3%; 20,5% | 21,6% |
| Fan-In > 0 | 2 | 399 | 240 | 60,2% | 33,3%; 50,0% | 40,6% | 7,9%; 21,0% | 17,8% |
| Fan-In > 0 | 3 | 396 | 238 | 60,1% | 32,8%; 50,0% | 46,7% | 8,2%; 22,6% | 18,6% |
| Fan-In > 0 | 4 | 386 | 203 | 52,6% | 13,8%; 50,0% | 33,9% | 1,8%; 18,3% | 21,8% |
| Fan-In > 0 | 5 | 366 | 211 | 57,7% | 17,2%; 50,0% | 41,8% | 3,6%; 17,2% | 13,7% |
| Fan-In > 0 | 6 | 365 | 212 | 58,1% | 16,7%; 50,0% | 39,3% | 3,8%; 19,6% | 20,3% |
| sin Fan-In y con código | todos | 400 | 169 | 42,2% | 0,0%; 50,0% | 20,1% | 0,0%; 19,1% | 7,5% |

## 6. Intentos del sorteo (dato)

Tasa de reemplazo: intentos inválidos que se consumieron antes de completar cada tramo, sobre n del tramo.

| Muestra | Tramo | Intentos | Inválidos | % inválidos | n | Inválidos consumidos | Tasa de reemplazo | download_error | low_coverage | no_code | timeout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Fan-In > 0 | 1 | 512 | 50 | 9,8% | 400 | 44 | 11,0% | 3 | 19 | 28 | 0 |
| Fan-In > 0 | 2 | 510 | 25 | 4,9% | 399 | 20 | 5,0% | 1 | 16 | 8 | 0 |
| Fan-In > 0 | 3 | 506 | 36 | 7,1% | 396 | 31 | 7,8% | 1 | 21 | 14 | 0 |
| Fan-In > 0 | 4 | 494 | 37 | 7,5% | 386 | 33 | 8,5% | 1 | 20 | 16 | 0 |
| Fan-In > 0 | 5 | 468 | 41 | 8,8% | 366 | 35 | 9,6% | 0 | 18 | 23 | 0 |
| Fan-In > 0 | 6 | 467 | 57 | 12,2% | 365 | 52 | 14,2% | 0 | 28 | 28 | 1 |
| sin Fan-In y con código | 0 | 512 | 78 | 15,2% | 400 | 72 | 18,0% | 2 | 25 | 50 | 1 |

**Ajuste 9: MAL-ID y 2024 en los descartados y en los aceptados.**

| Muestra | Intentos | Paquetes | Con MAL-ID | Creados en 2024 | Motivos |
|---|---|---|---|---|---|
| Fan-In > 0 | descartados | 246 | 1 (0,4%) | 117 (47,6%) | low_coverage 122; no_code 117; download_error 6; timeout 1 |
| Fan-In > 0 | aceptados (en la muestra) | 2.312 | 11 (0,5%) | 195 (8,4%) |  |
| sin Fan-In y con código | descartados | 78 | 4 (5,1%) | 18 (23,1%) | no_code 50; low_coverage 25; download_error 2; timeout 1 |
| sin Fan-In y con código | aceptados (en la muestra) | 400 | 4 (1,0%) | 51 (12,8%) |  |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Fan-In > 0: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv) | ok | 2.312 paquetes; 0 recuperados |
| Fan-In > 0: todos los paquetes de la muestra tienen métricas | ok | 0 sin métricas |
| sin Fan-In y con código: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv) | ok | 400 paquetes; 0 recuperados |
| sin Fan-In y con código: todos los paquetes de la muestra tienen métricas | ok | 0 sin métricas |
| Fan-In > 0: los mismos paquetes, tramo y orden que muestra_alineacion.csv | ok | 2.312 filas |
| Fan-In > 0: el grupo de uso coincide con muestra_alineacion.csv | ok | 2.312 de 2.312 |
| Sin Fan-In: todos están en A y tienen Fan-In 0 en el registro | ok | 400 en A; 400 con Fan-In 0 |
| La composición suma el total de cada muestra | ok | 2.312 y 400 |
| Las partes de .d.ts están entre 0 y 1 | ok |  |
| Y2-1 no compara grupos de uso en ninguna métrica | ok | inestabilidad, centralidad y .d.ts sin grupo |
