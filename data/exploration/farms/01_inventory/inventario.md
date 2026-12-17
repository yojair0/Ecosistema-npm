# Etapa 1: inventario de datos

Protocolo `fd1e56913f1b…`, configuración `b41ef08b4bb6…`. Raíz de datos: la raíz del repositorio.

## Archivos parquet

| Archivo | Filas | Columnas |
|---|---|---|
| data/07_inclusion_packages/inclusion_flags.parquet | 4.395.451 | 23 |
| data/07_inclusion_packages/population_with_families.parquet | 4.080.297 | 28 |
| data/fanin_population/fanin_population.parquet | 680.373 | 25 |
| data/exploration/fanin_clean/fanin_clean.parquet | 680.373 | 4 |

Las columnas de cada archivo están en `inventario.csv`.

## Poblaciones

| Población | Paquetes | Esperado |
|---|---|---|
| A | 4.080.297 | 4.080.297 |
| fanin_population | 680.373 | 680.373 |
| g1_clean | 668.424 | 668.424 |
| g3_clean | 295.069 | 295.069 |
| g3_reference | 238.179 | 238.179 |

## pasada2

| Tipo de registro | Registros |
|---|---|
| con_dependencias | 4.394.970 |
| error | 9.487 |
| sin_version | 1.280 |

89 shards. Nombres repetidos en minúsculas: 785, de ellos en A: 0.

## 04_profile

90 shards. Campos: `created`, `deprecated`, `file_count`, `has_github`, `keywords`, `latest`, `modified`, `n_keywords`, `n_maintainers`, `n_opt`, `n_peer`, `n_versions`, `name`, `opt`, `peer`, `unpacked`.

## Qué permiten los datos

| Dato | Existe | Nota |
|---|---|---|
| Nombres de mantenedores o publicador | no | El perfil solo trae `n_maintainers` (un conteo). |
| Muestra con nombres de cuentas (`data/audit_sample.jsonl`) | sí | Muestra al azar de 10.000: no sirve para un censo. |
| Fecha de cada versión | no | Solo `created` y `modified` del paquete. |
| Descargas (`data/downloads/`) | no | La señal Fan-In frente a descargas queda pendiente. |
| Versión vigente y tarball | sí | `latest_p2` y `tarball` en fanin_population. |
| Perfil antiguo (`data/profile/`) | sí | No se usa. |
| Aristas (`data/aristas.jsonl`) | sí | Primera línea: `{"src": "--123hoodmane-pyodide", "dst": "base-64", "type": "prod"}`. No se usa. |

Espacio libre en disco: 133,5 GB.

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Conteo A = 4.080.297 | ok | obtenido 4.080.297 |
| Conteo fanin_population = 680.373 | ok | obtenido 680.373 |
| Conteo g1_clean = 668.424 | ok | obtenido 668.424 |
| Conteo g3_clean = 295.069 | ok | obtenido 295.069 |
| Conteo g3_reference = 238.179 | ok | obtenido 238.179 |
| fanin_population tiene los paquetes de A con fan_in > 0 | ok | 680.373 en inclusion_flags, 680.373 en fanin_population |
| fanin_clean tiene los mismos nombres que fanin_population | ok | 680.373 filas |
| Todo G3 limpio tiene tarball | ok | 0 sin tarball |
| Ningún nombre de A se repite en pasada2 | ok | 0 repetidos en A (785 en todo pasada2) |
| Cada paquete de A tiene exactamente un registro en 04_profile | ok | 0 sin registro, 0 con más de uno |
| Las fechas de creación, en segundos, caen entre 2009 y el snapshot | ok | 0 fuera de rango |
| created_date del parquet = fecha de `created` en 04_profile, en todo A | ok | 0 distintos |
