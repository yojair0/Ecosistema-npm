# Etapa 3b: paquetes maliciosos de la OpenSSF (MAL-ID)

Fuente: `https://osv-vulnerabilities.storage.googleapis.com/npm/all.zip`. SHA-256 del zip: `23206e66892f89ba4cb9721535026b88e7a18b1ae34a842cd1ff77e3355c9db3`. ETag "ebd59b339388daf8670f1c31bb074179", Last-Modified Sat, 14 Nov 2026 20:48:01 GMT.

| Medida | Valor |
|---|---|
| Entradas en el zip | 232.472 |
| Entradas MAL-* | 224.329 |
| MAL retiradas (fuera) | 338 |
| Paquetes de otro ecosistema (fuera) | 0 |
| Paquetes de A con al menos un MAL-ID | 49.696 |
| De ellos, con la versión del snapshot afectada | 47.051 |

Este cruce es evidencia de validación: no entra a la regla.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| El volcado tiene entradas MAL-* | ok | 224.329 entradas MAL |
| Solo se cruzan entradas npm no retiradas | ok | 338 retiradas y 0 de otro ecosistema fuera |
