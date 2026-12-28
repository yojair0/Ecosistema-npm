# x5, bloque C2, con la muestra final (v2)

**Exploratorio: el bloque C2 de x5 con la muestra final de tu compañera. Solo conteos, sin nombres de cuentas y sin lecturas.** No toca la carpeta de x5, sus lecturas congeladas ni `bloques.json`.

Muestra: `data/sample_jtmetrics/sample.csv` del commit 8d2c652, 2.284 paquetes con Fan-In externo > 0.

## C2. Cuentas en la muestra, como en x5 (cuentas de 3c y 2c)

| Tramo | Muestra | Con cuenta observada | Sin cuenta | Cuentas distintas | Cuentas con 2 o más paquetes | Paquetes en esas cuentas | Máximo de paquetes de una cuenta |
|---|---|---|---|---|---|---|---|
| 1 | 400 | 394 | 6 | 370 | 7 | 31 | 19 |
| 2 | 398 | 397 | 1 | 349 | 12 | 60 | 36 |
| 3 | 392 | 389 | 3 | 317 | 20 | 92 | 43 |
| 4 | 378 | 378 | 0 | 280 | 20 | 118 | 67 |
| 5 | 356 | 356 | 0 | 245 | 28 | 139 | 55 |
| 6 | 360 | 359 | 1 | 199 | 38 | 198 | 58 |
| muestra entera | 2.284 | 2.273 | 11 | 1.564 | 179 | 888 | 278 |

En la muestra entera, 179 cuentas tienen 2 o más paquetes y reúnen 888; 139 de esas cuentas aparecen en más de un tramo.

## Dato: sumando las descargas de las muestras

Las mismas cuentas más las bajadas para la muestra sin Fan-In (`npm_user_zero`) y para las muestras v2 (`npm_user_v2`), si existen. No reemplaza la tabla de arriba.

| Tramo | Muestra | Con cuenta observada | Sin cuenta | Cuentas distintas | Cuentas con 2 o más paquetes | Paquetes en esas cuentas | Máximo de paquetes de una cuenta |
|---|---|---|---|---|---|---|---|
| 1 | 400 | 399 | 1 | 375 | 7 | 31 | 19 |
| 2 | 398 | 398 | 0 | 350 | 12 | 60 | 36 |
| 3 | 392 | 391 | 1 | 319 | 20 | 92 | 43 |
| 4 | 378 | 378 | 0 | 280 | 20 | 118 | 67 |
| 5 | 356 | 356 | 0 | 245 | 28 | 139 | 55 |
| 6 | 360 | 359 | 1 | 199 | 38 | 198 | 58 |
| muestra entera | 2.284 | 2.281 | 3 | 1.571 | 180 | 890 | 278 |

Con las descargas: 2.281 de 2.284 con cuenta observada (antes 2.273).

**Fuentes de cuentas:**

| Fuente | Paquetes con cuenta | De ellos, en la muestra |
|---|---|---|
| 3c | 2.360.561 | 2.079 |
| 2c | 382.883 | 194 |
| npm_user_zero | 150 | 0 |
| npm_user_v2 | 130 | 8 |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Lo de tu compañera se lee en el commit esperado | ok | 8d2c652 (esperado 8d2c652) |
| La muestra tiene todos sus nombres (los vacíos se recuperan de attempts.csv) | ok | 2.284 paquetes; 0 recuperados |
| Todas las filas de sample.csv están en la muestra (in_sample) | ok | 2.284 de 2.284 |
| Cada paquete aparece una sola vez en la muestra | ok |  |
| Están las cuentas de 3c y de 2c (las de x5) | ok | 3c, 2c, npm_user_zero, npm_user_v2 |
| Un paquete que está en 3c y en 2c tiene la misma cuenta en las dos | ok | 0 en las dos |
| Un paquete que está en varias fuentes tiene la misma cuenta en todas | ok | 0 en más de una |
| x5: con cuenta + sin cuenta = muestra, y los tramos suman la muestra entera | ok |  |
| con_descargas: con cuenta + sin cuenta = muestra, y los tramos suman la muestra entera | ok |  |
| Los CSV solo tienen conteos (ninguna columna con nombres) | ok |  |
