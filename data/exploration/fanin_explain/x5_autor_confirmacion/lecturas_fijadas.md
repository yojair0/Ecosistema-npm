# x5: lecturas fijadas antes de correr

**Exploratorio-confirmatorio: confirma x4 con datos y diseños nuevos; no cambia ninguna decisión.**

Este texto se escribió y se congeló (SHA-256 en `lecturas_fijadas.sha256`) antes de correr cualquier bloque. No se
cambia después. Lo que se vea después de correr va en la sección "Visto después, sin prueba" del reporte.

**Población principal (la de x4):** G3 limpio con algún dependiente de otra cuenta (`solo_mismo_autor` = no), con el
Fan-In de otros autores. **Medida 1:** ρ de Spearman entre el Fan-In del paquete y el promedio del log del Fan-In de los
demás paquetes de su cuenta, con intervalo del 95% por bootstrap por cuenta (1.000 réplicas). **Medida 2:** ICC del
log del Fan-In entre cuentas, frente a 1.000 permutaciones. Semilla 20261124.

**Criterio doble** (B2, B4, A1 y A3): (i) el ICC supera el máximo de las 1.000 permutaciones; (ii) el intervalo del
95% de |ρ de la medida 1| − |ρ de Versiones| (mismo subconjunto, mismas réplicas) queda entero sobre 0.

## Regla global de síntesis
- A2 se cumple si su lectura es "el autor predice más que el perfil del paquete" o "el autor predice más que todo lo
  anterior" ("depende del peso de los años" no se cumple). A1 se cumple solo con "se replica". B1 se cumple con "el
  autor agrega algo más allá del perfil".
- **"Confirmado"**: se cumplen A2, A1 y B1.
- **"Confirmado en parte"**: se cumple solo una de A1 o A2. Si se cumplen A1 y A2 pero no B1: **"confirmado en
  parte, sin B1"**.
- **"No confirmado"**: fallan A1 y A2.
- B2, B3 y B4 se informan como robustez y no entran en la regla.
- Mientras A1 esté pendiente, el reporte dice **"síntesis pendiente de A1"** y muestra solo lo que ya se cumple.

## B. Amenazas, en la población principal (subconjunto con cuentas de 2 o más paquetes)
**B1, más allá del perfil.** Regresión lineal sobre rangos (rangos promedio). Modelo 0: rango del Fan-In sobre las 7
variables del perfil y el Fan-Out. Modelo 1: lo mismo más la medida 1 (el promedio de los demás paquetes de la
cuenta). ΔR² = R²₁ − R²₀. Referencia: 1.000 permutaciones de las cuentas; en cada una, la medida 1 se recalcula con
cuentas al azar (mismos tamaños) y se reajusta el modelo 1. Como dato, el intervalo de ΔR² por bootstrap por cuenta
(con modelos anidados ΔR² no puede ser negativo, así que ese intervalo no sirve como criterio; se cambió antes de
congelar estas lecturas). ICC por cuenta de los residuos del modelo 0, frente a 1.000 permutaciones.
- "el autor agrega algo más allá del perfil": el ΔR² observado supera el máximo de las permutaciones **y** el ICC
  residual supera el máximo de su permutación.
- Si se cumple solo una: "el autor agrega algo en parte" (se dice cuál). Si ninguna: "el autor no agrega más allá
  del perfil".

**B2, uso conjunto a nivel de cuenta.** El Fan-In B2 de un paquete p de la cuenta a cuenta las cuentas dependientes
distintas b (observadas, b ≠ a) cuyo conjunto de paquetes depende de un solo paquete de a, que es p. Población: la
principal con Fan-In B2 ≥ 1. Con el criterio doble: las dos, "x4 se sostiene sin el uso conjunto"; una, "x4 se
sostiene en parte sin el uso conjunto"; ninguna, "x4 no se sostiene sin el uso conjunto". **Que x4 no se sostenga sin
el uso conjunto no prueba que el efecto sea artificial: usar varios paquetes del mismo autor también puede ser
confianza en el autor. B2 es una cota conservadora.**

**B3, por tamaño de cuenta** (paquetes de la cuenta en la población: 2 a 3, 4 a 10, 11 a 100, más de 100). Medidas 1
y 2 dentro de cada banda, con la permutación dentro de la banda. **Descriptivo, sin lectura.** La banda de más de 100
paquetes (37 cuentas) se informa sin interpretarla.

**B4, sin cuentas en ráfaga** (definición y umbrales de la etapa 4). Salen todos los paquetes de las cuentas con algún
paquete en ráfaga en 3c. Con el criterio doble: "x4 se sostiene sin las cuentas en ráfaga", "x4 se sostiene en parte
sin las cuentas en ráfaga" o "x4 no se sostiene sin las cuentas en ráfaga". Como dato: sacar solo los paquetes en
ráfaga.

## A2. Predicción hacia adelante (población principal)
Predictor: el promedio del log del Fan-In de otros autores de los paquetes de su cuenta en la población creados
**estrictamente antes** que él (por `created_s`; los creados en el mismo segundo no se cuentan entre sí). **El Fan-In
de los anteriores es el de hoy, no el del momento de publicar el paquete.** ρ de Spearman con el Fan-In del paquete
dentro de cada año de creación (años con n ≥ 4), combinado con z de Fisher de dos formas: ponderado por n − 3 y con
los años pesando igual. Referencias: Versiones y Dependientes de desarrollo, con el mismo combinado. Intervalos por
bootstrap por cuenta, pareados.
- "el autor predice más que el perfil del paquete": el intervalo de |ρ del predictor| − |ρ de Versiones| queda entero
  sobre 0; "el autor predice más que todo lo anterior": además supera a Dependientes de desarrollo; si no supera a
  Versiones: "el autor no predice más que el perfil". La lectura vale solo si las dos ponderaciones coinciden; si no,
  **"depende del peso de los años"**.
- Sensibilidad, como dato: el promedio de los anteriores sin los dependientes que también usan el paquete que se
  predice (con log(1 + ·), y el predictor principal también con log(1 + ·) al lado).

## A3. Réplica con descargas (diseño; se corre cuando existan las descargas de la VM)
Medidas 1 y 2 de x4 en la población principal, con log(1 + descargas) en lugar del Fan-In. Con el criterio doble: las
dos, "se replica con descargas"; una, "se replica en parte con descargas"; ninguna, "no se replica con descargas".

## A1. Réplica en familias (P2, después de x3 con familias)
x4 en P2 con el Fan-In "otros" (ni de la misma familia ni de la misma cuenta). Predicción: (i) el ICC entre cuentas
supera el máximo de 1.000 permutaciones; (ii) la medida 1 supera a Versiones, con el intervalo de la diferencia
entero sobre 0. Las dos: **"se replica"**; una: **"se replica en parte"**; ninguna: **"no se replica"**. Riesgo
declarado ahora: en P2 la cuenta y la familia casi coinciden y el uso conjunto puede pesar más que en G3; por eso se
informa también A1 con la definición de B2, como dato.

## C. Otras verificaciones
**C1** (en `strata_relations`): el tamaño del ρ combinado dentro de los tramos, con su intervalo, al lado de L-D; no
cambia ninguna lectura. **C2**: cuentas con 2 o más paquetes en la muestra de JTMetrics, por tramo, con las cuentas
de 3c y 2c; solo conteos, sin nombres.
