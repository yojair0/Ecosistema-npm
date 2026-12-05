# Extensión a G1, paso 2c: cuenta publicadora (_npmUser), cobertura

> Extensión a G1 (población con familias), decidida después de ver los resultados de G3. Mismo protocolo y mismos umbrales; no cambia ninguna decisión de v1.

Mismo método que la etapa 3c (versión del snapshot, mismos parámetros); solo los paquetes que 3c no descargó: los P2 y los dependientes de G1 fuera de G1. Este reporte es ciego: no dice cuántas cuentas publican en ráfaga. Eso se informa en el paso 3.

| Grupo | Creados | Paquetes | Descargados | Con publicador | Cobertura |
|---|---|---|---|---|---|
| p2 | todos | 187.694 | 187.694 | 187.158 | 99,7% |
| p2 | antes de 2024 | 90.499 | 90.499 | 90.415 | 99,9% |
| dependientes_g1 | todos | 196.418 | 196.418 | 195.725 | 99,6% |
| dependientes_g1 | antes de 2024 | 79.893 | 79.893 | 79.769 | 99,8% |

Completo: sí.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Una fila por paquete procesado, sin repetidos | ok | 384.112 filas |
| Ninguno de la lista estaba ya en 3c de v1 | ok |  |
| Ninguna columna guarda emails | ok |  |
| Los estados suman lo procesado | ok |  |
| Todos los procesados son de la lista | ok |  |
