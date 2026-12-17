# Extensión a G1, paso 1: inventario

> Extensión a G1 (población con familias), decidida después de ver los resultados de G3. Mismo protocolo y mismos umbrales; no cambia ninguna decisión de v1.

Solo lectura: no descarga nada ni modifica archivos de v1. La evidencia se informa como cobertura (cuántos paquetes tienen cada evidencia observada), no como cuántos tienen evidencia: eso es el paso 3.

## Poblaciones

| Grupo | Paquetes |
|---|---|
| G1 limpio (P1 + P2) | 668.424 |
| P1 = G3 limpio | 295.069 |
| P2 = de familia con dependientes | 373.355 |
| Dependientes de G1 (cualquier paquete de A con una dependencia en G1) | 2.565.659 |
| Dependientes de G1 fuera de G1 | 2.084.432 |
| … ya descargados en 3c (son dependientes de G3) | 1.888.014 |

## Qué existe de v1 y si sirve para G1

| Pieza | ¿Sirve? | Detalle |
|---|---|---|
| Etapa 2: marcas (signals.parquet) | sí, tal cual | marcas de todo A; P2 con sus propios umbrales (referencia P2 anterior a 2024). P2 marcados: 1.123 (antes de 2024: 278, 2024: 347, 2025–26: 498) |
| Etapa 4: tablas de P2 | no, no son interpretables | tea.yaml observable en 0 de 373.355 P2; cuenta en ráfaga observable en 184.974, con el umbral de los dependientes; 'cualquiera' trata como observables a los 373.355, así que los P2 sin datos cuentan como 'sin evidencia' |
| Etapa 5: fanin_farmfree.parquet | sí, tal cual | Fan-In sin marcados de 668.424 de 668.424 paquetes de G1 |
| Etapa 6: impacto | en parte | están las correlaciones y curvas de G1 con y sin marcados (g1_con_regla, g1_sin_regla); faltan por año, r(2024) y su límite, r(9), tramos, retención y sensibilidades |
| cuts/checks/check_fanin_cluster.py | sí, con un envoltorio | acepta --population g1 y --value; escribe en una carpeta fija, usa el Fan-In del registro y no deja run_metadata.json |

## Cobertura de la evidencia

MAL-ID cruzó todo A por nombre en 3b, así que cubre todo. tea.yaml no se busca en los dependientes, como en v1.

| Evidencia | Tipo | Creados | Paquetes | En la lista | Observables | Faltan |
|---|---|---|---|---|---|---|
| tea.yaml | P1 (G3) | todos | 295.069 | 295.069 | 294.897 | 0 |
| tea.yaml | P1 (G3) | antes de 2024 | 238.179 | 238.179 | 238.110 | 0 |
| tea.yaml | P1 (G3) | 2024 | 34.720 | 34.720 | 34.692 | 0 |
| tea.yaml | P1 (G3) | 2025–26 | 22.170 | 22.170 | 22.095 | 0 |
| tea.yaml | P2 | todos | 373.355 | 0 | 0 | 373.355 |
| tea.yaml | P2 | antes de 2024 | 198.564 | 0 | 0 | 198.564 |
| tea.yaml | P2 | 2024 | 34.733 | 0 | 0 | 34.733 |
| tea.yaml | P2 | 2025–26 | 140.058 | 0 | 0 | 140.058 |
| tea.yaml | Dependientes de G1 fuera de G1 | todos | 2.084.432 | no aplica (como en v1) |  |  |
| tea.yaml | Dependientes de G1 fuera de G1 | antes de 2024 | 1.165.130 | no aplica (como en v1) |  |  |
| tea.yaml | Dependientes de G1 fuera de G1 | 2024 | 417.796 | no aplica (como en v1) |  |  |
| tea.yaml | Dependientes de G1 fuera de G1 | 2025–26 | 501.506 | no aplica (como en v1) |  |  |
| MAL-ID | P1 (G3) | todos | 295.069 | 295.069 | 295.069 | 0 |
| MAL-ID | P1 (G3) | antes de 2024 | 238.179 | 238.179 | 238.179 | 0 |
| MAL-ID | P1 (G3) | 2024 | 34.720 | 34.720 | 34.720 | 0 |
| MAL-ID | P1 (G3) | 2025–26 | 22.170 | 22.170 | 22.170 | 0 |
| MAL-ID | P2 | todos | 373.355 | 373.355 | 373.355 | 0 |
| MAL-ID | P2 | antes de 2024 | 198.564 | 198.564 | 198.564 | 0 |
| MAL-ID | P2 | 2024 | 34.733 | 34.733 | 34.733 | 0 |
| MAL-ID | P2 | 2025–26 | 140.058 | 140.058 | 140.058 | 0 |
| MAL-ID | Dependientes de G1 fuera de G1 | todos | 2.084.432 | 2.084.432 | 2.084.432 | 0 |
| MAL-ID | Dependientes de G1 fuera de G1 | antes de 2024 | 1.165.130 | 1.165.130 | 1.165.130 | 0 |
| MAL-ID | Dependientes de G1 fuera de G1 | 2024 | 417.796 | 417.796 | 417.796 | 0 |
| MAL-ID | Dependientes de G1 fuera de G1 | 2025–26 | 501.506 | 501.506 | 501.506 | 0 |
| _npmUser | P1 (G3) | todos | 295.069 | 295.069 | 293.745 | 0 |
| _npmUser | P1 (G3) | antes de 2024 | 238.179 | 238.179 | 236.961 | 0 |
| _npmUser | P1 (G3) | 2024 | 34.720 | 34.720 | 34.692 | 0 |
| _npmUser | P1 (G3) | 2025–26 | 22.170 | 22.170 | 22.092 | 0 |
| _npmUser | P2 | todos | 373.355 | 185.661 | 184.974 | 187.694 |
| _npmUser | P2 | antes de 2024 | 198.564 | 108.065 | 107.905 | 90.499 |
| _npmUser | P2 | 2024 | 34.733 | 17.657 | 17.611 | 17.076 |
| _npmUser | P2 | 2025–26 | 140.058 | 59.939 | 59.458 | 80.119 |
| _npmUser | Dependientes de G1 fuera de G1 | todos | 2.084.432 | 1.888.014 | 1.881.842 | 196.418 |
| _npmUser | Dependientes de G1 fuera de G1 | antes de 2024 | 1.165.130 | 1.085.237 | 1.081.691 | 79.893 |
| _npmUser | Dependientes de G1 fuera de G1 | 2024 | 417.796 | 393.113 | 392.708 | 24.683 |
| _npmUser | Dependientes de G1 fuera de G1 | 2025–26 | 501.506 | 409.664 | 407.443 | 91.842 |

## Lo que falta descargar (paso 2)

| Descarga | Paquetes | Sin tamaño | Descomprimido (GB) | Antes de 2024 | 2024 | 2025–26 |
|---|---|---|---|---|---|---|
| 2a tea.yaml: P2, pase principal | 371.938 | 5.992 | 303,7 | 197.865 | 34.599 | 139.474 |
| 2a tea.yaml: P2, pase final (más de 50 MB) | 1.417 | 0 | 167,1 | 699 | 134 | 584 |
| 2c _npmUser: P2 que faltan | 187.694 | — | — | 90.499 | 17.076 | 80.119 |
| 2c _npmUser: dependientes de G1 que faltan | 196.418 | — | — | 79.893 | 24.683 | 91.842 |

2a lee los tarballs en streaming y no guarda ninguno; el tamaño descomprimido no es lo que se transfiere (en 3a se transfirió cerca de un tercio).

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| thresholds.toml es el que escribió la etapa 2 (huellas, nivel elegido y cada umbral igual a señales.csv) | ok | 348 umbrales; sha256 79fb4de42b4b… |
| Grado de entrada del grafo = Fan-In limpio de la etapa 2, en todo A | ok | 0 distintos |
| P1 de la etapa 2 = G3 limpio | ok | 295.069 y 295.069 |
| P2 de la etapa 2 = paquetes de familia con Fan-In limpio ≥ 1 | ok | 373.355 y 373.355 |
| Los dependientes de G3 (is_d de v1) son parte de los dependientes de G1 | ok |  |
| tea.yaml de v1 cubre exactamente G3 | ok |  |
| La lista de 3c es exactamente G3 más sus dependientes fuera de G3 | ok | 2.368.744 en 3c; 2.368.744 esperados |
| Cobertura: en la lista + faltan = paquetes, en cada fila | ok |  |
| 2a cubre todo P2 (pase principal + pase final) | ok |  |
| fanin_farmfree.parquet (etapa 5) cubre todo G1, con el mismo Fan-In limpio | ok | 668.424 de 668.424 |
| La etapa 6 tiene las curvas de G1 con y sin marcados | ok | g1_con_regla, g1_sin_regla |
