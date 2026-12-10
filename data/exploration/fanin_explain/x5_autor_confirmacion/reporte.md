# x5: confirmación de x4 (exploratorio-confirmatorio)

**Exploratorio-confirmatorio: confirma x4 con datos y diseños nuevos; no cambia ninguna decisión.** Lecturas: `lecturas_fijadas.md`, huella `499707144018887a…` (verificadas).

**Exploratorio-confirmatorio: confirma x4 con datos y diseños nuevos; no cambia ninguna decisión.**

Este texto se escribió y se congeló (SHA-256 en `lecturas_fijadas.sha256`) antes de correr cualquier bloque. No se
cambia después. Lo que se vea después de correr va en la sección "Visto después, sin prueba" del reporte.

**Población principal (la de x4):** G3 limpio con algún dependiente de otra cuenta (`solo_mismo_autor` = no), con el
Fan-In de otros autores. **Medida 1:** ρ de Spearman entre el Fan-In del paquete y el promedio del log del Fan-In de los
demás paquetes de su cuenta, con intervalo del 95% por bootstrap por cuenta (1.000 réplicas). **Medida 2:** ICC del
log del Fan-In entre cuentas, frente a 1.000 permutaciones. Semilla 20261124.

**Criterio doble** (B2, B4, A1 y A3): (i) el ICC supera el máximo de las 1.000 permutaciones; (ii) el intervalo del
95% de |ρ de la medida 1| − |ρ de Versiones| (mismo subconjunto, mismas réplicas) queda entero sobre 0.

## Regla global de síntesis
- A2 se cumple si su lectura es "el autor predice más que el perfil del paquete" o "el autor predice más que todo lo
  anterior" ("depende del peso de los años" no se cumple). A1 se cumple solo con "se replica". B1 se cumple con "el
  autor agrega algo más allá del perfil".
- **"Confirmado"**: se cumplen A2, A1 y B1.
- **"Confirmado en parte"**: se cumple solo una de A1 o A2. Si se cumplen A1 y A2 pero no B1: **"confirmado en
  parte, sin B1"**.
- **"No confirmado"**: fallan A1 y A2.
- B2, B3 y B4 se informan como robustez y no entran en la regla.
- Mientras A1 esté pendiente, el reporte dice **"síntesis pendiente de A1"** y muestra solo lo que ya se cumple.

## B. Amenazas, en la población principal (subconjunto con cuentas de 2 o más paquetes)
**B1, más allá del perfil.** Regresión lineal sobre rangos (rangos promedio). Modelo 0: rango del Fan-In sobre las 7
variables del perfil y el Fan-Out. Modelo 1: lo mismo más la medida 1 (el promedio de los demás paquetes de la
cuenta). ΔR² = R²₁ − R²₀. Referencia: 1.000 permutaciones de las cuentas; en cada una, la medida 1 se recalcula con
cuentas al azar (mismos tamaños) y se reajusta el modelo 1. Como dato, el intervalo de ΔR² por bootstrap por cuenta
(con modelos anidados ΔR² no puede ser negativo, así que ese intervalo no sirve como criterio; se cambió antes de
congelar estas lecturas). ICC por cuenta de los residuos del modelo 0, frente a 1.000 permutaciones.
- "el autor agrega algo más allá del perfil": el ΔR² observado supera el máximo de las permutaciones **y** el ICC
  residual supera el máximo de su permutación.
- Si se cumple solo una: "el autor agrega algo en parte" (se dice cuál). Si ninguna: "el autor no agrega más allá
  del perfil".

**B2, uso conjunto a nivel de cuenta.** El Fan-In B2 de un paquete p de la cuenta a cuenta las cuentas dependientes
distintas b (observadas, b ≠ a) cuyo conjunto de paquetes depende de un solo paquete de a, que es p. Población: la
principal con Fan-In B2 ≥ 1. Con el criterio doble: las dos, "x4 se sostiene sin el uso conjunto"; una, "x4 se
sostiene en parte sin el uso conjunto"; ninguna, "x4 no se sostiene sin el uso conjunto". **Que x4 no se sostenga sin
el uso conjunto no prueba que el efecto sea artificial: usar varios paquetes del mismo autor también puede ser
confianza en el autor. B2 es una cota conservadora.**

**B3, por tamaño de cuenta** (paquetes de la cuenta en la población: 2 a 3, 4 a 10, 11 a 100, más de 100). Medidas 1
y 2 dentro de cada banda, con la permutación dentro de la banda. **Descriptivo, sin lectura.** La banda de más de 100
paquetes (37 cuentas) se informa sin interpretarla.

**B4, sin cuentas en ráfaga** (definición y umbrales de la etapa 4). Salen todos los paquetes de las cuentas con algún
paquete en ráfaga en 3c. Con el criterio doble: "x4 se sostiene sin las cuentas en ráfaga", "x4 se sostiene en parte
sin las cuentas en ráfaga" o "x4 no se sostiene sin las cuentas en ráfaga". Como dato: sacar solo los paquetes en
ráfaga.

## A2. Predicción hacia adelante (población principal)
Predictor: el promedio del log del Fan-In de otros autores de los paquetes de su cuenta en la población creados
**estrictamente antes** que él (por `created_s`; los creados en el mismo segundo no se cuentan entre sí). **El Fan-In
de los anteriores es el de hoy, no el del momento de publicar el paquete.** ρ de Spearman con el Fan-In del paquete
dentro de cada año de creación (años con n ≥ 4), combinado con z de Fisher de dos formas: ponderado por n − 3 y con
los años pesando igual. Referencias: Versiones y Dependientes de desarrollo, con el mismo combinado. Intervalos por
bootstrap por cuenta, pareados.
- "el autor predice más que el perfil del paquete": el intervalo de |ρ del predictor| − |ρ de Versiones| queda entero
  sobre 0; "el autor predice más que todo lo anterior": además supera a Dependientes de desarrollo; si no supera a
  Versiones: "el autor no predice más que el perfil". La lectura vale solo si las dos ponderaciones coinciden; si no,
  **"depende del peso de los años"**.
- Sensibilidad, como dato: el promedio de los anteriores sin los dependientes que también usan el paquete que se
  predice (con log(1 + ·), y el predictor principal también con log(1 + ·) al lado).

## A3. Réplica con descargas (diseño; se corre cuando existan las descargas de la VM)
Medidas 1 y 2 de x4 en la población principal, con log(1 + descargas) en lugar del Fan-In. Con el criterio doble: las
dos, "se replica con descargas"; una, "se replica en parte con descargas"; ninguna, "no se replica con descargas".

## A1. Réplica en familias (P2, después de x3 con familias)
x4 en P2 con el Fan-In "otros" (ni de la misma familia ni de la misma cuenta). Predicción: (i) el ICC entre cuentas
supera el máximo de 1.000 permutaciones; (ii) la medida 1 supera a Versiones, con el intervalo de la diferencia
entero sobre 0. Las dos: **"se replica"**; una: **"se replica en parte"**; ninguna: **"no se replica"**. Riesgo
declarado ahora: en P2 la cuenta y la familia casi coinciden y el uso conjunto puede pesar más que en G3; por eso se
informa también A1 con la definición de B2, como dato.

## C. Otras verificaciones
**C1** (en `strata_relations`): el tamaño del ρ combinado dentro de los tramos, con su intervalo, al lado de L-D; no
cambia ninguna lectura. **C2**: cuentas con 2 o más paquetes en la muestra de JTMetrics, por tramo, con las cuentas
de 3c y 2c; solo conteos, sin nombres.

# Resultados

## Síntesis

**confirmado en parte.** Bloques corridos: B, A2, C, A1.

## B. Amenazas (población principal)

Población principal: 141.232 paquetes; subconjunto con cuentas de 2 o más: 101.133 paquetes en 17.867 cuentas.

### B1. Más allá del perfil

![B1](b1_perfil.png)

| Medida | Valor |
|---|---|
| Paquetes (sin vacíos en el perfil) | 101.133 |
| R² modelo 0 (perfil y Fan-Out, en rangos) | 0,218 |
| R² modelo 1 (más la medida 1) | 0,320 |
| ΔR² | 0,1019 |
| ΔR² con cuentas permutadas: media / máximo | 0,0000 / 0,0003 |
| ΔR², IC 95% por bootstrap por cuenta (dato) | [0,0708; 0,1232] |
| ICC del Fan-In sin ajustar (dato) | 0,261 |
| ICC de los residuos del modelo 0 | 0,265 |
| Permutación: media / P99,9 / máximo | -0,000 / 0,006 / 0,006 |

**Lectura B1: el autor agrega algo más allá del perfil.**

### B2 a B4. Las medidas de x4 con cada amenaza

![B2 a B4](b_robustez.png)

| Variante | Paquetes | Cuentas | ρ medida 1 [IC] | ρ Versiones | |ρ m1| − |ρ Versiones|, IC | ICC | Permutación: media / máx. | Lectura |
|---|---|---|---|---|---|---|---|---|
| x4, población principal (referencia) | 101.133 | 17.867 | 0,413 [0,347; 0,441] | 0,145 | [0,164; 0,324] | 0,261 | 0,000 / 0,007 |  |
| B2: uso conjunto a nivel de cuenta | 60.712 | 13.968 | 0,217 [0,190; 0,234] | 0,286 | [-0,093; -0,054] | 0,092 | -0,000 / 0,014 | x4 se sostiene en parte sin el uso conjunto (se cumple (i)) |
| B3: cuentas de 2 a 3 paquetes | 27.193 | 11.985 | 0,296 [0,281; 0,312] | 0,170 | [0,104; 0,148] | 0,313 | -0,000 / 0,026 | descriptivo |
| B3: cuentas de 4 a 10 paquetes | 25.265 | 4.456 | 0,378 [0,359; 0,397] | 0,205 | [0,143; 0,204] | 0,313 | 0,000 / 0,014 | descriptivo |
| B3: cuentas de 11 a 100 paquetes | 34.447 | 1.389 | 0,487 [0,463; 0,509] | 0,045 | [0,387; 0,491] | 0,288 | -0,000 / 0,005 | descriptivo |
| B3: cuentas de más de 100 paquetes | 14.228 | 37 | 0,091 [-0,430; 0,494] | 0,218 | [-0,237; 0,254] | 0,200 | 0,000 / 0,003 | sin interpretar |
| B4: sin las cuentas en ráfaga | 91.889 | 17.802 | 0,416 [0,401; 0,429] | 0,124 | [0,263; 0,321] | 0,280 | -0,000 / 0,008 | x4 se sostiene sin las cuentas en ráfaga |
| B4, dato: sin solo los paquetes en ráfaga | 98.926 | 17.861 | 0,409 [0,364; 0,430] | 0,148 | [0,175; 0,316] | 0,252 | 0,000 / 0,008 | dato |

B2: 38.788 paquetes quedan con Fan-In B2 = 0 y salen; 28.435 aristas no cuentan porque la cuenta del dependiente no es observable. **Que x4 no se sostenga sin el uso conjunto no prueba que el efecto sea artificial: usar varios paquetes del mismo autor también puede ser confianza en el autor. B2 es una cota conservadora.** B4: 194 cuentas de 3c con algún paquete en ráfaga; salen 9.281 paquetes de la población principal. B3 es descriptivo; la banda de más de 100 paquetes se informa sin interpretar.

## A2. Predicción hacia adelante

Paquetes con al menos un paquete anterior de su cuenta en la población: 83.227 (de 141.232); años con n ≥ 4: 17 de 17. **El Fan-In de los anteriores es el de hoy, no el del momento de publicar el paquete.**

![A2](a2_prediccion.png)

| Ponderación | ρ predictor [IC] | ρ Versiones [IC] | ρ Dependientes de desarrollo [IC] | Diferencia con Versiones, IC | Diferencia con Dep. desarrollo, IC | Lectura |
|---|---|---|---|---|---|---|
| ponderado por n − 3 | 0,410 [0,382; 0,440] | 0,236 [0,210; 0,262] | 0,470 [0,437; 0,502] | [0,124; 0,218] | [-0,113; -0,010] | el autor predice más que el perfil del paquete |
| años con igual peso | 0,365 [0,325; 0,424] | 0,275 [0,179; 0,351] | 0,569 [0,467; 0,621] | [0,013; 0,176] | [-0,243; -0,111] | el autor predice más que el perfil del paquete |

**Lectura A2: el autor predice más que el perfil del paquete.**

*Visto después, sin prueba:* A2 se cumple según la regla fijada; sin 2024 la ventaja sobre Versiones es chica y, con igual peso, no queda establecida (ver "Visto después, sin prueba"). No cambia la lectura.

**Sensibilidad (dato, no cambia la lectura):** el promedio de los anteriores sin los dependientes que también usan el paquete que se predice. Las dos columnas usan log(1 + ·) para compararse en la misma escala.

| Ponderación | ρ predictor con log(1 + ·) [IC] | ρ sin dependientes compartidos [IC] |
|---|---|---|
| ponderado por n − 3 | 0,410 [0,382; 0,441] | 0,316 [0,290; 0,335] |
| años con igual peso | 0,366 [0,328; 0,424] | 0,319 [0,268; 0,387] |

**Por año de creación del paquete predicho**

| Año | n | ρ predictor | ρ Versiones | ρ Dep. desarrollo | ρ sin compartidos (dato) |
|---|---|---|---|---|---|
| 2010 | 7 | 0,536 | 0,505 | 0,963 | 0,595 |
| 2011 | 658 | 0,402 | 0,444 | 0,821 | 0,395 |
| 2012 | 1.974 | 0,331 | 0,390 | 0,653 | 0,319 |
| 2013 | 4.902 | 0,343 | 0,403 | 0,621 | 0,336 |
| 2014 | 8.201 | 0,377 | 0,329 | 0,571 | 0,363 |
| 2015 | 10.746 | 0,362 | 0,332 | 0,573 | 0,337 |
| 2016 | 10.818 | 0,401 | 0,344 | 0,505 | 0,383 |
| 2017 | 9.045 | 0,370 | 0,289 | 0,520 | 0,336 |
| 2018 | 6.612 | 0,366 | 0,298 | 0,502 | 0,330 |
| 2019 | 4.863 | 0,337 | 0,271 | 0,472 | 0,309 |
| 2020 | 4.111 | 0,317 | 0,228 | 0,482 | 0,299 |
| 2021 | 3.198 | 0,337 | 0,253 | 0,522 | 0,327 |
| 2022 | 2.464 | 0,327 | 0,245 | 0,478 | 0,309 |
| 2023 | 2.166 | 0,279 | 0,199 | 0,434 | 0,248 |
| 2024 | 11.012 | 0,700 | -0,255 | -0,029 | 0,207 |
| 2025 | 1.377 | 0,245 | 0,193 | 0,361 | 0,227 |
| 2026 | 1.073 | 0,041 | 0,125 | 0,367 | 0,023 |

## C. Otras verificaciones

**C1** está en `data/strata_relations/reporte.md`, sección 6: el ρ de la población y los dos ρ combinados dentro de los tramos, con su intervalo, al lado de la lectura L-D (y en `lecturas_dentro.csv`). No cambia ninguna lectura.

**C2. Cuentas en la muestra de JTMetrics** (cuentas de 2c y 3c; muestra del commit 3e35e2c). Solo conteos, sin nombres.

| Tramo | Muestra | Con cuenta observada | Sin cuenta | Cuentas distintas | Cuentas con 2 o más paquetes | Paquetes en esas cuentas | Máximo de paquetes de una cuenta |
|---|---|---|---|---|---|---|---|
| 1 | 400 | 395 | 5 | 370 | 2 | 27 | 25 |
| 2 | 399 | 399 | 0 | 358 | 7 | 48 | 36 |
| 3 | 396 | 396 | 0 | 341 | 10 | 65 | 45 |
| 4 | 386 | 380 | 6 | 314 | 13 | 79 | 48 |
| 5 | 366 | 364 | 2 | 257 | 29 | 136 | 52 |
| 6 | 365 | 365 | 0 | 202 | 30 | 193 | 76 |
| muestra entera | 2.312 | 2.299 | 13 | 1.644 | 176 | 831 | 282 |

En la muestra entera, 147 de las cuentas con 2 o más paquetes aparecen en más de un tramo.

## A1. Réplica en familias (P2)

Población: los 58.573 paquetes de P2 con algún dependiente "otros" (ni de su familia ni de su cuenta), con ese Fan-In. Cuentas de 3c y 2c. Las filas "Dato" no cambian la lectura.

![A1](a1_familias.png)

| Variante | Paquetes | Grupos | ρ medida 1 [IC] | ρ Versiones | |ρ m1| − |ρ Versiones|, IC | ICC | Permutación: media / máx. | Lectura |
|---|---|---|---|---|---|---|---|---|
| A1: P2 por cuenta, Fan-In "otros" (lectura) | 50.560 | 5.695 | 0,398 [0,067; 0,569] | 0,239 | [-0,171; 0,350] | 0,246 | -0,000 / 0,008 | se replica en parte |
| Dato: P2 agrupando por scope en vez de por cuenta | 51.295 | 6.739 | 0,578 [0,556; 0,598] | 0,238 | [0,298; 0,385] | 0,395 | 0,000 / 0,008 | dato |
| Dato: P2 con la definición de B2, sin aristas de la misma familia | 15.389 | 3.121 | 0,205 [0,007; 0,293] | 0,158 | [-0,146; 0,142] | 0,102 | -0,000 / 0,024 | dato |
| Referencia: G3, población principal (bloque B) | 101.133 | 17.867 | 0,413 [0,347; 0,441] | 0,145 | [0,164; 0,324] | 0,261 | 0,000 / 0,007 |  |

**Lectura A1: se replica en parte.** (En la fila por scope, los grupos son scopes; en las demás, cuentas.)

**Dato: cuánto se superponen cuenta y scope en P2**

| Grupo | Cuentas | Cuentas en más de un scope | Scopes | Scopes con más de una cuenta | Pares cuenta–scope |
|---|---|---|---|---|---|
| P2 (todos con cuenta observada) | 70.341 | 9.313 (170.081 paquetes) | 83.939 | 6.612 (94.167 paquetes) | 94.648 |
| Población de A1 (P2 con Fan-In "otros" ≥ 1) | 13.708 | 1.364 (28.200 paquetes) | 14.017 | 2.315 (28.279 paquetes) | 18.196 |

Dato B2: 34.159 paquetes quedan con Fan-In B2 = 0 y salen; 6.102 aristas no cuentan porque la cuenta del dependiente no es observable.

## A3. Réplica con descargas

Pendiente: no existen los datos de descargas.

## Visto después, sin prueba

- **A2, visto después, sin prueba:** el año en que más cambia el predictor al quitar los dependientes compartidos es 2024 (11.012 paquetes): ρ del predictor 0,700, sin compartidos 0,207, Versiones -0,255, Dependientes de desarrollo -0,029. Con los años pesando igual, ese año pesa 1/17 del combinado; ponderado por n − 3 pesa más.

- **A2 sin 2024 y sin los marcados por v1 (visto después, sin prueba).** Los paquetes excluidos salen de la población por completo: no se predicen ni cuentan como anteriores. Cuando dije que con igual peso la lectura no cambia, me refería a la ponderación de los años (con igual peso, 2024 cuenta como uno de los años), no a sacar 2024; sacar 2024 es la variante de esta tabla. **Estas variantes no cambian ninguna lectura ni la síntesis, cualquiera sea su resultado.**

| Población | Ponderación | ρ predictor [IC] | ρ Versiones [IC] | |ρ predictor| − |ρ Versiones|, IC |
|---|---|---|---|---|
| A2 tal como se fijó (83.227 paquetes) | ponderado por n − 3 | 0,410 [0,382; 0,440] | 0,236 [0,210; 0,262] | [0,124; 0,218] |
| A2 tal como se fijó (83.227 paquetes) | años con igual peso | 0,365 [0,325; 0,424] | 0,275 [0,179; 0,351] | [0,013; 0,176] |
| sin los paquetes de 2024 (72.152 paquetes) | ponderado por n − 3 | 0,354 [0,323; 0,374] | 0,307 [0,276; 0,337] | [0,021; 0,071] |
| sin los paquetes de 2024 (72.152 paquetes) | años con igual peso | 0,338 [0,281; 0,394] | 0,306 [0,200; 0,388] | [-0,055; 0,118] |
| sin los marcados por v1 (76.434 paquetes) | ponderado por n − 3 | 0,374 [0,351; 0,391] | 0,282 [0,251; 0,310] | [0,059; 0,123] |
| sin los marcados por v1 (76.434 paquetes) | años con igual peso | 0,361 [0,316; 0,417] | 0,280 [0,180; 0,359] | [0,004; 0,173] |

- **A1, la cuenta más grande (visto después, sin prueba).** La cuenta con más paquetes en el subconjunto de comparación de A1 es la "cuenta A" de x3 (comparada en memoria con la tabla interna de x3; aquí solo va la etiqueta). Reúne 12.542 de los 50.560 paquetes (24,8%), en 2.598 scopes; la que le sigue reúne el 0,9%. Dentro de ella, el promedio de los demás paquetes casi no varía (desviación estándar 0,0001), así que cuántas veces entra en cada réplica del bootstrap por cuenta mueve mucho a ρ: por eso el intervalo de A1 es ancho. La fila sin esa cuenta usa su propio generador aleatorio. **No cambia ninguna lectura ni la síntesis.**

| Población | Paquetes | Cuentas | ρ medida 1 [IC] | ρ Versiones | |ρ m1| − |ρ Versiones|, IC | ICC (máx. permutación) |
|---|---|---|---|---|---|---|
| A1 tal como se fijó | 50.560 | 5.695 | 0,398 [0,067; 0,569] | 0,239 | [-0,171; 0,350] | 0,246 (0,008) |
| A1 sin esa cuenta | 38.018 | 5.694 | 0,553 [0,527; 0,575] | 0,228 | [0,286; 0,360] | 0,374 (0,012) |

- **Esa cuenta en todo P2 (visto después, sin prueba).** Entre los paquetes de P2 con la cuenta observada, publica 42.495 paquetes en 9.466 scopes y en 12 años de creación distintos (de 2015 a 2026). Por scope tiene una mediana de 2,0 paquetes y un máximo de 685. Solo conteos, sin nombres. **No cambia ninguna lectura ni la síntesis.**

## Límites

- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona.
- Las cuentas en ráfaga y el tamaño de cuenta se miden sobre lo descargado en 3c.
- ΔR² y las ρ miden asociación, no causa.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Las lecturas fijadas no cambiaron (huella) | ok | 499707144018887a… (verificadas) |
| A1: todo paquete de P2 con Fan-In "otros" ≥ 1 tiene la cuenta observada | ok | 58.573 paquetes |
| A1, dato B2: el Fan-In B2 nunca supera al Fan-In "otros" | ok |  |
| El gráfico del bloque A1 existe | ok | a1_familias.png |
| El reporte abre con las lecturas fijadas, tal cual | ok |  |
