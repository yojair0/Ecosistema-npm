# Etapa 4: validación contra la evidencia independiente

## Decisión (§10)

| Condición | Resultado |
|---|---|
| D1(a): algún nivel de exigencia cumple §6 bis | sí (nivel 0) |
| Lift de cualquier evidencia, G3 creados desde 2024 | 2,30 (25,8% en marcados, 11,2% en no marcados) |
| D1(b) con lift mínimo 5 | no cumple |
| D1(b) con lift mínimo 3 | no cumple |
| D1(b) con lift mínimo 10 | no cumple |
| **Se adopta la regla (lift 5)** | **no** |

Con lift 3 y 10 la decisión se informa como sensibilidad; la regla principal usa 5.

## Regla principal contra cada evidencia, en G3 (P1)

| Evidencia | Creados | Observables | Marcados | Con evidencia | Precisión | Cobertura | Lift | No observables |
|---|---|---|---|---|---|---|---|---|
| tea.yaml | antes de 2024 | 238.110 | 619 | 36 | 0,0% | 0,0% | 0,00 | 69 |
| tea.yaml | 2024 | 34.692 | 9.986 | 2.426 | 7,4% | 30,6% | 1,09 | 28 |
| tea.yaml | 2025–26 | 22.095 | 75 | 3 | 0,0% | 0,0% | 0,00 | 75 |
| MAL-ID | antes de 2024 | 238.179 | 619 | 181 | 0,0% | 0,0% | 0,00 | 0 |
| MAL-ID | 2024 | 34.720 | 9.986 | 46 | 0,1% | 10,9% | 0,30 | 0 |
| MAL-ID | 2025–26 | 22.170 | 75 | 53 | 0,0% | 0,0% | 0,00 | 0 |
| cuenta en ráfaga | antes de 2024 | 236.961 | 618 | 2.313 | 33,2% | 8,9% | 37,19 | 1.218 |
| cuenta en ráfaga | 2024 | 34.692 | 9.986 | 2.356 | 21,1% | 89,3% | 20,75 | 28 |
| cuenta en ráfaga | 2025–26 | 22.092 | 75 | 3.295 | 44,0% | 1,0% | 2,97 | 78 |
| cualquiera | antes de 2024 | 238.179 | 619 | 2.530 | 33,1% | 8,1% | 33,84 | 0 |
| cualquiera | 2024 | 34.720 | 9.986 | 4.525 | 25,7% | 56,7% | 3,24 | 0 |
| cualquiera | 2025–26 | 22.170 | 75 | 3.338 | 44,0% | 1,0% | 2,94 | 0 |

## Cada señal y cada camino contra cualquier evidencia, G3 creados en 2024

| Medida | Marcados | Precisión | Cobertura | Lift |
|---|---|---|---|---|
| S1 | 7.736 | 8,8% | 15,0% | 0,62 |
| S2 | 952 | 41,7% | 8,8% | 3,41 |
| S3 | 1.267 | 38,0% | 10,6% | 3,14 |
| S4 | 1.068 | 18,5% | 4,4% | 1,44 |
| S5 | 2.238 | 78,7% | 38,9% | 9,25 |
| E1 (marca propagada) | 216 | 43,1% | 2,1% | 3,35 |
| camino de una señal | 9.501 | 25,7% | 54,0% | 3,11 |
| camino de dos señales | 1.194 | 40,8% | 10,8% | 3,39 |
| marca directa | 9.770 | 25,3% | 54,7% | 3,08 |
| regla | 9.986 | 25,7% | 56,7% | 3,24 |
| regla (two_signals_p99_only) | 1.703 | 53,5% | 20,1% | 4,89 |
| regla (any_signal_p99) | 12.435 | 24,9% | 68,4% | 3,87 |
| regla (no_propagation) | 9.770 | 25,3% | 54,7% | 3,08 |
| regla (reference_before_2023) | 10.013 | 25,7% | 56,8% | 3,24 |
| regla (single_path_s1_min3) | 9.986 | 25,7% | 56,7% | 3,24 |

## Desacuerdos (lista completa en `desacuerdos.csv`)

| Desacuerdo | Tipo | Paquete | Paquetes |
|---|---|---|---|
| con evidencia y sin marca | E-a | D | 179.002 |
| con evidencia y sin marca | E-b | P1 | 1.173 |
| con evidencia y sin marca | E-b | P2 | 304 |
| con evidencia y sin marca | E-c | P1 | 6.393 |
| con evidencia y sin marca | E-c | P2 | 8.989 |
| con evidencia y sin marca | E-e | P1 | 23 |
| marcado sin evidencia | M-a | P1 | 612 |
| marcado sin evidencia | M-a | P2 | 38 |
| marcado sin evidencia | M-b | P1 | 1 |
| marcado sin evidencia | M-c | D | 52 |
| marcado sin evidencia | M-c | P1 | 410 |
| marcado sin evidencia | M-c | P2 | 278 |
| marcado sin evidencia | M-d | D | 2.870 |
| marcado sin evidencia | M-d | P1 | 119 |
| marcado sin evidencia | M-d | P2 | 20 |
| marcado sin evidencia | M-e | P1 | 6.734 |
| marcado sin evidencia | M-e | P2 | 786 |

Tipos: M-a comparte componente o conjunto idéntico con un paquete con evidencia; M-b evidencia no observable; M-c creado antes de 2024; M-d solo marca propagada; M-e resto. E-a sin señales activas; E-b superó exactamente una señal; E-c la mayoría de sus dependientes no está marcada; E-d tea.yaml fuera de la raíz; E-e resto.

## Cuenta en ráfaga

| Grupo | Referencia | Umbral (P99 estricto) |
|---|---|---|
| g3 | 236.961 | 42 |
| dependents | 1.189.596 | 143 |

Estado de la descarga de `_npmUser`: **ok**. Cobertura en `03c_npm_user/cobertura.csv`. Ventana de 24 h centrada en cada paquete.

## Análisis adicional: MAL-ID solo si afecta a la versión del snapshot

**Dato descriptivo, fuera del protocolo: no cambia D1 ni ninguna otra decisión.** El protocolo cruza MAL-ID por nombre; aquí solo cuenta si la versión del snapshot está entre las afectadas. Tabla completa en `adicional_mal_por_version.csv`.

| Evidencia | Tipo | Creados | Observables | Marcados | Con evidencia | Precisión | Cobertura | Lift |
|---|---|---|---|---|---|---|---|---|
| MAL-ID, versión del snapshot | P1 | antes de 2024 | 238.179 | 619 | 12 | 0,0% | 0,0% | 0,00 |
| MAL-ID, versión del snapshot | P1 | 2024 | 34.720 | 9.986 | 36 | 0,1% | 13,9% | 0,40 |
| MAL-ID, versión del snapshot | P1 | 2025–26 | 22.170 | 75 | 18 | 0,0% | 0,0% | 0,00 |
| MAL-ID, versión del snapshot | D | antes de 2024 | 1.347.139 | 701 | 47 | 0,0% | 0,0% | 0,00 |
| MAL-ID, versión del snapshot | D | 2024 | 440.096 | 26.645 | 45.190 | 5,2% | 3,1% | 0,49 |
| MAL-ID, versión del snapshot | D | 2025–26 | 481.962 | 105 | 528 | 0,0% | 0,0% | 0,00 |
| cualquiera, con MAL-ID por versión | P1 | antes de 2024 | 238.179 | 619 | 2.361 | 33,1% | 8,7% | 36,49 |
| cualquiera, con MAL-ID por versión | P1 | 2024 | 34.720 | 9.986 | 4.515 | 25,7% | 56,8% | 3,26 |
| cualquiera, con MAL-ID por versión | P1 | 2025–26 | 22.170 | 75 | 3.316 | 44,0% | 1,0% | 2,96 |
| cualquiera, con MAL-ID por versión | D | antes de 2024 | 1.347.139 | 701 | 13.233 | 29,1% | 1,5% | 30,07 |
| cualquiera, con MAL-ID por versión | D | 2024 | 440.096 | 26.645 | 149.158 | 61,0% | 10,9% | 1,90 |
| cualquiera, con MAL-ID por versión | D | 2025–26 | 481.962 | 105 | 45.422 | 22,9% | 0,1% | 2,43 |

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Cada desacuerdo tiene exactamente un tipo | ok |  |
| Las tablas de G3 suman todo G3 | ok | 295.069 de 295.069 |
| tea.yaml cubre todo G3 | ok |  |
