# Extensión a G1, paso 2a: censo de tea.yaml en P2

> Extensión a G1 (población con familias), decidida después de ver los resultados de G3. Mismo protocolo y mismos umbrales; no cambia ninguna decisión de v1.

Mismo método que la etapa 3a: este paso ejecuta el código de `farms/03a_tea_census.py` sin modificarlo, con la lista de P2 (373.355 paquetes: 371.938 en el pase principal y 1.417 en el pase final). Los textos "G3" del log, de `reporte.md` y de `run_metadata.json` vienen de 3a y se refieren a esta lista.

Este reporte es ciego: dice cuántos paquetes se pudieron revisar, no cuántos tienen tea.yaml. Eso se informa en el paso 3.

Estado: **ok**.

| Pase | Estado | Paquetes |
|---|---|---|
| final | not_found | 2 |
| final | ok | 1.415 |
| main | not_found | 1.276 |
| main | ok | 370.662 |
