<!-- coderabbit-ai-generated:v1 -->

# Propio dual v2 — informe técnico para ChatGPT

**Destinatario: ChatGPT.** Este documento describe implementación, evidencia y límites; no atribuye calidad perceptual sin escucha.

## Arquitectura común y entradas

El proceso usa un Mix y 16 guías: A/B/D de cada Reverb Removal, C/D/E de cada Karaoke y cuatro stems de apoyo. En `motor_dual.py:branch_masks`, para cada modelo Reverb se comparan `B` y `A − D` como guías instrumentales; para cada Karaoke se comparan `E` y `C + D` como guías vocales. No se mezclan componentes entre modelos. Las alternativas de cada modelo se promedian; las máscaras principales de las dos familias se combinan con sus apoyos mediante 0,75 y 0,25, respectivamente. Los complementos construidos con el Mix son estimaciones y no fuentes aisladas verificadas.

El código `motor_base.py` aplica por canal una STFT con FFT 4096, salto 1024, ventana Hann periódica y bloques de 32 tramas; sintetiza por solapamiento y normalización de pesos. Las dos máscaras independientes se aplican al Mix y se sintetizan como WAV float32. `RES` se calcula a partir del Mix y las dos salidas base, y se escribe como float32. `motor_dual_v2.py` calcula los resultados finales en float64, conserva ambos canales y comprueba las fórmulas sobre los WAV releídos. El uso de máscaras reales en STFT no garantiza fase idéntica después de la síntesis y nuevo análisis.

El código, dependencias y suites sintéticas están en `motor/`. Los scripts históricos en `evidencia/` documentan los comandos y rutas de la sesión original; contienen rutas absolutas y no son ejecutables portables sin adaptación. Los JSON conservan esas rutas como procedencia histórica. El README del motor contiene las instrucciones y contratos para una ejecución nueva.

## Reproducción y cautelas

El paquete conserva la evidencia que se usó en esa corrida, no acredita por sí mismo la integridad de los archivos completos en el dispositivo de Will. Comparar el SHA-256 de cada WAV con el inventario antes de construir un manifiesto nuevo; `--inventario` emite una plantilla sin certificar. La v2 requiere evidencia de alineación documentada por guía y canal, y no corrige retrasos. Las correlaciones son estimaciones; una prueba aislada no garantiza todas las posiciones ni fase perfecta. Los archivos finales WAV float64 pueden contener valores fuera de ±1,0; comprobar picos y la cadena de escucha antes de convertirlos a PCM.

La hipótesis perceptual debe contrastarse con escucha estéreo y, si existen, fuentes aisladas verificadas. Una reconstrucción matemática exacta no demuestra una buena separación. No se autoriza concluir un ganador por estas métricas. La ponderación 75/25 es una configuración experimental; no se ha confirmado que coincida con la prueba preferida de Will en cada canción.

## Máscara propia

En `motor_base.py:own_mask`, por guía, canal, frecuencia y trama se calcula `l = log(|V|+1e-10) − log(|I|+1e-10)`. Se toma la mediana `m`, se asigna `w = 1/(1+|l−m|)` y se forma el promedio ponderado `c = sum(w*l)/sum(w)`. La máscara es `sigmoid(clip(1,8*c, −40, 40))` y se suaviza en frecuencia con coeficientes 0,25 / 0,50 / 0,25. Son decisiones heurísticas, no una calibración perceptual demostrada. Para una sola guía el peso es trivial; para dos logits finitos ambos pesos resultan iguales salvo redondeo, por lo que no se detecta una guía atípica en esa pareja.

## Finalización para Elis

Sean M, V, I y R el Mix y los resultados de la misma corrida, con `R ≈ M − V − I` (R es float32). Para la opción `menos-res`, el código calcula `SDV_F = M − I − R`, `SDI_F_dos_stems = M − SDV_F` y `SDI_F = M − SDV_F − R`. Por tanto, `SDV_F ≈ V` y `SDI_F_dos_stems ≈ I + R`. La medición de esta corrida dio diferencia máxima SDV_F frente a V de 4,66 × 10⁻¹⁰ y error máximo de cierre de dos stems igual a 0 en ambos canales. Esa igualdad es un resultado de aritmética exportada, no una prueba de pureza vocal o instrumental.

Se usaron 17 WAV del commit d74f2123c455cb0cfe26e7575731fb9cc104dedf del repositorio de Elis. El usuario reportó correlación cero sobre canción completa y dos mitades en mono; se midieron máximos cero por canal sobre fragmento y mitades. Tres guías presentaron algunos máximos distintos de cero en ventanas cortas; no se identifica una causa concluyente. Las salidas SDI y SDV presentan picos de muestra superiores a 1,0. La escucha por Will de esta variante queda pendiente. Ver `resultados/informe.md` y `evidencia/` para detalles y hashes.

## Pruebas sintéticas y evidencia experimental

En la validación del 6 de diciembre de 2026 se ejecutaron 7 pruebas de `pruebas_duales.py` y 5 de `pruebas_duales_v2.py`, ambas con salida 0. Cubren geometría, bordes, canales, variantes, evidencia y reconstrucción, entre otros casos sintéticos. El informe de cada corrida y su `verificacion_independiente.json` documentan los resultados reales específicos de 30 segundos. Las pruebas sintéticas no certifican escucha, alineación absoluta ni comportamiento para todas las canciones.
