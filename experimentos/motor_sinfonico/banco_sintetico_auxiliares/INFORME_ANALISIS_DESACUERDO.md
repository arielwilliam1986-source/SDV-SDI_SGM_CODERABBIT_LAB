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

## Ampliación: D11 y evaluación en cobertura común

**Dictamen:** las dos observaciones quedan resueltas en el banco sintético, pendientes de auditoría independiente de Cris y aprobación de Will. La base de esta ampliación y padre directo del commit final es `aac6ef51403257071ee2e31c225ac015ed0845fd`, en `coderabbit/use-preferred-name/68ba415c`. El SHA final se proporciona en la entrega; también puede consultarse con `git log -1 --format=%H -- INFORME_ANALISIS_DESACUERDO.md` desde esta carpeta en la revisión publicada. Las secciones anteriores conservan la evidencia de la implementación original.

**Archivos modificados:** `fixtures_desacuerdo.py`, `comparar_desacuerdo.py`, `test_analisis_desacuerdo.py`, `resultados_desacuerdo_sinteticos.json`, `pruebas_desacuerdo_ejecutadas.txt` e `INFORME_ANALISIS_DESACUERDO.md`. No se añadieron archivos. Al retirar del JSON D11 y los campos nuevos, su contenido coincide íntegramente con la base: las entradas y los resultados anteriores D01–D10 se conservaron.

### D11: control positivo

Con X = 1 en cada celda, V sintética vale [0, 0,5, 1] en L y [1, 0, 0,5] en R; I = 1 − V. Las guías fijas E y K (C + D_K) corresponden a V en este fixture. Para esos tres valores, tanto el cociente de magnitudes W como la proyección P producen exactamente la referencia. Las guías son datos prefijados del fixture; ninguna estrategia recibe la referencia ni se ajusta a ella durante el cálculo.

| Método | Canal | Cobertura E/K | Desacuerdo máximo | Error máximo de ambas máscaras frente al oráculo |
|---|---|---:|---:|---:|
| W | L | 3/3 | 0 | 0 |
| W | R | 3/3 | 0 | 0 |
| P | L | 3/3 | 0 | 0 |
| P | R | 3/3 | 0 | 0 |

D11 muestra acuerdo exacto y correcto frente a la referencia sintética. D01 muestra acuerdo con error compartido; D02, compensación al promediar errores opuestos; D09, coincidencia con una referencia incorrecta en P. La coincidencia de E y K en D11 no demuestra independencia estadística ni corrección fuera del fixture.

### Evaluación de estrategias sobre las mismas celdas

Cada método, política y fixture incluye las 465 parejas distintas del catálogo de 31 estrategias. También se compara cada estrategia estricta con su versión renormalizada. El orden de la pareja queda en la clave JSON: al comparar estrategias se ordenan los nombres; al comparar políticas se pone primero la estricta. Se registra cobertura nativa de ambas, intersección válida, intersección evaluada después de excluir celdas sin oráculo y sus respectivos conteos y porcentajes sobre el total de cada canal. Los índices indican las celdas exactas. Solo sobre la intersección evaluada se calculan MAE, MSE y máximo absoluto contra el oráculo de máscara por salida, así como primera menos segunda para cada métrica. Cuando la intersección evaluada es vacía, las métricas y sus diferencias son `null` y el estado es `NOT_EVALUABLE`. La evaluación nativa previa se conserva separada.

Ejemplo D07, `C_E_50` frente a `ind_C`. L y R se calcularon independientemente y dieron los mismos valores. La segunda estrategia tiene MAE, MSE y máximo cero en todas estas intersecciones; por eso los valores de la primera también son las diferencias:

| Método | Política | Cobertura común por canal | MAE | MSE | Máximo |
|---|---|---:|---:|---:|---:|
| W | Estricta | 2/3 (66,67 %) | 0,105953 | 0,022452 | 0,211907 |
| W | Renormalizada | 3/3 (100 %) | 0,070636 | 0,014968 | 0,211907 |
| P | Estricta | 2/3 (66,67 %) | 0,075 | 0,01125 | 0,15 |
| P | Renormalizada | 3/3 (100 %) | 0,05 | 0,0075 | 0,15 |

Comparadas entre sí sobre las mismas dos celdas, las políticas de `C_E_50` tienen diferencias de error cero en W y P: la caída del MAE en tres celdas se debe a que entra una celda adicional en este caso, no a un cambio en el resultado de las dos celdas compartidas. D08 identifica métricas distintas según el canal; D10 no tiene celdas evaluables. Las métricas entre métodos no se restan ni se agregan. El oráculo se calcula después de generar las máscaras; su ausencia no cambia la cobertura nativa ni las celdas comunes.

### Pruebas y reproducibilidad de la ampliación

En Ubuntu 26.04.1 x86_64, Linux 6.18.56, Python 3.14.4 y NumPy 2.5.5, desde esta carpeta:

```sh
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B -m unittest -v test_analisis_desacuerdo test_banco test_estrategias_combinacion > /tmp/sgm-d11-tests.txt 2>&1
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B comparar_desacuerdo.py --salida /tmp/sgm-d11-a.json
OPENBLAS_NUM_THREADS=1 /tmp/sgm-d11/bin/python -B comparar_desacuerdo.py --salida /tmp/sgm-d11-b.json
cmp /tmp/sgm-d11-a.json /tmp/sgm-d11-b.json
```

Todos terminaron con código 0. Pasaron 30 pruebas de análisis (4 nuevas), 26 del banco y 20 de estrategias, sin errores, fallos ni omisiones. El registro incluye las salidas. Los dos JSON son idénticos. SHA-256: `7082cfd310353a9a8b87823ff9b72c946fc024023b41a0dc76c476febb3f0575`.

**Riesgos y límites:** métricas de coberturas distintas pueden ocultar diferencias de dificultad; no se infiere calidad de una cobertura mayor ni se generalizan resultados de casos construidos. El JSON de unos 51 MB contiene todas las parejas y sus trazas. Son coeficientes sintéticos independientes y no demuestran consistencia STFT, separación acústica o calidad perceptual. La polaridad de D_R y la utilidad en canciones siguen `UNKNOWN`. Audio real, archivos de canciones, escucha, Termux e integración: `NOT_EXECUTED`. No se modificaron los motores ni se seleccionaron ganadores.


<!-- /coderabbit-ai-generated:v1 -->
