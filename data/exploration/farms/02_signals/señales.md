# Etapa 2: señales, umbrales y marcas

Protocolo `fd1e56913f1b…`. Los umbrales quedaron en `thresholds.toml`.

## Criterio de aceptación (§6 bis)

| Nivel | Percentiles (dos señales / una / E1) | P1 | P2 | D | Cumple |
|---|---|---|---|---|---|
| 0 | 99,00 / 99,90 / 99,00 | 0,26% (619 de 238.179) | 0,14% (278 de 198.564) | 0,05% (701 de 1.347.139) | sí |
| 1 | 99,50 / 99,95 / 99,50 | 0,12% (278 de 238.179) | 0,07% (130 de 198.564) | 0,03% (346 de 1.347.139) | sí |
| 2 | 99,90 / 99,99 / 99,90 | 0,01% (15 de 238.179) | 0,00% (3 de 198.564) | 0,00% (11 de 1.347.139) | sí |

Nivel elegido: **0**.

Cada tasa es un límite superior del error: la referencia puede contener spam anterior a 2024.

## Umbrales del nivel elegido

| Camino | Tipo | Señal | Tramo | Referencia | Unido con | Umbral |
|---|---|---|---|---|---|---|
| dos_señales | P1 | S1 | todos | 238.179 |  | 2,000 |
| dos_señales | P1 | S2 | 1 | 120.871 |  | 67,000 |
| dos_señales | P1 | S2 | 2 | 37.012 |  | 13,000 |
| dos_señales | P1 | S2 | 3–4 | 28.066 |  | 7,000 |
| dos_señales | P1 | S2 | 5–9 | 21.439 |  | 4,000 |
| dos_señales | P1 | S2 | 10–19 | 11.837 |  | 2,000 |
| dos_señales | P1 | S2 | 20–49 | 8.525 |  | 1,000 |
| dos_señales | P1 | S2 | 50–99 | 3.687 |  | 1,000 |
| dos_señales | P1 | S2 | 100–999 | 5.440 |  | 1,000 |
| dos_señales | P1 | S2 | 1000 o más | 1.302 |  | 1,000 |
| dos_señales | P1 | S3 | 1 | 120.871 |  | apagada |
| dos_señales | P1 | S3 | 2 | 37.012 |  | apagada |
| dos_señales | P1 | S3 | 3–4 | 28.066 |  | apagada |
| dos_señales | P1 | S3 | 5–9 | 21.439 |  | apagada |
| dos_señales | P1 | S3 | 10–19 | 11.837 |  | apagada |
| dos_señales | P1 | S3 | 20–49 | 8.525 |  | 0,931 |
| dos_señales | P1 | S3 | 50–99 | 3.687 |  | 0,516 |
| dos_señales | P1 | S3 | 100–999 | 5.440 |  | 0,646 |
| dos_señales | P1 | S3 | 1000 o más | 1.302 |  | 0,165 |
| dos_señales | P1 | S4 | 1 | 120.871 |  | apagada |
| dos_señales | P1 | S4 | 2 | 37.012 |  | apagada |
| dos_señales | P1 | S4 | 3–4 | 28.066 |  | apagada |
| dos_señales | P1 | S4 | 5–9 | 21.439 |  | apagada |
| dos_señales | P1 | S4 | 10–19 | 11.837 |  | 0,929 |
| dos_señales | P1 | S4 | 20–49 | 8.525 |  | 0,913 |
| dos_señales | P1 | S4 | 50–99 | 3.687 |  | 0,851 |
| dos_señales | P1 | S4 | 100–999 | 5.440 |  | 0,557 |
| dos_señales | P1 | S4 | 1000 o más | 1.302 |  | 0,368 |
| dos_señales | P1 | S5 | todos | 120.871 |  | 2,000 |
| dos_señales | P2 | S1 | todos | 198.564 |  | 2,000 |
| dos_señales | P2 | S2 | 1 | 96.758 |  | 206,000 |
| dos_señales | P2 | S2 | 2 | 35.819 |  | 51,000 |
| dos_señales | P2 | S2 | 3–4 | 26.919 |  | 14,000 |
| dos_señales | P2 | S2 | 5–9 | 19.426 |  | 6,000 |
| dos_señales | P2 | S2 | 10–19 | 9.695 |  | 5,000 |
| dos_señales | P2 | S2 | 20–49 | 5.797 |  | 1,000 |
| dos_señales | P2 | S2 | 50–99 | 1.946 |  | 1,000 |
| dos_señales | P2 | S2 | 100–999 | 1.960 |  | 17,000 |
| dos_señales | P2 | S2 | 1000 o más | 2.204 | 100–999 a 1000 o más | 17,000 |
| dos_señales | P2 | S3 | 1 | 96.758 |  | apagada |
| dos_señales | P2 | S3 | 2 | 35.819 |  | apagada |
| dos_señales | P2 | S3 | 3–4 | 26.919 |  | apagada |
| dos_señales | P2 | S3 | 5–9 | 19.426 |  | apagada |
| dos_señales | P2 | S3 | 10–19 | 9.695 |  | apagada |
| dos_señales | P2 | S3 | 20–49 | 5.797 |  | apagada |
| dos_señales | P2 | S3 | 50–99 | 1.946 |  | apagada |
| dos_señales | P2 | S3 | 100–999 | 1.960 |  | apagada |
| dos_señales | P2 | S3 | 1000 o más | 2.204 | 100–999 a 1000 o más | apagada |
| dos_señales | P2 | S4 | 1 | 96.758 |  | apagada |
| dos_señales | P2 | S4 | 2 | 35.819 |  | apagada |
| dos_señales | P2 | S4 | 3–4 | 26.919 |  | apagada |
| dos_señales | P2 | S4 | 5–9 | 19.426 |  | apagada |
| dos_señales | P2 | S4 | 10–19 | 9.695 |  | apagada |
| dos_señales | P2 | S4 | 20–49 | 5.797 |  | apagada |
| dos_señales | P2 | S4 | 50–99 | 1.946 |  | 0,979 |
| dos_señales | P2 | S4 | 100–999 | 1.960 |  | 0,957 |
| dos_señales | P2 | S4 | 1000 o más | 2.204 | 100–999 a 1000 o más | 0,954 |
| dos_señales | P2 | S5 | todos | 96.758 |  | 3,000 |
| una_señal | P1 | S1 | todos | 238.179 |  | 6,000 |
| una_señal | P1 | S2 | 1 | 120.871 |  | 322,000 |
| una_señal | P1 | S2 | 2 | 37.012 |  | 31,000 |
| una_señal | P1 | S2 | 3–4 | 28.066 |  | 26,000 |
| una_señal | P1 | S2 | 5–9 | 21.439 |  | 34,000 |
| una_señal | P1 | S2 | 10–19 | 11.837 |  | 16,000 |
| una_señal | P1 | S2 | 20–49 | 8.525 |  | 3,000 |
| una_señal | P1 | S2 | 50–99 | 12.212 | 20–49 a 50–99 | 3,000 |
| una_señal | P1 | S2 | 100–999 | 5.440 |  | 4,000 |
| una_señal | P1 | S2 | 1000 o más | 6.742 | 100–999 a 1000 o más | 4,000 |
| una_señal | P1 | S3 | 1 | 120.871 |  | apagada |
| una_señal | P1 | S3 | 2 | 37.012 |  | apagada |
| una_señal | P1 | S3 | 3–4 | 28.066 |  | apagada |
| una_señal | P1 | S3 | 5–9 | 21.439 |  | apagada |
| una_señal | P1 | S3 | 10–19 | 11.837 |  | apagada |
| una_señal | P1 | S3 | 20–49 | 8.525 |  | apagada |
| una_señal | P1 | S3 | 50–99 | 12.212 | 20–49 a 50–99 | apagada |
| una_señal | P1 | S3 | 100–999 | 5.440 |  | 0,854 |
| una_señal | P1 | S3 | 1000 o más | 6.742 | 100–999 a 1000 o más | 0,854 |
| una_señal | P1 | S4 | 1 | 120.871 |  | apagada |
| una_señal | P1 | S4 | 2 | 37.012 |  | apagada |
| una_señal | P1 | S4 | 3–4 | 28.066 |  | apagada |
| una_señal | P1 | S4 | 5–9 | 21.439 |  | apagada |
| una_señal | P1 | S4 | 10–19 | 11.837 |  | apagada |
| una_señal | P1 | S4 | 20–49 | 8.525 |  | apagada |
| una_señal | P1 | S4 | 50–99 | 12.212 | 20–49 a 50–99 | apagada |
| una_señal | P1 | S4 | 100–999 | 5.440 |  | 0,921 |
| una_señal | P1 | S4 | 1000 o más | 6.742 | 100–999 a 1000 o más | 0,885 |
| una_señal | P1 | S5 | todos | 120.871 |  | 3,000 |
| una_señal | P2 | S1 | todos | 198.564 |  | 31,000 |
| una_señal | P2 | S2 | 1 | 96.758 |  | 396,000 |
| una_señal | P2 | S2 | 2 | 35.819 |  | 102,000 |
| una_señal | P2 | S2 | 3–4 | 26.919 |  | 51,000 |
| una_señal | P2 | S2 | 5–9 | 19.426 |  | 17,000 |
| una_señal | P2 | S2 | 10–19 | 9.695 |  | 25,000 |
| una_señal | P2 | S2 | 20–49 | 5.797 |  | 7,000 |
| una_señal | P2 | S2 | 50–99 | 7.743 | 20–49 a 50–99 | 5,000 |
| una_señal | P2 | S2 | 100–999 | 9.703 | 20–49 a 100–999 | 17,000 |
| una_señal | P2 | S2 | 1000 o más | 9.947 | 20–49 a 1000 o más | 17,000 |
| una_señal | P2 | S3 | 1 | 96.758 |  | apagada |
| una_señal | P2 | S3 | 2 | 35.819 |  | apagada |
| una_señal | P2 | S3 | 3–4 | 26.919 |  | apagada |
| una_señal | P2 | S3 | 5–9 | 19.426 |  | apagada |
| una_señal | P2 | S3 | 10–19 | 9.695 |  | apagada |
| una_señal | P2 | S3 | 20–49 | 5.797 |  | apagada |
| una_señal | P2 | S3 | 50–99 | 7.743 | 20–49 a 50–99 | apagada |
| una_señal | P2 | S3 | 100–999 | 9.703 | 20–49 a 100–999 | apagada |
| una_señal | P2 | S3 | 1000 o más | 9.947 | 20–49 a 1000 o más | apagada |
| una_señal | P2 | S4 | 1 | 96.758 |  | apagada |
| una_señal | P2 | S4 | 2 | 35.819 |  | apagada |
| una_señal | P2 | S4 | 3–4 | 26.919 |  | apagada |
| una_señal | P2 | S4 | 5–9 | 19.426 |  | apagada |
| una_señal | P2 | S4 | 10–19 | 9.695 |  | apagada |
| una_señal | P2 | S4 | 20–49 | 5.797 |  | apagada |
| una_señal | P2 | S4 | 50–99 | 7.743 | 20–49 a 50–99 | apagada |
| una_señal | P2 | S4 | 100–999 | 9.703 | 20–49 a 100–999 | apagada |
| una_señal | P2 | S4 | 1000 o más | 9.947 | 20–49 a 1000 o más | apagada |
| una_señal | P2 | S5 | todos | 96.758 |  | 4,000 |

E1: umbral 0,000, referencia 1.347.139 dependientes de G3 anteriores a 2024.

## Marcados por tipo y grupo de año

| Tipo | Creados | Paquetes | Marca directa | Marca propagada | Marcados |
|---|---|---|---|---|---|
| P1 (G3) | antes de 2024 | 238.179 | 445 | 174 | 0,26% |
| P1 (G3) | 2024 | 34.720 | 9.770 | 216 | 28,76% |
| P1 (G3) | 2025–26 | 22.170 | 48 | 27 | 0,34% |
| P2 | antes de 2024 | 198.564 | 228 | 50 | 0,14% |
| P2 | 2024 | 34.733 | 326 | 21 | 1,00% |
| P2 | 2025–26 | 140.058 | 495 | 3 | 0,36% |
| D | antes de 2024 | 1.347.139 | 466 | 235 | 0,05% |
| D | 2024 | 440.096 | 9.653 | 16.992 | 6,05% |
| D | 2025–26 | 481.962 | 77 | 28 | 0,02% |

Marca directa por camino: una_señal: 9.990, ambos: 984, dos_señales: 338.

## Sensibilidades (§10)

| Variante | Marca directa | Marca propagada | G3 marcados |
|---|---|---|---|
| two_signals_p99_only | 1.322 | 14.344 | 1.960 |
| any_signal_p99 | 22.159 | 97.098 | 18.314 |
| no_propagation | 11.312 | 0 | 10.263 |
| reference_before_2023 | 12.067 | 20.612 | 10.769 |
| single_path_s1_min3 | 11.312 | 17.566 | 10.680 |

Dependientes sin fecha de creación, fuera de S3: 0.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Grado de entrada = fan_in_clean en todo A | ok | 0 distintos |
| Leer los shards en orden inverso da el mismo grafo | ok |  |
| Cada umbral deja a lo más 1 − p de su referencia por encima | ok | 0 umbrales fallan |
