<!-- coderabbit-ai-generated:v1 -->

# Fusión dual v2 — informe técnico para ChatGPT

**Destinatario: ChatGPT.** Este documento describe implementación, evidencia y límites; no atribuye calidad perceptual sin escucha.

## Arquitectura común y entradas

El proceso usa un Mix y 16 guías: A/B/D de cada Reverb Removal, C/D/E de cada Karaoke y cuatro stems de apoyo. En `motor_dual.py:branch_masks`, para cada modelo Reverb se comparan `B` y `A − D` como guías instrumentales; para cada Karaoke se comparan `E` y `C + D` como guías vocales. No se mezclan componentes entre modelos. Las alternativas de cada modelo se promedian; las máscaras principales de las dos familias se combinan con sus apoyos mediante 0,75 y 0,25, respectivamente. Los complementos construidos con el Mix son estimaciones y no fuentes aisladas verificadas.

El código `motor_base.py` aplica por canal una STFT con FFT 4096, salto 1024, ventana Hann periódica y bloques de 32 tramas; sintetiza por solapamiento y normalización de pesos. Las dos máscaras independientes se aplican al Mix y se sintetizan como WAV float32. `RES` se calcula a partir del Mix y las dos salidas base, y se escribe como float32. `motor_dual_v2.py` calcula los resultados finales en float64, conserva ambos canales y comprueba las fórmulas sobre los WAV releídos. El uso de máscaras reales en STFT no garantiza fase idéntica después de la síntesis y nuevo análisis.

El código, dependencias y suites sintéticas están en `motor/`. Los scripts históricos en `evidencia/` documentan los comandos y rutas de la sesión original; contienen rutas absolutas y no son ejecutables portables sin adaptación. Los JSON conservan esas rutas como procedencia histórica. El README del motor contiene las instrucciones y contratos para una ejecución nueva.

## Reproducción y cautelas

El paquete conserva la evidencia que se usó en esa corrida, no acredita por sí mismo la integridad de los archivos completos en el dispositivo de Will. Comparar el SHA-256 de cada WAV con el inventario antes de construir un manifiesto nuevo; `--inventario` emite una plantilla sin certificar. La v2 requiere evidencia de alineación documentada por guía y canal, y no corrige retrasos. Las correlaciones son estimaciones; una prueba aislada no garantiza todas las posiciones ni fase perfecta. Los archivos finales WAV float64 pueden contener valores fuera de ±1,0; comprobar picos y la cadena de escucha antes de convertirlos a PCM.

La hipótesis perceptual debe contrastarse con escucha estéreo y, si existen, fuentes aisladas verificadas. Una reconstrucción matemática exacta no demuestra una buena separación. No se autoriza concluir un ganador por estas métricas. La ponderación 75/25 es una configuración experimental; no se ha confirmado que coincida con la prueba preferida de Will en cada canción.

## Máscara de fusión

En `motor_base.py:fusion_mask`, la máscara combina 0,50 de una razón tipo Wiener calculada con las magnitudes promedio, 0,35 de un consenso de máscaras individuales ponderado por acuerdo y 0,15 del módulo acotado de una razón compleja de promedios de las guías. La razón incluye un término de estabilización y su módulo se limita a [0,1]; la máscara aplicada al Mix es real. Los pesos son **heurísticos**, sin optimización publicada ni comparación de ablación que acredite superioridad. Con dos guías la ponderación por acuerdo es simétrica, de modo que el consenso es esencialmente su media.

## Finalización para Epica

Sean M, V, I y R el Mix y los resultados de la misma corrida, con `R ≈ M − V − I` (R se exporta en float32). Para la opción `mas-res`, el código calcula `SDV_F = M − I + R`, `SDI_F_dos_stems = M − SDV_F` y `SDI_F = M − SDV_F − R`. Por tanto, `SDV_F ≈ V + 2R`, `SDI_F_dos_stems ≈ I − R` y la alternativa con R original `SDI_F ≈ I − 2R`. En esta corrida el error máximo de cierre de dos stems fue 0 en ambos canales y la diferencia máxima SDV_F frente a V fue 0,011872. La suma fiel no verifica ausencia del bleeding vocal modular ni conservación del timbre.

Se usaron 17 WAV del commit 3b4e03545a030ed2004de210895a63771ca1f573 del repositorio de Epica. Will indicó alineación de los archivos completos; no se dispone aquí de esos archivos ni del registro original. Las correlaciones del fragmento completo y de cada mitad dieron máximos en cero por canal, aunque la correlación de NoReverb de Sucial fue débil en una mitad. Los picos de muestra de los tres WAV finales quedaron bajo 1,0; no se midió true peak. La escucha por Will de esta variante queda pendiente. Ver `resultados/informe.md` y `evidencia/` para detalles y hashes.

## Pruebas sintéticas y evidencia experimental

En la validación del 6 de diciembre de 2026 se ejecutaron 7 pruebas de `pruebas_duales.py` y 5 de `pruebas_duales_v2.py`, ambas con salida 0. Cubren geometría, bordes, canales, variantes, evidencia y reconstrucción, entre otros casos sintéticos. El informe de cada corrida y su `verificacion_independiente.json` documentan los resultados reales específicos de 30 segundos. Las pruebas sintéticas no certifican escucha, alineación absoluta ni comportamiento para todas las canciones.
