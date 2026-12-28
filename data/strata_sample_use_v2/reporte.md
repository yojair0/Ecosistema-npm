# Y2 v2: las dos muestras finales de JTMetrics según quién las usa y quién las publica

**Exploratorio: caracteriza las dos muestras finales de JTMetrics según quién las usa y quién las publica; no cambia las muestras, sus pesos ni ninguna decisión.** Lecturas fijadas antes de correr en `lecturas_fijadas.md` (huella `535ac49f1e3fedc2…`, verificada): son las de la versión anterior con solo los cambios de la tabla del plan. Muestras de la compañera del commit 8d2c652. La versión anterior (con su 3e35e2c) queda en `data/strata_sample_use/` y no se toca.

**Validez:** las dos muestras exigen código (el 25% de las líneas en `.js`, `.cjs` o `.ts`) **y que JTMetrics haya medido al menos un archivo**, y eso dejó fuera sobre todo paquetes de 2024 (en la muestra con Fan-In > 0, el 65,0% de los descartados es de 2024, frente al 9,2% de los aceptados). **Los resultados describen paquetes con código.** Es una asociación descriptiva: no dice por qué. Que no aparezca ninguna diferencia también es un hallazgo.

**Grupos (nuevo significado):** se miden con los dependientes de A que están **fuera de la familia** del paquete. Interno: todos de su propia cuenta; externo: al menos uno de otra cuenta. En la versión anterior, "interno" incluía el uso por la familia.

## Lecturas

| Lectura | Con todas las cuentas | Sin la cuenta A | Lectura final (ajuste 1) |
|---|---|---|---|
| L-U: interno frente a externo, dentro de los tramos | no se asocia (0 de 5) | no se asocia (0 de 5) | **no se asocia** |
| L-K: agrupación por cuenta | mixto (3 de 5) | la estructura interna se agrupa por cuenta (5 de 5) | **depende de la cuenta A** |
| L-S: agrupación por scope (familias) | mixto (3 de 5) | no se agrupa (0 de 5) | **depende de la cuenta A** |
| L-0: sin Fan-In y con código, dentro del tramo 1 | los paquetes sin Fan-In y con código se parecen más a los de uso solo interno (4 de 5 más cerca del interno) | los paquetes sin Fan-In y con código se parecen más a los de uso solo interno (5 de 5) | **los paquetes sin Fan-In y con código se parecen más a los de uso solo interno** |

`centrality_median` va como dato (ajuste 7). `instability_mean` se compara solo en paquetes con `edges_per_file` > 0; JTMetrics cuenta también las importaciones externas, así que mide la dependencia de los archivos en general, no solo el acoplamiento interno.

## Cuentas y cuenta A

| Muestra | Paquetes | Con cuenta observada | Cobertura |
|---|---|---|---|
| Fan-In > 0 | 2.284 | 2.281 | 99,9% |
| sin Fan-In y con código | 400 | 400 | 100,0% |

Fuentes: acc_3c, acc_2c, acc_zero, acc_v2. La cuenta A es la de más paquetes en la muestra con Fan-In > 0 y coincide con la cuenta A de x3 (comparado en memoria; su nombre no se escribe). Paquetes por tramo:

| Tramo | Muestra | Cuenta A | % | De ellos, internos | Externos |
|---|---|---|---|---|---|
| 1 | 400 | 19 | 4,8% | 12 | 7 |
| 2 | 398 | 36 | 9,0% | 4 | 32 |
| 3 | 392 | 43 | 11,0% | 0 | 43 |
| 4 | 378 | 67 | 17,7% | 0 | 67 |
| 5 | 356 | 55 | 15,4% | 0 | 55 |
| 6 | 360 | 58 | 16,1% | 0 | 58 |

## (b) Interno frente a externo, dentro de los tramos (L-U1)

δ de Cliff = P(interno > externo) − P(interno < externo). Por tramo evaluable: paquetes del grupo interno / externo después del filtro de cada métrica, y su δ.

| Variante | Métrica | Tramos evaluables (interno/externo, δ) | δ ponderado por n | IC | δ con tramos iguales | IC | Lectura |
|---|---|---|---|---|---|---|---|
| principal | Líneas de código (loc) | tramo 1: 232/154, δ -0,048; tramo 2: 79/318, δ 0,041 | -0,003 | [-0,091; 0,101] | -0,004 | [-0,092; 0,101] | no difiere |
| principal | Archivos (n_files) | tramo 1: 232/154, δ -0,049; tramo 2: 79/318, δ 0,006 | -0,021 | [-0,118; 0,075] | -0,022 | [-0,118; 0,075] | no difiere |
| principal | Importaciones internas por archivo | tramo 1: 178/121, δ 0,007; tramo 2: 65/261, δ -0,032 | -0,013 | [-0,116; 0,092] | -0,012 | [-0,116; 0,091] | no difiere |
| principal | % de archivos conectados | tramo 1: 178/121, δ -0,003; tramo 2: 65/261, δ -0,052 | -0,028 | [-0,128; 0,078] | -0,027 | [-0,130; 0,078] | no difiere |
| principal | Inestabilidad media | tramo 1: 135/92, δ -0,050; tramo 2: 49/208, δ -0,186 | -0,122 | [-0,235; 0,003] | -0,118 | [-0,231; 0,006] | no difiere |
| sin la cuenta A | Líneas de código (loc) | tramo 1: 220/147, δ -0,068; tramo 2: 75/286, δ 0,060 | -0,004 | [-0,112; 0,095] | -0,004 | [-0,112; 0,096] | no difiere |
| sin la cuenta A | Archivos (n_files) | tramo 1: 220/147, δ -0,054; tramo 2: 75/286, δ 0,018 | -0,018 | [-0,114; 0,080] | -0,018 | [-0,114; 0,080] | no difiere |
| sin la cuenta A | Importaciones internas por archivo | tramo 1: 167/114, δ -0,017; tramo 2: 61/233, δ -0,018 | -0,017 | [-0,130; 0,096] | -0,017 | [-0,130; 0,095] | no difiere |
| sin la cuenta A | % de archivos conectados | tramo 1: 167/114, δ -0,018; tramo 2: 61/233, δ -0,059 | -0,039 | [-0,149; 0,060] | -0,038 | [-0,148; 0,061] | no difiere |
| sin la cuenta A | Inestabilidad media | tramo 1: 125/86, δ -0,044; tramo 2: 46/187, δ -0,165 | -0,107 | [-0,220; 0,015] | -0,104 | [-0,214; 0,019] | no difiere |
| cuentas con igual peso | Líneas de código (loc) | tramo 1: 232/154, δ -0,068; tramo 2: 79/318, δ 0,083 | 0,008 | [-0,095; 0,106] | 0,007 | [-0,096; 0,105] | no difiere |
| cuentas con igual peso | Archivos (n_files) | tramo 1: 232/154, δ -0,049; tramo 2: 79/318, δ 0,049 | 0,001 | [-0,099; 0,102] | 0,000 | [-0,099; 0,101] | no difiere |
| cuentas con igual peso | Importaciones internas por archivo | tramo 1: 178/121, δ -0,018; tramo 2: 65/261, δ -0,034 | -0,026 | [-0,139; 0,087] | -0,026 | [-0,136; 0,086] | no difiere |
| cuentas con igual peso | % de archivos conectados | tramo 1: 178/121, δ 0,004; tramo 2: 65/261, δ -0,087 | -0,044 | [-0,157; 0,065] | -0,042 | [-0,154; 0,065] | no difiere |
| cuentas con igual peso | Inestabilidad media | tramo 1: 135/92, δ -0,050; tramo 2: 49/208, δ -0,122 | -0,088 | [-0,210; 0,032] | -0,086 | [-0,208; 0,032] | no difiere |
| solo sin familia | Líneas de código (loc) | tramo 1: 187/111, δ -0,033; tramo 2: 66/243, δ 0,060 | 0,014 | [-0,086; 0,117] | 0,014 | [-0,087; 0,115] | no difiere |
| solo sin familia | Archivos (n_files) | tramo 1: 187/111, δ -0,032; tramo 2: 66/243, δ -0,029 | -0,030 | [-0,132; 0,073] | -0,030 | [-0,131; 0,073] | no difiere |
| solo sin familia | Importaciones internas por archivo | tramo 1: 139/84, δ -0,051; tramo 2: 54/201, δ -0,048 | -0,049 | [-0,169; 0,063] | -0,049 | [-0,168; 0,064] | no difiere |
| solo sin familia | % de archivos conectados | tramo 1: 139/84, δ -0,086; tramo 2: 54/201, δ -0,050 | -0,067 | [-0,183; 0,050] | -0,068 | [-0,181; 0,048] | no difiere |
| solo sin familia | Inestabilidad media | tramo 1: 105/67, δ -0,002; tramo 2: 41/168, δ -0,192 | -0,106 | [-0,226; 0,017] | -0,097 | [-0,214; 0,025] | no difiere |
| dato: centrality_median | Centralidad, mediana (dato) | tramo 1: 178/121, δ 0,018; tramo 2: 65/261, δ -0,074 | -0,030 | [-0,138; 0,077] | -0,028 | [-0,134; 0,077] | no difiere |

![Interno frente a externo](y2_dentro_tramos.png)

## Robustez rotulada (no cambia la lectura principal)

| Lectura | Variante | Lectura global | Métricas | Frente a la principal |
|---|---|---|---|---|
| L-U | cuentas con igual peso | no se asocia | 0 | se sostiene |
| L-U | solo sin familia | no se asocia | 0 | se sostiene |
| L-0 | solo sin familia | los paquetes sin Fan-In y con código se parecen más a los de uso solo interno | 5 | se sostiene |

La robustez de `loc` y `n_files` sin los `.d.ts` sale: desde su 8d2c652 los `.d.ts` se borran antes de medir.

## (c) Agrupación por cuenta y por scope (L-K, L-S)

| Agrupación | Métrica | Paquetes | Grupos | ICC | Permutación: media / P99,9 / máx. | Se agrupa |
|---|---|---|---|---|---|---|
| cuenta | Líneas de código (loc) | 890 | 180 | 0,419 | -0,002 / 0,073 / 0,080 | sí |
| cuenta | Archivos (n_files) | 890 | 180 | 0,245 | -0,001 / 0,093 / 0,099 | sí |
| cuenta | Importaciones internas por archivo | 605 | 129 | 0,118 | -0,000 / 0,118 / 0,119 | no |
| cuenta | % de archivos conectados | 605 | 129 | 0,272 | -0,001 / 0,099 / 0,102 | sí |
| cuenta | Inestabilidad media | 429 | 89 | 0,181 | 0,004 / 0,185 / 0,210 | no |
| cuenta, sin la cuenta A | Líneas de código (loc) | 612 | 179 | 0,452 | -0,005 / 0,110 / 0,111 | sí |
| cuenta, sin la cuenta A | Archivos (n_files) | 612 | 179 | 0,421 | 0,010 / 0,135 / 0,138 | sí |
| cuenta, sin la cuenta A | Importaciones internas por archivo | 362 | 128 | 0,343 | -0,005 / 0,178 / 0,184 | sí |
| cuenta, sin la cuenta A | % de archivos conectados | 362 | 128 | 0,437 | 0,005 / 0,196 / 0,201 | sí |
| cuenta, sin la cuenta A | Inestabilidad media | 248 | 88 | 0,297 | 0,012 / 0,225 / 0,235 | sí |
| scope | Líneas de código (loc) | 127 | 52 | 0,354 | -0,002 / 0,303 / 0,387 | no |
| scope | Archivos (n_files) | 127 | 52 | 0,268 | -0,007 / 0,328 / 0,404 | no |
| scope | Importaciones internas por archivo | 97 | 40 | 0,518 | 0,013 / 0,358 / 0,397 | sí |
| scope | % de archivos conectados | 97 | 40 | 0,599 | 0,010 / 0,333 / 0,379 | sí |
| scope | Inestabilidad media | 58 | 25 | 0,688 | 0,010 / 0,551 / 0,562 | sí |
| scope, sin la cuenta A | Líneas de código (loc) | 71 | 29 | 0,342 | 0,005 / 0,382 / 0,393 | no |
| scope, sin la cuenta A | Archivos (n_files) | 71 | 29 | 0,097 | 0,000 / 0,402 / 0,511 | no |
| scope, sin la cuenta A | Importaciones internas por archivo | 56 | 23 | 0,462 | 0,002 / 0,480 / 0,480 | no |
| scope, sin la cuenta A | % de archivos conectados | 56 | 23 | 0,578 | 0,016 / 0,563 / 0,623 | no |
| scope, sin la cuenta A | Inestabilidad media | 36 | 16 | 0,728 | -0,000 / 0,745 / 0,751 | no |
| cuenta, muestra sin Fan-In (dato) | Líneas de código (loc) | 20 | 2 | 0,708 | -0,079 / 0,708 / 0,708 | no |
| cuenta, muestra sin Fan-In (dato) | Archivos (n_files) | 20 | 2 | 0,173 | -0,071 / 0,779 / 0,779 | no |
| cuenta, muestra sin Fan-In (dato) | Importaciones internas por archivo | 20 | 2 | -0,381 | -0,091 / 0,789 / 0,789 | no |
| cuenta, muestra sin Fan-In (dato) | % de archivos conectados | 20 | 2 | 0,389 | -0,059 / 0,435 / 0,435 | no |
| cuenta, muestra sin Fan-In (dato) | Inestabilidad media | 13 | 2 | -0,414 | -0,116 / 0,808 / 0,808 | no |

Dato: cada cuenta pesando igual (2 paquetes por cuenta, 200 repeticiones): Líneas de código (loc) ICC 0,418 (permutación: media -0,007, máx. 0,159); Archivos (n_files) ICC 0,351 (permutación: media 0,003, máx. 0,213); Importaciones internas por archivo ICC 0,455 (permutación: media 0,003, máx. 0,208); % de archivos conectados ICC 0,452 (permutación: media -0,003, máx. 0,314); Inestabilidad media ICC 0,284 (permutación: media 0,016, máx. 0,300).

## L-0: sin Fan-In y con código, dentro del tramo 1

δ = P(sin Fan-In > grupo) − P(sin Fan-In < grupo). El tramo 1 tiene 232 internos y 154 externos antes de los filtros.

| Variante | Métrica | Sin Fan-In / interno / externo | δ frente al interno | IC | δ frente al externo | IC | Más cerca de |
|---|---|---|---|---|---|---|---|
| principal | Líneas de código (loc) | 400 / 232 / 154 | -0,012 | [-0,119; 0,091] | -0,059 | [-0,175; 0,047] | interno |
| principal | Archivos (n_files) | 400 / 232 / 154 | -0,018 | [-0,119; 0,089] | -0,067 | [-0,177; 0,057] | interno |
| principal | Importaciones internas por archivo | 308 / 178 / 121 | -0,092 | [-0,196; 0,016] | -0,086 | [-0,202; 0,026] | externo |
| principal | % de archivos conectados | 308 / 178 / 121 | -0,096 | [-0,210; 0,024] | -0,098 | [-0,226; 0,027] | interno |
| principal | Inestabilidad media | 218 / 135 / 92 | -0,069 | [-0,198; 0,048] | -0,119 | [-0,259; 0,022] | interno |
| sin la cuenta A | Líneas de código (loc) | 382 / 220 / 147 | -0,010 | [-0,112; 0,090] | -0,075 | [-0,180; 0,040] | interno |
| sin la cuenta A | Archivos (n_files) | 382 / 220 / 147 | -0,012 | [-0,102; 0,078] | -0,065 | [-0,176; 0,041] | interno |
| sin la cuenta A | Importaciones internas por archivo | 290 / 167 / 114 | -0,074 | [-0,182; 0,043] | -0,091 | [-0,220; 0,034] | interno |
| sin la cuenta A | % de archivos conectados | 290 / 167 / 114 | -0,088 | [-0,202; 0,020] | -0,105 | [-0,234; 0,018] | interno |
| sin la cuenta A | Inestabilidad media | 207 / 125 / 86 | -0,094 | [-0,219; 0,035] | -0,136 | [-0,264; 0,008] | interno |
| solo sin familia | Líneas de código (loc) | 282 / 187 / 111 | -0,029 | [-0,133; 0,084] | -0,059 | [-0,179; 0,065] | interno |
| solo sin familia | Archivos (n_files) | 282 / 187 / 111 | -0,020 | [-0,143; 0,088] | -0,047 | [-0,178; 0,090] | interno |
| solo sin familia | Importaciones internas por archivo | 207 / 139 / 84 | -0,072 | [-0,201; 0,054] | -0,128 | [-0,277; 0,015] | interno |
| solo sin familia | % de archivos conectados | 207 / 139 / 84 | -0,053 | [-0,161; 0,061] | -0,135 | [-0,278; 0,016] | interno |
| solo sin familia | Inestabilidad media | 153 / 105 / 67 | -0,068 | [-0,205; 0,060] | -0,070 | [-0,228; 0,082] | interno |
| dato: todos los grupos juntos | Líneas de código (loc) | 400 / 332 / 1.923 | -0,021 | [-0,125; 0,093] | -0,077 | [-0,174; 0,020] | interno |
| dato: todos los grupos juntos | Archivos (n_files) | 400 / 332 / 1.923 | -0,024 | [-0,126; 0,068] | -0,063 | [-0,149; 0,025] | interno |
| dato: todos los grupos juntos | Importaciones internas por archivo | 308 / 259 / 1.433 | -0,090 | [-0,184; 0,014] | -0,096 | [-0,179; -0,009] | interno |
| dato: todos los grupos juntos | % de archivos conectados | 308 / 259 / 1.433 | -0,094 | [-0,189; -0,003] | -0,107 | [-0,204; -0,020] | interno |
| dato: todos los grupos juntos | Inestabilidad media | 218 / 198 / 1.098 | -0,059 | [-0,173; 0,059] | -0,122 | [-0,225; -0,018] | interno |

![Sin Fan-In frente al tramo 1](y2_sin_fanin.png)

## (a) Descriptivos por grupo

Los grupos con Fan-In > 0 se ponderan con N_h/n_h, con el N_h de su `allocation.csv` final (salvedad: su sorteo deja uno por scope dentro de cada tramo); la muestra sin Fan-In va sin ponderar. Intervalo de la mediana por bootstrap por cuenta. Las métricas de estructura van con sus filtros.

| Grupo | Métrica | Paquetes | Mediana (o %) | IC | Q1 a Q3 | Sin ponderar |
|---|---|---|---|---|---|---|
| interno | Líneas de código (loc) | 332 | 300 | [241; 389] | 68 a 1.137 | 308 |
| interno | Archivos (n_files) | 332 | 3 | [3; 5] | 2 a 11 | 4 |
| interno | Importaciones internas por archivo | 259 | 0,500 | [0,500; 0,667] | 0,097 a 1,000 | 0,500 |
| interno | % de archivos conectados | 259 | 80,0 | [66,7; 85,7] | 15,8 a 100,0 | 80,0 |
| interno | Inestabilidad media | 198 | 0,500 | [0,500; 0,500] | 0,417 a 0,556 | 0,500 |
| interno | Centralidad, mediana (dato) | 259 | 0,050 | [0,026; 0,062] | 0,000 a 0,167 | 0,045 |
| interno | % un solo archivo | 332 | 22,8% | [17,7%; 28,2%] |  | 22,0% |
| interno | % 35 líneas o menos | 332 | 14,9% | [10,1%; 19,8%] |  | 14,8% |
| interno | % 1 función o menos | 332 | 25,6% | [19,8%; 31,4%] |  | 25,3% |
| interno | % con ciclos | 332 | 6,2% | [3,7%; 9,2%] |  | 7,2% |
| externo | Líneas de código (loc) | 1.923 | 315 | [236; 432] | 84 a 1.528 | 464 |
| externo | Archivos (n_files) | 1.923 | 4 | [3; 5] | 2 a 13 | 4 |
| externo | Importaciones internas por archivo | 1.433 | 0,500 | [0,500; 0,650] | 0,134 a 1,000 | 0,500 |
| externo | % de archivos conectados | 1.433 | 80,0 | [66,7; 85,7] | 15,4 a 100,0 | 81,1 |
| externo | Inestabilidad media | 1.098 | 0,500 | [0,500; 0,500] | 0,438 a 0,583 | 0,500 |
| externo | Centralidad, mediana (dato) | 1.433 | 0,042 | [0,026; 0,062] | 0,000 a 0,167 | 0,038 |
| externo | % un solo archivo | 1.923 | 21,2% | [17,3%; 25,8%] |  | 25,5% |
| externo | % 35 líneas o menos | 1.923 | 13,6% | [10,3%; 17,0%] |  | 13,6% |
| externo | % 1 función o menos | 1.923 | 22,9% | [18,8%; 27,7%] |  | 21,3% |
| externo | % con ciclos | 1.923 | 6,7% | [4,2%; 9,0%] |  | 6,3% |
| sin Fan-In y con código | Líneas de código (loc) | 400 | 260 | [195; 387] | 59 a 1.151 | 265 |
| sin Fan-In y con código | Archivos (n_files) | 400 | 3 | [3; 4] | 2 a 11 | 3 |
| sin Fan-In y con código | Importaciones internas por archivo | 308 | 0,500 | [0,375; 0,500] | 0,000 a 0,875 | 0,500 |
| sin Fan-In y con código | % de archivos conectados | 308 | 66,7 | [58,8; 76,9] | 0,0 a 96,6 | 66,7 |
| sin Fan-In y con código | Inestabilidad media | 218 | 0,500 | [0,500; 0,500] | 0,400 a 0,503 | 0,500 |
| sin Fan-In y con código | Centralidad, mediana (dato) | 308 | 0,029 | [0,017; 0,045] | 0,000 a 0,125 | 0,029 |
| sin Fan-In y con código | % un solo archivo | 400 | 23,0% | [18,0%; 28,6%] |  | 23,0% |
| sin Fan-In y con código | % 35 líneas o menos | 400 | 20,0% | [16,1%; 24,2%] |  | 20,0% |
| sin Fan-In y con código | % 1 función o menos | 400 | 30,0% | [25,3%; 34,7%] |  | 30,0% |
| sin Fan-In y con código | % con ciclos | 400 | 3,8% | [2,0%; 5,8%] |  | 3,8% |
| externo en A = 0 (dato) | Líneas de código (loc) | 25 | 1.084 | [74; 2.537] | 233 a 2.537 | 248 |
| externo en A = 0 (dato) | Archivos (n_files) | 25 | 10 | [3; 16] | 3 a 16 | 3 |
| externo en A = 0 (dato) | Importaciones internas por archivo | 14 | 0,578 | [0,000; 1,188] | 0,000 a 1,188 | 0,570 |
| externo en A = 0 (dato) | % de archivos conectados | 14 | 69,0 | [0,0; 98,7] | 0,0 a 98,7 | 57,7 |
| externo en A = 0 (dato) | Inestabilidad media | 9 | 0,342 | [0,198; 0,521] | 0,309 a 0,521 | 0,342 |
| externo en A = 0 (dato) | Centralidad, mediana (dato) | 14 | 0,002 | [0,000; 0,042] | 0,000 a 0,042 | 0,007 |
| externo en A = 0 (dato) | % un solo archivo | 25 | 24,1% | [3,2%; 49,3%] |  | 44,0% |
| externo en A = 0 (dato) | % 35 líneas o menos | 25 | 16,3% | [1,1%; 39,8%] |  | 36,0% |
| externo en A = 0 (dato) | % 1 función o menos | 25 | 38,8% | [14,2%; 68,1%] |  | 52,0% |
| externo en A = 0 (dato) | % con ciclos | 25 | 14,6% | [0,0%; 35,2%] |  | 8,0% |
| no se sabe (dato) | Líneas de código (loc) | 4 | 469 | — | 469 a 469 | 58 |
| no se sabe (dato) | Archivos (n_files) | 4 | 1 | — | 1 a 1 | 2 |
| no se sabe (dato) | Importaciones internas por archivo | 3 | 0,500 | — | 0,000 a 0,500 | 0,500 |
| no se sabe (dato) | % de archivos conectados | 3 | 100,0 | — | 0,0 a 100,0 | 100,0 |
| no se sabe (dato) | Inestabilidad media | 2 | 0,500 | — | 0,500 a 0,500 | 0,625 |
| no se sabe (dato) | Centralidad, mediana (dato) | 3 | 0,167 | — | 0,000 a 0,500 | 0,167 |
| no se sabe (dato) | % un solo archivo | 4 | 87,5% | — |  | 25,0% |
| no se sabe (dato) | % 35 líneas o menos | 4 | 0,0% | — |  | 0,0% |
| no se sabe (dato) | % 1 función o menos | 4 | 100,0% | — |  | 100,0% |
| no se sabe (dato) | % con ciclos | 4 | 0,0% | — |  | 0,0% |

## (f) `.d.ts` del tarball (no medidos) por grupo de uso

| Grupo | Paquetes | % con .d.ts | Parte de los archivos del tarball (agregada) | Parte de las líneas (agregada) |
|---|---|---|---|---|
| interno | 332 | 40,7% | 13,8% | 11,9% |
| externo | 1.923 | 51,8% | 17,2% | 27,7% |
| sin Fan-In y con código | 400 | 45,2% | 13,9% | 9,4% |

## Dato: control de tamaño

δ interno frente a externo dentro de cada tramo y tercil de `loc` (celdas con al menos 10 por grupo), combinado:

| Métrica | Celdas evaluables | δ ponderado por n | δ con celdas iguales |
|---|---|---|---|
| Importaciones internas por archivo | 6 | -0,033 | -0,030 |
| % de archivos conectados | 6 | -0,044 | -0,043 |
| Inestabilidad media | 6 | -0,114 | -0,110 |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Las lecturas fijadas no cambiaron (huella) | ok | 535ac49f1e3fedc2 |
| Fan-In > 0: solo los grupos de v2 (interno, externo, externo en A = 0, no se sabe) | ok | externo 1.923, interno 332, externo_A_0 25, no_se_sabe 4 |
| La cuenta más grande de la muestra con Fan-In > 0 es la cuenta A de x3 (comparado en memoria) | ok | 278 paquetes; la segunda cuenta, 55 |
| allocation.csv: n_h de cada tramo = paquetes de la muestra | ok | tramo 1: N_h 296.427, n_h 400; tramo 2: N_h 73.499, n_h 398; tramo 3: N_h 18.827, n_h 392; tramo 4: N_h 6.830, n_h 378; tramo 5: N_h 3.197, n_h 356; tramo 6: N_h 3.546, n_h 360 |
| Todos los δ están entre −1 y 1 | ok | 82 valores; mínimo -0,136, máximo 0,014 |
| ICC: SST = SSB + SSW en todas las agrupaciones | ok |  |
| El reporte no contiene nombres de cuentas | ok | 0 encontrados |
| Los CSV no contienen nombres de cuentas | ok | 0 encontrados |
