# x2: el exceso de 2024 que la regla no explica (exploratorio)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas propias de este análisis (no son las de x1 ni las de x3); los nombres reales están solo en `cuentas_internas.csv` (interno, no publicar).

## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Población.** "G3 tras la regla": G3 sin marca directa ni propagada y con `fan_in_farmfree` ≥ 1, la misma de la
etapa 6 "con la regla". Ahí r(2024) sigue sobre el límite L3.

**Parte 1: ¿los no marcados de 2024 se apartan de sus vecinos?** Se compara 2024 con 2023 y 2025, que controlan la
antigüedad del paquete (x3 mostró que casi todo cambia con lo nuevo que es el paquete).
- Seis indicadores, con la dirección que sugeriría paquetes artificiales: % con una sola versión (↑); % con GitHub
  (↓); M1, tamaño mediano de la cuenta en 3c (↑); M2, % en cuentas con 100 o más paquetes (↑); M3, % en ráfaga del
  mismo día (↑); % creado en los 10 días con más creaciones del año (↑).
- Un indicador **se aparta** solo si se cumplen las dos condiciones: 2024 es más extremo que 2023 **y** que 2025
  en esa dirección, **y** la diferencia con el vecino más cercano (el de los dos cuyo valor queda más cerca del de
  2024) supera estrictamente dos errores estándar.
- **Error estándar.** En las proporciones, el de la diferencia de dos proporciones independientes,
  EE = √(p₁(1−p₁)/n₁ + p₂(1−p₂)/n₂). En M1, un bootstrap de la diferencia de medianas en log10 (se remuestrean los
  paquetes dentro de cada año; 2.000 réplicas; semilla 20261118); EE = desviación estándar de las réplicas.
- Para cada indicador se informa la diferencia de 2024 con cada vecino y su intervalo del 95% (proporciones:
  diferencia ± 1,96 EE; M1: percentiles 2,5 y 97,5 del bootstrap). El criterio de 2 EE es apenas más exigente que
  exigir que ese intervalo no contenga el 0.
- **Lectura:** 4 o más de 6 se apartan → "los no marcados de 2024 se apartan de sus vecinos en la dirección de lo
  artificial"; 2 o menos → "se parecen a sus vecinos"; 3 → "mixto".
- Fuera de la lectura, solo como descripción: el Fan-In (las granjas conocidas tienen Fan-In alto, como la red de
  Fan-In 9, y también bajo, como las cadenas, así que no tiene una dirección) y M4 (depende del tamaño del grupo, y
  2024 tiene el doble de paquetes que sus vecinos).

**Parte 2: ¿los dependientes con evidencia externa explican el exceso que queda?** Usa la evidencia como criterio.
- Evidencia externa de un dependiente: MAL-ID por nombre, o cuenta en ráfaga (definición y umbrales de la etapa 4).
  Un dependiente con la cuenta no observable no cuenta como "sin evidencia": se informa aparte y entra en la cota
  superior.
- Exceso E = n(2024) − √(n(2023)·n(2025)). E0 es el de G3 tras la regla; E1, el del recuento sin esos dependientes,
  cada uno con los n de su propio recuento. q = (E0 − E1) / E0 es la parte del exceso que desaparece.
- **Lectura** (solo la variante principal): r(2024) tras el recuento en o bajo L3 → "lo explican"; si no,
  q ≥ 50% → "explican la mayor parte"; 10% ≤ q < 50% → "explican una parte menor"; q < 10% → "no lo explican".
  10% y 50% son convenciones redondas, fijadas sin mirar los datos. Las demás variantes y la medida por paquete se
  informan como dato.

## Parte 1: G3 tras la regla, 2024 frente a sus vecinos

G3 tras la regla: 284.251 paquetes. La tabla por año completa está en `por_anio.csv`.

| Medida | 2023 | 2024 | 2025 | 2023, todos |
|---|---|---|---|---|
| Paquetes | 12.562 | 24.662 | 10.173 | 12.583 |
| Fan-In mediano | 1,0 | 1,0 | 1,0 | 1,0 |
| % con Fan-In 1 | 61,1% | 57,8% | 66,1% | 61,0% |
| Versiones (mediana) | 7,0 | 2,0 | 6,0 | 7,0 |
| % con una sola versión | 14,9% | 44,6% | 17,4% | 14,9% |
| % con GitHub | 59,3% | 79,3% | 62,6% | 59,3% |
| M1, tamaño mediano de la cuenta en 3c | 9 | 6 | 10 | 9 |
| M2, % en cuentas con 100 o más | 13,4% | 8,9% | 19,3% | 13,4% |
| M3, % en ráfaga del mismo día | 8,6% | 10,3% | 17,4% | 8,6% |
| M4, % cubierto por las 10 cuentas más grandes | 10,2% | 6,2% | 15,7% | 10,2% |
| % en los 10 días con más creaciones | 5,4% | 32,2% | 6,0% | 5,4% |

**Por tramo de Fan-In sin marcados** (descriptivo)

| Tramo | 2023 | 2024 | 2025 | 2023, todos |
|---|---|---|---|---|
| 1 | 61,1% | 57,8% | 66,1% | 61,0% |
| 2 | 16,0% | 14,4% | 15,5% | 16,0% |
| 3–4 | 10,5% | 10,9% | 9,8% | 10,5% |
| 5–9 | 6,7% | 6,9% | 5,2% | 6,7% |
| 10–19 | 2,9% | 3,1% | 2,0% | 2,9% |
| 20–49 | 1,5% | 2,7% | 0,8% | 1,5% |
| 50–99 | 0,6% | 1,9% | 0,3% | 0,6% |
| 100–999 | 0,6% | 1,8% | 0,2% | 0,6% |
| 1000 o más | 0,1% | 0,6% | 0,0% | 0,1% |

### Aplicación de la lectura de la parte 1

Diferencias de 2024 menos cada vecino, con su intervalo del 95% (en las proporciones, en puntos porcentuales; en M1, en unidades de log10).

| Indicador | Dirección | 2023 | 2024 | 2025 | 2024 − 2023 | 2024 − 2025 | Más extremo que los dos | Vecino más cercano | Supera 2 EE | Se aparta |
|---|---|---|---|---|---|---|---|---|---|---|
| % con una sola versión | ↑ | 14,9% | 44,6% | 17,4% | 29,8 pp [28,9; 30,6] | 27,3 pp [26,3; 28,2] | sí | 2025 | sí | **sí** |
| % con GitHub | ↓ | 59,3% | 79,3% | 62,6% | 20,0 pp [19,0; 21,0] | 16,7 pp [15,7; 17,8] | no | 2025 | no | no |
| M1, tamaño mediano de la cuenta en 3c (log10) | ↑ | 0,954 | 0,778 | 1,000 | -0,176 [-0,222; -0,176] | -0,222 [-0,222; -0,222] | no | 2023 | no | no |
| M2, % en cuentas con 100 o más paquetes | ↑ | 13,4% | 8,9% | 19,3% | -4,5 pp [-5,2; -3,8] | -10,4 pp [-11,2; -9,5] | no | 2023 | no | no |
| M3, % en ráfaga del mismo día | ↑ | 8,6% | 10,3% | 17,4% | 1,7 pp [1,1; 2,3] | -7,1 pp [-7,9; -6,3] | no | 2023 | sí | no |
| % creado en los 10 días con más creaciones del año | ↑ | 5,4% | 32,2% | 6,0% | 26,8 pp [26,1; 27,5] | 26,3 pp [25,5; 27,0] | sí | 2025 | sí | **sí** |

**Lectura de la parte 1: los no marcados de 2024 se parecen a sus vecinos** (2 de 6 indicadores se apartan).

- **M2 y M3:** los paquetes de una misma cuenta no son independientes, así que el EE binomial es **demasiado chico** y el criterio de 2 EE es más fácil de cumplir de lo que parece.
- **10 días:** los días se eligen mirando los datos (los 10 con más creaciones), lo que sube más la proporción en los grupos chicos; el EE binomial no considera esa selección.
- Se informan sin corregir. Una alternativa sería un bootstrap por cuenta.

### Las 10 cuentas más grandes de G3 tras la regla, 2024 (etiquetas)

| Cuenta | Paquetes en 2024 | Paquetes de la cuenta en 3c | Primera | Última | Lapso (días) |
|---|---|---|---|---|---|
| cuenta A | 824 | 80.662 | 2024-01-02 | 2024-12-31 | 364,4 |
| cuenta B | 148 | 351 | 2024-01-16 | 2024-12-17 | 335,9 |
| cuenta C | 111 | 590 | 2024-01-12 | 2024-12-28 | 350,9 |
| cuenta D | 98 | 100 | 2024-01-24 | 2024-01-25 | 0,1 |
| cuenta E | 95 | 99 | 2024-03-01 | 2024-03-23 | 21,6 |
| cuenta F | 69 | 139 | 2024-03-07 | 2024-04-04 | 28,0 |
| cuenta G | 49 | 55 | 2024-05-05 | 2024-05-09 | 4,3 |
| cuenta H | 47 | 50 | 2024-03-23 | 2024-04-06 | 13,2 |
| cuenta I | 47 | 1.233 | 2024-01-03 | 2024-12-07 | 339,2 |
| cuenta J | 43 | 56 | 2024-03-27 | 2024-03-27 | 0,1 |

## Parte 2: dependientes con evidencia externa

**Esta parte usa la evidencia como criterio; no se puede validar con esa misma evidencia.** Además, la cuenta en ráfaga marca por construcción cerca del 1% de su cohorte de referencia (anterior a 2024), así que el recuento se hace en todos los años y los demás años sirven de control.

Umbrales de cuenta en ráfaga (de la etapa 4): G3 42, dependientes 143 paquetes de la misma cuenta en 24 h. Paquetes de la población A con la cuenta en ráfaga: 202.394; con MAL-ID por nombre: 49.696.

**Evidencia entre los dependientes no marcados de G3 tras la regla, por año del paquete de G3**

| Año | Aristas | Parte de las aristas con evidencia | Dependientes distintos | Parte de ellos con evidencia | Aristas con la cuenta no observable | Paquetes que quedan con Fan-In 0 |
|---|---|---|---|---|---|---|
| 2010 | 107.104 | 1,5% | 92.212 | 1,4% | 1,4% | 0,0% |
| 2011 | 1.574.290 | 6,5% | 863.217 | 5,0% | 0,5% | 0,0% |
| 2012 | 899.261 | 3,8% | 539.898 | 2,4% | 0,3% | 0,0% |
| 2013 | 1.400.290 | 2,5% | 759.751 | 1,9% | 0,2% | 0,1% |
| 2014 | 1.495.947 | 5,9% | 830.408 | 5,6% | 0,2% | 0,1% |
| 2015 | 1.292.517 | 4,0% | 571.946 | 2,8% | 0,2% | 0,1% |
| 2016 | 872.014 | 3,1% | 459.106 | 2,1% | 0,3% | 0,0% |
| 2017 | 578.479 | 5,5% | 326.387 | 3,4% | 0,2% | 0,4% |
| 2018 | 407.668 | 7,5% | 262.386 | 7,9% | 0,3% | 0,2% |
| 2019 | 209.550 | 4,9% | 143.526 | 3,6% | 0,2% | 0,2% |
| 2020 | 347.260 | 8,4% | 261.108 | 7,8% | 0,5% | 0,1% |
| 2021 | 172.291 | 8,2% | 129.462 | 8,3% | 0,4% | 0,1% |
| 2022 | 112.127 | 7,0% | 81.510 | 6,5% | 0,4% | 0,5% |
| 2023 | 92.789 | 15,3% | 60.629 | 13,3% | 0,4% | 0,8% |
| 2024 | 787.833 | 61,6% | 209.296 | 54,2% | 0,0% | 0,4% |
| 2025 | 29.602 | 9,2% | 23.589 | 9,7% | 0,6% | 1,9% |
| 2026 | 23.329 | 16,7% | 17.631 | 15,7% | 0,6% | 13,6% |

**Recuento sin los dependientes con evidencia**

Sin ese recuento (G3 tras la regla): n(2023) = 12.562, n(2024) = 24.662, n(2025) = 10.173; r(2024) = 2,182, r_b(2024) = 2,350; exceso E0 = 13.357. Límites: L3 = 1,156; hacia atrás, 1,181.

| Variante | n(2023) | n(2024) | n(2025) | r(2024) | r_b(2024) | Exceso | q |
|---|---|---|---|---|---|---|---|
| MAL-ID por nombre o cuenta en ráfaga (principal) | 12.460 | 24.559 | 9.981 | 2,202 | 2,366 | 13.407 | -0,4% |
| solo MAL-ID por nombre | 12.551 | 24.623 | 10.154 | 2,181 | 2,350 | 13.334 | 0,2% |
| solo cuenta en ráfaga | 12.471 | 24.596 | 10.003 | 2,202 | 2,366 | 13.427 | -0,5% |
| MAL-ID por versión o cuenta en ráfaga | 12.469 | 24.565 | 10.000 | 2,200 | 2,364 | 13.399 | -0,3% |
| principal + dependientes con la cuenta no observable (cota superior) | 12.450 | 24.524 | 9.946 | 2,204 | 2,365 | 13.396 | -0,3% |
| principal + sin los paquetes de G3 con evidencia propia | 12.397 | 22.650 | 9.520 | 2,085 | 2,199 | 11.786 | 11,8% |

**Lectura de la parte 2 (variante principal): no lo explican.** r(2024) pasa de 2,182 a 2,202 (L3 = 1,156); q = -0,4%.

**Retención por año, variante principal** (los demás años son el control)

| Año | G3 tras la regla | Sin dependientes con evidencia | Retención | Quedan con Fan-In 0 |
|---|---|---|---|---|
| 2010 | 78 | 78 | 100,0% | 0,0% |
| 2011 | 2.351 | 2.351 | 100,0% | 0,0% |
| 2012 | 5.147 | 5.147 | 100,0% | 0,0% |
| 2013 | 11.085 | 11.075 | 99,9% | 0,1% |
| 2014 | 18.880 | 18.864 | 99,9% | 0,1% |
| 2015 | 27.248 | 27.221 | 99,9% | 0,1% |
| 2016 | 30.963 | 30.948 | 100,0% | 0,0% |
| 2017 | 30.112 | 30.002 | 99,6% | 0,4% |
| 2018 | 25.723 | 25.675 | 99,8% | 0,2% |
| 2019 | 20.782 | 20.741 | 99,8% | 0,2% |
| 2020 | 18.316 | 18.296 | 99,9% | 0,1% |
| 2021 | 19.219 | 19.198 | 99,9% | 0,1% |
| 2022 | 15.038 | 14.959 | 99,5% | 0,5% |
| 2023 | 12.562 | 12.460 | 99,2% | 0,8% |
| 2024 | 24.662 | 24.559 | 99,6% | 0,4% |
| 2025 | 10.173 | 9.981 | 98,1% | 1,9% |
| 2026 | 11.912 | 10.295 | 86,4% | 13,6% |

## Límites

- La evidencia externa no prueba artificialidad: MAL-ID es un aviso de malware, y la cuenta en ráfaga es un patrón de publicación. Por eso la parte 2 no es un filtro, solo una medida de cuánto del exceso depende de dependientes con esa evidencia.
- La cuenta en ráfaga y el tamaño de cuenta se miden sobre lo descargado en 3c (G3 y sus dependientes); las cuentas que publican fuera de ese conjunto quedan cortas.
- `_npmUser` es la cuenta que publicó la versión del snapshot, no el autor del código.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Los umbrales de cuenta en ráfaga reproducen los de la etapa 4 (decision.json) | ok | g3 42; dependents 143 |
| Los años de G3 tras la regla suman toda la población | ok | 284.251 paquetes |
| Sin evidencia, el recuento reproduce fan_in_farmfree de la etapa 5 en todo G3 | ok | 295.069 paquetes |
| G3 tras la regla por año coincide con la etapa 6 (con la regla) | ok | 2024: 24.662 |
| r(2024) de G3 tras la regla coincide con la etapa 6 | ok | 2,182 y 2,182 |
| fan_in_farmfree = Fan-In sin evidencia + descuento, con descuento ≥ 0 (todo G3) | ok |  |
| reporte.md no contiene nombres reales de cuentas | ok | 0 nombres encontrados |
