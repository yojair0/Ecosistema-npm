# Relaciones por tramo de Fan-In (exploratorio)

**Exploratorio: relaciones por tramo; los cortes son los de `strata.csv` (6 tramos, con pico), fijos.** Lo de tu compañera se leyó de `Ecosistema-npm-revision` (commit 3e35e2c), sin modificarlo ni correr sus scripts.

## Lecturas fijadas antes de correr

**Exploratorio: no cambia los tramos ni la muestra.** Los cortes son los de `strata.csv` ("6 tramos, con pico":
1, 4, 13, 50, 164 y 454), fijos. Ningún criterio usa un corte convencional de tamaño de efecto: cada uno se apoya en el
intervalo del 95% o en variables de referencia medidas en estos mismos datos.

- **L-B, entre tramos.** Para cada variable, épsilon² de Kruskal-Wallis (H/(n−1)) con intervalo del 95% (bootstrap
  estratificado por tramo, 1.000 réplicas, semilla 20261123). Se compara con **Versiones** y con **Dependientes de
  desarrollo**, con el intervalo de la diferencia de épsilon² en las mismas réplicas: "se separa más que …" si queda
  entero sobre 0, "menos que …" si queda entero bajo 0, "igual que …" si contiene el 0. Las referencias son, en G3
  limpio (x3), la variable del perfil que más se asocia sin ser otra forma de uso (ρ 0,227) y la que más se asocia de
  todas (0,412).
- **L-C, tendencia.** ρ de la variable con el número de tramo (1 a 6), con intervalo por el mismo bootstrap: "sube con
  el tramo" o "baja con el tramo" si el intervalo excluye el 0; si no, "sin tendencia". Se marca, como dato, si las
  medianas no son monótonas.
- **L-D, dentro de los tramos** (con el Fan-In y con el Fan-Out). ρ de Spearman en cada tramo con intervalo de
  Bonett-Wright, y el ρ combinado de los 6 tramos (promedio de z de Fisher) calculado de dos formas: ponderado por
  n − 3, y con los tramos pesando igual. Con el ρ de la población (todos los tramos juntos):
  - "se mantiene dentro de los tramos": el combinado excluye el 0 con el mismo signo que la población, que también
    lo excluye;
  - "la relación es entre tramos": la población excluye el 0 y el combinado no;
  - "cambia de signo dentro de los tramos": los dos excluyen el 0 con signos opuestos;
  - "aparece solo dentro de los tramos": el combinado excluye el 0 y la población no;
  - "sin relación": ninguno excluye el 0.
  La lectura vale solo si las dos formas del combinado coinciden; si no, **"depende del peso de los tramos"**. El
  rango restringido de cada tramo achica ρ, así que los tamaños no se comparan entre tramos; el signo y el intervalo
  sí. Como medida de cuánto achica la restricción por sí sola se informa el cociente combinado / población de
  Dependientes de desarrollo.
- **L-A, alineación.** Una columna de alineación **importa** si cambia alguna lectura L-B, L-C o L-D respecto de la
  columna anterior. Que un valor quede fuera del intervalo de la columna anterior se informa solo como dato.
- **Muestra de JTMetrics.** Un paquete de la muestra que con una columna queda con Fan-In 0 o en otro tramo está fuera
  del diseño de esa columna y necesitaría reemplazo. Es un criterio de diseño, no estadístico.

## 1. Reproducción de sus tablas

Con su población (G1, Fan-In del registro, 680.373 paquetes), sus cortes y sus variables: `within_strata_spearman.csv` con diferencia máxima 9.7e-17; `between_strata.csv` con 1.4e-16. El H calculado por tabla (el que usa el bootstrap) difiere del de scipy en 7.8e-15 relativo.

## 2. Alineación

| Población | Columna | Paquetes | Salen respecto de la anterior | Cambian de tramo |
|---|---|---|---|---|
| G3 | base (la suya: Fan-In del registro) | 300.348 | — | — |
| G3 | (a) Fan-In limpio | 295.069 | 5.279 | 2.833 |
| G3 | (b) sin los usados solo por su autor | 143.023 | 152.046 | 0 |
| G3 | (c) sin los marcados por v1 | 135.204 | 7.819 | 0 |
| P2 | base (la suya: Fan-In del registro) | 380.025 | — | — |
| P2 | (a) Fan-In limpio | 373.355 | 6.670 | 2.024 |
| P2 | (b) sin los usados solo por su familia o su autor | 58.763 | 314.592 | 0 |
| P2 | (c) sin los marcados por v1 | 58.525 | 238 | 0 |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | 372.232 | 1.123 | 0 |
| G1 | base (la suya: Fan-In del registro) | 680.373 | — | — |
| G1 | (a) Fan-In limpio | 668.424 | 11.949 | 4.857 |
| G1 | (b) sin los usados solo por su familia o su autor | 201.786 | 466.638 | 0 |
| G1 | (c) sin los marcados por v1 | 193.729 | 8.057 | 0 |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | 656.621 | 11.803 | 0 |

Ningún paquete sube de tramo: el Fan-In limpio nunca supera al del registro. La matriz tramo × tramo está en `alineacion_matriz.csv`. En P2 y G1, (b) saca los paquetes usados solo por su familia o su autor (`solo_familia_o_autor` = sí, de x3 con familias; los vacíos se quedan), y (c) se calcula sobre (b), como en G3. En los paquetes sin familia de G1, esa columna es igual a `solo_mismo_autor` de x3 (verificado). La fila "(c) sobre (a), sin aplicar (b)" es la (c) de la corrida anterior, cuando (b) estaba pendiente: queda como dato, con los mismos números, y se compara con (a).

**L-A: ¿la columna cambia alguna lectura?**

| Población | Paso | Importa | Lecturas que cambian | Variables con épsilon² fuera del intervalo anterior (dato) |
|---|---|---|---|---|
| G3 | base → a | no | 0 | 5 |
| G3 | a → b | **sí** | 3 | 8 |
| G3 | b → c | **sí** | 4 | 7 |
| P2 | base → a | **sí** | 3 | 2 |
| P2 | a → b | **sí** | 4 | 7 |
| P2 | b → c | **sí** | 2 | 0 |
| P2 | a → c_sin_b (dato) | **sí** | 1 | 3 |
| G1 | base → a | **sí** | 1 | 6 |
| G1 | a → b | **sí** | 4 | 5 |
| G1 | b → c | **sí** | 5 | 5 |
| G1 | a → c_sin_b (dato) | **sí** | 3 | 7 |

El detalle de qué lectura cambia está en `lectura_alineacion.csv` y al final de este reporte.

## 3. Su muestra de JTMetrics con cada columna

| Tramo | Muestra | Familia (P2) | Fuera con (a) | Salen con (b), sin familia | Salen con (b), familia | Salen con (c) |
|---|---|---|---|---|---|---|
| 1 a 3 | 400 | 220 | 8 | 111 | 198 | 0 |
| 4 a 12 | 399 | 214 | 14 | 40 | 142 | 15 |
| 13 a 49 | 396 | 179 | 18 | 17 | 81 | 4 |
| 50 a 163 | 386 | 117 | 35 | 6 | 20 | 13 |
| 164 a 453 | 366 | 73 | 26 | 1 | 3 | 4 |
| 454 o más | 365 | 49 | 10 | 0 | 0 | 7 |

Cada paquete cuenta en la primera columna que lo saca. En (b), los paquetes sin familia salen si los usa solo su autor (x3); los de familia, si los usa solo su familia o su autor (x3 con familias). Totales: sigue en su tramo: 1.539; (b) usado solo por su familia o su autor: 444; (b) usado solo por su autor: 175; (c) marcado por v1: 43; (a) baja al tramo 4: 22; (a) Fan-In limpio 0: 21; (a) baja al tramo 1: 21; (a) baja al tramo 3: 21; (a) baja al tramo 2: 19; (a) baja al tramo 5: 7. La lista completa, con el motivo, está en `muestra_alineacion.csv` (la columna `b_fuente` dice de dónde sale (b) para cada paquete).

## 4. Composición de los tramos (G3)

| Columna | Tramo | Paquetes | Solo su autor | Marca directa | Marca propagada | S1 / S2 / S3 / S4 / S5 sobre P99 | Creados en 2024 |
|---|---|---|---|---|---|---|---|
| base (la suya: Fan-In del registro) | 1 a 3 | 220.484 | 63,4% | 1,2% | 0,1% | 0,5% / 1,0% / 0,0% / 0,0% / 1,6% | 9,9% |
| base (la suya: Fan-In del registro) | 4 a 12 | 48.701 | 21,3% | 12,1% | 0,1% | 12,8% / 0,9% / 0,0% / 0,3% / 0,0% | 18,2% |
| base (la suya: Fan-In del registro) | 13 a 49 | 17.677 | 8,7% | 3,8% | 0,3% | 4,1% / 1,8% / 2,1% / 3,6% / 0,0% | 11,3% |
| base (la suya: Fan-In del registro) | 50 a 163 | 7.185 | 3,3% | 8,9% | 0,9% | 4,8% / 3,2% / 7,6% / 7,2% / 0,0% | 21,2% |
| base (la suya: Fan-In del registro) | 164 a 453 | 2.980 | 1,4% | 5,8% | 0,1% | 1,5% / 2,6% / 6,2% / 2,5% / 0,0% | 17,7% |
| base (la suya: Fan-In del registro) | 454 o más | 3.321 | 1,1% | 7,9% | 0,2% | 3,1% / 4,7% / 10,8% / 1,3% / 0,0% | 21,8% |
| (a) Fan-In limpio | 1 a 3 | 217.127 | 64,6% | 1,2% | 0,1% | 0,5% / 1,0% / 0,0% / 0,0% / 1,6% | 10,1% |
| (a) Fan-In limpio | 4 a 12 | 48.191 | 21,1% | 12,3% | 0,1% | 13,4% / 0,8% / 0,0% / 0,3% / 0,0% | 18,7% |
| (a) Fan-In limpio | 13 a 49 | 17.269 | 8,2% | 4,6% | 0,2% | 2,8% / 2,7% / 2,2% / 3,6% / 0,0% | 10,7% |
| (a) Fan-In limpio | 50 a 163 | 6.638 | 3,1% | 7,4% | 0,2% | 4,2% / 1,3% / 8,6% / 7,9% / 0,0% | 16,6% |
| (a) Fan-In limpio | 164 a 453 | 2.751 | 1,5% | 6,1% | 0,1% | 1,5% / 2,8% / 5,9% / 2,1% / 0,0% | 12,6% |
| (a) Fan-In limpio | 454 o más | 3.093 | 0,8% | 8,2% | 0,2% | 3,1% / 4,7% / 11,5% / 1,3% / 0,0% | 17,4% |
| (b) sin los usados solo por su autor | 1 a 3 | 76.942 | 0,0% | 0,6% | 0,0% | 0,5% / 1,7% / 0,0% / 0,0% / 0,7% | 7,1% |
| (b) sin los usados solo por su autor | 4 a 12 | 38.015 | 0,0% | 15,2% | 0,0% | 16,2% / 0,8% / 0,0% / 0,2% / 0,0% | 20,8% |
| (b) sin los usados solo por su autor | 13 a 49 | 15.855 | 0,0% | 4,2% | 0,2% | 2,2% / 2,7% / 1,6% / 2,6% / 0,0% | 9,9% |
| (b) sin los usados solo por su autor | 50 a 163 | 6.431 | 0,0% | 6,1% | 0,2% | 3,2% / 1,1% / 6,9% / 6,7% / 0,0% | 15,2% |
| (b) sin los usados solo por su autor | 164 a 453 | 2.711 | 0,0% | 5,2% | 0,1% | 1,1% / 2,8% / 5,1% / 1,5% / 0,0% | 11,5% |
| (b) sin los usados solo por su autor | 454 o más | 3.069 | 0,0% | 8,0% | 0,2% | 3,1% / 4,7% / 11,0% / 1,3% / 0,0% | 16,7% |
| (c) sin los marcados por v1 | 1 a 3 | 76.407 | 0,0% | 0,0% | 0,0% | 0,3% / 1,7% / 0,0% / 0,0% / 0,3% | 6,5% |
| (c) sin los marcados por v1 | 4 a 12 | 32.231 | 0,0% | 0,0% | 0,0% | 1,2% / 0,9% / 0,0% / 0,2% / 0,0% | 6,6% |
| (c) sin los marcados por v1 | 13 a 49 | 15.158 | 0,0% | 0,0% | 0,0% | 0,5% / 0,7% / 0,1% / 0,9% / 0,0% | 5,9% |
| (c) sin los marcados por v1 | 50 a 163 | 6.025 | 0,0% | 0,0% | 0,0% | 0,3% / 0,2% / 3,7% / 2,5% / 0,0% | 9,6% |
| (c) sin los marcados por v1 | 164 a 453 | 2.566 | 0,0% | 0,0% | 0,0% | 0,4% / 0,9% / 1,9% / 1,2% / 0,0% | 6,9% |
| (c) sin los marcados por v1 | 454 o más | 2.817 | 0,0% | 0,0% | 0,0% | 0,5% / 0,4% / 4,5% / 0,8% / 0,0% | 9,4% |

**P2 y G1: cuánto de cada tramo usan solo su familia o su autor.** Con el tramo de la columna (a); los paquetes que quedan con (b), con su tramo de (b):

| Población | Tramo | Paquetes en (a) | Solo su familia o su autor | Quedan en (b) | Marcados por v1, en (b) | Creados en 2024, en (b) |
|---|---|---|---|---|---|---|
| P2 | 1 a 3 | 291.035 | 90,5% | 27.778 | 0,2% | 11,0% |
| P2 | 4 a 12 | 60.435 | 70,3% | 17.926 | 0,4% | 9,5% |
| P2 | 13 a 49 | 16.505 | 45,8% | 8.941 | 1,3% | 9,6% |
| P2 | 50 a 163 | 3.454 | 24,3% | 2.615 | 0,4% | 6,6% |
| P2 | 164 a 453 | 1.186 | 24,3% | 898 | 0,1% | 7,0% |
| P2 | 454 o más | 740 | 18,2% | 605 | 0,0% | 9,6% |
| G1 | 1 a 3 | 508.162 | 79,4% | 104.720 | 0,6% | 8,1% |
| G1 | 4 a 12 | 108.626 | 48,5% | 55.941 | 10,5% | 17,2% |
| G1 | 13 a 49 | 33.774 | 26,6% | 24.796 | 3,3% | 9,8% |
| G1 | 50 a 163 | 10.092 | 10,4% | 9.046 | 4,6% | 12,7% |
| G1 | 164 a 453 | 3.937 | 8,3% | 3.609 | 4,0% | 10,4% |
| G1 | 454 o más | 3.833 | 4,1% | 3.674 | 6,9% | 15,6% |

El resto de la composición de P2 y G1 está en `composicion.csv` (en P2 y G1, la columna `pct_solo_autor` es "solo su familia o su autor").

## 5. Entre tramos (G3)

![épsilon² entre tramos](epsilon2_entre_tramos.png)

![Cajas por tramo](cajas_por_tramo.png)

| Columna | Variable | épsilon² × 100 [IC 95%] | ρ con el tramo [IC 95%] | L-B frente a Versiones | L-B frente a Dep. de desarrollo | L-C | Medianas monótonas |
|---|---|---|---|---|---|---|---|
| base (la suya: Fan-In del registro) | Versiones | 4,09 [3,96; 4,24] | 0,190 [0,186; 0,193] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Mantenedores | 3,85 [3,69; 4,04] | 0,179 [0,175; 0,183] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Edad (años) | 2,16 [2,06; 2,27] | 0,130 [0,126; 0,134] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | En GitHub | 2,49 [2,42; 2,56] | 0,144 [0,141; 0,147] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Palabras clave | 1,31 [1,23; 1,39] | 0,105 [0,101; 0,108] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Dependencias de desarrollo | 1,30 [1,23; 1,38] | 0,114 [0,110; 0,117] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Dependientes de desarrollo | 23,25 [22,91; 23,60] | 0,430 [0,427; 0,434] | más que Versiones | referencia | sube con el tramo | sí |
| base (la suya: Fan-In del registro) | Fan-Out | 0,61 [0,55; 0,67] | 0,060 [0,056; 0,064] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (a) Fan-In limpio | Versiones | 4,60 [4,46; 4,75] | 0,197 [0,193; 0,200] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | Mantenedores | 4,11 [3,93; 4,29] | 0,182 [0,178; 0,186] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | Edad (años) | 2,55 [2,45; 2,67] | 0,137 [0,133; 0,141] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | En GitHub | 2,39 [2,33; 2,46] | 0,140 [0,137; 0,143] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | Palabras clave | 1,28 [1,20; 1,36] | 0,103 [0,099; 0,107] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | Dependencias de desarrollo | 1,38 [1,31; 1,47] | 0,117 [0,113; 0,120] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (a) Fan-In limpio | Dependientes de desarrollo | 24,30 [23,98; 24,65] | 0,434 [0,431; 0,438] | más que Versiones | referencia | sube con el tramo | sí |
| (a) Fan-In limpio | Fan-Out | 0,66 [0,60; 0,72] | 0,058 [0,055; 0,062] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los usados solo por su autor | Versiones | 5,07 [4,86; 5,30] | 0,188 [0,183; 0,193] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los usados solo por su autor | Mantenedores | 2,39 [2,23; 2,58] | 0,132 [0,127; 0,137] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los usados solo por su autor | Edad (años) | 1,99 [1,85; 2,14] | 0,083 [0,078; 0,088] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los usados solo por su autor | En GitHub | 2,09 [2,00; 2,18] | 0,103 [0,098; 0,107] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (b) sin los usados solo por su autor | Palabras clave | 0,63 [0,55; 0,71] | 0,053 [0,048; 0,058] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los usados solo por su autor | Dependencias de desarrollo | 0,84 [0,75; 0,95] | 0,089 [0,084; 0,094] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (b) sin los usados solo por su autor | Dependientes de desarrollo | 25,37 [24,93; 25,84] | 0,448 [0,443; 0,452] | más que Versiones | referencia | sube con el tramo | sí |
| (b) sin los usados solo por su autor | Fan-Out | 1,58 [1,44; 1,72] | 0,076 [0,071; 0,082] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | no |
| (c) sin los marcados por v1 | Versiones | 7,40 [7,14; 7,66] | 0,265 [0,260; 0,270] | referencia | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Mantenedores | 2,90 [2,72; 3,11] | 0,158 [0,153; 0,164] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Edad (años) | 2,71 [2,56; 2,89] | 0,155 [0,150; 0,160] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | En GitHub | 2,39 [2,26; 2,51] | 0,154 [0,149; 0,158] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Palabras clave | 0,80 [0,70; 0,90] | 0,086 [0,081; 0,092] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Dependencias de desarrollo | 0,84 [0,75; 0,94] | 0,087 [0,082; 0,093] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |
| (c) sin los marcados por v1 | Dependientes de desarrollo | 29,16 [28,71; 29,59] | 0,495 [0,491; 0,500] | más que Versiones | referencia | sube con el tramo | sí |
| (c) sin los marcados por v1 | Fan-Out | 0,04 [0,03; 0,07] | 0,017 [0,011; 0,022] | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | sí |

## 6. Dentro de los tramos (G3)

![ρ dentro de los tramos](rho_dentro_de_tramos.png)

El tamaño de cada ρ, con su intervalo del 95% (Bonett-Wright), va al lado de la lectura L-D: "se mantiene dentro de los tramos" dice que el intervalo excluye el 0, no que la relación sea grande.

| Columna | Eje | Variable | ρ población [IC] | ρ combinado (n − 3) [IC] | ρ combinado (igual) [IC] | L-D |
|---|---|---|---|---|---|---|
| base (la suya: Fan-In del registro) | Fan-In | Versiones | 0,222 [0,218; 0,225] | 0,096 [0,092; 0,099] | 0,043 [0,033; 0,053] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Mantenedores | 0,182 [0,178; 0,185] | 0,061 [0,058; 0,065] | 0,046 [0,036; 0,055] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Edad (años) | 0,152 [0,148; 0,156] | 0,061 [0,058; 0,065] | 0,041 [0,031; 0,050] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | En GitHub | 0,156 [0,153; 0,160] | 0,047 [0,043; 0,051] | 0,023 [0,013; 0,032] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Palabras clave | 0,114 [0,110; 0,117] | 0,039 [0,035; 0,043] | 0,019 [0,009; 0,028] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Dependencias de desarrollo | 0,125 [0,121; 0,128] | 0,060 [0,056; 0,063] | 0,043 [0,034; 0,053] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Dependientes de desarrollo | 0,409 [0,405; 0,412] | 0,125 [0,122; 0,129] | 0,156 [0,146; 0,165] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-In | Fan-Out | 0,055 [0,052; 0,059] | 0,035 [0,031; 0,038] | 0,059 [0,049; 0,068] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Versiones | 0,124 [0,121; 0,128] | 0,135 [0,132; 0,139] | 0,066 [0,056; 0,076] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Mantenedores | 0,089 [0,085; 0,092] | 0,087 [0,083; 0,090] | 0,084 [0,075; 0,094] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Edad (años) | -0,106 [-0,110; -0,103] | -0,106 [-0,110; -0,103] | -0,211 [-0,220; -0,201] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | En GitHub | -0,013 [-0,016; -0,009] | -0,022 [-0,026; -0,019] | -0,036 [-0,046; -0,026] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Palabras clave | -0,068 [-0,071; -0,064] | -0,071 [-0,074; -0,067] | -0,099 [-0,109; -0,090] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Dependencias de desarrollo | 0,189 [0,186; 0,193] | 0,186 [0,182; 0,189] | 0,124 [0,115; 0,133] | se mantiene dentro de los tramos |
| base (la suya: Fan-In del registro) | Fan-Out | Dependientes de desarrollo | -0,012 [-0,016; -0,009] | -0,007 [-0,011; -0,004] | -0,059 [-0,069; -0,050] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Versiones | 0,227 [0,224; 0,231] | 0,098 [0,094; 0,101] | 0,049 [0,040; 0,059] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Mantenedores | 0,184 [0,181; 0,188] | 0,062 [0,059; 0,066] | 0,048 [0,038; 0,058] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Edad (años) | 0,156 [0,152; 0,159] | 0,060 [0,056; 0,063] | 0,044 [0,034; 0,054] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | En GitHub | 0,154 [0,151; 0,158] | 0,048 [0,044; 0,051] | 0,022 [0,012; 0,032] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Palabras clave | 0,113 [0,109; 0,117] | 0,039 [0,035; 0,042] | 0,014 [0,004; 0,024] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Dependencias de desarrollo | 0,127 [0,123; 0,130] | 0,060 [0,056; 0,063] | 0,042 [0,032; 0,052] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Dependientes de desarrollo | 0,412 [0,409; 0,415] | 0,128 [0,125; 0,132] | 0,168 [0,158; 0,178] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-In | Fan-Out | 0,055 [0,051; 0,058] | 0,034 [0,031; 0,038] | 0,057 [0,048; 0,067] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Versiones | 0,124 [0,120; 0,127] | 0,135 [0,131; 0,138] | 0,099 [0,089; 0,109] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Mantenedores | 0,089 [0,086; 0,093] | 0,088 [0,085; 0,092] | 0,099 [0,089; 0,109] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Edad (años) | -0,107 [-0,110; -0,103] | -0,106 [-0,110; -0,103] | -0,198 [-0,207; -0,188] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | En GitHub | -0,015 [-0,019; -0,012] | -0,023 [-0,027; -0,020] | -0,028 [-0,038; -0,018] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Palabras clave | -0,071 [-0,074; -0,067] | -0,073 [-0,076; -0,069] | -0,098 [-0,108; -0,088] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Dependencias de desarrollo | 0,188 [0,184; 0,191] | 0,185 [0,181; 0,188] | 0,138 [0,128; 0,148] | se mantiene dentro de los tramos |
| (a) Fan-In limpio | Fan-Out | Dependientes de desarrollo | -0,013 [-0,017; -0,010] | -0,006 [-0,010; -0,003] | -0,037 [-0,047; -0,027] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Versiones | 0,188 [0,183; 0,193] | 0,028 [0,023; 0,033] | 0,036 [0,026; 0,047] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Mantenedores | 0,131 [0,126; 0,136] | 0,022 [0,017; 0,027] | 0,033 [0,023; 0,043] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Edad (años) | 0,080 [0,075; 0,085] | -0,004 [-0,009; 0,001] | 0,024 [0,013; 0,034] | depende del peso de los tramos |
| (b) sin los usados solo por su autor | Fan-In | En GitHub | 0,100 [0,095; 0,105] | -0,002 [-0,008; 0,003] | 0,005 [-0,005; 0,015] | la relación es entre tramos |
| (b) sin los usados solo por su autor | Fan-In | Palabras clave | 0,048 [0,043; 0,053] | -0,010 [-0,015; -0,005] | -0,003 [-0,013; 0,007] | depende del peso de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Dependencias de desarrollo | 0,096 [0,091; 0,101] | 0,043 [0,038; 0,049] | 0,034 [0,024; 0,044] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Dependientes de desarrollo | 0,438 [0,434; 0,443] | 0,104 [0,099; 0,109] | 0,157 [0,147; 0,167] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-In | Fan-Out | 0,089 [0,084; 0,095] | 0,072 [0,066; 0,077] | 0,068 [0,058; 0,078] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Versiones | 0,099 [0,094; 0,104] | 0,119 [0,114; 0,125] | 0,116 [0,106; 0,126] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Mantenedores | 0,112 [0,107; 0,118] | 0,113 [0,108; 0,119] | 0,118 [0,108; 0,128] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Edad (años) | -0,180 [-0,185; -0,175] | -0,176 [-0,181; -0,171] | -0,200 [-0,210; -0,190] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | En GitHub | -0,088 [-0,093; -0,083] | -0,083 [-0,088; -0,078] | -0,040 [-0,050; -0,030] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Palabras clave | -0,093 [-0,098; -0,087] | -0,090 [-0,095; -0,085] | -0,092 [-0,102; -0,082] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Dependencias de desarrollo | 0,181 [0,176; 0,186] | 0,176 [0,171; 0,181] | 0,147 [0,137; 0,157] | se mantiene dentro de los tramos |
| (b) sin los usados solo por su autor | Fan-Out | Dependientes de desarrollo | -0,027 [-0,032; -0,021] | -0,021 [-0,026; -0,015] | -0,025 [-0,035; -0,015] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Versiones | 0,275 [0,270; 0,280] | 0,089 [0,084; 0,094] | 0,080 [0,069; 0,090] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Mantenedores | 0,160 [0,154; 0,165] | 0,044 [0,038; 0,049] | 0,047 [0,037; 0,058] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Edad (años) | 0,161 [0,155; 0,166] | 0,055 [0,050; 0,061] | 0,065 [0,055; 0,075] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | En GitHub | 0,165 [0,159; 0,170] | 0,055 [0,049; 0,060] | 0,040 [0,030; 0,051] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Palabras clave | 0,086 [0,081; 0,091] | 0,020 [0,015; 0,025] | 0,012 [0,002; 0,023] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Dependencias de desarrollo | 0,089 [0,084; 0,095] | 0,025 [0,020; 0,030] | 0,019 [0,008; 0,029] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Dependientes de desarrollo | 0,487 [0,482; 0,491] | 0,141 [0,135; 0,146] | 0,199 [0,189; 0,210] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-In | Fan-Out | 0,019 [0,014; 0,025] | 0,008 [0,002; 0,013] | 0,010 [-0,000; 0,021] | depende del peso de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Versiones | 0,244 [0,239; 0,249] | 0,256 [0,251; 0,262] | 0,256 [0,246; 0,266] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Mantenedores | 0,167 [0,162; 0,173] | 0,168 [0,163; 0,174] | 0,180 [0,170; 0,190] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Edad (años) | -0,069 [-0,075; -0,064] | -0,070 [-0,075; -0,065] | -0,105 [-0,115; -0,094] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | En GitHub | 0,007 [0,002; 0,012] | 0,006 [0,000; 0,011] | 0,017 [0,006; 0,027] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Palabras clave | -0,038 [-0,043; -0,033] | -0,039 [-0,044; -0,034] | -0,047 [-0,057; -0,036] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Dependencias de desarrollo | 0,172 [0,167; 0,177] | 0,172 [0,167; 0,177] | 0,165 [0,154; 0,175] | se mantiene dentro de los tramos |
| (c) sin los marcados por v1 | Fan-Out | Dependientes de desarrollo | 0,033 [0,028; 0,039] | 0,048 [0,043; 0,054] | 0,060 [0,050; 0,071] | se mantiene dentro de los tramos |

Cuánto achica la restricción de rango por sí sola (cociente combinado / población de Dependientes de desarrollo con el Fan-In): base 0,31; a 0,31; b 0,24; c 0,29. Los ρ de cada tramo, con su intervalo, están en `dentro_de_tramos.csv`.

## 7. P2 y G1 (lecturas)

| Población | Columna | Variable | épsilon² × 100 | L-B Versiones | L-B Dep. desarrollo | L-C | L-D Fan-In | L-D Fan-Out |
|---|---|---|---|---|---|---|---|---|
| P2 | base (la suya: Fan-In del registro) | Versiones | 5,49 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In del registro) | Mantenedores | 2,20 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | base (la suya: Fan-In del registro) | Edad (años) | 1,43 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | base (la suya: Fan-In del registro) | En GitHub | 1,13 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In del registro) | Palabras clave | 0,12 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | la relación es entre tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In del registro) | Dependencias de desarrollo | 0,02 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | base (la suya: Fan-In del registro) | Dependientes de desarrollo | 9,84 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | cambia de signo dentro de los tramos |
| P2 | base (la suya: Fan-In del registro) | Fan-Out | 0,39 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (a) Fan-In limpio | Versiones | 5,50 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In limpio | Mantenedores | 2,17 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In limpio | Edad (años) | 1,44 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In limpio | En GitHub | 1,08 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In limpio | Palabras clave | 0,10 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In limpio | Dependencias de desarrollo | 0,02 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (a) Fan-In limpio | Dependientes de desarrollo | 10,09 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (a) Fan-In limpio | Fan-Out | 0,36 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (b) sin los usados solo por su familia o su autor | Versiones | 8,70 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Mantenedores | 1,20 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Edad (años) | 2,03 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | la relación es entre tramos |
| P2 | (b) sin los usados solo por su familia o su autor | En GitHub | 1,58 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Palabras clave | 0,11 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Dependencias de desarrollo | 0,01 | menos que Versiones | menos que Dependientes de desarrollo | sin tendencia | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Dependientes de desarrollo | 24,55 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (b) sin los usados solo por su familia o su autor | Fan-Out | 0,69 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (c) sin los marcados por v1 | Versiones | 8,79 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Mantenedores | 1,15 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Edad (años) | 2,10 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | En GitHub | 1,56 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | Palabras clave | 0,10 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Dependencias de desarrollo | 0,00 | menos que Versiones | menos que Dependientes de desarrollo | sin tendencia | sin relación | se mantiene dentro de los tramos |
| P2 | (c) sin los marcados por v1 | Dependientes de desarrollo | 24,89 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sin los marcados por v1 | Fan-Out | 0,66 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Versiones | 5,60 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Mantenedores | 2,18 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Edad (años) | 1,47 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | En GitHub | 1,06 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Palabras clave | 0,11 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Dependencias de desarrollo | 0,03 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Dependientes de desarrollo | 10,37 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| P2 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Fan-Out | 0,31 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |
| G1 | base (la suya: Fan-In del registro) | Versiones | 4,20 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Mantenedores | 1,85 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Edad (años) | 2,22 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | En GitHub | 1,88 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Palabras clave | 0,72 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Dependencias de desarrollo | 0,41 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Dependientes de desarrollo | 16,52 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | base (la suya: Fan-In del registro) | Fan-Out | 0,32 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (a) Fan-In limpio | Versiones | 4,40 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | Mantenedores | 1,90 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | Edad (años) | 2,40 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | En GitHub | 1,80 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | Palabras clave | 0,67 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | Dependencias de desarrollo | 0,45 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (a) Fan-In limpio | Dependientes de desarrollo | 17,17 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | aparece solo dentro de los tramos |
| G1 | (a) Fan-In limpio | Fan-Out | 0,32 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (b) sin los usados solo por su familia o su autor | Versiones | 5,69 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Mantenedores | 1,94 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Edad (años) | 1,43 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | En GitHub | 1,78 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Palabras clave | 0,39 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Dependencias de desarrollo | 0,42 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Dependientes de desarrollo | 25,10 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (b) sin los usados solo por su familia o su autor | Fan-Out | 1,27 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (c) sin los marcados por v1 | Versiones | 7,97 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Mantenedores | 2,45 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Edad (años) | 1,50 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | En GitHub | 1,93 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (c) sin los marcados por v1 | Palabras clave | 0,38 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | la relación es entre tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Dependencias de desarrollo | 0,42 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Dependientes de desarrollo | 27,90 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sin los marcados por v1 | Fan-Out | 0,25 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | — |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Versiones | 5,67 | referencia | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Mantenedores | 2,21 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Edad (años) | 2,83 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | En GitHub | 1,93 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Palabras clave | 0,81 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Dependencias de desarrollo | 0,45 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | se mantiene dentro de los tramos | se mantiene dentro de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Dependientes de desarrollo | 18,50 | más que Versiones | referencia | sube con el tramo | se mantiene dentro de los tramos | depende del peso de los tramos |
| G1 | (c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior) | Fan-Out | 0,06 | menos que Versiones | menos que Dependientes de desarrollo | sube con el tramo | depende del peso de los tramos | — |

## 8. Qué lectura cambia en cada paso de la alineación

- **G3, base → a:** ninguna

- **G3, a → b:** L-D Edad (años) Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D En GitHub Fan-In: se mantiene dentro de los tramos → la relación es entre tramos; L-D Palabras clave Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos

- **G3, b → c:** L-D Edad (años) Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D En GitHub Fan-In: la relación es entre tramos → se mantiene dentro de los tramos; L-D Palabras clave Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Fan-Out Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos

- **P2, base → a:** L-D Palabras clave Fan-In: la relación es entre tramos → depende del peso de los tramos; L-D En GitHub Fan-Out: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Dependientes de desarrollo Fan-Out: cambia de signo dentro de los tramos → depende del peso de los tramos

- **P2, a → b:** L-C Dependencias de desarrollo: sube con el tramo → sin tendencia; L-D Dependencias de desarrollo Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Mantenedores Fan-Out: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Edad (años) Fan-Out: depende del peso de los tramos → la relación es entre tramos

- **P2, b → c:** L-D Dependencias de desarrollo Fan-In: depende del peso de los tramos → sin relación; L-D Edad (años) Fan-Out: la relación es entre tramos → depende del peso de los tramos

- **P2, a → c_sin_b:** L-D Mantenedores Fan-Out: depende del peso de los tramos → se mantiene dentro de los tramos

- **G1, base → a:** L-D Dependientes de desarrollo Fan-Out: se mantiene dentro de los tramos → aparece solo dentro de los tramos

- **G1, a → b:** L-D Edad (años) Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D En GitHub Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Palabras clave Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Dependientes de desarrollo Fan-Out: aparece solo dentro de los tramos → depende del peso de los tramos

- **G1, b → c:** L-D Edad (años) Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D En GitHub Fan-In: depende del peso de los tramos → se mantiene dentro de los tramos; L-D Palabras clave Fan-In: depende del peso de los tramos → la relación es entre tramos; L-D En GitHub Fan-Out: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Dependientes de desarrollo Fan-Out: depende del peso de los tramos → se mantiene dentro de los tramos

- **G1, a → c_sin_b:** L-D Fan-Out Fan-In: se mantiene dentro de los tramos → depende del peso de los tramos; L-D En GitHub Fan-Out: se mantiene dentro de los tramos → depende del peso de los tramos; L-D Dependientes de desarrollo Fan-Out: aparece solo dentro de los tramos → depende del peso de los tramos

## Lo que no se pudo calcular

- Intervalos que consideren que los paquetes de una misma cuenta se parecen: los de dentro de los tramos suponen paquetes independientes.
- tea.yaml de P2 como composición (2a no ha terminado); las marcas de v1 sí existen.
- Las métricas de JTMetrics fuera de su muestra.

## Límites

- El Fan-Out es el del perfil (`fan_out` de `fanin_population`), como en los análisis de ella y en x3.
- épsilon² se calcula con rangos; en una variable binaria (GitHub) no es comparable con la V de Cramér de ella.
- Dentro de un tramo el rango de Fan-In es angosto, y ρ se achica (restricción de rango).

## Verificaciones propias

| Verificación | Resultado | Detalle |
|---|---|---|
| Los cortes de strata.csv coinciden con su run_metadata.json | ok | 1, 4, 13, 50, 164, 454 |
| Reproduce within_strata_spearman.csv (G1, Fan-In del registro) | ok | diferencia máxima 9.7e-17; 680.373 paquetes |
| Reproduce between_strata.csv (H, épsilon², V y ρ con tramo) | ok | diferencia máxima 1.4e-16 |
| El H por tabla de este análisis es igual al de scipy en sus datos | ok | diferencia relativa máxima 7.8e-15 |
| x3 con familias cubre la columna (a) de P2 y G1 (Fan-In limpio ≥ 1) | ok | 668.424 de 668.424 |
| En P1, solo_familia_o_autor (x3 con familias) = solo_mismo_autor (x3), vacíos incluidos | ok | 295.069 paquetes |
| G3: la columna a está contenida en la base | ok |  |
| G3: la columna b está contenida en la a | ok |  |
| G3: la columna c está contenida en la b | ok |  |
| P2: la columna a está contenida en la base | ok |  |
| P2: la columna b está contenida en la a | ok |  |
| P2: la columna c está contenida en la b | ok |  |
| G1: la columna a está contenida en la base | ok |  |
| G1: la columna b está contenida en la a | ok |  |
| G1: la columna c está contenida en la b | ok |  |
| Alineación: cada columna = la anterior − las que salen + las que entran | ok |  |
| Con el Fan-In limpio ningún paquete sube de tramo | ok | 0 suben |
| G3 con el Fan-In limpio = las filas de x3 (G3 limpio) | ok | 295.069 y 295.069 |
| Muestra: nombres vacíos recuperados desde attempts.csv (paquetes como 'nan') | ok | 0 recuperados |
| Muestra: todos sus paquetes están en la población | ok | 2.312 paquetes |
| Los gráficos existen | ok | cajas_por_tramo.png, rho_dentro_de_tramos.png, epsilon2_entre_tramos.png |
