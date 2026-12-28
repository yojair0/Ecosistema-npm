# Etapa 5: Fan-In sin las granjas — regla no adoptada (informativo)

**Regla no adoptada (informativo).** D1(b) no se cumple: el lift es 2,3, menor que 5 (§10, D2). Las cifras con la regla describen qué pasaría si se aplicara. **La lista de excluidos no debe usarse para reemplazar paquetes en la muestra.**

| Medida | Valor |
|---|---|
| G3 limpio | 295.069 |
| Población tras la regla | 284.251 |
| Excluidos por marca directa | 10.263 |
| Excluidos por marca propagada | 417 |
| Excluidos porque su Fan-In cae a 0 | 138 |
| Fan-In descontado por marcas directas (suma en G3) | 192.341 |
| Fan-In descontado por propagación (suma en G3) | 288.471 |
| Fan-In limpio total en G3 | 11.064.095 |

## Por tramo de Fan-In limpio

| Tramo | G3 | Quedan | Descuento directo | Descuento propagado |
|---|---|---|---|---|
| 1 | 152.472 | 149.745 | 2.390 | 67 |
| 2 | 44.141 | 43.908 | 242 | 155 |
| 3–4 | 32.951 | 32.744 | 729 | 77 |
| 5–9 | 29.889 | 24.119 | 50.342 | 292 |
| 10–19 | 13.372 | 12.959 | 2.733 | 3.575 |
| 20–49 | 9.762 | 9.241 | 6.809 | 5.132 |
| 50–99 | 4.429 | 4.187 | 7.364 | 6.576 |
| 100–999 | 6.506 | 5.903 | 35.918 | 93.648 |
| 1000 o más | 1.547 | 1.445 | 85.814 | 178.949 |

## Sensibilidades

| Variante | G3 antes | G3 después | Excluidos |
|---|---|---|---|
| principal | 295.069 | 284.251 | 10.818 |
| two_signals_p99_only | 295.069 | 293.017 | 2.052 |
| any_signal_p99 | 295.069 | 276.131 | 18.938 |
| no_propagation | 295.069 | 284.688 | 10.381 |
| reference_before_2023 | 295.069 | 284.152 | 10.917 |
| single_path_s1_min3 | 295.069 | 284.251 | 10.818 |

`marcados_para_sensibilidad.csv` lista los marcados de G3 con su tramo, año y la señal que los marcó. **No excluir: solo para análisis de sensibilidad.**

La lista de excluidos está en `excluidos.csv` solo como información (columna `regla_adoptada` = False): no se aplica a la muestra.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| signals.parquet tiene el mismo orden que A | ok |  |
| El recuento sin marcas reproduce fan_in_clean | ok | 0 distintos |
| Sin marcas, fan_in_farmfree = fan_in_clean | ok |  |
| fan_in_clean = farmfree + descuento directo + descuento propagado | ok |  |
| fan_in_farmfree ≤ fan_in_clean | ok |  |
