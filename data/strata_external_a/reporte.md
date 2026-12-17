# Su estratificación con el Fan-In externo contado solo en A

**Sensibilidad, solo conteos.** Aplica sus cortes finales al Fan-In externo contado solo con dependientes de A. No cambia sus tramos, su población ni su muestra. Lo de tu compañera se leyó de `Ecosistema-npm-revision` (commit 8d2c652), sin modificarlo ni correr sus scripts.

## Definición

- **Sus tramos:** "6 tramos, con pico", cortes 1, 4, 19, 70, 207, 502, asignados con `fan_in_external` (dependientes de producción fuera de su scope, en todo el registro).
- **Externo en A:** `f − misma_familia` de x3 con familias, es decir, los dependientes de producción que están en A y fuera de su familia. Vale 0 si el paquete no está en x3 con familias (Fan-In limpio 0).
- Se asigna con los mismos cortes. "Externo en A = 0" significa que pasaría al grupo sin Fan-In.

## Su población (402.326 paquetes)

| Tramo (el suyo) | Paquetes | Externo en A = 0 | Bajan | Suben | Iguales | % a externo A 0 | % cambia de tramo |
|---|---|---|---|---|---|---|---|
| 1 (1 a 3) | 296.427 | 7.518 | 0 | 0 | 288.909 | 2,5% | 0,0% |
| 2 (4 a 18) | 73.499 | 136 | 1.660 | 0 | 71.703 | 0,2% | 2,3% |
| 3 (19 a 69) | 18.827 | 72 | 1.133 | 0 | 17.622 | 0,4% | 6,0% |
| 4 (70 a 206) | 6.830 | 234 | 322 | 0 | 6.274 | 3,4% | 4,7% |
| 5 (207 a 501) | 3.197 | 80 | 208 | 0 | 2.909 | 2,5% | 6,5% |
| 6 (502 o más) | 3.546 | 36 | 226 | 0 | 3.284 | 1,0% | 6,4% |
| **Total** | 402.326 | 8.076 | 3.549 | 0 | 390.701 | 2,0% | 0,9% |

De los 8.076 con externo en A = 0, 7.302 no están en G1 limpio (Fan-In limpio 0) y 774 tienen todos sus dependientes de A en su familia. La matriz tramo × tramo está en `matriz.csv`.

## Su muestra de JTMetrics (2.284 paquetes)

| Tramo (el suyo) | Paquetes | Externo en A = 0 | Bajan | Suben | Iguales | % a externo A 0 | % cambia de tramo |
|---|---|---|---|---|---|---|---|
| 1 (1 a 3) | 400 | 13 | 0 | 0 | 387 | 3,2% | 0,0% |
| 2 (4 a 18) | 398 | 1 | 5 | 0 | 392 | 0,3% | 1,3% |
| 3 (19 a 69) | 392 | 4 | 28 | 0 | 360 | 1,0% | 7,1% |
| 4 (70 a 206) | 378 | 5 | 20 | 0 | 353 | 1,3% | 5,3% |
| 5 (207 a 501) | 356 | 2 | 27 | 0 | 327 | 0,6% | 7,6% |
| 6 (502 o más) | 360 | 0 | 21 | 0 | 339 | 0,0% | 5,8% |
| **Total** | 2.284 | 25 | 101 | 0 | 2.158 | 1,1% | 4,4% |

La lista por paquete está en `muestra_paquetes.csv`.

## Paquetes con externo en A mayor que `fan_in_external`

| Paquete | fan_in | fan_in_internal (05) | fan_in_external | f (en A) | misma_familia (en A) | Externo en A | Tramo suyo → externo A | Dependientes de su familia fuera de A |
|---|---|---|---|---|---|---|---|---|
| @beisen/beisen-scroll-bar | 72 | 5 | 67 | 72 | 3 | 69 | 3 → 3 | `@beisen/Transfer`, `@beisen/Tree` |

Esos dependientes tienen otro registro con el mismo nombre en minúsculas (por eso quedan fuera de A, por nombre repetido). Su 05 cuenta `fan_in_internal` con el primer registro de cada nombre que tiene dependencias, y su `fan_in` sale del 03, que usa el último. Aquí el primero depende del paquete y el último no, así que su `fan_in_external` (= `fan_in` − `fan_in_internal`) queda por debajo. La revisión completa está en `revision_05/reporte.md`. Se informa y no se corrige.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Los cortes de strata.csv coinciden con su run_metadata.json | ok | 1, 4, 19, 70, 207, 502 |
| Su población: fan_in_external > 0 en population_with_families = suma de n de strata.csv | ok | 402.326 y 402.326 |
| Paquetes por tramo iguales a los n de strata.csv | ok | 296.427, 73.499, 18.827, 6.830, 3.197, 3.546 |
| Sus dos parquets: mismos nombres, en el mismo orden, y mismos valores en las columnas comunes que population_with_families separado por fan_in_external (> 0 y = 0) | ok | positivo: 402.326 filas, 25 columnas (todas en la nuestra, mismo orden), mismos valores y orden de filas; solo nuestras: self_deps, file_count, unpacked; cero: 3.677.971 filas, 25 columnas (todas en la nuestra, mismo orden), mismos valores y orden de filas; solo nuestras: self_deps, file_count, unpacked |
| Externo en A ≥ 0 | ok |  |
| Cada paquete con externo en A > fan_in_external se explica por dependientes de su familia fuera de A, que 05 cuenta en fan_in_internal | ok | 1 paquetes; explicados 1 |
| Muestra: todos sus paquetes están en su población | ok | 2.284 paquetes; 0 nombres recuperados |
| Muestra: su tramo es el que dan sus cortes con fan_in_external | ok | 2.284 iguales |
| Muestra: su fan_in_external es el de population_with_families | ok |  |
| En la población, por tramo: externo A 0 + bajan + suben + iguales = n | ok |  |
| En la muestra, por tramo: externo A 0 + bajan + suben + iguales = n | ok |  |
