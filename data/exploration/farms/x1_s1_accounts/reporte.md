# x1: cuentas que publicaron la red de S1 (exploratorio)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas; los nombres reales están solo en `cuentas_internas.csv` (interno, no publicar).

## Lectura fijada antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

Se comparan cuatro medidas por paquete. El tamaño de cada cuenta y las ráfagas se cuentan sobre todo lo
descargado en 3c (G3 y dependientes), no dentro de cada grupo.

- **M1:** tamaño mediano de la cuenta publicadora (paquetes de esa cuenta en 3c).
- **M2:** qué parte de los paquetes pertenece a cuentas con 100 o más paquetes en 3c.
- **M3:** qué parte de los paquetes comparte día de creación (UTC) con al menos otros 9 de su misma cuenta.
- **M4:** qué parte de los paquetes del grupo cubren sus 10 cuentas más grandes.

**Regla de lectura.** Para cada medida se ve si el grupo S1 queda más cerca del control positivo S5 o del
control negativo (Fan-In 8 y 10 sin ciclo, 2024). M1 se compara en escala logarítmica; M2 a M4, en puntos
porcentuales. Un empate no cuenta para ninguno.
- Si S1 queda más cerca de S5 en 3 o 4 medidas: **apoya que la red de S1 es artificial**.
- Si queda más cerca del control en 3 o 4: **no lo apoya**.
- En cualquier otro caso: **inconcluso**.

## Resultado

| Medida | S1 | S1_amplio | S5 | control | control_todos |
|---|---|---|---|---|---|
| Paquetes | 6.724 | 7.736 | 2.108 | 408 | 5.543 |
| Con publicador | 6.724 | 7.736 | 2.108 | 408 | 5.513 |
| Cuentas distintas | 601 | 1.111 | 240 | 297 | 3.964 |
| Paquetes por cuenta (mediana / máximo) | 2 / 138 | 2 / 138 | 2 / 1.313 | 1 / 20 | 1 / 254 |
| **M1** tamaño mediano de la cuenta en 3c | 61 | 57 | 1.837 | 11 | 25 |
| **M2** en cuentas con 100 o más paquetes | 10,4% | 9,4% | 81,5% | 13,0% | 23,6% |
| **M3** ráfaga del mismo día (10 o más) | 4,9% | 4,5% | 81,9% | 20,3% | 7,3% |
| **M4** cubierto por las 10 cuentas más grandes | 12,8% | 11,1% | 83,4% | 20,1% | 8,1% |
| Cubierto por las 50 más grandes | 50,0% | 43,5% | 87,3% | 39,5% | 13,6% |
| Rango de creación | 2024-01-26 a 2024-10-21 | 2024-01-07 a 2024-12-26 | 2024-02-28 a 2024-12-13 | 2024-01-01 a 2024-12-20 | 2010-12-25 a 2026-09-01 |
| Lapso mediano de cada cuenta (días) | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |

Grupos: **S1** = S1: G3 de 2024 con marca directa por S1 (una señal); **S1_amplio** = S1 amplio: G3 de 2024 con S1 sobre P99; **S5** = S5 (control positivo): G3 de 2024 con marca directa por S5 (una señal); **control** = Control: G3 de 2024 con Fan-In 8 o 10 y sin ciclo; **control_todos** = Control, todos los años: G3 con Fan-In 8 o 10 y sin ciclo.

Paquetes en S1 y S5 a la vez: 91. Cuentas de S1 que también publican en S5: 3; en el control: 4.

## Aplicación de la regla de lectura (S1 frente a S5 y al control de 2024)

| Medida | Distancia a S5 | Distancia al control | Más cerca de |
|---|---|---|---|
| M1 | 1,48 | 0,74 | control |
| M2 | 71,10 | 2,59 | control |
| M3 | 76,99 | 15,41 | control |
| M4 | 70,61 | 7,31 | control |

**Lectura: no apoya que la red de S1 sea artificial.** (M1 en unidades de log10; M2 a M4 en puntos porcentuales.)

## Las cuentas más grandes de cada grupo (etiquetas)

**S1**

| Cuenta | Paquetes en el grupo | Paquetes de la cuenta en 3c | Primera | Última | Lapso (días) |
|---|---|---|---|---|---|
| cuenta B | 138 | 495 | 2024-01-26 | 2024-03-02 | 36,4 |
| cuenta D | 114 | 114 | 2024-05-03 | 2024-06-12 | 40,5 |
| cuenta I | 76 | 76 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta G | 76 | 76 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta F | 76 | 76 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta E | 76 | 76 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta J | 76 | 105 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta M | 76 | 107 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta K | 76 | 106 | 2024-05-03 | 2024-06-13 | 41,5 |
| cuenta H | 76 | 105 | 2024-05-03 | 2024-06-13 | 41,5 |

**S5**

| Cuenta | Paquetes en el grupo | Paquetes de la cuenta en 3c | Primera | Última | Lapso (días) |
|---|---|---|---|---|---|
| cuenta A | 1.313 | 1.837 | 2024-04-04 | 2024-05-24 | 50,0 |
| cuenta B | 405 | 495 | 2024-03-02 | 2024-03-07 | 5,1 |
| cuenta AQ | 9 | 10 | 2024-02-28 | 2024-02-29 | 0,0 |
| cuenta AO | 9 | 11 | 2024-05-05 | 2024-05-05 | 0,0 |
| cuenta AR | 5 | 10 | 2024-08-20 | 2024-08-20 | 0,0 |
| cuenta AT | 4 | 4 | 2024-03-08 | 2024-03-11 | 3,1 |
| cuenta AS | 4 | 4 | 2024-03-08 | 2024-03-11 | 3,2 |
| cuenta AV | 3 | 4 | 2024-03-08 | 2024-03-11 | 3,2 |
| cuenta AU | 3 | 3 | 2024-03-22 | 2024-03-23 | 0,7 |
| cuenta AY | 3 | 3 | 2024-03-08 | 2024-03-11 | 3,2 |

**control**

| Cuenta | Paquetes en el grupo | Paquetes de la cuenta en 3c | Primera | Última | Lapso (días) |
|---|---|---|---|---|---|
| cuenta C | 20 | 80.662 | 2024-02-08 | 2024-11-25 | 291,4 |
| cuenta Z | 20 | 27 | 2024-05-05 | 2024-05-11 | 6,0 |
| cuenta AE | 15 | 351 | 2024-01-18 | 2024-12-07 | 323,9 |
| cuenta AN | 10 | 36 | 2024-03-31 | 2024-04-14 | 14,0 |
| cuenta AZ | 3 | 54 | 2024-03-07 | 2024-03-15 | 8,2 |
| cuenta BC | 3 | 12 | 2024-03-07 | 2024-03-08 | 1,0 |
| cuenta BB | 3 | 296 | 2024-11-12 | 2024-11-13 | 0,9 |
| cuenta BD | 3 | 10 | 2024-03-08 | 2024-03-08 | 0,0 |
| cuenta AW | 3 | 24 | 2024-04-24 | 2024-04-24 | 0,0 |
| cuenta BQ | 2 | 13 | 2024-03-22 | 2024-05-18 | 56,5 |

La lista completa (20 por grupo) está en `cuentas_top.csv`.

## Observación descriptiva, sin prueba

De las 10 cuentas más grandes de S1, 8 tienen exactamente 76 paquetes en el grupo. Crearon esos paquetes entre el 2024-05-03 y el 2024-06-13, con lapsos de 41,5 días.

Se notó después de ver los resultados de x1. Un criterio diseñado para capturar este patrón no puede confirmarlo con los mismos datos, así que queda como observación, sin prueba ni análisis posterior.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Grupo S1: cuadra con signals.parquet y sin repetidos | ok | 6.724 paquetes |
| Grupo S1_amplio: cuadra con signals.parquet y sin repetidos | ok | 7.736 paquetes |
| Grupo S5: cuadra con signals.parquet y sin repetidos | ok | 2.108 paquetes |
| Grupo control: cuadra con signals.parquet y sin repetidos | ok | 408 paquetes |
| Grupo control_todos: cuadra con signals.parquet y sin repetidos | ok | 5.543 paquetes |
| reporte.md no contiene nombres reales de cuentas | ok | 0 nombres encontrados |
