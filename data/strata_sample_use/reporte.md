# Y2-2: las dos muestras de JTMetrics según quién las usa y quién las publica

**Exploratorio: caracteriza las dos muestras de JTMetrics según quién las usa y quién las publica; no cambia las muestras, sus pesos ni ninguna decisión.** Lecturas fijadas antes de correr en `lecturas_fijadas.md` (huella `2ce52a0c54bc9827…`, verificada). Muestras de la compañera del commit 3e35e2c.

**Las dos muestras exigen código**, y eso dejó fuera sobre todo paquetes de 2024 (en la muestra con Fan-In > 0, el 47,6% de los descartados es de 2024, frente al 8,4% de los aceptados). **Los resultados describen paquetes con código.** Es una asociación descriptiva: no dice por qué. Que no aparezca ninguna diferencia también es un hallazgo.

## Lecturas

| Lectura | Con todas las cuentas | Sin la cuenta A | Lectura final (ajuste 1) |
|---|---|---|---|
| L-U: interno frente a externo, dentro de los tramos | no se asocia (2 de 5) | no se asocia (2 de 5) | **no se asocia** |
| L-K: agrupación por cuenta | la estructura interna se agrupa por cuenta (5 de 5) | la estructura interna se agrupa por cuenta (5 de 5) | **la estructura interna se agrupa por cuenta** |
| L-S: agrupación por scope (familias) | no se agrupa (0 de 5) | no se agrupa (1 de 5) | **no se agrupa** |
| L-0: sin Fan-In y con código, dentro del tramo 1 | se parecen más a los usados por otros (1 de 5 más cerca del interno) | se parecen más a los usados por otros (2 de 5) | **se parecen más a los usados por otros** |

`centrality_median` salió de las principales por el ajuste 7. `instability_mean` se compara solo en paquetes con `edges_per_file` > 0; JTMetrics cuenta también las importaciones externas, así que mide la dependencia de los archivos en general, no solo el acoplamiento interno.

## (b) Interno frente a externo, dentro de los tramos (L-U1)

δ de Cliff = P(interno > externo) − P(interno < externo). Por tramo evaluable: paquetes del grupo interno / externo después del filtro de cada métrica, y su δ.

| Variante | Métrica | Tramos evaluables (interno/externo, δ) | δ ponderado por n | IC | δ con tramos iguales | IC | Lectura |
|---|---|---|---|---|---|---|---|
| principal | Líneas de código (loc) | tramo 1: 309/83, δ 0,165; tramo 2: 187/212, δ 0,087; tramo 3: 100/295, δ 0,027; tramo 4: 30/344, δ -0,159 | 0,032 | [-0,045; 0,117] | 0,030 | [-0,048; 0,116] | no difiere |
| principal | Archivos (n_files) | tramo 1: 309/83, δ 0,223; tramo 2: 187/212, δ 0,168; tramo 3: 100/295, δ 0,145; tramo 4: 30/344, δ 0,066 | 0,152 | [0,084; 0,240] | 0,151 | [0,082; 0,239] | difiere dentro de los tramos (el interno tiene más) |
| principal | Importaciones internas por archivo | tramo 1: 273/63, δ 0,085; tramo 2: 174/180, δ -0,068; tramo 3: 92/252, δ -0,057; tramo 4: 25/298, δ -0,137 | -0,044 | [-0,121; 0,048] | -0,044 | [-0,124; 0,051] | no difiere |
| principal | % de archivos conectados | tramo 1: 273/63, δ 0,003; tramo 2: 174/180, δ -0,126; tramo 3: 92/252, δ -0,155; tramo 4: 25/298, δ -0,183 | -0,115 | [-0,190; -0,043] | -0,115 | [-0,191; -0,042] | difiere dentro de los tramos (el interno tiene menos) |
| principal | Inestabilidad media | tramo 1: 185/41, δ -0,103; tramo 2: 115/125, δ 0,016; tramo 3: 63/177, δ 0,075 | -0,002 | [-0,095; 0,097] | -0,004 | [-0,098; 0,094] | no difiere |
| sin la cuenta A | Líneas de código (loc) | tramo 1: 292/75, δ 0,163; tramo 2: 174/189, δ 0,088; tramo 3: 92/258, δ 0,045; tramo 4: 29/297, δ -0,138 | 0,044 | [-0,041; 0,125] | 0,039 | [-0,048; 0,121] | no difiere |
| sin la cuenta A | Archivos (n_files) | tramo 1: 292/75, δ 0,258; tramo 2: 174/189, δ 0,169; tramo 3: 92/258, δ 0,189; tramo 4: 29/297, δ 0,089 | 0,179 | [0,098; 0,256] | 0,176 | [0,093; 0,256] | difiere dentro de los tramos (el interno tiene más) |
| sin la cuenta A | Importaciones internas por archivo | tramo 1: 256/55, δ 0,114; tramo 2: 161/158, δ -0,094; tramo 3: 84/216, δ -0,045; tramo 4: 24/252, δ -0,103 | -0,030 | [-0,117; 0,059] | -0,032 | [-0,123; 0,060] | no difiere |
| sin la cuenta A | % de archivos conectados | tramo 1: 256/55, δ 0,010; tramo 2: 161/158, δ -0,161; tramo 3: 84/216, δ -0,158; tramo 4: 24/252, δ -0,169 | -0,118 | [-0,199; -0,036] | -0,120 | [-0,202; -0,034] | difiere dentro de los tramos (el interno tiene menos) |
| sin la cuenta A | Inestabilidad media | tramo 1: 173/35, δ -0,128; tramo 2: 107/112, δ 0,010; tramo 3: 57/149, δ 0,086 | -0,011 | [-0,108; 0,084] | -0,011 | [-0,107; 0,085] | no difiere |
| cuentas con igual peso | Líneas de código (loc) | tramo 1: 309/83, δ 0,157; tramo 2: 187/212, δ 0,074; tramo 3: 100/295, δ 0,057; tramo 4: 30/344, δ -0,179 | 0,030 | [-0,059; 0,119] | 0,027 | [-0,065; 0,119] | no difiere |
| cuentas con igual peso | Archivos (n_files) | tramo 1: 309/83, δ 0,264; tramo 2: 187/212, δ 0,156; tramo 3: 100/295, δ 0,177; tramo 4: 30/344, δ 0,051 | 0,164 | [0,084; 0,245] | 0,162 | [0,083; 0,245] | difiere dentro de los tramos (el interno tiene más) |
| cuentas con igual peso | Importaciones internas por archivo | tramo 1: 273/63, δ 0,119; tramo 2: 174/180, δ -0,111; tramo 3: 92/252, δ -0,017; tramo 4: 25/298, δ -0,134 | -0,036 | [-0,127; 0,060] | -0,036 | [-0,129; 0,062] | no difiere |
| cuentas con igual peso | % de archivos conectados | tramo 1: 273/63, δ 0,011; tramo 2: 174/180, δ -0,178; tramo 3: 92/252, δ -0,141; tramo 4: 25/298, δ -0,245 | -0,138 | [-0,229; -0,052] | -0,138 | [-0,229; -0,051] | difiere dentro de los tramos (el interno tiene menos) |
| cuentas con igual peso | Inestabilidad media | tramo 1: 185/41, δ -0,101; tramo 2: 115/125, δ 0,012; tramo 3: 63/177, δ 0,021 | -0,021 | [-0,125; 0,073] | -0,023 | [-0,126; 0,071] | no difiere |
| solo sin familia | Líneas de código (loc) | tramo 1: 111/66, δ 0,074; tramo 2: 43/142, δ 0,083 | 0,079 | [-0,067; 0,212] | 0,079 | [-0,067; 0,213] | no difiere |
| solo sin familia | Archivos (n_files) | tramo 1: 111/66, δ 0,131; tramo 2: 43/142, δ 0,112 | 0,121 | [-0,017; 0,254] | 0,121 | [-0,016; 0,254] | no difiere |
| solo sin familia | Importaciones internas por archivo | tramo 1: 90/49, δ 0,109; tramo 2: 35/115, δ -0,060 | 0,021 | [-0,125; 0,177] | 0,024 | [-0,121; 0,180] | no difiere |
| solo sin familia | % de archivos conectados | tramo 1: 90/49, δ 0,059; tramo 2: 35/115, δ -0,093 | -0,020 | [-0,167; 0,125] | -0,017 | [-0,164; 0,128] | no difiere |
| solo sin familia | Inestabilidad media | tramo 1: 63/32, δ -0,093; tramo 2: 24/83, δ -0,099 | -0,096 | [-0,288; 0,095] | -0,096 | [-0,284; 0,094] | no difiere |
| loc y n_files sin .d.ts | loc sin .d.ts | tramo 1: 309/83, δ 0,135; tramo 2: 187/212, δ 0,035; tramo 3: 100/295, δ -0,040; tramo 4: 30/344, δ -0,142 | -0,002 | [-0,074; 0,076] | -0,003 | [-0,078; 0,076] | no difiere |
| loc y n_files sin .d.ts | n_files sin .d.ts | tramo 1: 309/83, δ 0,132; tramo 2: 187/212, δ 0,103; tramo 3: 100/295, δ 0,124; tramo 4: 30/344, δ 0,012 | 0,094 | [0,024; 0,169] | 0,093 | [0,022; 0,168] | difiere dentro de los tramos (el interno tiene más) |
| dato: centrality_median | Centralidad, mediana (dato) | tramo 1: 273/63, δ -0,042; tramo 2: 174/180, δ -0,166; tramo 3: 92/252, δ -0,179; tramo 4: 25/298, δ -0,238 | -0,156 | [-0,231; -0,079] | -0,156 | [-0,231; -0,079] | difiere dentro de los tramos (el interno tiene menos) |

![Interno frente a externo](y2_dentro_tramos.png)

## Robustez rotulada (no cambia la lectura principal)

| Lectura | Variante | Lectura global | Métricas | Frente a la principal |
|---|---|---|---|---|
| L-U | cuentas con igual peso | no se asocia | 2 | se sostiene |
| L-U | solo sin familia | no se asocia | 0 | se sostiene |
| L-U | loc y n_files sin .d.ts | no se asocia | 2 | se sostiene |
| L-0 | solo sin familia | se parecen más a los usados por otros | 1 | se sostiene |
| L-0 | loc y n_files sin .d.ts | se parecen más a los usados por otros | 1 | se sostiene |

Para `loc` y `n_files` sin los `.d.ts` se resta `lines_dts` y `dts_files`, sin bajar de 0. La resta da negativa en 16 paquetes para `n_files` y en 35 para `loc` (JTMetrics no leyó todos los archivos que se contaron); ahí queda en 0. **Las métricas de acoplamiento no se pueden corregir** sin los JSON crudos.

## (c) Agrupación por cuenta y por scope (L-K, L-S)

| Agrupación | Métrica | Paquetes | Grupos | ICC | Permutación: media / P99,9 / máx. | Se agrupa |
|---|---|---|---|---|---|---|
| cuenta | Líneas de código (loc) | 831 | 176 | 0,400 | -0,000 / 0,089 / 0,094 | sí |
| cuenta | Archivos (n_files) | 831 | 176 | 0,324 | -0,005 / 0,083 / 0,085 | sí |
| cuenta | Importaciones internas por archivo | 678 | 134 | 0,134 | -0,005 / 0,085 / 0,113 | sí |
| cuenta | % de archivos conectados | 678 | 134 | 0,255 | -0,003 / 0,091 / 0,101 | sí |
| cuenta | Inestabilidad media | 430 | 79 | 0,198 | 0,002 / 0,128 / 0,129 | sí |
| cuenta, sin la cuenta A | Líneas de código (loc) | 549 | 175 | 0,467 | -0,005 / 0,098 / 0,119 | sí |
| cuenta, sin la cuenta A | Archivos (n_files) | 549 | 175 | 0,505 | -0,010 / 0,139 / 0,152 | sí |
| cuenta, sin la cuenta A | Importaciones internas por archivo | 404 | 133 | 0,309 | -0,017 / 0,113 / 0,139 | sí |
| cuenta, sin la cuenta A | % de archivos conectados | 404 | 133 | 0,394 | -0,008 / 0,141 / 0,143 | sí |
| cuenta, sin la cuenta A | Inestabilidad media | 229 | 78 | 0,274 | 0,009 / 0,253 / 0,264 | sí |
| scope | Líneas de código (loc) | 176 | 78 | 0,246 | -0,002 / 0,288 / 0,326 | no |
| scope | Archivos (n_files) | 176 | 78 | 0,186 | -0,002 / 0,264 / 0,311 | no |
| scope | Importaciones internas por archivo | 165 | 74 | 0,156 | 0,004 / 0,295 / 0,315 | no |
| scope | % de archivos conectados | 165 | 74 | 0,284 | 0,006 / 0,302 / 0,360 | no |
| scope | Inestabilidad media | 98 | 44 | 0,229 | -0,015 / 0,385 / 0,532 | no |
| scope, sin la cuenta A | Líneas de código (loc) | 127 | 56 | 0,346 | -0,008 / 0,326 / 0,345 | sí |
| scope, sin la cuenta A | Archivos (n_files) | 127 | 56 | 0,141 | -0,017 / 0,267 / 0,311 | no |
| scope, sin la cuenta A | Importaciones internas por archivo | 118 | 52 | 0,132 | -0,020 / 0,292 / 0,366 | no |
| scope, sin la cuenta A | % de archivos conectados | 118 | 52 | 0,279 | -0,015 / 0,354 / 0,389 | no |
| scope, sin la cuenta A | Inestabilidad media | 66 | 29 | 0,305 | -0,004 / 0,417 / 0,458 | no |
| cuenta, muestra sin Fan-In (dato) | Líneas de código (loc) | 15 | 2 | 0,476 | -0,080 / 0,578 / 0,578 | no |
| cuenta, muestra sin Fan-In (dato) | Archivos (n_files) | 15 | 2 | -0,256 | -0,071 / 0,823 / 0,823 | no |
| cuenta, muestra sin Fan-In (dato) | Importaciones internas por archivo | 12 | 2 | 0,036 | -0,070 / 0,817 / 0,817 | no |
| cuenta, muestra sin Fan-In (dato) | % de archivos conectados | 12 | 2 | 0,071 | -0,073 / 0,711 / 0,711 | no |
| cuenta, muestra sin Fan-In (dato) | Inestabilidad media | 5 | 1 | — | — / — / — | no |

Dato: cada cuenta pesando igual (2 paquetes por cuenta, 200 repeticiones): Líneas de código (loc) ICC 0,472 (permutación: media -0,005, máx. 0,242); Archivos (n_files) ICC 0,431 (permutación: media 0,003, máx. 0,196); Importaciones internas por archivo ICC 0,360 (permutación: media 0,015, máx. 0,350); % de archivos conectados ICC 0,388 (permutación: media -0,001, máx. 0,212); Inestabilidad media ICC 0,381 (permutación: media -0,005, máx. 0,440).

## L-0: sin Fan-In y con código, dentro del tramo 1

δ = P(sin Fan-In > grupo) − P(sin Fan-In < grupo). Las dos muestras exigen código: el grupo es "sin Fan-In y con código".

| Variante | Métrica | Sin Fan-In / interno / externo | δ frente al interno | IC | δ frente al externo | IC | Más cerca de |
|---|---|---|---|---|---|---|---|
| principal | Líneas de código (loc) | 400 / 309 / 83 | -0,144 | [-0,233; -0,049] | 0,018 | [-0,113; 0,161] | externo |
| principal | Archivos (n_files) | 400 / 309 / 83 | -0,124 | [-0,204; -0,028] | 0,103 | [-0,038; 0,261] | externo |
| principal | Importaciones internas por archivo | 325 / 273 / 63 | -0,102 | [-0,192; -0,013] | -0,020 | [-0,158; 0,150] | externo |
| principal | % de archivos conectados | 325 / 273 / 63 | -0,080 | [-0,174; 0,007] | -0,071 | [-0,233; 0,089] | externo |
| principal | Inestabilidad media | 209 / 185 / 41 | -0,013 | [-0,134; 0,102] | -0,105 | [-0,275; 0,062] | interno |
| sin la cuenta A | Líneas de código (loc) | 387 / 292 / 75 | -0,130 | [-0,222; -0,036] | 0,031 | [-0,113; 0,179] | externo |
| sin la cuenta A | Archivos (n_files) | 387 / 292 / 75 | -0,105 | [-0,185; -0,020] | 0,156 | [0,019; 0,297] | interno |
| sin la cuenta A | Importaciones internas por archivo | 315 / 256 / 55 | -0,095 | [-0,196; -0,009] | 0,015 | [-0,153; 0,177] | externo |
| sin la cuenta A | % de archivos conectados | 315 / 256 / 55 | -0,077 | [-0,172; 0,012] | -0,057 | [-0,222; 0,116] | externo |
| sin la cuenta A | Inestabilidad media | 204 / 173 / 35 | -0,008 | [-0,115; 0,106] | -0,125 | [-0,313; 0,075] | interno |
| solo sin familia | Líneas de código (loc) | 286 / 111 / 66 | -0,084 | [-0,210; 0,050] | -0,003 | [-0,168; 0,151] | externo |
| solo sin familia | Archivos (n_files) | 286 / 111 / 66 | -0,022 | [-0,160; 0,105] | 0,116 | [-0,031; 0,278] | interno |
| solo sin familia | Importaciones internas por archivo | 226 / 90 / 49 | -0,150 | [-0,295; -0,009] | -0,038 | [-0,209; 0,129] | externo |
| solo sin familia | % de archivos conectados | 226 / 90 / 49 | -0,160 | [-0,306; -0,014] | -0,093 | [-0,269; 0,100] | externo |
| solo sin familia | Inestabilidad media | 149 / 63 / 32 | 0,041 | [-0,138; 0,212] | -0,038 | [-0,249; 0,166] | externo |
| loc y n_files sin .d.ts | loc sin .d.ts | 400 / 309 / 83 | -0,122 | [-0,209; -0,031] | 0,007 | [-0,112; 0,138] | externo |
| loc y n_files sin .d.ts | n_files sin .d.ts | 400 / 309 / 83 | -0,102 | [-0,184; -0,019] | 0,033 | [-0,103; 0,188] | externo |
| dato: todos los grupos juntos | Líneas de código (loc) | 400 / 630 / 1.657 | -0,141 | [-0,233; -0,046] | -0,032 | [-0,134; 0,075] | externo |
| dato: todos los grupos juntos | Archivos (n_files) | 400 / 630 / 1.657 | -0,136 | [-0,219; -0,049] | 0,024 | [-0,085; 0,140] | externo |
| dato: todos los grupos juntos | Importaciones internas por archivo | 325 / 568 / 1.399 | -0,094 | [-0,187; -0,008] | -0,072 | [-0,165; 0,025] | externo |
| dato: todos los grupos juntos | % de archivos conectados | 325 / 568 / 1.399 | -0,065 | [-0,145; 0,029] | -0,089 | [-0,189; 0,005] | interno |
| dato: todos los grupos juntos | Inestabilidad media | 209 / 381 / 976 | -0,018 | [-0,127; 0,087] | -0,063 | [-0,184; 0,048] | interno |

![Sin Fan-In frente al tramo 1](y2_sin_fanin.png)

## (a) Descriptivos por grupo

Los grupos con Fan-In > 0 se ponderan con N_h/n_h (los pesos de la compañera, con su salvedad: el sorteo deja uno por scope y por `dep_hash`); la muestra sin Fan-In va sin ponderar. Intervalo de la mediana por bootstrap por cuenta. Las métricas de estructura van con sus filtros.

| Grupo | Métrica | Paquetes | Mediana (o %) | IC | Q1 a Q3 | Sin ponderar |
|---|---|---|---|---|---|---|
| interno | Líneas de código (loc) | 630 | 663 | [506; 879] | 168 a 2.479 | 636 |
| interno | Archivos (n_files) | 630 | 7 | [6; 8] | 2 a 26 | 8 |
| interno | Importaciones internas por archivo | 568 | 0,429 | [0,333; 0,500] | 0,000 a 0,857 | 0,376 |
| interno | % de archivos conectados | 568 | 50,0 | [42,9; 58,8] | 0,0 a 76,8 | 47,6 |
| interno | Inestabilidad media | 381 | 0,500 | [0,500; 0,523] | 0,463 a 0,598 | 0,507 |
| interno | loc sin .d.ts | 630 | 498 | [388; 690] | 114 a 1.940 | 476 |
| interno | n_files sin .d.ts | 630 | 5 | [4; 6] | 2 a 15 | 5 |
| interno | Centralidad, mediana (dato) | 568 | 0,002 | [0,000; 0,010] | 0,000 a 0,062 | 0,001 |
| interno | % un solo archivo | 630 | 11,1% | [7,9%; 14,4%] |  | 9,8% |
| interno | % 35 líneas o menos | 630 | 9,6% | [6,7%; 12,7%] |  | 9,5% |
| interno | % 1 función o menos | 630 | 26,1% | [21,1%; 31,2%] |  | 24,8% |
| interno | % con ciclos | 630 | 7,3% | [4,9%; 10,0%] |  | 7,1% |
| externo | Líneas de código (loc) | 1.657 | 413 | [254; 554] | 107 a 1.583 | 563 |
| externo | Archivos (n_files) | 1.657 | 5 | [3; 6] | 2 a 14 | 5 |
| externo | Importaciones internas por archivo | 1.399 | 0,400 | [0,286; 0,500] | 0,000 a 0,800 | 0,500 |
| externo | % de archivos conectados | 1.399 | 54,5 | [45,5; 61,3] | 0,0 a 83,3 | 55,8 |
| externo | Inestabilidad media | 976 | 0,500 | [0,500; 0,528] | 0,500 a 0,606 | 0,500 |
| externo | loc sin .d.ts | 1.657 | 339 | [227; 441] | 91 a 1.250 | 463 |
| externo | n_files sin .d.ts | 1.657 | 3 | [3; 4] | 1 a 10 | 4 |
| externo | Centralidad, mediana (dato) | 1.399 | 0,007 | [0,000; 0,022] | 0,000 a 0,100 | 0,006 |
| externo | % un solo archivo | 1.657 | 19,6% | [14,1%; 25,7%] |  | 15,6% |
| externo | % 35 líneas o menos | 1.657 | 10,5% | [6,9%; 15,2%] |  | 9,7% |
| externo | % 1 función o menos | 1.657 | 24,3% | [19,0%; 30,2%] |  | 19,9% |
| externo | % con ciclos | 1.657 | 4,8% | [2,5%; 7,3%] |  | 6,5% |
| sin Fan-In y con código | Líneas de código (loc) | 400 | 364 | [278; 481] | 80 a 1.887 | 365 |
| sin Fan-In y con código | Archivos (n_files) | 400 | 5 | [4; 6] | 2 a 16 | 5 |
| sin Fan-In y con código | Importaciones internas por archivo | 325 | 0,259 | [0,214; 0,364] | 0,000 a 0,667 | 0,259 |
| sin Fan-In y con código | % de archivos conectados | 325 | 42,9 | [33,3; 50,0] | 0,0 a 73,8 | 42,9 |
| sin Fan-In y con código | Inestabilidad media | 209 | 0,500 | [0,500; 0,509] | 0,480 a 0,599 | 0,500 |
| sin Fan-In y con código | loc sin .d.ts | 400 | 306 | [240; 366] | 54 a 1.504 | 308 |
| sin Fan-In y con código | n_files sin .d.ts | 400 | 4 | [3; 4] | 1 a 10 | 4 |
| sin Fan-In y con código | Centralidad, mediana (dato) | 325 | 0,000 | [0,000; 0,012] | 0,000 a 0,068 | 0,000 |
| sin Fan-In y con código | % un solo archivo | 400 | 18,5% | [14,7%; 22,5%] |  | 18,5% |
| sin Fan-In y con código | % 35 líneas o menos | 400 | 16,0% | [12,4%; 19,8%] |  | 16,0% |
| sin Fan-In y con código | % 1 función o menos | 400 | 23,2% | [18,7%; 27,8%] |  | 23,2% |
| sin Fan-In y con código | % con ciclos | 400 | 2,5% | [1,2%; 4,1%] |  | 2,5% |
| Fan-In limpio 0 (dato) | Líneas de código (loc) | 21 | 431 | [69; 10.844] | 90 a 1.317 | 431 |
| Fan-In limpio 0 (dato) | Archivos (n_files) | 21 | 7 | [2; 10] | 2 a 10 | 7 |
| Fan-In limpio 0 (dato) | Importaciones internas por archivo | 17 | 0,000 | [0,000; 0,875] | 0,000 a 0,875 | 0,444 |
| Fan-In limpio 0 (dato) | % de archivos conectados | 17 | 0,0 | [0,0; 62,4] | 0,0 a 62,4 | 47,1 |
| Fan-In limpio 0 (dato) | Inestabilidad media | 9 | 0,469 | [0,206; 0,571] | 0,469 a 0,571 | 0,206 |
| Fan-In limpio 0 (dato) | loc sin .d.ts | 21 | 336 | [36; 10.844] | 90 a 1.305 | 336 |
| Fan-In limpio 0 (dato) | n_files sin .d.ts | 21 | 6 | [2; 8] | 2 a 8 | 6 |
| Fan-In limpio 0 (dato) | Centralidad, mediana (dato) | 17 | 0,000 | [0,000; 0,012] | 0,000 a 0,012 | 0,000 |
| Fan-In limpio 0 (dato) | % un solo archivo | 21 | 12,7% | [0,1%; 39,8%] |  | 19,0% |
| Fan-In limpio 0 (dato) | % 35 líneas o menos | 21 | 0,6% | [0,0%; 2,5%] |  | 14,3% |
| Fan-In limpio 0 (dato) | % 1 función o menos | 21 | 50,2% | [13,1%; 85,2%] |  | 57,1% |
| Fan-In limpio 0 (dato) | % con ciclos | 21 | 12,1% | [0,0%; 41,5%] |  | 4,8% |
| no se sabe (dato) | Líneas de código (loc) | 4 | 89 | — | 89 a 150 | 146 |
| no se sabe (dato) | Archivos (n_files) | 4 | 5 | — | 5 a 5 | 5 |
| no se sabe (dato) | Importaciones internas por archivo | 4 | 0,000 | — | 0,000 a 0,400 | 0,400 |
| no se sabe (dato) | % de archivos conectados | 4 | 0,0 | — | 0,0 a 40,0 | 50,0 |
| no se sabe (dato) | Inestabilidad media | 3 | 0,458 | — | 0,458 a 0,500 | 0,500 |
| no se sabe (dato) | loc sin .d.ts | 4 | 57 | — | 57 a 150 | 146 |
| no se sabe (dato) | n_files sin .d.ts | 4 | 3 | — | 3 a 5 | 4 |
| no se sabe (dato) | Centralidad, mediana (dato) | 4 | 0,000 | — | 0,000 a 0,000 | 0,062 |
| no se sabe (dato) | % un solo archivo | 4 | 0,0% | — |  | 0,0% |
| no se sabe (dato) | % 35 líneas o menos | 4 | 0,0% | — |  | 0,0% |
| no se sabe (dato) | % 1 función o menos | 4 | 0,0% | — |  | 0,0% |
| no se sabe (dato) | % con ciclos | 4 | 0,0% | — |  | 0,0% |

## (f) Peso de los `.d.ts` por grupo de uso

| Grupo | Paquetes | % con .d.ts | Parte de archivos (agregada) | Parte de líneas (agregada) |
|---|---|---|---|---|
| interno | 630 | 63,0% | 41,8% | 23,5% |
| externo | 1.657 | 54,7% | 39,9% | 18,2% |
| sin Fan-In y con código | 400 | 42,2% | 20,1% | 7,5% |

## Dato: control de tamaño

δ interno frente a externo dentro de cada tramo y tercil de `loc` (celdas con al menos 10 por grupo), combinado:

| Métrica | Celdas evaluables | δ ponderado por n | δ con celdas iguales |
|---|---|---|---|
| Importaciones internas por archivo | 11 | -0,084 | -0,084 |
| % de archivos conectados | 11 | -0,107 | -0,106 |
| Inestabilidad media | 9 | -0,001 | -0,002 |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Las lecturas fijadas no cambiaron (huella) | ok | 2ce52a0c54bc9827 |
| La cuenta más grande de la muestra con Fan-In > 0 es la cuenta A de x3 (comparado en memoria) | ok | 282 paquetes |
| Todos los δ están entre −1 y 1 | ok | 90 valores; mínimo -0,160, máximo 0,179 |
| ICC: SST = SSB + SSW en todas las agrupaciones | ok |  |
| El reporte no contiene nombres de cuentas | ok | 0 encontrados |
