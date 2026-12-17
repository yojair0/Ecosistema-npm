# x3 con familias: de quién viene el Fan-In de G1 (exploratorio)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión. Extensión de x3 a G1 (con familias).** Las cuentas son las de 3c y de 2c; la familia es el scope del nombre.

## Lectura fijada antes de correr (descriptiva)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** La lectura que decide es A1 de x5, ya congelada
en `x5_autor_confirmacion/lecturas_fijadas.md`; esta es solo descriptiva. La referencia es G3 (P1), calculada en esta
misma corrida; no hay umbrales convencionales.

- **"P2 depende más de su familia y de su autor que G3"** si se cumplen las dos: (1) la parte "otros" del Fan-In total
  de P2 es menor que la de G3, y (2) el % de paquetes de P2 con Fan-In "otros" ≥ 1 es menor que el de G3.
- Si se cumple solo una: **"mixto"** (se dice cuál).
- Si no se cumple ninguna: **"P2 no depende más de su familia y de su autor que G3"**.

Se informan las dos medidas: la parte del Fan-In total y lo que pasa por paquete (en x3, la medida sobre el total
escondía lo que pasaba en cada paquete).

## Resultado por tipo

| Tipo | Paquetes | Fan-In total | Misma familia | Mismo autor fuera de la familia | Otros | No se sabe | Mediana por paquete (familia o autor) | Todo de la familia o del autor | Con algún dependiente "otros" |
|---|---|---|---|---|---|---|---|---|---|
| P1 | 295.069 | 11.064.095 | 0,0% | 6,3% | 93,4% | 0,3% | 100,0% | 51,5% | 47,9% |
| P2 | 373.355 | 3.143.932 | 39,0% | 5,7% | 55,1% | 0,2% | 100,0% | 84,3% | 15,7% |

**Lectura: P2 depende más de su familia y de su autor que G3.** G3 (P1): parte "otros" 93,4%, paquetes con algún dependiente "otros" 47,9%. P2: 55,1% y 15,7%.

## Columna para A1 y para la muestra

`fanin_familia_autor.parquet` tiene una fila por paquete de G1 con las cuatro partes y la columna `solo_familia_o_autor`: sí si todo su Fan-In viene de su familia o de su propia cuenta; no si tiene algún dependiente "otros"; vacío si no se puede saber (ningún "otros" observado y alguna cuenta no observable). El vacío nunca cuenta como "no".

| Tipo | Sí | No | No se sabe |
|---|---|---|---|
| P1 | 152.046 | 141.232 | 1.791 |
| P2 | 314.592 | 58.573 | 190 |

## Por tramo de Fan-In limpio

| Tipo | Tramo | Paquetes | Misma familia | Mismo autor fuera de la familia | Otros | No se sabe | Todo de la familia o del autor |
|---|---|---|---|---|---|---|---|
| P1 | 1 | 152.472 | 0,0% | 72,5% | 26,8% | 0,7% | 72,5% |
| P1 | 2 | 44.141 | 0,0% | 58,5% | 40,8% | 0,7% | 49,4% |
| P1 | 3–4 | 32.951 | 0,0% | 47,8% | 51,4% | 0,8% | 35,0% |
| P1 | 5–9 | 29.889 | 0,0% | 27,8% | 71,6% | 0,6% | 18,7% |
| P1 | 10–19 | 13.372 | 0,0% | 23,9% | 75,3% | 0,8% | 12,5% |
| P1 | 20–49 | 9.762 | 0,0% | 14,5% | 84,9% | 0,7% | 6,2% |
| P1 | 50–99 | 4.429 | 0,0% | 11,3% | 88,2% | 0,5% | 4,0% |
| P1 | 100–999 | 6.506 | 0,0% | 3,9% | 95,8% | 0,4% | 1,2% |
| P1 | 1000 o más | 1.547 | 0,0% | 2,9% | 96,9% | 0,3% | 0,8% |
| P2 | 1 | 189.558 | 84,1% | 9,5% | 6,4% | 0,0% | 93,5% |
| P2 | 2 | 69.054 | 81,8% | 8,9% | 9,3% | 0,1% | 86,6% |
| P2 | 3–4 | 51.352 | 79,4% | 7,8% | 12,8% | 0,0% | 79,5% |
| P2 | 5–9 | 34.282 | 73,4% | 7,1% | 19,4% | 0,1% | 68,9% |
| P2 | 10–19 | 15.390 | 64,3% | 6,4% | 29,2% | 0,1% | 55,1% |
| P2 | 20–49 | 8.339 | 50,9% | 6,4% | 42,6% | 0,1% | 40,5% |
| P2 | 50–99 | 2.504 | 35,9% | 6,4% | 57,5% | 0,2% | 25,2% |
| P2 | 100–999 | 2.522 | 27,2% | 4,6% | 68,0% | 0,2% | 21,8% |
| P2 | 1000 o más | 354 | 13,3% | 4,2% | 82,2% | 0,3% | 22,6% |

## Por año de creación

| Tipo | Año | Paquetes | Misma familia | Mismo autor fuera de la familia | Otros | No se sabe | Todo de la familia o del autor |
|---|---|---|---|---|---|---|---|
| P1 | 2010 | 78 | 0,0% | 0,2% | 98,3% | 1,4% | 0,0% |
| P1 | 2011 | 2.352 | 0,0% | 0,8% | 98,5% | 0,7% | 8,2% |
| P1 | 2012 | 5.147 | 0,0% | 1,0% | 98,5% | 0,6% | 18,7% |
| P1 | 2013 | 11.088 | 0,0% | 1,4% | 98,4% | 0,2% | 30,0% |
| P1 | 2014 | 18.904 | 0,0% | 2,2% | 97,5% | 0,2% | 34,7% |
| P1 | 2015 | 27.294 | 0,0% | 3,2% | 96,5% | 0,2% | 38,8% |
| P1 | 2016 | 31.054 | 0,0% | 5,3% | 94,4% | 0,3% | 43,4% |
| P1 | 2017 | 30.196 | 0,0% | 8,0% | 91,8% | 0,2% | 48,9% |
| P1 | 2018 | 25.890 | 0,0% | 9,4% | 90,3% | 0,3% | 53,8% |
| P1 | 2019 | 20.828 | 0,0% | 14,5% | 85,2% | 0,2% | 55,1% |
| P1 | 2020 | 18.429 | 0,0% | 12,7% | 86,8% | 0,5% | 55,8% |
| P1 | 2021 | 19.262 | 0,0% | 18,7% | 80,9% | 0,4% | 66,2% |
| P1 | 2022 | 15.074 | 0,0% | 21,5% | 78,2% | 0,4% | 66,3% |
| P1 | 2023 | 12.583 | 0,0% | 26,1% | 73,5% | 0,4% | 65,3% |
| P1 | 2024 | 34.720 | 0,0% | 18,1% | 81,9% | 0,0% | 51,8% |
| P1 | 2025 | 10.187 | 0,0% | 54,4% | 45,0% | 0,6% | 73,2% |
| P1 | 2026 | 11.983 | 0,0% | 80,0% | 19,3% | 0,6% | 84,2% |
| P2 | 2015 | 744 | 8,2% | 1,7% | 89,8% | 0,2% | 70,6% |
| P2 | 2016 | 2.738 | 6,1% | 1,0% | 92,6% | 0,2% | 67,1% |
| P2 | 2017 | 8.492 | 8,0% | 2,5% | 89,4% | 0,1% | 67,9% |
| P2 | 2018 | 18.307 | 23,8% | 3,1% | 72,9% | 0,2% | 72,7% |
| P2 | 2019 | 26.689 | 21,2% | 4,8% | 73,8% | 0,2% | 75,5% |
| P2 | 2020 | 29.964 | 18,7% | 6,1% | 74,8% | 0,4% | 75,3% |
| P2 | 2021 | 36.437 | 36,3% | 6,4% | 57,2% | 0,2% | 80,3% |
| P2 | 2022 | 37.261 | 48,0% | 6,6% | 45,2% | 0,2% | 80,5% |
| P2 | 2023 | 37.932 | 45,0% | 8,4% | 46,4% | 0,3% | 80,5% |
| P2 | 2024 | 34.733 | 60,9% | 6,0% | 32,9% | 0,2% | 83,0% |
| P2 | 2025 | 39.215 | 65,3% | 10,1% | 24,4% | 0,2% | 88,1% |
| P2 | 2026 | 100.843 | 85,6% | 6,7% | 7,7% | 0,1% | 96,5% |

## Visto después, sin prueba

- **G1 completo:** 199.805 de 668.424 paquetes de G1 (29,9%) tienen algún dependiente "otros" (ni de su familia ni de su cuenta): 141.232 de P1 y 58.573 de P2. No cambia la lectura.

## Límites

- La familia es el scope. Una familia publicada sin scope (paquetes con un prefijo común, sin `@`) cuenta como "mismo autor fuera de la familia" si la cuenta coincide, y como "otros" si no.
- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona: una persona con dos cuentas aparece como "otros".
- Cada arista cuenta con su multiplicidad, igual que el Fan-In limpio.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Grado de entrada del grafo = Fan-In limpio de la etapa 2, en todo A | ok | 0 distintos |
| Un paquete que está en 3c y en 2c tiene la misma cuenta en las dos | ok | 0 paquetes en las dos |
| Las cuatro partes suman el Fan-In limpio en todo G1 | ok | 668.424 paquetes |
| En P1 (G3), la parte de la misma familia es 0 | ok |  |
| En P1, mismo autor / otros / no se sabe reproducen exactamente x3 | ok | 295.069 paquetes de P1 y 295.069 de x3 |
| Los tipos, tramos y años suman todo G1 | ok |  |
| reporte.md no contiene nombres de cuentas (las 50 más grandes revisadas) | ok | 0 encontrados |
