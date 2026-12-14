# Y2 v2: lecturas fijadas antes de correr (muestras finales de la compañera, commit 8d2c652)

Son las lecturas de la versión anterior (huella `2ce52a0c…`) con solo los cambios de la tabla del plan (AA.5, 4c, filas 1 a 8), listados al final.

**Exploratorio: caracteriza las dos muestras de JTMetrics según quién las usa y quién las publica; no cambia las
muestras, sus pesos ni ninguna decisión.** Es una asociación descriptiva: no dice por qué. Que no aparezca ninguna
diferencia también es un hallazgo.

**Las dos muestras exigen código** (el 25% de las líneas en `.js`, `.cjs` o `.ts`) **y que JTMetrics haya medido
al menos un archivo**, y eso dejó fuera sobre todo paquetes de 2024: en la muestra con Fan-In > 0, el 65,0% de
los intentos descartados es de 2024, frente al 9,2% de los aceptados (y1 v2). Los resultados describen **paquetes
con código**. El grupo sin Fan-In se llama "sin Fan-In y con código".

## Grupos
- Los grupos se miden **sin el uso por la familia**, porque su Fan-In (`fan_in_external`) ya no la cuenta: con los
  dependientes de A que están fuera de la familia del paquete (externo en A = `f − misma_familia`, x3 con familias).
  **Interno:** externo en A ≥ 1 y todos esos dependientes son de su propia cuenta (`solo_familia_o_autor` = sí).
  **Externo:** al menos uno es de otra cuenta (`otros` ≥ 1). "No se sabe" y "externo en A = 0" van aparte, como
  dato. En la versión anterior, "interno" incluía el uso por la familia.
- **Sin Fan-In y con código:** la muestra de la compañera con `fan_in_external` = 0 (commit 8d2c652), que es como se
  sorteó; 32 de sus paquetes tienen `fan_in` > 0 (solo los usa su familia).
- **Tramo:** el de la compañera (su diseño), con sus cortes finales (1, 4, 19, 70, 207 y 502).

## Métricas principales (5)
- `loc` y `n_files` (volumen), en todos los paquetes.
- `edges_per_file` y `coupled_files_pct` (acoplamiento entre archivos), solo en paquetes con 2 o más archivos.
- `instability_mean`, solo en paquetes con `edges_per_file` > 0. **JTMetrics cuenta también las importaciones de
  paquetes externos, así que `instability_mean` mide la dependencia de los archivos en general, no solo el
  acoplamiento interno.**
- `centrality_median` salió de las principales por el ajuste 7 (Y2-1 la mostró como valor por defecto, y la y1 de v2 da lo mismo). Va como dato,
  sin lectura.
- Un tramo es evaluable para una métrica si, después del filtro de esa métrica, tiene al menos 20 paquetes en cada
  grupo que se compara. Una métrica sin ningún tramo evaluable se informa como "no evaluable" y no cuenta como
  "difiere".

## L-U1, por métrica: interno contra externo dentro de los tramos
δ de Cliff = P(interno > externo) − P(interno < externo) en cada tramo evaluable, combinado de dos formas (ponderado
por los paquetes del tramo y con los tramos pesando igual), con intervalo del 95% por bootstrap por cuenta (1.000
réplicas, semilla 20261201; cada paquete sin cuenta observada es su propio grupo).
- "**difiere dentro de los tramos**" si el intervalo del δ combinado excluye el 0 con el mismo signo en las dos
  ponderaciones; se dice el sentido (el uso interno tiene más o menos).
- "**depende del peso de los tramos**" si lo excluye solo en una.
- "**no difiere**" en otro caso.

## L-U, global
De las 5 métricas: 4 o más que difieren → "**el uso solo interno se asocia con otra estructura interna**"; 2 o menos
→ "**no se asocia**"; 3 → "**mixto**".

## L-K y L-S: agrupación
Cada métrica "**se agrupa por cuenta**" (L-K: muestra con Fan-In > 0, cuentas con 2 o más paquetes después del
filtro) o "**por scope**" (L-S: paquetes de familia, scopes con 2 o más paquetes) si su ICC supera el máximo de 1.000
permutaciones de las cuentas (o scopes) dentro de cada tramo. `loc`, `n_files` y `edges_per_file` en log10(1 + x).
Global: 4 o más de 5 → "**la estructura interna se agrupa por cuenta**" (o "por scope"); 2 o menos → "**no se
agrupa**"; 3 → "**mixto**".

## Ajuste 1: la cuenta A
L-U, L-K, L-S y L-0 valen solo si dan lo mismo con y sin la cuenta A (la cuenta con más paquetes en la muestra, que
es la "cuenta A" de x3). Si difieren, la lectura es "**depende de la cuenta A**". En las familias, la cuenta A cuenta
por sus paquetes con scope.

## L-0: sin Fan-In y con código, dentro del tramo 1
En la muestra nueva, el tramo 1 tiene 232 internos y 154 externos antes de los filtros de cada métrica (en la
anterior, 309 y 83).
Para cada métrica, con sus filtros: |δ(sin Fan-In contra el interno del tramo 1)| frente a |δ(sin Fan-In contra el
externo del tramo 1)|; está más cerca del interno si el primero es menor (un empate exacto no cuenta para ninguno).
4 o más de 5 más cerca del interno → "**los paquetes sin Fan-In y con código se parecen más a los de uso solo
interno**"; 2 o menos → "**se parecen más a los usados por otros**"; 3 → "**mixto**". Una métrica no evaluable no
cuenta para ninguno. **Dato:** la comparación con todos los grupos juntos (Fan-In > 0 ponderado con N_h/n_h, con el N_h de su
`allocation.csv` final).
**Robustez rotulada:** L-0 solo con paquetes sin familia.

## Robustez rotulada (no cambia la lectura principal; cada fila dice "se sostiene" o "cambia")
- Cuentas con igual peso (cada paquete pesa 1/n de su cuenta).
- Solo paquetes sin familia (L-U y L-0).
- Sale la robustez de `loc` y `n_files` sin los `.d.ts`: desde el commit 8d2c652 los `.d.ts` se borran antes de
  medir, así que JTMetrics ya no los cuenta.
- (c) con 2 paquetes por cuenta y 200 repeticiones (dato).

## Descriptivo, sin lectura
(a) mediana, Q1 a Q3 y % de condiciones por grupo, con intervalo por bootstrap por cuenta; (f) los `.d.ts` del
tarball (no medidos) por grupo de uso; control de tamaño (terciles de `loc` dentro de cada tramo) para las 3 métricas de estructura;
`centrality_median`.

## Cambios respecto de la versión anterior (plan AA.5, tabla de 4c)
1. Muestras finales: 2.284 paquetes con Fan-In > 0 (400, 398, 392, 378, 356 y 360) y 400 sin Fan-In; N_h de su
   `allocation.csv` final, con los pesos N_h/n_h de siempre.
2. "Sin Fan-In" significa `fan_in_external` = 0, que es como se sorteó su muestra.
3. La muestra sin Fan-In se verifica con `fan_in_external` = 0 en `sample.csv` y en `population_with_families`.
4. Validez: código (25% de las líneas) y al menos un archivo medido por JTMetrics.
5. Sale la robustez sin `.d.ts`; los `.d.ts` se describen solo desde el tarball, rotulados "no medidos".
6. Las columnas que ella sacó no se usan; `instability_mean` y `centrality_median` no cambiaron de código.
7. Los grupos se leen de `data/strata_relations_v2/muestra_alineacion.csv`.
8. Nuevo significado de interno y externo (sin el uso por la familia, solo la propia cuenta) y las cifras nuevas del
   tramo 1 en L-0.
