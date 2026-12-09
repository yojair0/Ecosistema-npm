# Revisión del 05: dependientes de su familia en `fan_in_internal` que no están en `fan_in`

**Revisión del 05 de la compañera (solo lectura, como dato para ella).** No modifica nada suyo, no corre sus scripts y no cambia sus tramos, su población ni su muestra. Cortes finales leídos de `Ecosistema-npm-revision` (commit 8d2c652).

## Causa, en el código

- **`fan_in` sale del 03** (`03_build_dependency_graph.py`). Para cada nombre en minúsculas guarda las dependencias del **último** registro sin error y sin `sin_version` (`deps_de[nombre] = ...`, línea 65; los errores se saltan en 55-57 y `sin_version` en 61-63), y cuenta cada dependencia cuyo destino es un nodo (líneas 82-88). El 05 le resta las autodependencias que cuenta él (líneas 786-789).
- **`fan_in_internal` sale del 05** (`load_dependency_check`, líneas 298-325). Salta los registros con error (302-303) y sin dependencias (304-306), y para cada nombre en minúsculas usa el **primero** con dependencias (`seen`, 307-310). Cuenta las de su mismo scope cuyo destino está en su universo (320-325).
- `fan_in_external = (fan_in − fan_in_internal).clip(lower=0)` (líneas 793-794).
- Cuando dos registros tienen el mismo nombre en minúsculas (por ejemplo `@beisen/Transfer` y `@beisen/transfer`) y sus dependencias difieren, el 03 usa uno y el 05 el otro. Esos nombres quedan fuera de A por el criterio de nombre único (líneas 173-175), pero sus dependencias siguen contando en el Fan-In de otros.

Reproducción: con las dos reglas, este script da exactamente su `fan_in` y su `fan_in_internal` en los 4.080.297 paquetes de `population_with_families` (ver verificaciones). En pasada2 hay 787 nombres en minúsculas con más de un registro sin error.

## Cuántos paquetes

- **sobra:** `fan_in_internal` cuenta dependientes de su familia que no están en su `fan_in` (lo que se preguntó). Su `fan_in_external` queda por debajo.
- **falta (dato):** al revés, `fan_in` cuenta dependientes de su familia que `fan_in_internal` no cuenta. Su `fan_in_external` queda por encima.

| Grupo | Paquetes en A | En su población (> 0) | En su población (= 0) | En su muestra | En su muestra sin Fan-In | Dependientes de diferencia |
|---|---|---|---|---|---|---|
| sobra | 1 | 1 | 0 | 0 | 0 | 2 |
| falta | 0 | 0 | 0 | 0 | 0 | 0 |

## Si se corrigiera

Externo corregido = `fan_in` − dependientes de su familia que están en `fan_in`. Tramos con sus cortes finales (1, 4, 19, 70, 207, 502); tramo 0 = `fan_in_external` = 0.

| Grupo | Cambio del externo (suma) | Mediana | Mínimo a máximo | Cambian de tramo | De 0 a > 0 | De > 0 a 0 | Suben | Bajan |
|---|---|---|---|---|---|---|---|---|
| sobra | 2 | 2,0 | 2 a 2 | 0 | 0 | 0 | 0 | 0 |
| falta | 0 | — | 0 a 0 | 0 | 0 | 0 | 0 | 0 |

- **`fan_in_external` negativo:** su 05 lo recorta en 0. Antes del recorte, `fan_in − fan_in_internal` es negativo en **0** paquetes; con la corrección, en 0.
- Paquetes con autodependencias contadas distinto por el 03 y el 05: 0.

## Los 10 con más dependientes de sobra

| Paquete | fan_in | fan_in_internal | fan_in_external | Sobra | Externo corregido | Tramo → corregido |
|---|---|---|---|---|---|---|
| @beisen/beisen-scroll-bar | 72 | 5 | 67 | 2 | 69 | 3 → 3 |

La lista completa está en `paquetes.csv`.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| La regla del 03 reproduce su fan_in en todo population_with_families | ok | 0 distintos de 4.080.297 |
| La regla del 05 reproduce su fan_in_internal en todo population_with_families | ok | 0 distintos |
| fan_in_internal − sobra + falta = dependientes de su familia que están en fan_in | ok |  |
| Paquetes con sobra o falta = filas de paquetes.csv | ok |  |
