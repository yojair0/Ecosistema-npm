# Etapa 3a: censo de tea.yaml (cobertura)

Este reporte es ciego: dice cuántos paquetes se pudieron revisar, no cuántos tienen tea.yaml. Eso se informa en la etapa 4.

| Pase | Estado | Paquetes |
|---|---|---|
| final | not_found | 1 |
| final | ok | 1.205 |
| main | corrupt | 1 |
| main | not_found | 170 |
| main | ok | 293.692 |

Pase principal completo: sí. Pase final completo: sí.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Una fila por paquete de G3 | ok | 295.069 filas para 295.069 paquetes |
| Los estados suman el total | ok |  |
| Los paquetes de más de 50 MB se procesaron en el pase final | ok | 1.206 en el pase final |
