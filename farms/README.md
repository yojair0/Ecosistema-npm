# farms: granjas de dependencias, autoconsumo y autor

Estudio de si parte de G3 (paquetes sin familia con Fan-In limpio) son granjas de dependencias,
y análisis exploratorios de cuánto del Fan-In viene del propio autor o de la familia.
El protocolo v1 (PROTOCOLO.md y config.toml) está congelado por su huella en protocol_hash.txt:
no se editan. Todas las salidas van a data/exploration/farms/ o data/exploration/fanin_explain/.

Antes de empezar se necesitan, sin versionar: data/pasada2/, data/04_profile/,
data/07_inclusion_packages/, data/fanin_population/ (07_fanin_population.py del commit 3e35e2c: ver abajo),
data/exploration/fanin_clean/fanin_clean.parquet (archive/exploration/check_fanin_clean.py)
y data/presentation/fanin_cutoff_curve/curvas.csv (presentation/fanin_cutoff_curve.py).

Orden de las etapas (protocolo v1):
  00_freeze_protocol.py   congela el protocolo (ya corrido; no se vuelve a correr)
  01_inventory.py         inventario de los datos                          -> 01_inventory/
  02_signals.py           señales, umbrales y regla; escribe thresholds.toml -> 02_signals/
  03a_tea_census.py       censo de tea.yaml (descarga larga)               -> 03a_tea/
  03b_mal_osv.py          MAL-ID de OSV                                    -> 03b_osv/
  03c_npm_user.py         cuenta que publicó cada versión (descarga larga) -> 03c_npm_user/
  04_validation.py        validación contra la evidencia y decisión D1/D2  -> 04_validation/
  05_fanin_recount.py     Fan-In sin los marcados (informativo)            -> 05_fanin/
  06_impact.py            impacto, H3 y H4 (informativo)                   -> 06_impact/
  run_all.py              corre 01, 02, 03b, 04, 05 y 06 (nunca las descargas)

Extensión a G1 (con familias): g1_1_inventory.py, g1_2a_tea_p2.py y g1_2c_npm_user.py
-> data/exploration/farms/g1_extension/. Módulo común: g1_common.py.

Exploratorios (fuera del protocolo; no cambian ninguna decisión):
  x1_s1_accounts.py            cuentas de la red S1          -> data/exploration/farms/x1_s1_accounts/
  x2_excess_2024.py            exceso de 2024                -> data/exploration/farms/x2_excess_2024/
  x3_same_author_fanin.py      Fan-In del mismo autor (G3)   -> data/exploration/fanin_explain/
  x3f_family_author_fanin.py   familia, autor y otros (G1)   -> data/exploration/fanin_explain/x3_familias/
  x4_author_fanin.py           el Fan-In según la cuenta     -> data/exploration/fanin_explain/x4_autor/
  x5_author_confirmation.py    confirmación de x4 (--bloque B, A2, C, A1)
                                                             -> data/exploration/fanin_explain/x5_autor_confirmacion/
x5 tiene sus lecturas congeladas en lecturas_fijadas.md; si el texto cambia, no corre.

Pruebas, con datos armados: python -m unittest discover -s farms/tests -v
Los nombres reales de cuentas quedan solo en cuentas_internas.csv, que no se versiona.
Los run_metadata.json tampoco se versionan, porque guardan rutas del PC; cada reporte.md trae su
tabla de verificaciones.

## data/fanin_population/fanin_population.parquet

farms/, strata_relations/strata_relations.py (v1) y cuts/checks/check_fanin_cluster.py usan el archivo
que escribe 07_fanin_population.py en el commit 3e35e2c: los paquetes de A con Fan-In del registro > 0
(680.373 filas, sha256 573192928ad8…). El 07 de main (desde 8d2c652) escribe en la misma ruta otra población (Fan-In externo
> 0, 402.326 filas); si los scripts la encuentran, se detienen con código 2 sin calcular ni escribir nada.
Para generar el archivo correcto sin tocar esta copia, con el 07 de 3e35e2c en un worktree aparte:

    git worktree add --detach ../npm-07-3e35e2c 3e35e2c
    # copiar a ../npm-07-3e35e2c/data/07_inclusion_packages/ sus dos entradas, que no se versionan:
    #   data/07_inclusion_packages/population_with_families.parquet
    #   data/07_inclusion_packages/population_without_families.parquet
    python ../npm-07-3e35e2c/07_fanin_population.py    # escribe en ../npm-07-3e35e2c/data/fanin_population/
    # copiar fanin_population.parquet de esa carpeta a data/fanin_population/ y comprobar el sha256
    git worktree remove --force ../npm-07-3e35e2c

El 07 no modifica ningún archivo versionado del worktree: solo lee esas dos entradas y escribe en su
propia carpeta data/fanin_population/.
