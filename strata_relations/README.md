# strata_relations: relaciones por tramo y caracterización de las muestras de JTMetrics

Usa los tramos oficiales ("6 tramos, con pico", cortes 1, 4, 13, 50, 164 y 454) y las muestras
de JTMetrics, leídos de una copia de solo lectura de la rama principal
(--entrada-companera <carpeta>). Necesita antes las salidas de farms (x3, x3 con familias,
02_signals, 03b, 03c y 2c).

  strata_relations.py --entrada-companera <carpeta>
      relaciones por tramo con el Fan-In limpio y sus columnas de alineación
      -> data/strata_relations/
  sample_zero_npm_user.py --entrada-companera <carpeta>
      cuenta de los paquetes de la muestra sin Fan-In que faltaban (descarga corta)
      -> data/strata_sample_use/npm_user_zero/
  sample_use_author.py --etapa y1 --entrada-companera <carpeta>
      diagnóstico, sin comparar grupos
      -> data/strata_sample_use/y1_diagnostico/
  sample_use_author.py --etapa congelar --entrada-companera <carpeta>
      congela las lecturas
      -> data/strata_sample_use/lecturas_fijadas.md
  sample_use_author.py --etapa y2 --entrada-companera <carpeta>
      comparaciones con las lecturas congeladas
      -> data/strata_sample_use/

strata_relations.py (v1) lee además data/fanin_population/fanin_population.parquet del 07 del commit
3e35e2c, y se detiene si encuentra otro: ver esa sección en farms/README.md.

Las carpetas de la muestra se buscan primero con su nombre nuevo (data/sample_jtmetrics) y
después con el anterior (data/strata_jtmetrics_sample).
Pruebas, con datos armados: python -m unittest discover -s strata_relations/tests -v
