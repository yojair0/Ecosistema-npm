# x3: Fan-In del mismo autor en G3 limpio (exploratorio)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas propias de este análisis (no son las de x1); los nombres reales están solo en `cuentas_internas.csv` (interno, no publicar).

## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Medidas.**
- **Parte del mismo autor:** Fan-In que viene de dependientes publicados por la misma cuenta, dividido por el
  Fan-In limpio total de G3.
- **Δρ de la medida:** para cada una de las 8 correlaciones (las 7 variables del perfil de la curva de cortes y
  el Fan-Out), ρ con el Fan-In de otros autores menos ρ con el Fan-In limpio, las dos en los mismos paquetes
  (los que tienen Fan-In de otros autores ≥ 1).
- **Umbral de cambio:** 0,05, el mismo `CHANGE` de la curva de cortes (`cuts/fanin_cutoff_curve.py`). El corte
  del 10% es una convención redonda, fijada sin mirar los datos.

**Interpretaciones.**
- **I1, el Fan-In mide uso por otros autores:** la parte del mismo autor es menor al 10%, **y** en 5 o más de
  las 8 correlaciones |Δρ de la medida| < 0,05.
- **I2, el autoconsumo es una parte importante y cambia la relación con el perfil:** la parte del mismo autor
  es del 10% o más, **y** en 5 o más de las 8 correlaciones |Δρ de la medida| ≥ 0,05.
- **Mixto:** cualquier otra combinación; se dice qué condición se cumplió.

**Dónde se concentra (lectura aparte, descriptiva).**
- **Concentrado en 2024** si la parte de 2024 supera la mayor de los años de referencia (los de H3; con los
  datos reales, 2012 a 2022).
- **Concentrado en Fan-In bajo** si la parte del tramo 1 supera la de todos los demás tramos.

Que el perfil siga correlacionando débil también es un hallazgo posible.

## Cuánto del Fan-In viene del mismo autor

| Medida | Valor |
|---|---|
| Paquetes de G3 | 295.069 |
| Fan-In limpio total | 11.064.095 |
| Del mismo autor | 693.669 (6,3%) |
| De otros autores | 10.333.531 (93,4%) |
| Desconocido (alguna cuenta no observada) | 36.895 (0,3%) |
| Paquetes con todo su Fan-In del mismo autor | 152.046 (51,5%) |
| Paquetes con más de la mitad del mismo autor | 160.083 (54,3%) |
| Paquetes con Fan-In de otros autores ≥ 1 | 141.232 |

## Por tramo de Fan-In limpio

| Tramo | Paquetes | Fan-In total | Del mismo autor | Desconocido | Mediana por paquete | Todo del mismo autor | Más de la mitad |
|---|---|---|---|---|---|---|---|
| 1 | 152.472 | 152.472 | 72,5% | 0,7% | 100,0% | 72,5% | 72,5% |
| 2 | 44.141 | 88.282 | 58,5% | 0,7% | 50,0% | 49,4% | 49,4% |
| 3–4 | 32.951 | 111.290 | 47,8% | 0,8% | 33,3% | 35,0% | 45,2% |
| 5–9 | 29.889 | 206.897 | 27,8% | 0,6% | 0,0% | 18,7% | 27,4% |
| 10–19 | 13.372 | 180.923 | 23,9% | 0,8% | 6,2% | 12,5% | 21,1% |
| 20–49 | 9.762 | 298.218 | 14,5% | 0,7% | 2,1% | 6,2% | 11,9% |
| 50–99 | 4.429 | 307.812 | 11,3% | 0,5% | 1,2% | 4,0% | 9,3% |
| 100–999 | 6.506 | 2.054.598 | 3,9% | 0,4% | 0,2% | 1,2% | 3,0% |
| 1000 o más | 1.547 | 7.663.603 | 2,9% | 0,3% | 0,1% | 0,8% | 2,3% |

## Por año de creación

Los años marcados con ✓ son los de referencia de H3 (2012 a 2022).

| Año | Paquetes | Fan-In total | Del mismo autor | Desconocido | Mediana por paquete | Todo del mismo autor | Más de la mitad |
|---|---|---|---|---|---|---|---|
| 2010 | 78 | 108.831 | 0,2% | 1,4% | 0,0% | 0,0% | 0,0% |
| 2011 | 2.352 | 1.583.829 | 0,8% | 0,7% | 0,0% | 8,2% | 10,5% |
| 2012 ✓ | 5.147 | 902.649 | 1,0% | 0,6% | 0,0% | 18,7% | 21,3% |
| 2013 ✓ | 11.088 | 1.405.751 | 1,4% | 0,2% | 3,0% | 30,0% | 33,3% |
| 2014 ✓ | 18.904 | 1.500.920 | 2,2% | 0,2% | 12,5% | 34,7% | 38,3% |
| 2015 ✓ | 27.294 | 1.297.091 | 3,2% | 0,2% | 25,0% | 38,8% | 42,3% |
| 2016 ✓ | 31.054 | 875.710 | 5,3% | 0,3% | 50,0% | 43,4% | 46,5% |
| 2017 ✓ | 30.196 | 581.133 | 8,0% | 0,2% | 75,0% | 48,9% | 51,8% |
| 2018 ✓ | 25.890 | 410.456 | 9,4% | 0,3% | 100,0% | 53,8% | 56,4% |
| 2019 ✓ | 20.828 | 210.374 | 14,5% | 0,2% | 100,0% | 55,1% | 57,5% |
| 2020 ✓ | 18.429 | 349.048 | 12,7% | 0,5% | 100,0% | 55,8% | 58,2% |
| 2021 ✓ | 19.262 | 174.907 | 18,7% | 0,4% | 100,0% | 66,2% | 68,2% |
| 2022 ✓ | 15.074 | 113.609 | 21,5% | 0,4% | 100,0% | 66,3% | 68,4% |
| 2023 | 12.583 | 95.664 | 26,1% | 0,4% | 100,0% | 65,3% | 67,9% |
| 2024 | 34.720 | 1.400.512 | 18,1% | 0,0% | 100,0% | 51,8% | 54,5% |
| 2025 | 10.187 | 29.874 | 54,4% | 0,6% | 100,0% | 73,2% | 75,5% |
| 2026 | 11.983 | 23.737 | 80,0% | 0,6% | 100,0% | 84,2% | 85,4% |

## Correlaciones de Spearman con el Fan-In

(1) todo G3 con el Fan-In limpio; (2) los paquetes con Fan-In de otros autores ≥ 1, con el Fan-In limpio; (3) esos mismos paquetes con el Fan-In de otros autores. Δ de la medida = (3) − (2); Δ de la población = (2) − (1).

| Variable | (1) Actual | (2) Misma población | (3) Solo otros autores | Δ de la medida | Δ de la población |
|---|---|---|---|---|---|
| Versiones | 0,227 | 0,187 | 0,159 | -0,028 | -0,041 |
| Edad | 0,156 | 0,087 | 0,087 | -0,000 | -0,069 |
| Mantenedores | 0,184 | 0,129 | 0,128 | -0,001 | -0,055 |
| En GitHub | 0,154 | 0,099 | 0,096 | -0,003 | -0,055 |
| Palabras clave | 0,113 | 0,046 | 0,059 | 0,013 | -0,067 |
| Dependientes de desarrollo | 0,412 | 0,438 | 0,450 | 0,012 | 0,026 |
| Dependencias de desarrollo | 0,127 | 0,092 | 0,100 | 0,008 | -0,034 |
| Fan-Out | 0,055 | 0,089 | 0,079 | -0,010 | 0,035 |

Sensibilidad, con el desconocido contado como otro autor (143.023 paquetes): Δ de la medida Versiones -0,028, Edad 0,003, Mantenedores -0,001, En GitHub -0,003, Palabras clave 0,013, Dependientes de desarrollo 0,012, Dependencias de desarrollo 0,006, Fan-Out -0,011.

## Aplicación de la lectura

**Lectura: I1: el Fan-In mide uso por otros autores.** parte del mismo autor 6,3% (menor que el 10%); 8 de 8 correlaciones con |Δρ| < 0,05 y 0 con |Δρ| ≥ 0,05.

Sensibilidad (desconocido como otro autor): I1: el Fan-In mide uso por otros autores.

- 2024: parte del mismo autor 18,1%; la mayor de los años de referencia es 21,5%: **no concentrado en 2024**.
- Tramo 1: **concentrado en Fan-In bajo** (tabla por tramo).

## Cuentas con más Fan-In del mismo autor (etiquetas)

Para ver si una sola cuenta (por ejemplo, de publicación automática) domina el resultado.

| Cuenta | Aristas del mismo autor | Parte de todas | Paquetes de G3 que las reciben |
|---|---|---|---|
| cuenta A | 104.685 | 15,1% | 6.953 |
| cuenta B | 18.816 | 2,7% | 6 |
| cuenta C | 8.563 | 1,2% | 10 |
| cuenta D | 8.063 | 1,2% | 482 |
| cuenta E | 7.075 | 1,0% | 5 |
| cuenta F | 6.730 | 1,0% | 1 |
| cuenta G | 6.653 | 1,0% | 11 |
| cuenta H | 6.545 | 0,9% | 5 |
| cuenta I | 6.024 | 0,9% | 5 |
| cuenta J | 5.843 | 0,8% | 4 |

## Límites

- `_npmUser` es la cuenta que publicó la versión, no el autor del código. Una persona con varias cuentas aparece como autores distintos, así que la parte del mismo autor es un **mínimo**.
- El mismo autor no implica artificialidad: un autor con muchos paquetes sin scope que se usan entre sí es normal.
- Cada arista cuenta con su multiplicidad, igual que el Fan-In limpio.

## Columna para la muestra

Agregada después de ver los resultados, a pedido, para que la muestra se pueda analizar con y sin los paquetes que solo usa su autor. `fanin_mismo_autor.parquet` tiene una fila por paquete de G3 (se une por `name`) y la columna `solo_mismo_autor`:

| Valor | Cuándo | Paquetes |
|---|---|---|
| sí (`True`) | Todo su Fan-In limpio viene de su propia cuenta | 152.046 (51,5%) |
| no (`False`) | Al menos un dependiente de otra cuenta | 141.232 (47,9%) |
| vacío (no se sabe) | Ningún dependiente de otra cuenta observado, pero alguno con la cuenta no observable | 1.791 (0,6%) |

- "Sin ellos" quiere decir sin los `True`. Los vacíos no cuentan como "no": se informan aparte, o como sensibilidad sumados a cada lado.
- `_npmUser` es la cuenta, no la persona: `True` es un **mínimo** del autoconsumo, y una persona con dos cuentas cae en `False`.
- Por tramo, la parte con `True` es la columna "Todo del mismo autor" de la tabla por tramo.

## Cuenta A: descriptivo, visto después de los resultados

Se agregó después de ver los resultados de x3, para verificar que x1 y x3 sean coherentes. Es descriptivo: no tiene lectura fijada ni prueba, y no cambia ninguna decisión.

La cuenta A es la primera de la tabla anterior (la que tiene más aristas del mismo autor). Los paquetes descritos son los de G3 que reciben esas aristas.

| Medida | Valor |
|---|---|
| Paquetes de G3 que reciben aristas del mismo autor de A | 6.953 |
| Paquetes de G3 publicados por A (en total) | 9.806 |
| Paquetes de A descargados en 3c (con publicador) | 80.662 |
| Aristas del mismo autor de A | 104.685 |
| Dependientes distintos que las emiten | 51.275 |
| De ellos, en G3 | 4.083 (8,0%) |
| Fan-In limpio total de los paquetes que las reciben | 2.300.420 |
| De ese Fan-In, del mismo autor | 104.685 (4,6%) |
| Paquetes usados solo por su autor (solo_mismo_autor = sí) | 3.168 (45,6%) |

**Por año de creación**

| Año | Paquetes | Parte |
|---|---|---|
| 2010 | 2 | 0,0% |
| 2011 | 59 | 0,8% |
| 2012 | 69 | 1,0% |
| 2013 | 121 | 1,7% |
| 2014 | 182 | 2,6% |
| 2015 | 252 | 3,6% |
| 2016 | 247 | 3,6% |
| 2017 | 348 | 5,0% |
| 2018 | 309 | 4,4% |
| 2019 | 301 | 4,3% |
| 2020 | 364 | 5,2% |
| 2021 | 351 | 5,0% |
| 2022 | 388 | 5,6% |
| 2023 | 497 | 7,1% |
| 2024 | 618 | 8,9% |
| 2025 | 854 | 12,3% |
| 2026 | 1.991 | 28,6% |

**Por tramo de Fan-In limpio**

| Tramo | Paquetes | Parte | Fan-In mediano | Mediana de la parte del mismo autor | Usados solo por su autor |
|---|---|---|---|---|---|
| 1 | 2.206 | 31,7% | 1,0 | 100,0% | 2.206 |
| 2 | 938 | 13,5% | 2,0 | 100,0% | 545 |
| 3–4 | 792 | 11,4% | 3,0 | 66,7% | 267 |
| 5–9 | 750 | 10,8% | 6,0 | 40,0% | 115 |
| 10–19 | 548 | 7,9% | 14,0 | 23,1% | 26 |
| 20–49 | 529 | 7,6% | 29,0 | 14,3% | 9 |
| 50–99 | 315 | 4,5% | 70,0 | 9,0% | 0 |
| 100–999 | 626 | 9,0% | 261,0 | 5,4% | 0 |
| 1000 o más | 249 | 3,6% | 2.539,0 | 2,8% | 0 |

**Solapamiento con los grupos de x1 y con las marcas de v1**

| Grupo | Paquetes del grupo | Paquetes de A en el grupo | Parte de los de A | Parte del grupo |
|---|---|---|---|---|
| grupo S1 de x1 (G3 de 2024 con marca directa por S1, una señal) | 6.724 | 0 | 0,0% | 0,0% |
| S1 amplio de x1 (G3 de 2024 con S1 sobre P99) | 7.736 | 1 | 0,0% | 0,0% |
| grupo S5 de x1 (G3 de 2024 con marca directa por S5, una señal) | 2.108 | 0 | 0,0% | 0,0% |
| marca directa de v1 | 10.263 | 1 | 0,0% | 0,0% |
| marca directa de v1, camino de una señal | 8.973 | 0 | 0,0% | 0,0% |
| marca directa de v1, camino de dos señales | 323 | 1 | 0,0% | 0,3% |
| marca directa de v1, los dos caminos | 967 | 0 | 0,0% | 0,0% |
| marca propagada de v1 | 417 | 0 | 0,0% | 0,0% |
| cualquier marca de v1 | 10.680 | 1 | 0,0% | 0,0% |

| Dependientes que emiten las aristas de A | Paquetes |
|---|---|
| Dependientes que emiten las aristas de A | 51.275 |
| Con marca directa de v1 | 0 |
| Con marca propagada de v1 | 0 |

**Correspondencia con x1**

La cuenta A de x3 es la **cuenta C** de x1.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| mismo + otro + desconocido = Fan-In limpio, en todo G3 | ok | 295.069 paquetes |
| Todo G3 tiene Fan-In limpio ≥ 1 | ok |  |
| solo_mismo_autor: sí + no + no se sabe = todo G3, y cada estado cumple su definición | ok | 152.046 / 141.232 / 1.791 |
| Los tramos y los años suman todo G3 | ok |  |
| La columna 'actual' reproduce G3 sin regla de la etapa 6 (primer corte) | ok | 8 correlaciones comparadas |
| Los grupos S1, S1 amplio y S5 recalculados coinciden con x1 (resumen.csv) | ok | x1 6.724, 7.736, 2.108; aquí 6.724, 7.736, 2.108 |
| reporte.md no contiene nombres reales de cuentas | ok | 0 nombres encontrados |
