# Versión anterior (3e35e2c) frente a versión final (8d2c652) de tu compañera

**Dato, sin lectura.** Pone lado a lado nuestros análisis sobre la versión anterior de tu compañera (commit 3e35e2c, "v1") y sobre su versión final (commit 8d2c652, "v2"). Solo lee salidas ya hechas: no recalcula nada ni cambia ninguna lectura o decisión.

**Qué cambió en lo suyo:** la población pasa del Fan-In del registro a `fan_in_external` (sin el uso por su familia); los cortes, por eso; las dos muestras se sortearon de nuevo; los `.d.ts` ya no se miden. **Qué cambió en lo nuestro:** "interno" y "externo" se miden ahora sin la familia (en v1, "interno" incluía el uso por la familia), y la columna (a) es el externo en A en vez del Fan-In limpio.

## Resumen por sección

| Sección | Igual | Cambia | Dato | Solo en v1 | Solo en v2 |
|---|---|---|---|---|---|
| 1. Población y cortes | 2 | 18 | 0 | 0 | 0 |
| 2. Columnas de alineación | 28 | 11 | 0 | 8 | 0 |
| 3. Muestras | 2 | 6 | 2 | 0 | 0 |
| 4. Sensibilidad (a) | 1 | 15 | 0 | 0 | 0 |
| 5. Grupos de uso (y1) | 2 | 26 | 0 | 0 | 0 |
| 6. Cuentas y C2 | 4 | 49 | 0 | 0 | 7 |
| 7. Lecturas por tramo (strata_relations) | 438 | 39 | 0 | 80 | 0 |
| 7b. Cifras por tramo (dato) | 0 | 0 | 276 | 46 | 0 |
| 8. Lecturas de la caracterización (y2) | 11 | 15 | 0 | 4 | 0 |
| 8b. Por métrica (y2) | 40 | 26 | 0 | 4 | 0 |
| 8c. Cifras por métrica (dato) | 0 | 0 | 86 | 6 | 0 |

"Dato" son cifras continuas, que siempre difieren un poco; la tabla completa, fila por fila, está en `comparacion.csv`.

## 1. Población y cortes

| Tramo | v1: Fan-In del registro | v1: paquetes (G1) | v2: Fan-In externo | v2: paquetes (G1) | G3 (a), v1 | G3 (a), v2 |
|---|---|---|---|---|---|---|
| 1 | 1 a 3 | 516.849 | 1 a 3 | 296.427 | 217.127 | 217.127 |
| 2 | 4 a 12 | 109.911 | 4 a 18 | 73.499 | 48.191 | 54.941 |
| 3 | 13 a 49 | 34.367 | 19 a 69 | 18.827 | 17.269 | 12.991 |
| 4 | 50 a 163 | 10.975 | 70 a 206 | 6.830 | 6.638 | 4.859 |
| 5 | 164 a 453 | 4.179 | 207 a 501 | 3.197 | 2.751 | 2.388 |
| 6 | 454 o más | 4.092 | 502 o más | 3.546 | 3.093 | 2.763 |
| **Total** |  | 680.373 |  | 402.326 | 295.069 | 295.069 |

G3 tiene el mismo número de paquetes en las dos versiones, en las columnas base, (a), (b) y (c): sin familia, `fan_in_internal` es 0, así que el Fan-In externo es el Fan-In del registro y el externo en A es el Fan-In limpio (ver las verificaciones). **En G3, lo que cambia entre versiones se debe solo a los cortes.**

## 2. Muestras

| Tramo | Fan-In > 0, v1 | Fan-In > 0, v2 |
|---|---|---|
| 1 | 400 | 400 |
| 2 | 399 | 398 |
| 3 | 396 | 392 |
| 4 | 386 | 378 |
| 5 | 366 | 356 |
| 6 | 365 | 360 |
| **Total** | 2.312 | 2.284 |

Paquetes en las dos muestras con Fan-In > 0: 125. En las dos muestras sin Fan-In y con código (400 y 400): 0.

## 3. Sensibilidad de los tramos a la columna (a)

v1: Fan-In limpio. v2: externo en A (AA.4). "Salen" pasarían al grupo sin Fan-In; "bajan" cambian a un tramo más bajo. Ningún paquete sube en ninguna de las dos.

|  | v1 | v2 |
|---|---|---|
| Población G1: salen | 11.949 | 8.076 |
| Población G1: bajan | 4.857 | 3.549 |
| Muestra, tramo 1: salen / bajan | 8 / 0 | 13 / 0 |
| Muestra, tramo 2: salen / bajan | 0 / 14 | 1 / 5 |
| Muestra, tramo 3: salen / bajan | 0 / 18 | 4 / 28 |
| Muestra, tramo 4: salen / bajan | 11 / 24 | 5 / 20 |
| Muestra, tramo 5: salen / bajan | 1 / 25 | 2 / 27 |
| Muestra, tramo 6: salen / bajan | 1 / 9 | 0 / 21 |
| **Muestra: salen / bajan** | 21 / 90 | 25 / 101 |

## 4. Grupos de uso en la muestra con Fan-In > 0

El significado cambió: en v1, "interno" es "usado solo por su familia o su autor"; en v2, "usado fuera de su familia solo por su propia cuenta".

| Tramo | Interno, v1 | Interno, v2 | Externo, v1 | Externo, v2 | No se sabe, v1 | No se sabe, v2 | Fuera, v1 | Fuera, v2 |
|---|---|---|---|---|---|---|---|---|
| 1 | 309 | 232 | 83 | 154 | 0 | 1 | 8 | 13 |
| 2 | 187 | 79 | 212 | 318 | 0 | 0 | 0 | 1 |
| 3 | 100 | 17 | 295 | 369 | 1 | 2 | 0 | 4 |
| 4 | 30 | 3 | 344 | 370 | 1 | 0 | 11 | 5 |
| 5 | 4 | 0 | 359 | 354 | 2 | 0 | 1 | 2 |
| 6 | 0 | 1 | 364 | 358 | 0 | 1 | 1 | 0 |
| **Total** | 630 | 332 | 1.657 | 1.923 | 4 | 4 | 21 | 25 |

"Fuera": Fan-In limpio 0 en v1; externo en A = 0 en v2.

## 5. Cuentas y C2

|  | v1 | v2 |
|---|---|---|
| Fan-In > 0: paquetes con cuenta | 2.299 de 2.312 | 2.281 de 2.284 |
| Sin Fan-In y con código: paquetes con cuenta | 400 de 400 | 400 de 400 |
| Cuenta A en la muestra con Fan-In > 0 | 282 | 278 |
| Cuenta A en la muestra sin Fan-In | 13 | 18 |
| Cuenta A en el tramo 1 | 25 | 19 |
| Cuenta A en el tramo 2 | 36 | 36 |
| Cuenta A en el tramo 3 | 45 | 43 |
| Cuenta A en el tramo 4 | 48 | 67 |
| Cuenta A en el tramo 5 | 52 | 55 |
| Cuenta A en el tramo 6 | 76 | 58 |
| C2 (3c y 2c), muestra entera: con_cuenta | 2.299 | 2.273 |
| C2 (3c y 2c), muestra entera: sin_cuenta | 13 | 11 |
| C2 (3c y 2c), muestra entera: cuentas | 1.644 | 1.564 |
| C2 (3c y 2c), muestra entera: cuentas_con_2_o_mas | 176 | 179 |
| C2 (3c y 2c), muestra entera: paquetes_en_esas_cuentas | 831 | 888 |
| C2 (3c y 2c), muestra entera: max_paquetes_por_cuenta | 282 | 278 |
| C2 (3c y 2c), muestra entera: cuentas_en_mas_de_un_tramo | 147 | 139 |

v1 toma la cobertura de y1 (corrido después de E4); v2, la de y2 (corrido después de AA.6). C2 usa solo 3c y 2c en las dos versiones; la fila con las descargas de v2 está en `comparacion.csv`.

## 6. Lecturas por tramo (strata_relations)

| Lectura | Igual | Cambia | Dato | Solo en v1 | Solo en v2 |
|---|---|---|---|---|---|
| L-A | 5 | 4 | 0 | 2 | 0 |
| L-B | 191 | 1 | 0 | 32 | 0 |
| L-C | 94 | 2 | 0 | 16 | 0 |
| L-D | 148 | 32 | 0 | 30 | 0 |

Por población (lecturas que cambian, de las que existen en las dos versiones):

| Población | L-B | L-C | L-D |
|---|---|---|---|
| G3 | 1 de 64 | 0 de 32 | 3 de 60 |
| P2 | 0 de 64 | 2 de 32 | 22 de 60 |
| G1 | 0 de 64 | 0 de 32 | 7 de 60 |

En G3, las cuatro columnas tienen los mismos paquetes y el mismo Fan-In en las dos versiones, así que sus cambios vienen solo de los cortes. En P2 y G1 cambian también los paquetes de cada columna (por ejemplo, P2 (a) tiene 373.355 paquetes en v1 y 99.181 en v2). La columna `c_sin_b` ((c) sin (b)) solo se calculó en v1.

**Lecturas que cambian en G3** (los mismos paquetes; cambian solo los cortes):

| Lectura | v1 | v2 |
|---|---|---|
| L-B frente a Versiones: G3 base, Mantenedores | menos que Versiones | igual que Versiones |
| L-D: G3 a, Palabras clave con Fan-In | se mantiene dentro de los tramos | depende del peso de los tramos |
| L-D: G3 b, En GitHub con Fan-In | la relación es entre tramos | se mantiene dentro de los tramos |
| L-D: G3 c, Fan-Out con Fan-In | depende del peso de los tramos | la relación es entre tramos |

**L-A (si una columna de alineación importa):**

| Paso | v1 | v2 | Estado |
|---|---|---|---|
| G1 a → b | sí | sí | igual |
| G1 a → c_sin_b | sí | — | solo en v1 |
| G1 b → c | sí | sí | igual |
| G1 base → a | sí | no | cambia |
| G3 a → b | sí | sí | igual |
| G3 b → c | sí | sí | igual |
| G3 base → a | no | sí | cambia |
| P2 a → b | sí | sí | igual |
| P2 a → c_sin_b | sí | — | solo en v1 |
| P2 b → c | sí | no | cambia |
| P2 base → a | sí | no | cambia |

## 7. Lecturas de la caracterización de las muestras (y2)

La lectura de L-0 se compara sin el nombre del grupo que la versión final agregó a su texto ("los paquetes sin Fan-In y con código ...").

| Lectura | Variante | v1 | v2 | Estado |
|---|---|---|---|---|
| L-U | principal | no se asocia (2 de 5) | no se asocia (0 de 5) | igual |
| L-U | sin la cuenta A | no se asocia (2 de 5) | no se asocia (0 de 5) | igual |
| **L-U** | **final (ajuste 1)** | **no se asocia** | **no se asocia** | **igual** |
| L-K | principal | la estructura interna se agrupa por cuenta (5 de 5) | mixto (3 de 5) | cambia |
| L-K | sin la cuenta A | la estructura interna se agrupa por cuenta (5 de 5) | la estructura interna se agrupa por cuenta (5 de 5) | igual |
| **L-K** | **final (ajuste 1)** | **la estructura interna se agrupa por cuenta** | **depende de la cuenta A** | **cambia** |
| L-S | principal | no se agrupa (0 de 5) | mixto (3 de 5) | cambia |
| L-S | sin la cuenta A | no se agrupa (1 de 5) | no se agrupa (0 de 5) | igual |
| **L-S** | **final (ajuste 1)** | **no se agrupa** | **depende de la cuenta A** | **cambia** |
| L-0 | principal | se parecen más a los usados por otros (1 de 5) | se parecen más a los de uso solo interno (4 de 5) | cambia |
| L-0 | sin la cuenta A | se parecen más a los usados por otros (2 de 5) | se parecen más a los de uso solo interno (5 de 5) | cambia |
| **L-0** | **final (ajuste 1)** | **se parecen más a los usados por otros** | **se parecen más a los de uso solo interno** | **cambia** |

Para L-0, "métricas" cuenta las que quedan más cerca del interno.

**Robustez:**

| Robustez | v1 | v2 | Estado |
|---|---|---|---|
| L-0, loc y n_files sin .d.ts: lectura | se parecen más a los usados por otros | — | solo en v1 |
| L-0, solo sin familia: lectura | se parecen más a los usados por otros | se parecen más a los de uso solo interno | cambia |
| L-U, cuentas con igual peso: lectura | no se asocia | no se asocia | igual |
| L-U, loc y n_files sin .d.ts: lectura | no se asocia | — | solo en v1 |
| L-U, solo sin familia: lectura | no se asocia | no se asocia | igual |
| L-0, loc y n_files sin .d.ts: frente a la principal | se sostiene | — | solo en v1 |
| L-0, solo sin familia: frente a la principal | se sostiene | se sostiene | igual |
| L-U, cuentas con igual peso: frente a la principal | se sostiene | se sostiene | igual |
| L-U, loc y n_files sin .d.ts: frente a la principal | se sostiene | — | solo en v1 |
| L-U, solo sin familia: frente a la principal | se sostiene | se sostiene | igual |

**Por métrica (principal):**

| Métrica | Versión | L-U1: interno frente a externo | ICC por cuenta (se agrupa) | ICC sin la cuenta A (se agrupa) | Scope: se agrupa | L-0: más cerca de (δ frente al interno / externo) |
|---|---|---|---|---|---|---|
| Líneas de código (loc) | v1 | no difiere (δ 0,032) | 0,400 (sí) | 0,467 (sí) | no | externo (δ -0,144 / 0,018) |
|  | v2 | no difiere (δ -0,003) | 0,419 (sí) | 0,452 (sí) | no | interno (δ -0,012 / -0,059) |
| Archivos (n_files) | v1 | difiere dentro de los tramos (δ 0,152) | 0,324 (sí) | 0,505 (sí) | no | externo (δ -0,124 / 0,103) |
|  | v2 | no difiere (δ -0,021) | 0,245 (sí) | 0,421 (sí) | no | interno (δ -0,018 / -0,067) |
| Importaciones internas por archivo | v1 | no difiere (δ -0,044) | 0,134 (sí) | 0,309 (sí) | no | externo (δ -0,102 / -0,020) |
|  | v2 | no difiere (δ -0,013) | 0,118 (no) | 0,343 (sí) | sí | externo (δ -0,092 / -0,086) |
| % de archivos conectados | v1 | difiere dentro de los tramos (δ -0,115) | 0,255 (sí) | 0,394 (sí) | no | externo (δ -0,080 / -0,071) |
|  | v2 | no difiere (δ -0,028) | 0,272 (sí) | 0,437 (sí) | sí | interno (δ -0,096 / -0,098) |
| Inestabilidad media | v1 | no difiere (δ -0,002) | 0,198 (sí) | 0,274 (sí) | no | interno (δ -0,013 / -0,105) |
|  | v2 | no difiere (δ -0,122) | 0,181 (no) | 0,297 (sí) | sí | interno (δ -0,069 / -0,119) |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Las salidas que se comparan terminaron con status ok | ok | strata_relations v1: ok, strata_relations v2: ok, y1 v1: ok, y1 v2: ok, y2 v1: ok, y2 v2: ok |
| Las dos versiones tienen el mismo número de tramos | ok | 6 y 6 |
| v1: G1 (base) por tramo suma lo de alineacion.csv | ok | 680.373 |
| v1: G3 (a) por tramo suma lo de alineacion.csv | ok | 295.069 |
| v2: G1 (base) por tramo suma lo de alineacion.csv | ok | 402.326 |
| v2: G3 (a) por tramo suma lo de alineacion.csv | ok | 295.069 |
| G3 tiene el mismo número de paquetes en las dos versiones en las columnas base, (a), (b) y (c) | ok |  |
| Sin familia (scope_size < 2), fan_in_external = fan_in en todos los paquetes, así que G3 base es el mismo conjunto en las dos versiones | ok | 300.348 paquetes con Fan-In > 0 |
| v1: la muestra con Fan-In > 0 tiene los mismos paquetes en strata_relations y en y1 | ok | 2.312 y 2.312 |
| v2: la muestra con Fan-In > 0 tiene los mismos paquetes en strata_relations y en y1 | ok | 2.284 y 2.284 |
| v2: la columna (a) de G1 reproduce la población de AA.4 (salen = externo en A 0; cambian = bajan) | ok | 8.076 y 3.549 |
| v2: la muestra de strata_relations_v2 reproduce la muestra de AA.4 | ok | salen 25, bajan 101 |
| La suma de los grupos de y1 es la muestra con Fan-In > 0 | ok | v1 2.312, v2 2.284 |
| v2: la cuenta A por tramo de paquetes.parquet es la de cuenta_a_por_tramo.csv, y suma su total | ok | 19, 36, 43, 67, 55, 58 |
| v1: la cuenta A por tramo suma su total | ok | 282 |
| v1: en C2, con cuenta + sin cuenta = muestra | ok | 2.312 |
| v2: en C2, con cuenta + sin cuenta = muestra | ok | 2.284 |
| Cada fila tiene un estado válido | ok | 1.252 |
| Ningún elemento se repite dentro de su sección | ok |  |
