# Protocolo: granjas de dependencias en la población de estudio

- **Versión:** 1.0
- **Fecha:** 14-11-2026
- **Estado:** congelado por su huella SHA-256 en `farms/protocol_hash.txt` (§2, principio 2). El commit se hace junto con los resultados validados.
- **Parámetros:** están en `farms/config.toml`. Los valores de este documento y los de `config.toml` deben coincidir, y las pruebas lo verifican.
- **Umbrales calculados:** quedan en `farms/thresholds.toml`, que la etapa 2 escribe una sola vez.

## 0. Datos, poblaciones y conocimiento previo

### Datos
- **Copia del registro de npm:** snapshot del 18-09-2026.
- **Población A:** 4.080.297 paquetes que cumplen los criterios de inclusión (`05_inclusion_population.py`).
- **Fan-In limpio (`fan_in_clean`):** dependientes de producción que están en A. Se cuenta en minúsculas y sin autodependencias (`archive/exploration/check_fanin_clean.py`).
- **G3 limpio:** paquetes sin familia (`scope_size` < 2) con `fan_in_clean` ≥ 1. Son 295.069 y es la población principal.
- **G1 limpio:** todos los paquetes con `fan_in_clean` ≥ 1. Son 668.424 y es la población secundaria.
- **Cohorte de referencia de G3:** los paquetes de G3 limpio creados antes de 2024. Son 238.179.

### Lo que se sabía antes de fijar este protocolo
Se declara para que nadie lo confunda con resultados.

- **Paquetes de G3 limpio por año de creación:**
  - 2023: 12.583;
  - 2024: 34.720;
  - 2025: 10.187.
  - La razón entre 2024 y el promedio geométrico de 2023 y 2025 es 3,067.
- **Días de 2024 con más paquetes creados en G3:** 7, 8 y 9 de marzo.
- **Red de Fan-In 9 dentro de G3** (`cuts/checks/check_fanin_cluster.py`):
  - unos 5.000 paquetes;
  - dos de cada tres son de 2024 y tienen una sola versión;
  - el 63% está en ciclos, contra menos del 1% de sus vecinos;
  - la mayoría declara unas 18 dependencias.
- **Spam del protocolo Tea:** está documentado por Phylum, Socket, Sonatype y Amazon Inspector.
  - Según Socket, el 8 de abril y el 8 y 9 de julio de 2024 son los días con más versiones publicadas en todo npm.
- **Verificación de la URL de descarga:** se revisaron 5 tarballs. Uno de ellos era un miembro de la red de Fan-In 9 que está en un ciclo (`analsorhost-simple-bs-aaron-jakubowski`), y **no tiene tea.yaml**.
  - Es un solo caso, pero sugiere que esa red podría no ser Tea. Por eso la regla se construye con estructura y no con tea.yaml.

- **Tablas de razones de G3 limpio, sin regla:** se calcularon los conteos por año de creación y por Fan-In limpio, y con ellas se fijaron los límites de H3 y H4 (§1).
  - **Observación:** las razones de Fan-In 16 (1,133) y 20 (1,200) están sobre el ruido de conteo esperado.
    - Ese ruido, suponiendo conteos de Poisson, es de unos 3,7% y 4,5%.
    - Las dos razones quedan unas 4 a 5 desviaciones sobre las razones vecinas, que rondan 0,96.
    - No cambia la regla. Queda para revisar después.

Antes de fijar este protocolo no se calculó ninguna señal ni se miró evidencia de otros paquetes.

---

## 1. Pregunta e hipótesis
- **H1.** Parte de G3, concentrada en 2024, pertenece a granjas de dependencias: grupos cuyo Fan-In viene de dependientes artificiales.
- **H2 (validación).** Entre los paquetes de G3 creados en 2024 o después, la evidencia independiente es al menos 5 veces más frecuente en los marcados que en los no marcados. La evidencia es tea.yaml, MAL-ID o una cuenta publicadora en ráfaga.
- **H3 (predicción).** Con la regla, r(2024) = n(2024) / √(n(2023)·n(2025)) queda en o bajo el límite L3 = 1,156.
  - n(t) cuenta los paquetes de la población tras la regla (§7) creados en el año t.
- **H4 (predicción secundaria).** Con la regla, r(9) = n(9) / √(n(8)·n(10)) queda en o bajo el límite L4 = 1,010.
  - n(k) cuenta los paquetes de la población tras la regla con `fan_in_farmfree` = k.

### Límites de H3 y H4

**H3.**
- L3 es la mayor razón r(t) = n(t) / √(n(t−1)·n(t+1)) de G3 limpio, sin regla, entre los años de referencia.
- **Años de referencia:**
  - t ≤ 2022;
  - n(t−1), n(t) y n(t+1) de al menos 1.000 paquetes cada uno, para que el ruido de conteo quede cerca del 3%;
  - se excluyen 2023 y 2025, porque sus vecinos incluyen 2024.
- Resultado: k = 11 años (2012 a 2022) y L3 = 1,156 (2021). Sin regla, r(2024) = 3,067.
- Si los años son comparables, la probabilidad de que un año normal supere ese máximo es 1/(k+1) = 1/12 ≈ 8,3%.
- **El valor de 1.000 no decide el resultado.** L3 vale 1,156 con cualquier mínimo de conteo entre 79 y 15.074:
  - con 78 o menos entra 2011, cuya razón usa 2010 (78 paquetes) y vale 3,712;
  - con más de 15.074 sale 2021.
- **Sensibilidad, extrapolando solo con años anteriores:**
  - El 2024 esperado es n(2023)² / n(2022), porque 2025 tiene menos paquetes usados, en parte por ser más nuevo.
  - La razón es r_b(t) = n(t)·n(t−2) / n(t−1)².
  - Su límite es el máximo de r_b en los años de referencia: t ≤ 2023 (la fórmula no toca 2024), con n(t−2), n(t−1) y n(t) de al menos 1.000 cada uno.
  - Resultado: k = 11 años (2013 a 2023) y límite 1,181 (2021). Sin regla, r_b(2024) = 3,306.
  - Ese límite vale 1,181 con cualquier mínimo hasta 18.429.

**H4.**
- L4 es la mayor razón r(k) = n(k) / √(n(k−1)·n(k+1)) de Fan-In limpio en G3, sin regla, para k de 5 a 20, sin 8, 9 ni 10, y con n(k−1), n(k) y n(k+1) de al menos 1.000 paquetes cada uno.
- Resultado: k = 8 valores (5, 6, 7 y 11 a 15) y L4 = 1,010 (Fan-In 13). Sin regla, r(9) = 2,629.
- La probabilidad de que un valor normal supere ese máximo es 1/(k+1) = 1/9 ≈ 11,1%.
- **Aquí el límite sí depende del mínimo:**
  - 1,010 con mínimos de 930 a 1.222;
  - 1,133 con 929 o menos, porque entra el Fan-In 16 (n(17) = 929);
  - 1,200 con 575 o menos, porque entra el 20 (n(21) = 575);
  - 1,007 con más de 1.222, porque sale el 13.
- **Sensibilidad:** el límite con mínimo 500 es 1,200, con k = 13 y 1/14 ≈ 7,1%. r(9) tras la regla se informa contra los dos límites, 1,010 y 1,200.
- **Advertencia:** las razones vecinas comparten conteos, y en una distribución que decrece suave r(k) queda algo bajo 1. Por eso la intercambiabilidad, y con ella 1/(k+1), es aproximada. Lo mismo vale, en menor grado, para los años.

**H3 y H4, reglas comunes.**
- Los límites quedan fijos con los conteos sin regla y están en `config.toml`.
- La etapa 6 los recalcula y verifica que coincidan, junto con los rangos de mínimos declarados arriba.
- Además informa, solo como dato, los límites recalculados con los conteos tras la regla.
- Si ningún valor de referencia cumple el mínimo (k = 0), la hipótesis se informa como no evaluable.

## 2. Principios
1. **Censo.** Cada señal se calcula para todos los paquetes de su tipo. No hay muestras al azar.
2. **Protocolo congelado por huella.** Este documento y `config.toml` quedan congelados por su huella SHA-256, guardada en `farms/protocol_hash.txt` antes de la etapa 2.
   - La huella se calcula sobre el contenido con los finales de línea normalizados a LF. Git en este equipo tiene `core.autocrlf = true`, y al hacer checkout cambiaría LF por CRLF.
   - Cada etapa verifica la huella al iniciar, se niega a correr si no coincide, y la guarda en su `run_metadata.json`.
   - El commit se hace junto con los resultados validados.
3. **Umbrales.** El umbral sale de la cohorte de referencia del mismo tipo de paquete, creada antes de 2024.
   - Se usa el P99 para el camino de dos señales y el P99,9 para el camino de una señal; en el nivel 0 de §6 bis son esos.
   - Un paquete queda marcado solo si supera estrictamente el umbral.
   - Los umbrales se calculan una vez, se guardan en `farms/thresholds.toml` y quedan congelados.
4. **La evidencia solo valida.** tea.yaml, MAL-ID y `_npmUser` nunca entran a la regla.
5. **Determinismo.** Todo se ordena por nombre, los hashes son blake2b (nunca `hash()` de Python), los resultados no dependen del orden ni de la concurrencia, y las semillas son fijas.

## 3. Grafo y tipos de paquete
- **Grafo:** los nodos son los paquetes de A, y las aristas son las dependencias de producción de `data/pasada2/`.
  - Las reglas son las de `check_fanin_clean.py`: nombres en minúsculas, sin registros con `error` o `sin_version`, sin autodependencias, y solo con origen y destino en A.
  - Así, el grado de entrada es `fan_in_clean`.
- **Tipos y sus cohortes de referencia** (en todos los casos, creados antes de 2024):

| Tipo | Quiénes son | Cohorte de referencia |
|---|---|---|
| P1 | Con dependientes y sin familia: G3 limpio | G3 limpio |
| P2 | Con dependientes y de familia: G1 limpio con `scope_size` ≥ 2 | P2 |
| D | Dependientes | Dependientes de G3 |

- El tipo P2 sirve para marcar a los paquetes de familia como dependientes sin aplicarles los umbrales de G3, porque en los monorepos los ciclos y los conjuntos idénticos son normales.

## 4. Señales de estructura, paso 1 (tipos P1 y P2)

Sea f = `fan_in_clean`. Los tramos de Fan-In, para los umbrales por tramo, son 1, 2, 3–4, 5–9, 10–19, 20–49, 50–99, 100–999 y 1000 o más.

**Umbral de percentil p.** Es el menor valor observado v tal que a lo más una fracción 1 − p de la referencia supera v. Para que al menos 5 paquetes lo superen, el tramo necesita al menos 5 / (1 − p) paquetes de referencia:

| Percentil | Paquetes de referencia mínimos |
|---|---|
| P99 | 500 |
| P99,5 | 1.000 |
| P99,9 | 5.000 |
| P99,95 | 10.000 |
| P99,99 | 50.000 |

Si un tramo no los tiene, se une al tramo de abajo solo para ese umbral (el tramo 1 se une al de arriba). Si ni uniendo todos los tramos se alcanza el mínimo, ese percentil queda apagado para esa señal y ese tipo, y el reporte lo dice.

| Señal | Definición | Definida si | Umbral |
|---|---|---|---|
| S1 Ciclo | Tamaño de la componente fuertemente conexa que contiene al paquete | Siempre | Único |
| S2 Dependientes idénticos | Cuántos paquetes de A tienen exactamente el mismo conjunto de dependientes | f ≥ 1 | Por tramo |
| S3 Ráfaga de dependientes | La mayor fracción de sus dependientes cuyo `created` cae en una misma ventana móvil de 24 h | f ≥ 1 | Por tramo |
| S4 Fan-In de segundo orden | Qué parte de sus dependientes tiene a su vez `fan_in_clean` ≥ 1 | f ≥ 1 | Por tramo |
| S5 Hilo | Número de paquetes del hilo que contiene al paquete (definición abajo) | f = 1 | Único (solo existe en el tramo 1) |

**Hilo.**
- Una arista u → v es parte de un hilo si f(u) = 1, f(v) = 1 y v es la única dependencia de u con Fan-In 1.
- El hilo es el conjunto de paquetes unidos por esas aristas. Un paquete de Fan-In 1 sin esas aristas es un hilo de 1.
- Ejemplo: en a → b → c → d, donde b, c y d tienen Fan-In 1 y a tiene Fan-In 0, el hilo es b, c, d y mide 3.

**Reglas generales:**
- Una señal no definida no cuenta como superada.
- Si en un tramo el umbral es igual al máximo posible, la señal queda apagada en ese tramo, y el reporte lo dice.

**Marca directa.** El paquete queda marcado si cumple al menos uno de estos caminos:
- **camino de una señal:** supera estrictamente el P99,9 de su referencia en alguna señal;
- **camino de dos señales:** supera estrictamente el P99 de su referencia en al menos 2 señales.

Los percentiles son los del nivel 0 y solo cambian si falla el criterio de §6 bis. El reporte informa por qué camino se marcó cada paquete.

## 5. Propagación, paso 2 (E1, solo un paso)
- Sea d un paquete de A con dependencias en A, y sea m el número de sus dependencias con marca directa.
- E1 = m / (sus dependencias en A).
- **Marca por propagación**, si d no tiene marca directa y se cumplen las tres condiciones:
  - E1 supera estrictamente el P99 de los dependientes de G3 creados antes de 2024 (o el percentil de E1 del nivel de exigencia vigente);
  - m ≥ 2;
  - E1 > 0,5.
- No se encadena: las marcas por propagación no alimentan otra ronda.

## 6. Trampas corregidas
1. **S3 por tramo y con umbral estricto.**
   - Un paquete con Fan-In 1 siempre tiene S3 = 1,0, porque su único dependiente es "todos en 24 h".
   - Con un umbral global, o el P99 es 1 y S3 no marca a nadie en ningún tramo, o el P99 es menor que 1 y marca a todos los de Fan-In 1.
   - Por tramo y con umbral estricto, el umbral del tramo 1 es 1,0 y nadie lo supera, así que la señal se apaga sola.
   - S2 y S4 tienen el mismo problema, y por eso reciben el mismo tratamiento:
     - S4 con Fan-In 1 vale 0 o 1;
     - S2 con Fan-In 1 cuenta las dependencias de su único dependiente que no tienen otro dependiente, así que crece con el tamaño de ese dependiente y no con la coordinación.
2. **E1 con piso.**
   - Una aplicación con una sola dependencia que, por mala suerte, es un falso positivo tiene E1 = 1,0 y quedaría marcada.
   - Exigir m ≥ 2 y más de la mitad marcada evita que una sola marca dudosa se propague.
   - Ejemplo: una aplicación con 2 de 4 dependencias marcadas (50%) no queda marcada.
3. **Con solo el camino de dos señales, el tramo 1 queda ciego.**
   - En el tramo 1, S3 y S4 se apagan solas, y S2 vale 1 en anillos y cadenas.
   - Un anillo de 10 con Fan-In 1 solo supera S1, así que con la regla de "al menos 2 señales" no se marca.
   - Lo mismo le pasa a una estrella cuyos emisores no se crearon en ráfaga: solo supera S2.
   - Corrección: el camino de una señal, con P99,9, para los casos extremos de una sola señal.
   - Una cadena sin ciclo no la ve ninguna de S1 a S4. Por eso existe S5.
4. **La cota del error no es 0,4%.**
   - Esa cifra (4 señales por 0,1%) cubre solo el camino de una señal. Con S5 son 5 señales, así que ese camino marca a lo más el 0,5% de cada referencia.
   - El camino de dos señales no tiene una cota útil. Si dos señales están correlacionadas, como S2 y S3, que suben juntas en una estrella, un solo par puede marcar cerca del 1%, y hay 10 pares posibles.
   - A eso se suma la propagación.
   - Por eso el error total se mide, no se supone: es el criterio de aceptación de §6 bis.

## 6 bis. Criterio de aceptación y endurecimiento
1. Al terminar la etapa 2, la regla final completa (los dos caminos y la propagación) se aplica a la cohorte de referencia de cada tipo (P1, P2 y D), y se informa qué porcentaje marca.
2. **Criterio:** en los tres tipos, ese porcentaje debe ser 1% o menos.
   - La tasa es un **límite superior** del error, no el error: la referencia puede contener spam anterior a 2024, y esos paquetes marcados serían aciertos.
3. **Endurecimiento:** si algún tipo supera el 1%, se sube un nivel, con todos los umbrales a la vez:

| Nivel | Camino de dos señales | Camino de una señal | E1 |
|---|---|---|---|
| 0 | P99 | P99,9 | P99 |
| 1 | P99,5 | P99,95 | P99,5 |
| 2 | P99,9 | P99,99 | P99,9 |

4. Se usa el primer nivel que cumple el criterio. `thresholds.toml` guarda los umbrales y las tasas de los tres niveles, y el nivel elegido.
5. Si ni el nivel 2 cumple, la regla no se acepta: se informa, y las etapas 5 y 6 no la aplican (D2).
6. El procedimiento mira solo la cohorte de referencia. No usa la evidencia ni los paquetes de 2024 en adelante.

## 7. Recálculo del Fan-In y población resultante
- Marcados = marcas directas ∪ marcas por propagación.
- `fan_in_farmfree` cuenta los dependientes en A que no están marcados, con la misma lógica que `check_fanin_clean.py`.
- Se cumple que `fan_in_clean = fan_in_farmfree + descuento_directo + descuento_propagado`, y el reporte separa ambos descuentos.
- La población tras la regla es G3 limpio sin los marcados y con `fan_in_farmfree` ≥ 1.
- Cada paquete excluido lleva su motivo: `marca_directa`, `marca_propagada` o `fan_in_cae_a_0`. La lista se entrega para reemplazar esos paquetes en la muestra, cada uno por otro del mismo tramo, con el método de selección que use ese tramo.

## 8. Evidencia independiente (solo para validar)

### tea.yaml (censo de G3)
- Se busca un archivo `tea.yaml` o `tea.yml`, sin distinguir mayúsculas, justo debajo de la carpeta raíz del tarball de `latest_p2`.
- Si aparece en otra profundidad, se registra aparte.
- Si aparece, se guardan el sha256 del archivo y la primera dirección `0x…`.
- El tarball se lee en streaming: solo los nombres de los archivos y, si existe, tea.yaml. No se extrae ni se guarda nada.
- **Dos pases, y los dos son parte del censo:**
  - **Pase principal:** todo G3 salvo los paquetes con `unpacked` mayor a 50 MB. Los 82.322 sin tamaño entran aquí.
  - **Pase final:** los 1.206 paquetes con `unpacked` mayor a 50 MB, después de todos los demás y con menos hilos.
  - La etapa 4 no corre hasta que terminen los dos pases. Los paquetes que fallen tras los reintentos quedan como evidencia no observable (M-b) y se cuentan.

### MAL-ID
- Se cruzan, por nombre en minúsculas, todos los paquetes de A con las entradas `MAL-*` del volcado OSV de npm, sin las retiradas (`withdrawn`).
- También se registra si `latest_p2` está entre las versiones afectadas.

### `_npmUser` (G3 y sus dependientes, unos 2,37 M paquetes)
- Se pide por versión, con `registry.npmjs.org/<nombre>/<versión del snapshot>`, para que corresponda al snapshot.
- Se guarda solo el nombre de la cuenta, nunca el email.
- **Orden determinista:** primero G3 y después sus dependientes. Dentro de cada grupo, el orden es por tipo y luego por nombre.
- Se define una cuenta en ráfaga así:
  1. Para cada paquete se cuentan los paquetes de la misma cuenta, dentro del conjunto descargado, creados en una ventana de 24 h.
  2. El umbral es el P99 estricto de ese conteo en la cohorte de su tipo creada antes de 2024.
- **Si 3c no termina:**
  - La etapa 4 se corre con lo descargado, e informa la cobertura de `_npmUser` por tipo: el % descargado de G3 y de los dependientes, con y sin los creados antes de 2024.
  - La cuenta en ráfaga se calcula solo con los paquetes descargados. Con cobertura parcial, el conteo por cuenta puede quedar corto, y el reporte lo advierte.
  - Los paquetes no descargados quedan como evidencia no observable (M-b) para esta evidencia.
  - Como G3 va primero, su cobertura se completa antes que la de los dependientes.

### Sin evidencia observable
Si un tarball o manifiesto da 404 o 410, o falla tras los reintentos, el paquete queda en una categoría propia. No cuenta como "sin evidencia".

## 9. Validación
- Se arman tablas cruzadas de cada señal (S1 a S5 y E1), de cada camino de la marca directa, de la marca propagada y de la regla, contra cada evidencia y contra "cualquier evidencia".
- Se calculan por grupo de año (antes de 2024, 2024, y 2025–26) y por tipo.
- Se informan:
  - **Precisión:** qué parte de los marcados tiene evidencia.
  - **Cobertura:** qué parte de los que tienen evidencia quedó marcada.
  - **Lift:** la tasa de evidencia en los marcados dividida por la tasa en los no marcados.
- **Los desacuerdos se listan completos.** Cada uno recibe el primer tipo que le corresponda, en este orden:
  - **Marcado sin evidencia:**
    - M-a: comparte componente o conjunto idéntico con un paquete que tiene evidencia;
    - M-b: su evidencia no es observable;
    - M-c: fue creado antes de 2024 (el ruido esperado de la referencia);
    - M-d: solo tiene marca por propagación;
    - M-e: resto.
  - **Con evidencia y sin marca:**
    - E-a: no tiene ninguna señal definida, o todas están apagadas en su tramo;
    - E-b: superó exactamente 1 señal;
    - E-c: la mayoría de sus dependientes no está marcada;
    - E-d: tea.yaml está fuera de la carpeta raíz;
    - E-e: resto.

## 10. Regla de decisión
- **D1.** La regla se adopta como criterio de exclusión de la muestra si se cumplen las dos condiciones:
  - (a) hay un nivel de exigencia (0, 1 o 2) en el que la regla marca a lo más el 1% de la referencia de cada tipo (§6 bis);
  - (b) el lift de "cualquier evidencia" es 5 o más en G3 entre los creados en 2024 o después.
- **D2.** Si (a) o (b) fallan, la regla no se adopta y eso se informa como hallazgo. Cualquier regla nueva será un protocolo v2, exploratorio, con su propia validación, y no reemplaza los resultados de v1.
- **D3.** H3, H4 y las correlaciones se informan siempre y no influyen en la adopción, porque un filtro se justifica con evidencia de artificialidad, nunca porque mejore una correlación.
- **Sensibilidades fijadas de antemano.** Cada una se informa junto a la regla principal en las etapas 4, 5 y 6:
  - **la regla anterior:** solo el camino de dos señales, en P99, sin el camino de una señal;
  - cualquier señal sola en P99;
  - sin propagación;
  - cohorte de referencia antes de 2023, por si la de antes de 2024 ya está contaminada;
  - **S1 de 3 o más en el camino de una señal:** S1 solo cuenta en ese camino si la componente tiene 3 o más paquetes. En el camino de dos señales, S1 se usa igual que en la regla principal.
    - Mide cuánto de la marca se debe a pares mutuos (ciclos de 2), que pueden ser legítimos.
  - **D1(b) con lift mínimo de 3 y de 10:** la decisión se informa también con esos dos valores. El lift mínimo de la regla principal sigue siendo 5.
  - **H3 extrapolando solo con años anteriores** y **H4 con mínimo de conteo 500** (§1).

## 11. Señales que no se pueden calcular con los datos actuales
- **Ráfaga por cuenta como señal de la regla.** No hay nombres de cuentas en el perfil (solo `n_maintainers`). `_npmUser` se descarga solo para validar, y solo para G3 y sus dependientes.
- **Fan-In frente a descargas.** No existe `data/downloads/`, así que queda pendiente.
- **Ráfaga por versión.** No hay fecha de cada versión, así que S3 usa la fecha de creación del paquete.
- **tea.yaml en versiones anteriores.** Solo se revisa la versión vigente al snapshot.
- **Paquetes borrados por npm después del 18-09-2026.** Su evidencia no es observable. Quedan en la categoría M-b y se cuentan.

## 12. Límite conocido
Si en los datos reales los ciclos son menos del 0,1% de la referencia P1, el P99,9 de S1 es 1, y entonces cualquier ciclo marca por el camino de una señal, también un par mutuo legítimo.

- En la referencia, ese camino marca a lo más el 0,1%, y lo controla §6 bis.
- Un par legítimo creado en 2024 sí quedaría marcado.
- La etapa 2 informa cuántos pares mutuos quedan marcados, y la sensibilidad "S1 de 3 o más" mide su peso.

---

## Anexo: origen de las decisiones (14-11-2026)
1. **Ráfaga.**
   - S3 entra a la regla, por tramo y con umbral estricto.
   - `_npmUser` se baja solo para G3 y sus dependientes, solo como evidencia, y después del censo de tea.yaml.
2. **Dependientes.**
   - Se marcan por propagación (E1): un paso, umbral desde los dependientes de G3 anteriores a 2024, y piso de m ≥ 2 con más de la mitad marcada.
   - El reporte separa el descuento directo del propagado.
3. **Principio 3.** El umbral sale de la cohorte de referencia del mismo tipo de paquete, creada antes de 2024.
4. **Regla en dos caminos.**
   - Una señal en P99,9, o dos señales en P99.
   - Criterio de aceptación con endurecimiento (§6 bis).
   - La regla anterior queda como sensibilidad.
5. **Agregados aprobados.**
   - S2 y S4 por tramo, el tipo P2, umbral estricto en todas las señales, `_npmUser` por versión, log ciego en las descargas, dirección `0x…` de tea.yaml como evidencia, S5 (Hilo) y la prueba de la escalera de endurecimiento.
6. **Ajustes finales.**
   - tea.yaml en dos pases.
   - `_npmUser` con G3 primero y cobertura informada si no termina.
   - Sensibilidad "S1 de 3 o más en el camino de una señal".
   - Todo corre en un PC con Windows, sin VM.
7. **Congelamiento y límites.**
   - El protocolo se congela por huella SHA-256, normalizada a LF, en lugar de un commit.
   - Los límites de H3 y H4 salen de la referencia, con un mínimo de 1.000 en los tres conteos de cada razón. Se declara su robustez frente al mínimo, y H4 tiene una sensibilidad con mínimo 500.
   - D1(b) se informa también con lift 3 y 10.
   - El reemplazo en la muestra usa el método de selección del tramo.
