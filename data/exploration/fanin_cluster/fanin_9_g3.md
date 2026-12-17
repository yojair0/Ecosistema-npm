# Paquetes con Fan-In exactamente 9: G3, sin familias

Generado 2026-11-09 14:58. Fan-In del registro. Grupo de control: los paquetes con Fan-In 8 y 10.

## 1. ¿Hay un exceso?

Lo esperado para cada valor es el promedio geométrico de sus dos vecinos; una razón cercana a 1 es normal, y muy por encima de 1 es un exceso.

| Fan-In | Paquetes | Esperado según los vecinos | Razón |
|---|---|---|---|
| 5 | 8.186 | 8.483 | 0,96 |
| 6 | 5.776 | 6.111 | 0,95 |
| 7 | 4.562 | 4.750 | 0,96 |
| 8 | 3.907 | 5.985 | 0,65 |
| 9 ← | 7.852 | 3.029 | 2,59 |
| 10 | 2.349 | 3.903 | 0,60 |
| 11 | 1.940 | 1.980 | 0,98 |
| 12 | 1.669 | 1.679 | 0,99 |
| 13 | 1.453 | 1.441 | 1,01 |
| 14 | 1.245 | 1.289 | 0,97 |
| 15 | 1.143 | 1.153 | 0,99 |

Con Fan-In 9 hay 7.852 paquetes, contra 3.029 esperados: un exceso de unos 4.823.

## 2. Su perfil, frente a sus vecinos

| Medida | Fan-In 8 | Fan-In 9 (el grupo) | Fan-In 10 |
|---|---|---|---|
| Paquetes | 3.907 | 7.852 | 2.349 |
| Creados en 2024 | 21,1% | 65,6% | 7,9% |
| Creados en 2025 o 2026 | 3,0% | 1,3% | 2,3% |
| Versiones (mediana) | 8,0 | 1,0 | 12,0 |
| Con una sola versión | 21,6% | 65,2% | 8,5% |
| En GitHub | 81,4% | 54,3% | 90,3% |
| Fan-Out (mediana) | 2,0 | 18,0 | 1,0 |
| Fan-Out igual a 9 | 1,4% | 0,5% | 1,7% |
| Fan-Out entre 5 y 17 | 16,2% | 7,0% | 17,0% |

Muestra de nombres con Fan-In 8: `advanced-map-initialized`, `apostrophe`, `basic-aut-fdhentreication-system`, `devsig-jeff-mcglynn`, `flesch`, `grunt-bytesize`, `mysql-ssh`, `prisma-dr.-sara`, `pull-stream-to-async-iterator`, `stremio-addons`, `tech-trend-lew`, `use-voice-recorder`

Muestra de nombres con Fan-In 9: `@spore-sdk/core`, `analsorhost-simple-bs-sharon-streich`, `argparse-emilio-breitenberg`, `bootstrap-hope-mayer`, `disbot-ts-dr.-freddie`, `massa-web3-randal-zulauf`, `ora-dr.-darren`, `sizeitup-miss-jessie`, `sprucecss-violet-reinger`, `tie-logger-christopher-wilkinson`, `tie-logger-ms.-marilyn`, `tiny-skeleton-loader-react`

Muestra de nombres con Fan-In 10: `evergreen-layers`, `image-filter-core`, `import-export`, `ligula_tenet`, `multicall-few-v3-sdk-1`, `parsegraph-method`, `powerbi-visuals-api`, `react-clonewithprops`, `s3-client`, `sockjs-client-ws`, `x2node-common`, `zhipu-ai-provider`

## 3. Sus dependientes

| Medida | Fan-In 8 | Fan-In 9 (el grupo) | Fan-In 10 |
|---|---|---|---|
| Paquetes revisados | 3.907 | 7.852 | 2.349 |
| Conteo distinto del Fan-In (debería ser 0) | 4 | 6 | 9 |
| En un conjunto de dependientes idéntico compartido por 5 o más | 0,7% | 0,2% | 1,5% |
| Conjuntos idénticos así | 2 | 2 | 4 |
| Dependientes que son del mismo grupo | 14,3% | 62,6% | 0,3% |
| Con al menos una dependencia recíproca | 15,2% | 63,2% | 0,9% |
| En ciclos de dependencias | 15,2% | 63,3% | 0,9% |
| Dependientes distintos | 25.288 | 29.411 | 21.756 |
| Dependientes que pasaron la limpieza (en A) | 97,7% | 98,2% | 97,3% |
| Dependientes creados en 2024 | 13,7% | 26,7% | 11,7% |

Los conjuntos idénticos más grandes con Fan-In 9:

| Paquetes que lo comparten | Ejemplos de esos paquetes | Ejemplos de sus dependientes |
|---|---|---|
| 11 | `babel-plugin-constant-folding`, `babel-plugin-dead-code-elimination`, `babel-plugin-eval` | `@boundless-inc/mobiledoc-dom-renderer`, `@cdevine49/react-numeric-input`, `babel-core-flint` |
| 7 | `altmeme`, `bering-tea1`, `bering-tea2` | `locker-alt`, `locker2`, `nft-price-checker` |

## Cómo leerlo

- **Uso real:** el grupo se parece a sus vecinos en las tres secciones.
- **Red artificial:** exceso claro en la sección 1, perfil distinto de los vecinos en la 2, y en la 3 muchos paquetes con el mismo conjunto de dependientes, dependientes del mismo grupo, dependencias recíprocas o ciclos, mucho más que en los vecinos.
- Si el conteo de la sección 3 difiere del Fan-In, revisar eso antes de interpretar.
