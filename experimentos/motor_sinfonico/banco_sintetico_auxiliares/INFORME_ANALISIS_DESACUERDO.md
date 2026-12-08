<!-- coderabbit-ai-generated:v1 -->

# Informe de análisis sintético de desacuerdo, consenso y abstención

## Dictamen y alcance

La implementación aislada reproduce los oráculos calculables de D01–D10 y permite describir desacuerdos y cobertura en este banco. El acuerdo no demuestra corrección y la discrepancia no identifica la candidata correcta. **No se declara una estrategia ganadora.** La aprobación corresponde a Will, después de auditoría independiente de Cris.

Rama: `coderabbit/use-preferred-name/68ba415c`. Base y padre directo obligatorio: `81d81785a1feba7d8c23e9700b75c88d656a9af3`. El commit resultante es el que contiene este informe; su SHA exacto consta en Git (`git log -1 --format=%H -- experimentos/motor_sinfonico/banco_sintetico_auxiliares/INFORME_ANALISIS_DESACUERDO.md`) y en el enlace de entrega. No se inserta un SHA en el propio contenido que lo determina.

Todos los archivos siguientes se **añaden**, ninguno se modifica, dentro de `experimentos/motor_sinfonico/banco_sintetico_auxiliares/`:

1. `analisis_desacuerdo.py`: diagnóstico aislado, métricas y trazas.
2. `fixtures_desacuerdo.py`: D01–D10, datos y expectativas prefijadas.
3. `comparar_desacuerdo.py`: ejecución y evaluación posterior con verdad sintética.
4. `test_analisis_desacuerdo.py`: pruebas automatizadas.
5. `resultados_desacuerdo_sinteticos.json`: resultados reproducibles.
6. `pruebas_desacuerdo_ejecutadas.txt`: salida completa de suites.
7. `INFORME_ANALISIS_DESACUERDO.md`: este informe.

Ningún motor, implementación histórica, fórmula, diseño aprobado o configuración se modificó. Se reutilizan `mask_for`, `calculate`, catálogo, políticas y métricas históricas del commit base. No hay selector adaptativo ni integración con el motor.

## Método y trazabilidad

El diagnóstico recibe exclusivamente X, guías y W o P. Las candidatas se orientan a conservación vocal: C, D_K, E, K=C+D_K directamente; B, R+=A−D_R, R−=A+D_R y A bajo hipótesis instrumental mediante complemento. D_R y A−B se consideran hipótesis vocales, no verdades. **La polaridad real de D_R es UNKNOWN**; un complemento no invierte la polaridad de una señal. K y las otras reconstrucciones llevan sus dependencias declaradas: no son votos independientes por definición.

Para cada pareja prefijada y canal, solo en la intersección nativa compatible: diferencia firmada, absoluta, media, mínimo y máximo; cuantiles 0,50 y 0,90 con rango `ceil(p*n)` sin interpolación; valores ordenados; mapas y perfiles por frecuencia y trama; celdas válidas de cada candidata, comparables, motivos y energía cubierta/excluida. La media ponderada por energía y su denominador se registran separadamente. Sin dos candidatas comparables hay abstención diagnóstica y valores no evaluables `null`; no se rellena la máscara con 0 o 0,5. Se rechazan comparaciones con método, rejilla, orientación o procedencia incompatibles. Las coordenadas son índices sintéticos, no Hz ni segundos. El resumen L/R usa sumas y conteos.

Se comparan parejas dentro de cada familia y entre familias, los grupos E/K y B/R+, y la agrupación histórica C/D_K/K/E frente a B/R+. Para las estrategias del catálogo histórico se registran políticas estricta y renormalizada, máscaras, votos y pesos efectivos, comparación de cada salida con sus votos y comparaciones prefijadas entre estrategias y políticas. La multiplicidad declarada se muestra aparte; una sola candidata no constituye consenso. P incluye las proyecciones sin limitar y conteos de limitación. W y P se calculan, registran y evalúan por separado. No se incorporan umbrales universales ni decisiones a partir del desacuerdo.

La evaluación posterior, separada de `diagnostic(x, guides, method)`, usa V e I para el oráculo y métricas históricas de error, fugas y cierre tanto en cobertura nativa como en intersecciones; se registran cobertura y denominadores. La prueba `test_aislamiento_oraculo` modifica V/I conservando X y las guías: cambia la evaluación, no el diagnóstico. No se usan la verdad, etiquetas, referencia externa ni errores en cálculo, pesos o abstención. El ejemplo de referencia externa equivocada solo se usa en la evaluación posterior. No se afirma independencia estadística de las familias.

## Resultados D01–D10

Medias del desacuerdo absoluto **por canal**, W y P presentados separadamente. El par es E/K salvo indicación C/E. En todos los casos L=R salvo D08. Son cifras redondeadas; el JSON conserva precisión y mapas. `NE` significa NO_EVALUABLE.

| Caso | W L / R | P L / R | Cobertura por canal | Observación sintética |
|---|---:|---:|---:|---|
| D01 | 0 / 0 | 0 / 0 | 1/1 | Error compartido E/K frente al oráculo: W 0,423814; P 0,3. |
| D02 | 0,847628 / 0,847628 | 0,6 / 0,6 | 1/1 | Errores opuestos; media fija 0,5 para P y W. Compensación de este fixture. |
| D03 | 0,211907 / 0,211907 | 0,15 / 0,15 | 4/4 | Pico localizado W 0,847628 y P 0,6; las otras tres celdas son cero. |
| D04 | 0 / 0 | 0 / 0 | 1/1 | E/K y B/R+ coinciden dentro de cada par; diferencia entre esas medias: W 0,847628, P 0,6. C y D_K son parciales y no entran en ese resumen. |
| D05 C/E | 0,847628 / 0,847628 | 0,6 / 0,6 | 1/1 | Divergencia entre componente y guía completa; no identifica cuál es correcta. |
| D06 | 0,847628 / 0,847628 | 0,6 / 0,6 | 1/1 | Lista E/K/K/K: media de seis pares W 0,423814 y P 0,3; un par único W 0,847628 y P 0,6. No son pruebas independientes. |
| D07 C/E | 0,211907 / 0,211907 | 0,15 / 0,15 | 2/3 | Tercera celda: UNA_CANDIDATA, sin comparación; la política renormalizada conserva un voto, la estricta se abstiene. |
| D08 | 0,847628 / 0 | 0,6 / 0 | 1/1 | Diferencia por canal; resumen por cuentas W 0,423814, P 0,3. |
| D09 | 0 / 0 | 0 / 0 | 1/1 | Referencia externa 0,2 frente a E/K: error P 0 y W 0,123814; frente al oráculo verdadero: P 0,3 y W 0,423814. El acuerdo con referencia P es engañoso. |
| D10 | NE / NE | NE / NE | 0/1 | X=0; ninguna comparación ni puntuación, abstención. |

Para D02, el promedio coincide con la verdad construida; no se infiere que promediar sea correcto en otros casos. D09 ilustra coincidencia accidental con referencia incorrecta. Los resultados de D04 no prueban acuerdo de todos los componentes de una familia.

## Validación ejecutada

Directorio: `experimentos/motor_sinfonico/banco_sintetico_auxiliares/`. Ubuntu 26.04.1 x86_64, Linux 6.18.56, Python 3.14.4, NumPy 2.5.5, sin servicios. La instalación aislada usó la versión ya fijada en `../requirements.txt`; no cambian las dependencias del repositorio. Al inicio el Python del sistema no tenía NumPy (`ModuleNotFoundError`, salida 1); se preparó un entorno temporal con el pin existente.

| Comando exacto | Ejecutadas | PASS | FAIL | ERROR | Salida |
|---|---:|---:|---:|---:|---:|
| `OPENBLAS_NUM_THREADS=1 /tmp/sgm-desacuerdo-env/bin/python -B -m unittest -v test_analisis_desacuerdo` | 26 | 26 | 0 | 0 | 0 |
| `OPENBLAS_NUM_THREADS=1 /tmp/sgm-desacuerdo-env/bin/python -B -m unittest -v test_banco` | 26 | 26 | 0 | 0 | 0 |
| `OPENBLAS_NUM_THREADS=1 /tmp/sgm-desacuerdo-env/bin/python -B -m unittest -v test_estrategias_combinacion` | 20 | 20 | 0 | 0 | 0 |

Las dos suites históricas se ejecutaron en este trabajo con sus archivos intactos y no dependen de los módulos nuevos. La suite nueva se ejecutó de nuevo después de ampliar las trazas. Los oráculos numéricos comparan con tolerancias absoluta y relativa de `1e-12`; los conteos y estados son exactos. Se cubren métodos, cobertura, ausencia, origen, fase/proyección limitada, permutaciones L/R y orden, diferencias locales, energía, políticas, duplicación y aislamiento de verdad. El registro adjunto conserva cada nombre de prueba y salida completa.

Dos ejecuciones independientes del generador con `--salida /tmp/desacuerdo-final-a.json` y `--salida /tmp/desacuerdo-final-b.json`, usando `OPENBLAS_NUM_THREADS=1 /tmp/sgm-desacuerdo-env/bin/python -B comparar_desacuerdo.py`, finalizaron con salida 0. `cmp /tmp/desacuerdo-final-a.json /tmp/desacuerdo-final-b.json` terminó con salida 0: bytes idénticos. SHA-256 del JSON publicado: `5235e3de75aa81a145052c521c6251a776135e5fc7ab2627057542fac2b4eabe`.

SHA-256 de entradas nuevas probadas:

- `analisis_desacuerdo.py`: `e137685c6af7ad2721dbe016a1cb7cc9ad5298393cbb175bc962b74ec5ceaa2a`.
- `fixtures_desacuerdo.py`: `9bef0bc47742f4343b9e93f546f68b9be0bc84cc161880a99d330717176f766c`.
- `comparar_desacuerdo.py`: `58066413183139fd88c95b4cebf57d375bf31c2e8458020718749269c0f808d2`.
- `test_analisis_desacuerdo.py`: `017e02a59180f71bc73c1ecea4b89771e25d63a999590c8b2bcd50ddb2cc0ef7`.

## Limitaciones, UNKNOWN y decisiones pendientes

Los coeficientes complejos independientes por celda no garantizan una STFT consistente. Estas pruebas respaldan comportamiento matemático sintético, no demuestran separación acústica, calidad perceptual, fase de una fuente real ni compatibilidad con todas las señales. D01–D10 son casos pequeños y preconstruidos; no son un estudio estadístico. El JSON es exhaustivo y voluminoso: su uso en Android de memoria limitada no se ha medido. La prueba de aislamiento comprueba las entradas de la API y una perturbación controlada, no constituye una prueba formal de seguridad.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:852f9651e62ca84b80f7ceac4785ed706f729d7a01db20f2d2a38cb5745df03e -->

**UNKNOWN:** polaridad real de D_R, dependencia y fiabilidad de familias en canciones, efecto audible y utilidad práctica de los indicadores, rendimiento en Android/Termux. **NOT_EXECUTED:** canciones, audio real, WAV/FLAC reales, escucha, Termux, integración y validación acústica. No se han detectado discrepancias con los oráculos prefijados del diseño en los fixtures ejecutados; eso no cierra la auditoría independiente. Cualquier uso en producción, nueva fase, selección, umbral o integración requiere decisión y autorización posteriores.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4c9d80f59edfb662375e82627e25a2d9301c111e4e1ffd9bef820971f1e46d63 -->

## Ampliación: D11 y evaluación en cobertura común

**Dictamen:** las dos observaciones quedan resueltas en el banco sintético, pendientes de auditoría independiente de Cris y aprobación de Will. La ampliación se publicó en `56a81ab69ac2f96a361c459f2985ea1ca84927bb`, cuyo padre directo es `aac6ef51403257071ee2e31c225ac015ed0845fd`, en `coderabbit/use-preferred-name/68ba415c`. El cierre documental parte del commit publicado y actualiza únicamente este informe. Las secciones anteriores conservan la evidencia de la implementación original.

**Archivos modificados en la ampliación original:** `fixtures_desacuerdo.py`, `comparar_desacuerdo.py`, `test_analisis_desacuerdo.py`, `resultados_desacuerdo_sinteticos.json`, `pruebas_desacuerdo_ejecutadas.txt` e `INFORME_ANALISIS_DESACUERDO.md`. No se añadieron archivos. Al retirar del JSON D11 y los campos nuevos, su contenido coincide íntegramente con la base: las entradas y los resultados anteriores D01–D10 se conservaron.

### Identificación del JSON auditado

- Archivo: `resultados_desacuerdo_sinteticos.json` en el commit `56a81ab69ac2f96a361c459f2985ea1ca84927bb`.
- Tamaño exacto: **51 151 695 bytes**. SHA-256: `7082cfd310353a9a8b87823ff9b72c946fc024023b41a0dc76c476febb3f0575`.
- **11 casos** bajo `fixtures.D01`–`fixtures.D11`, con resultados W y P separados. Hay **31 estrategias y 465 parejas** por caso, método y política. El bloque `evaluacion_cobertura_comun` reúne **42 284 registros de cobertura común** en total, contando cada fila L o R por separado: 40 920 entre estrategias y 1 364 entre políticas.

### D11: control positivo

Con X = 1 en cada celda, V sintética vale [0, 0,5, 1] en L y [1, 0, 0,5] en R; I = 1 − V. Las guías fijas E y K (C + D_K) corresponden a V en este fixture. Para esos tres valores, tanto el cociente de magnitudes W como la proyección P producen exactamente la referencia. Las guías son datos prefijados del fixture; ninguna estrategia recibe la referencia ni se ajusta a ella durante el cálculo.

| Método | Canal | Cobertura E/K | Desacuerdo máximo | Error máximo de ambas máscaras frente al oráculo |
|---|---|---:|---:|---:|
| W | L | 3/3 | 0 | 0 |
| W | R | 3/3 | 0 | 0 |
| P | L | 3/3 | 0 | 0 |
| P | R | 3/3 | 0 | 0 |

En las cuatro filas hay dos candidatos comparables (E y K), tres celdas evaluadas de tres (100 %) y error absoluto cero en cada celda para ambos candidatos. El estado de la pareja es `COMPARABLE`; el de cada canal, `EVALUABLE`. Rutas: `fixtures.D11.metodos.{W,P}.diagnostico.pares.E__K` y `fixtures.D11.metodos.{W,P}.evaluacion_posterior.E__K`.

D11 muestra acuerdo exacto y correcto frente a la referencia sintética. D01 muestra acuerdo con error compartido; D02, compensación al promediar errores opuestos; D09, coincidencia con una referencia incorrecta en P. La coincidencia de E y K en D11 no demuestra independencia estadística ni corrección fuera del fixture.

### Evaluación de estrategias sobre las mismas celdas

Cada método, política y fixture incluye las 465 parejas distintas del catálogo de 31 estrategias. También se compara cada estrategia estricta con su versión renormalizada. El orden de la pareja queda en la clave JSON: al comparar estrategias se ordenan los nombres; al comparar políticas se pone primero la estricta. Se registra cobertura nativa de ambas, intersección válida, intersección evaluada después de excluir celdas sin oráculo y sus respectivos conteos y porcentajes sobre el total de cada canal. Los índices indican las celdas exactas. Solo sobre la intersección evaluada se calculan MAE, MSE y máximo absoluto contra el oráculo de máscara por salida, así como primera menos segunda para cada métrica. Cuando la intersección evaluada es vacía, las métricas y sus diferencias son `null` y el estado es `NOT_EVALUABLE`. La evaluación nativa previa se conserva separada.

Ejemplo D07, `C_E_50` frente a `ind_C`. L y R se calcularon independientemente y dieron los mismos valores. La segunda estrategia tiene MAE, MSE y máximo cero en todas estas intersecciones; por eso los valores de la primera también son las diferencias:

| Método | Política | Cobertura nativa (C_E_50 / ind_C) | Intersección evaluada por canal | MAE | MSE | Máximo |
|---|---|---|---|---:|---:|---:|
| W | Estricta | 2/3 · 3/3 | 2/3 (66.66666666666667 %) | 0.10595344397816076 | 0.0224522645816665 | 0.2119068879563215 |
| W | Renormalizada | 3/3 · 3/3 | 3/3 (100 %) | 0.07063562931877383 | 0.014968176387777666 | 0.2119068879563215 |
| P | Estricta | 2/3 · 3/3 | 2/3 (66.66666666666667 %) | 0.07500000000000001 | 0.011250000000000003 | 0.15000000000000002 |
| P | Renormalizada | 3/3 · 3/3 | 3/3 (100 %) | 0.05000000000000001 | 0.007500000000000002 | 0.15000000000000002 |

Ruta: `fixtures.D07.metodos.{W,P}.evaluacion_cobertura_comun.entre_estrategias.{ESTRICTA,RENORMALIZADA}.C_E_50__ind_C.{L,R}`. En `entre_politicas.C_E_50`, estricta y renormalizada tienen diferencias de error cero cuando se evalúan sobre las mismas dos celdas, para W y P, en L y R. El MAE disminuye al incluir una tercera celda en este caso.

Se verificó que ambas salidas de cada pareja usan las mismas celdas de la intersección evaluada. D08 muestra que los resultados pueden diferir entre L y R. Los **3 844 registros `NOT_EVALUABLE`** pertenecen a D10: la mezcla es cero, no hay intersección válida y las métricas y sus diferencias son `null`. Por cada método y canal hay 465 en estricta, 465 en renormalizada y 31 entre políticas. No se encontraron intersecciones válidas descartadas por falta de oráculo.

### Orden de evaluación y uso del oráculo

- `diagnostic()` genera las salidas de candidatos y estrategias a partir de la mezcla, las guías y el método, antes de la evaluación posterior contra el oráculo.
- Dentro de `evaluate()` se calcula el oráculo antes de volver a construir las máscaras candidatas. Esa reconstrucción recibe la mezcla, las guías, la orientación y el método; no recibe el oráculo. El orden local de las llamadas no implica que el oráculo influya en la construcción.
- `compare_strategy_errors()` recibe las salidas ya calculadas por `diagnostic()`. La validez del oráculo solo restringe qué celdas de la intersección se puntúan; no cambia las salidas ni su cobertura nativa.

### Alcance de la verificación extractiva

Las cifras se verificaron mediante lectura local del archivo publicado y comprobaciones extractivas. Los 42 284 registros se contrastaron con las máscaras y entradas almacenadas: no se encontraron parejas ausentes, claves duplicadas ni inconsistencias de cobertura, índices, estado o métricas; el recálculo de lectura coincidió con tolerancia absoluta de `1e-15`. El orden de evaluación se verificó por inspección del código. No se regeneró el JSON ni se volvieron a ejecutar las suites. Esto documenta el cierre de las dos observaciones sintéticas; la auditoría final de Cris y la decisión de Will siguen pendientes.

### Pruebas y reproducibilidad de la ampliación original

En Ubuntu 26.04.1 x86_64, Linux 6.18.56, Python 3.14.4 y NumPy 2.5.5, desde esta carpeta:

```sh
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B -m unittest -v test_analisis_desacuerdo test_banco test_estrategias_combinacion > /tmp/sgm-d11-tests.txt 2>&1
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B comparar_desacuerdo.py --salida /tmp/sgm-d11-a.json
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B comparar_desacuerdo.py --salida /tmp/sgm-d11-b.json
cmp /tmp/sgm-d11-a.json /tmp/sgm-d11-b.json
```

Todos terminaron con código 0. Pasaron 30 pruebas de análisis (4 nuevas), 26 del banco y 20 de estrategias, sin errores, fallos ni omisiones. El registro incluye las salidas. Los dos JSON son idénticos. SHA-256: `7082cfd310353a9a8b87823ff9b72c946fc024023b41a0dc76c476febb3f0575`.

**Riesgos y límites:** métricas de coberturas distintas pueden ocultar diferencias de dificultad; no se infiere calidad de una cobertura mayor ni se generalizan resultados de casos construidos. El tamaño del JSON refleja que contiene todas las parejas y sus trazas. Son coeficientes sintéticos independientes y no demuestran consistencia STFT, separación acústica o calidad perceptual. La polaridad de D_R y la utilidad en canciones siguen `UNKNOWN`. Audio real, archivos de canciones, escucha, Termux e integración: `NOT_EXECUTED`. No se modificaron los motores ni se seleccionaron ganadores.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->
