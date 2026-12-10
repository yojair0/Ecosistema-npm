# x4: el Fan-In según la cuenta y los mantenedores (exploratorio)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas propias de este análisis (no son las de x1, x2 ni x3); los nombres reales están solo en `cuentas_internas.csv` (interno, no publicar).

## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Poblaciones.** Principal: G3 con algún dependiente de otra cuenta (`solo_mismo_autor` = no, de x3), con el Fan-In de
otros autores. Secundaria: todo G3 con la cuenta observada, con el Fan-In limpio. Todas las ρ de la lectura se calculan
en el **subconjunto de comparación**: los paquetes cuya cuenta tiene 2 o más paquetes en la población.

**Medida 1, sin circularidad.** ρ de Spearman entre el Fan-In de cada paquete y el promedio del log del Fan-In de los
**demás** paquetes de su cuenta. Intervalo del 95% con un bootstrap que remuestrea cuentas (1.000 réplicas, semilla
20261119), porque los paquetes de una cuenta no son independientes; el mismo método para todas las variables.

**Lectura** (población principal). Referencias, en el mismo subconjunto y las mismas réplicas: Versiones (la mejor
variable del perfil que no es otra forma de uso) y Dependientes de desarrollo (la mejor de todas). "Supera" quiere decir
que el intervalo del 95% de la diferencia |ρ de la medida 1| − |ρ de la referencia| queda entero sobre 0.
- Si supera a Versiones: **"el autor explica más que el perfil del paquete"**.
- Si además supera a Dependientes de desarrollo: **"el autor explica más que todo lo anterior"**.
- Si no supera a Versiones: **"el autor no explica más que el perfil"**.
- La versión estricta (los dos intervalos de |ρ| sin tocarse) se informa como dato. La misma regla se informa, como
  dato, para la población secundaria y para los grupos cuenta × año.

**Medida 2.** Correlación intraclase (ICC) del log del Fan-In entre cuentas, estimador ANOVA para grupos desiguales,
frente a 1.000 permutaciones de las cuentas. Frase fijada: "la variación entre cuentas supera la de la permutación" si
el ICC observado supera el máximo de las permutaciones; si no, se informa p.

**Medida 3, por época.** Lo mismo con grupos cuenta × año de creación; la permutación se hace **dentro de cada año**,
así que lo que da la permutación ya incluye el efecto de la época.

Es una **asociación descriptiva: no dice por qué importa el autor.** La medida 1 recoge todo lo que comparten los
paquetes de una cuenta: el autor, el tema o ecosistema, la época (la medida 3 la separa) y los dependientes
compartidos (una sensibilidad los separa). Que la cuenta no explique más que el perfil también es un hallazgo posible.

## Poblaciones

| Población | Paquetes | Cuentas | Cuentas con 2 o más | Subconjunto de comparación | En grupos cuenta × año de 2 o más |
|---|---|---|---|---|---|
| Principal: Fan-In de otros autores | 141.232 | 57.966 | 17.867 | 101.133 | 79.892 |
| Secundaria: Fan-In limpio | 293.745 | 103.941 | 39.406 | 229.210 | 194.788 |

## Medida 1 y lectura

Diferencia = |ρ de la medida 1| − |ρ de la referencia|, con su intervalo del 95% (bootstrap por cuenta, mismas réplicas). "Estricta" = los dos intervalos de |ρ| no se tocan (dato).

| Población | Grupos | Referencia | ρ medida 1 | ρ referencia | Diferencia, IC 95% | Supera | Estricta |
|---|---|---|---|---|---|---|---|
| principal | cuenta | Versiones | 0,413 | 0,145 | [0,174; 0,326] | sí | sí |
| principal | cuenta | Dependientes de desarrollo | 0,413 | 0,448 | [-0,129; 0,019] | no | no |
| principal | cuenta × año | Versiones | 0,484 | 0,114 | [0,316; 0,418] | sí | sí |
| principal | cuenta × año | Dependientes de desarrollo | 0,484 | 0,431 | [-0,000; 0,101] | no | no |
| secundaria | cuenta | Versiones | 0,441 | 0,225 | [0,157; 0,252] | sí | sí |
| secundaria | cuenta | Dependientes de desarrollo | 0,441 | 0,409 | [-0,025; 0,064] | no | no |
| secundaria | cuenta × año | Versiones | 0,488 | 0,213 | [0,242; 0,309] | sí | sí |
| secundaria | cuenta × año | Dependientes de desarrollo | 0,488 | 0,395 | [0,062; 0,121] | sí | sí |

**Lectura (población principal, por cuenta): el autor explica más que el perfil del paquete.** Es una asociación descriptiva: no dice por qué importa el autor.

Lectura con la misma regla, como dato: principal, cuenta × año: el autor explica más que el perfil del paquete; secundaria, cuenta: el autor explica más que el perfil del paquete; secundaria, cuenta × año: el autor explica más que todo lo anterior.

## Todas las variables, en el subconjunto de comparación

![Correlaciones](x4_correlaciones.png)

| Población | Variable | Tipo | n | ρ [IC 95%] |
|---|---|---|---|---|
| principal | Medida 1 por año (misma cuenta y año) | cuenta | 79.892 | 0,484 [0,468; 0,500] |
| principal | Dependientes de desarrollo | perfil | 101.133 | 0,448 [0,414; 0,484] |
| principal | Medida 1: los demás paquetes de la cuenta | cuenta | 101.133 | 0,413 [0,352; 0,442] |
| principal | Mantenedores (manifiesto) | mantenedores | 101.133 | 0,149 [0,118; 0,179] |
| principal | Versiones | perfil | 101.133 | 0,145 [0,109; 0,183] |
| principal | Paquetes de la cuenta en 3c | cuenta | 101.133 | 0,125 [0,097; 0,153] |
| principal | Mantenedores | mantenedores | 101.133 | 0,120 [0,087; 0,151] |
| principal | Dependencias de desarrollo | perfil | 101.133 | 0,105 [0,085; 0,123] |
| principal | Fan-Out | perfil | 101.133 | 0,086 [0,063; 0,109] |
| principal | En GitHub | perfil | 101.133 | 0,054 [0,031; 0,079] |
| principal | Palabras clave | perfil | 101.133 | 0,053 [0,029; 0,081] |
| principal | Antigüedad de la cuenta | cuenta | 101.133 | 0,045 [0,004; 0,082] |
| principal | Edad | perfil | 101.133 | 0,039 [0,001; 0,084] |
| secundaria | Medida 1 por año (misma cuenta y año) | cuenta | 194.788 | 0,488 [0,470; 0,505] |
| secundaria | Medida 1: los demás paquetes de la cuenta | cuenta | 229.210 | 0,441 [0,411; 0,458] |
| secundaria | Dependientes de desarrollo | perfil | 229.210 | 0,409 [0,381; 0,441] |
| secundaria | Versiones | perfil | 229.210 | 0,225 [0,195; 0,259] |
| secundaria | Mantenedores (manifiesto) | mantenedores | 229.210 | 0,203 [0,180; 0,226] |
| secundaria | Mantenedores | mantenedores | 229.210 | 0,186 [0,162; 0,208] |
| secundaria | Paquetes de la cuenta en 3c | cuenta | 229.210 | 0,183 [0,147; 0,211] |
| secundaria | Antigüedad de la cuenta | cuenta | 229.210 | 0,147 [0,115; 0,177] |
| secundaria | Dependencias de desarrollo | perfil | 229.210 | 0,139 [0,122; 0,157] |
| secundaria | En GitHub | perfil | 229.210 | 0,139 [0,125; 0,153] |
| secundaria | Edad | perfil | 229.210 | 0,122 [0,103; 0,145] |
| secundaria | Palabras clave | perfil | 229.210 | 0,111 [0,094; 0,131] |
| secundaria | Fan-Out | perfil | 229.210 | 0,055 [0,038; 0,070] |

La medida 1 por año usa solo los paquetes en grupos cuenta × año de 2 o más. Las ρ del perfil en la población completa (que reproducen x3) están en `correlaciones.csv`.

![Fan-In frente a los demás paquetes de la cuenta](x4_cuenta_loglog.png)

## Medidas 2 y 3: variación entre cuentas frente a la permutación

![ICC frente a la permutación](x4_icc_permutacion.png)

| Población | Grupos | Variante | Paquetes | Grupos (k) | ICC | Permutación: media / P99,9 / máx. | Frase fijada | ρ medida 1 | ρ nula: media / P99,9 |
|---|---|---|---|---|---|---|---|---|---|
| principal | cuenta | base | 101.133 | 17.867 | 0,261 | 0,000 / 0,008 / 0,008 | la variación entre cuentas supera la de la permutación | 0,413 [0,352; 0,442] | -0,004 / 0,008 |
| principal | cuenta × año | base | 79.892 | 17.779 | 0,372 | 0,043 / 0,052 / 0,053 | la variación entre cuentas supera la de la permutación | 0,484 [0,468; 0,500] | 0,095 / 0,107 |
| principal | cuenta | sin las 10 cuentas más grandes | 90.386 | 17.857 | 0,306 | 0,000 / 0,007 / 0,009 | la variación entre cuentas supera la de la permutación | 0,420 [0,406; 0,434] | 0,000 / 0,013 |
| principal | cuenta | sin los marcados por v1 | 93.745 | 17.278 | 0,218 | -0,000 / 0,009 / 0,010 | la variación entre cuentas supera la de la permutación | 0,363 [0,294; 0,389] | -0,005 / 0,008 |
| principal | cuenta | sin dependientes compartidos | 74.110 | 15.195 | 0,131 | -0,000 / 0,010 / 0,010 | la variación entre cuentas supera la de la permutación | 0,279 [0,232; 0,301] | -0,003 / 0,013 |
| secundaria | cuenta | base | 229.210 | 39.406 | 0,298 | -0,000 / 0,005 / 0,005 | la variación entre cuentas supera la de la permutación | 0,441 [0,411; 0,458] | -0,002 / 0,006 |
| secundaria | cuenta × año | base | 194.788 | 42.809 | 0,407 | 0,045 / 0,051 / 0,051 | la variación entre cuentas supera la de la permutación | 0,488 [0,470; 0,505] | 0,094 / 0,102 |
| secundaria | cuenta | sin las 10 cuentas más grandes | 212.919 | 39.396 | 0,332 | 0,000 / 0,006 / 0,006 | la variación entre cuentas supera la de la permutación | 0,438 [0,427; 0,449] | 0,000 / 0,009 |
| secundaria | cuenta | sin los marcados por v1 | 218.840 | 38.716 | 0,253 | 0,000 / 0,006 / 0,006 | la variación entre cuentas supera la de la permutación | 0,396 [0,370; 0,411] | -0,002 / 0,006 |

En los grupos cuenta × año, la permutación es dentro del año: su ICC ya incluye el efecto de la época. Las variantes distintas de "base" son sensibilidades (dato): sin las 10 cuentas más grandes, sin los marcados por v1, y sin dependientes compartidos (solo la principal; salen 25.678 paquetes que quedan con Fan-In 0 al contar solo los dependientes que usan un único paquete de la cuenta).

## Medida 4: la cuenta

| Población | Variable | ρ [IC 95%] |
|---|---|---|
| principal | Paquetes de la cuenta en 3c | 0,125 [0,097; 0,153] |
| principal | Antigüedad de la cuenta | 0,045 [0,004; 0,082] |
| secundaria | Paquetes de la cuenta en 3c | 0,183 [0,147; 0,211] |
| secundaria | Antigüedad de la cuenta | 0,147 [0,115; 0,177] |

La antigüedad de la cuenta y la edad del paquete correlacionan 0,679 (principal), 0,736 (secundaria): miden en parte lo mismo. El tamaño y la antigüedad se cuentan sobre lo descargado en 3c (G3 y sus dependientes), así que quedan cortos para las cuentas que publican fuera de ese conjunto.

## Medida 5: mantenedores

| Población | Paquetes | Iguales | Más en el perfil | Más en el manifiesto | Falta alguno | Manifiesto con 0 | ρ perfil–Fan-In | ρ manifiesto–Fan-In | ρ entre fuentes |
|---|---|---|---|---|---|---|---|---|---|
| principal | 141.232 | 129.401 | 7.302 | 4.529 | 0 | 351 | 0,128 | 0,151 | 0,890 |
| secundaria | 293.745 | 277.632 | 10.746 | 5.367 | 0 | 671 | 0,185 | 0,198 | 0,875 |

El perfil cuenta los mantenedores del paquete en la copia del registro; el manifiesto, en general, los que quedaron registrados en la versión del snapshot al publicarla.

## Las 10 cuentas más grandes del subconjunto principal (etiquetas)

| Cuenta | Paquetes | Parte del subconjunto | Fan-In mediano | Promedio de log10 Fan-In | Paquetes en 3c |
|---|---|---|---|---|---|
| cuenta A | 6.630 | 6,6% | 4 | 0,851 | 80.662 |
| cuenta B | 1.069 | 1,1% | 18 | 1,412 | 1.118 |
| cuenta C | 585 | 0,6% | 21 | 1,218 | 656 |
| cuenta D | 553 | 0,5% | 4 | 0,901 | 1.085 |
| cuenta E | 395 | 0,4% | 20 | 1,339 | 445 |
| cuenta F | 372 | 0,4% | 2 | 0,388 | 399 |
| cuenta G | 371 | 0,4% | 6 | 0,891 | 733 |
| cuenta H | 290 | 0,3% | 274 | 2,068 | 411 |
| cuenta I | 249 | 0,2% | 1 | 0,008 | 253 |
| cuenta J | 233 | 0,2% | 5 | 0,762 | 508 |

## Límites

- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona ni el autor del código.
- La medida 1 recoge todo lo que comparten los paquetes de una cuenta, no solo al autor.
- Las ρ pesan por paquete: una cuenta con miles de paquetes pesa más (por eso la sensibilidad sin las 10 más grandes).
- El bootstrap por cuenta trata a las cuentas como independientes; dependientes compartidos entre cuentas distintas no se modelan.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| El Fan-In de otros autores recalculado desde el grafo coincide con x3 en todo G3 | ok | 295.069 paquetes |
| Fan-In sin dependientes compartidos ≤ Fan-In de otros autores | ok |  |
| Población principal = paquetes con solo_mismo_autor = no (x3) | ok | 141.232 |
| Secundaria + sin cuenta observada = todo G3 | ok | 293.745 + 1.324 |
| Las ρ del perfil en la población completa reproducen x3 (solo otros autores y actual) | ok | 8 variables × 2 poblaciones |
| ICC: SST = SSB + SSW en los casos base | ok |  |
| En cuentas de 2 paquetes, el promedio de los demás es el log del otro | ok |  |
| Mantenedores: iguales + más en el perfil + más en el manifiesto + falta alguno = población | ok |  |
| Los 3 gráficos existen | ok | x4_correlaciones.png, x4_cuenta_loglog.png, x4_icc_permutacion.png |
| reporte.md no contiene nombres reales de cuentas | ok | 0 nombres encontrados |
