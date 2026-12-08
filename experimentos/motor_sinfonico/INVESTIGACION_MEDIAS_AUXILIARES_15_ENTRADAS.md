<!-- coderabbit-ai-generated:v1 -->

# Investigación: integración de 15 entradas y medias auxiliares SDV/SDI

Dirigido a Will y Cris. **Estado: investigación y diseño documental para revisión; implementación no autorizada.** No se ejecutaron el motor, pruebas nuevas, canciones ni audio real. No se establece un ganador ni una fórmula definitiva. Referencia: repositorio SDV-SDI_SGM_CODERABBIT_LAB, rama `coderabbit/use-preferred-name/68ba415c`, commit `0bba0a791148471cca2c4d2b70d3439a69e54120`.

## 1. Dictamen y alcance de la propuesta

La estructura aprobada tiene quince entradas: Mix, cuatro pares base y tres componentes de cada familia auxiliar. Las medias propuestas pueden construirse como **señales guía** y compararse con B/E y con las reconstrucciones por separado. Integrarlas en las máscaras auxiliares es una hipótesis concreta y verificable; aún no hay evidencia de que esas medias conserven mejor la voz o el instrumental en una canción.

El código actual acepta los quince roles del esquema 2, pero **solo B y E participan en las máscaras auxiliares**. A, D_R, C y D_K se leen y registran como referencias. Usar también esas cuatro señales para el cálculo cambiaría el comportamiento anterior de las máscaras auxiliares y potencialmente las salidas; es una propuesta futura, no una reparación ya efectuada. Las fórmulas de M0/M1 podrían permanecer intactas. Este nuevo encargo define una sola terna por familia y cuatro pares completos; el inventario anterior de dos modelos por familia y Multichannel correspondía a otro planteamiento. No se concluye que los archivos reales ya disponibles cumplan el nuevo inventario.

**Estados:** comportamiento actual respaldado por código; relaciones y beneficios de las medias son hipótesis; comparación de integración y efecto auditivo **UNKNOWN**; cualquier implementación y audio real **NOT_EXECUTED**. El estudio previo y su banco sintético ayudan a diseñar pruebas, pero no prueban estas medias complejas aplicadas al motor completo.

## 2. Las 15 entradas en el motor actual

La tabla asigna funciones de esquema 2. Son roles del manifiesto, no una afirmación de que ya se hayan comprobado los archivos.

| Entradas | Cantidad | Uso actual |
|---|---:|---|
| Mix estéreo M | 1 | Fuente de la STFT del Mix y referencia del residual. |
| BS-Roformer vocal/instrumental | 2 | Primera pareja del estimador base. |
| Mel-Band vocal/instrumental | 2 | Segunda pareja del estimador base. |
| PolarFormer vocal/instrumental | 2 | Tercera pareja del estimador base. |
| Sub-Roformer vocal/instrumental | 2 | Cuarta pareja del estimador base. |
| Reverb B: instrumental | 1 | Guía auxiliar instrumental para SDV. |
| Reverb A: restored; D_R: no-reverb vocal | 2 | Validadas y registradas, sin alimentar actualmente la máscara. |
| Karaoke E: vocals-full | 1 | Guía auxiliar vocal para SDI. |
| Karaoke C: vocals-back; D_K: vocals-lead | 2 | Validadas y registradas, sin alimentar actualmente la máscara. |

D_R y D_K son señales diferentes. Conservar cada terna de la misma familia, modelo y proceso; el manifiesto identifica las funciones, pero el código no autentica por sí mismo la identidad del contenido. [Inventario y selección de roles](motor_sinfonico.py#L25-L29); [lectura y validación](motor_sinfonico.py#L74-L124).

**Máscara base:** M0 calcula para cada pareja una razón de magnitudes con exponente 1,8 y promedia los votos válidos; M1 usa log-razones, mediana, pesos por distancia y suavizado frecuencial. Sin evidencia base el valor es 0,5 según sus reglas. La máscara instrumental base es el complemento de la vocal. [M0 y combinación actual](mascaras.py#L4-L38), [M1](mascara_m1.py#L10-L38).

**Apoyos actuales:** para guía compleja G y Mix complejo X, por canal, frecuencia y trama, la máscara es `q(G) = |G|^1,8 / (|G|^1,8 + |X−G|^1,8)`; se considera válida si el denominador supera 10⁻¹⁰. En esquema 2, G=B orienta el instrumental a retirar para SDV y G=E la voz a retirar para SDI. Si el apoyo no es válido en una celda, `blend` conserva la base. Los perfiles existentes son `base-sola` 0/0, `denso-duro` 1/4–1/4 y `voces-multiples` 1/4–1/3 como pesos externos Reverb/Karaoke. Se aplican sus complementos al espectro del Mix; no se suman máscaras al audio. [Render](motor_sinfonico.py#L211-L238).

FFT 4096, salto 1024, Hann periódica y bloques de 32 tramas; canales separados y síntesis OLA. El motor mide `residual = Mix − SDV − SDI` desde las salidas; no lo exporta como WAV ni lo distribuye. Las salidas actuales son WAV Float32 y tienen la longitud del Mix. [Síntesis](audio_dsp.py#L25-L94), [medición y salida](motor_sinfonico.py#L241-L317).

## 3. Análisis matemático de las dos medias

Operaciones complejas en la misma rejilla STFT o equivalentes muestra a muestra con tratamiento de bordes idéntico; no promediar magnitudes como si fueran espectros complejos. Denotemos B instrumental, A restored, D_R voz no-reverb, E vocals-full, C backs y D_K lead.

### Reverb: guía instrumental

- Reconstrucción propuesta: `R = A − D_R`.
- Diferencia: `ΔR = R − B`.
- Media: `I_R = (B + R) / 2 = B + ΔR / 2`.

La relación `R ≈ B` es una hipótesis para analizar, no una identidad garantizada por los nombres de las pistas. R puede conservar o perder contenido distinto al de B; la resta puede cancelar o reforzar componentes si difieren fase, polaridad, niveles, reverberación o errores de separación. I_R queda a mitad de camino en el espacio complejo: puede reducir un error opuesto de las dos estimaciones, conservar un error común o cancelar información útil; no corrige automáticamente ninguna de ellas. La orientación y polaridad física de D_R siguen **UNKNOWN**. Como diagnóstico de polaridad se puede comparar también `A + D_R` sin invertir ni modificar los originales; un residuo menor frente a B no demuestra por sí solo cuál signo es correcto.

**Comparación directa propuesta para SDV:** `M − B`, `M − R` y `M − I_R`. Por linealidad, el tercer candidato es la media de los otros dos en precisión ideal, con igual tratamiento de bordes. Si B o R arrastra voz, su resta puede llevarse esa voz o sus colas; si omite instrumentos, estos pueden quedar en SDV. La naturalidad y la conservación de reverberación vocal son **UNKNOWN** hasta la escucha y comparación con referencias adecuadas.

### Karaoke: guía vocal

- Reconstrucción propuesta: `K = C + D_K`.
- Diferencia: `ΔK = K − E`.
- Media: `V_K = (E + K) / 2 = E + ΔK / 2`.

Will observó previamente que C+D_K se aproxima a E; no se ha medido aquí. K y E son estimaciones relacionadas, no dos fuentes independientes. La suma C+D_K puede reforzar contenido compartido o cancelar componentes con fase opuesta; la media puede diluir una voz captada solo por una representación, conservar errores comunes o reducir discrepancias opuestas. C y D_K pueden ser útiles en regiones específicas aun si el conjunto los difumina; no se asume que deban ser equivalentes a una voz completa.

**Comparación directa propuesta para SDI:** `M − E`, `M − K` y `M − V_K`. También en precisión ideal la última es el promedio de las dos anteriores. Una voz ausente de la guía puede quedar en SDI; un instrumento presente en la guía puede quitarse de SDI. No se puede determinar bleeding ni naturalidad por la cercanía entre E y K.

La división por dos está autorizada como parte de las **hipótesis de media**; no propone normalizar ni cambiar la ganancia de los WAV de entrada. Tampoco impide que las señales intermedias superen el rango nominal. No se modifica ningún archivo original.

## 4. Alternativas para integrar las cuatro parejas base

Ninguna alternativa está aprobada para implementación. En todas se conserva la identidad de las 15 entradas, los cuatro pares y el Mix. M0 y M1 permanecen como estimadores base; no se introduce M2. Los pesos exteriores y perfiles existentes se fijan como control, sin ajustar automáticamente.

| Alternativa de comparación | Cálculo | Consecuencias y límites |
|---|---|---|
| **Control actual** | Base M0 o M1; q(B) para SDV y q(E) para SDI con perfiles actuales. | Referencia reproducible para saber qué cambia. |
| **Media de señales** | Formar I_R y V_K con suma y resta complejas; aplicar q(I_R) y q(V_K) como candidatas auxiliares. Mezclarlas con las máscaras base con los pesos exteriores existentes. | Incorpora los seis componentes; fase y cancelaciones afectan la señal antes de q. Es una propuesta de cambio al apoyo, no a M0/M1. |
| **Media de máscaras** | Calcular por separado q(B), q(R), q(E), q(K) y evaluar la media fija de las dos máscaras válidas dentro de cada familia. | La fórmula no es equivalente a la media de señales: q es no lineal. Debe definirse cómo tratar cobertura parcial antes de implementarla; la media no convierte votos correlacionados en independientes. |
| **Candidatas separadas** | Con base fija, comparar q(B) con q(R), y q(E) con q(K), en corridas o variantes separadas. | Permite observar contribuciones sin asumir que mezclarlas mejora el resultado. |
| **Resta directa como referencia** | Comparar M−B, M−R, M−I_R y las tres restas vocales indicadas. | Estas señales restadas son candidatas de comparación; no equivalen en general a las salidas del motor, que aplica una máscara real al Mix. |

Para describir la alternativa de media de señales, sea `m_B` la máscara vocal base. Con q(I_R) instrumental y q(V_K) vocal, y **solo donde esos apoyos son válidos**, se mantendrían los pesos ya existentes:

- `SDV_STFT = [1 − ((1−w_R)·(1−m_B) + w_R·q(I_R))] · X`.
- `SDI_STFT = [1 − ((1−w_K)·m_B + w_K·q(V_K))] · X`.

Estas son expresiones de diseño por bin y canal antes de OLA, no código nuevo. Con apoyo inválido se propone preservar el fallback actual a la base, pero su comportamiento con las señales derivadas debe especificarse y probarse. Con `base-sola` ambos pesos son cero: los apoyos no afectan la salida. Sin evidencia base, M0/M1 mantienen sus reglas actuales. Los WAV de salida se sintetizarían usando la misma OLA y formato actual; no se afirma que una STFT nueva de esas salidas tenga exactamente las máscaras originales.

Una máscara real acotada aplica una fracción del coeficiente complejo del Mix por bin: no puede recuperar por sí sola una fuente cuyo coeficiente requiera una fase o amplitud que no esté representada por esa fracción, por ejemplo ante cancelación entre fuentes. El suavizado de M1 y la síntesis también deben evaluarse sin atribuirles garantías de separación.

## 5. Reconstrucción, residual y riesgos

En las restas directas, si `SDV=M−I_R` y `SDI=M−V_K`, entonces `residual = M−SDV−SDI = I_R + V_K − M`. Esta identidad no establece separación: las guías pueden duplicar o dejar fuera la misma información. En el motor de máscaras, la discrepancia depende de las máscaras de ambas ramas y la síntesis; cambiar apoyos puede cambiar el residual aunque su fórmula siga igual. Un residual pequeño o una suma cercana al Mix **no prueban** que no haya bleeding, ni que se preserven detalles.

Riesgos a medir por separado en L/R: cancelación o refuerzo en las sumas complejas; señales de fases o polaridades distintas; colas vocales retiradas del SDV o retenidas en SDI; pérdida de guitarras, transitorios o detalles vocales; instrumentos contaminando guías vocales; fuentes compartidas entre guías que generan confianza engañosa; bins sin energía o con denominador cercano a cero; diferencias de máscara entre canales e imagen estéreo; diferencias entre operación por bloques y límites de la señal. Las mezclas de señales y mezclas de máscaras se comparan por separado, no se tratan como equivalentes.

## 6. Plan de validación sintética propuesto — NOT_EXECUTED

Antes de ejecutar cualquier variante: fijar entradas, generador, parámetros, tolerancias numéricas, cobertura y criterios; identificar hashes y versión. No usar el oráculo sintético para seleccionar o ajustar guías o pesos. Conservar los archivos y resultados existentes, y evitar cualquier procesamiento de canciones sin nueva autorización.

1. **Identidades algebraicas:** fixtures con V e I conocidas, M=V+I y ternas para las que B=R y E=K; verificar que ambas medias coinciden con sus candidatas. Añadir casos donde las diferencias sean conocidas y comprobar `I_R−B=ΔR/2` y `V_K−E=ΔK/2`.
2. **Fase, polaridad y no linealidad:** generar señales complejas con coincidencia, desfase, signo contrario y errores compartidos u opuestos. Verificar por valores calculados a mano cuándo se atenúan o refuerzan, incluyendo q(media de señales) frente a media de q. Incluir posibles sumas >1 y denominadores cero o muy pequeños; no corregir polaridad ni inventar valores como evidencia.
3. **Ramas y controles:** mismas cuatro parejas y Mix para B, R, media, E, K, media; contraste con control B/E y con base sola, usando perfiles y parámetros fijos. Verificar M0 y M1 frente a sus garantías originales y que los cambios afecten solo al apoyo propuesto. Probar individualmente C, D_K, A y D_R como controles experimentales orientados, sin asumir que una componente es una fuente completa ni que deba incluirse indiscriminadamente.
4. **Bloques y estéreo:** impulsos al inicio, final y fronteras, silencios, longitudes cortas y superiores a un bloque, cambio de tamaño de bloque solo como prueba de invariancia técnica sin modificar el parámetro de producción; entradas L/R diferentes y permutación de canales. Comparar OLA y residual escrito con tolerancias justificadas por dtype; validar entradas sin cambios mediante hashes.
5. **Medidas:** por rama y canal, pico, RMS y energía de ΔR/ΔK en ventanas y bandas, fase relativa donde sea evaluable, diferencia entre candidatas y error de reconstrucción Mix−SDV−SDI. Con referencias aisladas sintéticas conocidas, medir error de SDV y SDI, voz residual e instrumentos perdidos, además de su cobertura. Para señales silenciosas o sin denominador suficiente registrar NO_EVALUABLE. Fijar tolerancias para errores de redondeo y no usar un umbral arbitrario como medida de calidad.
6. **Escucha posterior, bajo autorización:** comparar los mismos pasajes y condiciones estéreo con referencias disponibles: timbre, reverberación y colas, coros, guturales, ataques, guitarras, voz fantasma y estabilidad espacial. La comparación numérica sintética no reemplaza la escucha ni demuestra calidad en canciones.

Las pruebas previas del banco de coeficientes complejos D01–D11 son evidencia de comportamientos sintéticos concretos, no de una STFT realizable ni de la integración de estas medias en el motor. [Informe de ese banco](banco_sintetico_auxiliares/INFORME_ANALISIS_DESACUERDO.md).

## 7. Cambios futuros y decisiones

Si Will autoriza una implementación después de la auditoría, habría que diseñar: lectura de A/D_R/C/D_K como señales de proceso; generación de R, K e hipotéticas medias en memoria por bloques sin modificar entradas; cálculo y mezcla de máscaras bajo políticas explícitas de validez; pruebas que preserven M0/M1, OLA y los 15 roles; procedencia que registre fórmula, familias, modelos, parámetros y hashes. Cambiar cuáles señales participan puede también afectar el alcance de la evidencia de alineación que exige actualmente el motor; no se propone generar offsets ni introducir nuevos bloqueos. La simplificación de evidencia solicitada por Will está **pendiente de implementación**: el código actual exige evidencia externa y ciertos indicios bloquean la ejecución. El contrato anterior de la Base Universal exigía verificar alineación; una futura simplificación autorizada cambiaría esa garantía y deberá documentarse como tal, sin asegurar alineación no observada. No se modifica aquí.

Decisiones pendientes: autorizar o descartar cada alternativa tras revisión de Cris; confirmar semántica y procedencia de cada terna sin cruzar modelos; definir la política de cobertura de las máscaras derivadas y qué hacer si un componente falta; elegir las comparaciones y criterios de aceptación con referencias apropiadas; decidir si se mantiene o cambia el contrato de evidencia existente. El motor ya exige los 15 archivos del esquema 2; no se propone reducirlos ni modificar los originales para acomodar la implementación.

## 8. Termux y límites

Termux Android 16 aarch64 con Python 3.14.6, NumPy 2.5.4 y SoundFile 0.14.0 es el entorno comunicado por el usuario, no verificado aquí. El repositorio fija NumPy 2.5.5 y SoundFile 0.14.0 como entorno de laboratorio. Disponibilidad de versiones, compatibilidad con libsndfile, memoria y rendimiento de las guías derivadas: **UNKNOWN**, sin instalación ni benchmark. El código actual procesa bloques, pero el costo de las alternativas propuestas no está medido.

**Sin comprobación actual:** no se consultaron fuentes externas nuevas porque la herramienta de acceso devolvió HTTP 404; las afirmaciones técnicas se apoyan en código y documentos locales citados. No se realizaron nuevos experimentos, cambios de configuración, procesamiento de audio, pruebas del motor ni validación perceptual. Cualquier avance a implementación o pruebas reales requiere autorización expresa.
