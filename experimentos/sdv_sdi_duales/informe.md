<!-- coderabbit-ai-generated:v1 -->

# Informe — motores duales experimentales SDV/SDI

## Resultado

Se prepararon dos motores experimentales para las 17 entradas acordadas: propio dual y fusión dual. Ambos producen SDV, SDI y un residual. Cada uno se ejecutó con apoyos y solo con la familia principal, para que Will pueda comparar. **No se ha determinado cuál suena mejor ni si alguno mejora la prueba previa de 9/10.**

## Entradas

- Fuente: [repositorio Highlights, commit 0db668d](https://github.com/arielwilliam1986-source/Pruebas-de-laboratorio-y-sonido/tree/0db668df9a2fb8bcafe86642f5ce9de52a5d23c7).
- 17 WAV: Mix; A, B, D de Reverb Removal Anvuew mt3 y Sucial mt4; C, D, E de Karaoke mt8 y mt0; instrumentales BS-Roformer mt81 y Mel-Band mt4; vocales PolarFormer mt163 y Multichannel mt3.
- Descargas contrastadas con los blobs Git y registradas mediante SHA-256. Todos los archivos: 44.100 Hz, 2 canales, 1.323.000 muestras, 30 s. Algunos son PCM de 16 bits y otros float. Se conservaron sus valores.
- La correlación con el Mix tuvo su máximo de magnitud en retardo cero dentro de ±2048 muestras en los dos canales de cada archivo. Es un indicio, **no una demostración de alineación exacta**. EVF es la procedencia indicada por Will; no se verificó la configuración original de MVSep.

## Diseño

Se mantiene la STFT del prototipo anterior: FFT 4096, salto 1024, Hann periódica, 32 tramas por bloque, exponente 1,8 y máscaras independientes por canal.

Para SDV, cada modelo Reverb proporciona las alternativas (Mix−B, B) y (Mix−A+D, A−D), con instrumentales de BS-Roformer y Mel-Band como apoyos. Para SDI, cada modelo Karaoke proporciona E o C+D con sus complementos obtenidos del Mix; PolarFormer y Multichannel son apoyos vocales. Las alternativas del mismo modelo se promedian dentro del modelo. E no se suma a C+D.

El motor propio usa log-razones, mediana, pesos y suavizado del prototipo anterior; el fusión usa sus tres componentes con pesos originales 50/35/15. Cada rama combina por defecto 75 % familia principal y 25 % apoyo. **75/25 y los promedios son decisiones heurísticas sin calibración perceptual**. Se generaron también salidas 100 % principal para comparación. La fusión toma técnicas de los motores existentes; no los ejecuta íntegramente.

Las ramas son independientes: el archivo residual contiene Mix − SDV − SDI. No se ha aplicado reconciliación, normalización, limitación, EQ, downmix, resampling, truncamiento, dither ni correcciones automáticas de ganancia, polaridad o alineación.

## Datos observados

La diferencia Karaoke E − (C+D), RMS en dBFS por canal izquierdo/derecho, fue:

| Modelo | Izquierdo | Derecho |
|---|---:|---:|
| MVSep Team mt8 | −54,68 | −54,03 |
| viperx/aufr33 mt0 | −89,49 | −89,52 |

Estas cifras no establecen calidad ni audibilidad. A−B−D en Reverb quedó aproximadamente entre −93,97 y −94,58 dBFS según modelo y canal.

| Motor y configuración | RMS residual L/R, dBFS | Pico SDI, dBFS |
|---|---:|---:|
| Propio, con apoyos | −63,59 / −63,32 | +0,81 |
| Fusión, con apoyos | −63,29 / −62,84 | +0,89 |
| Propio, solo principal | −75,05 / −74,00 | +0,82 |
| Fusión, solo principal | −74,40 / −73,28 | +0,90 |

Son picos de muestra, no true peak. Un residual menor evalúa la suma de salidas, no determina la separación más fiel. La diferencia RMS entre las versiones con apoyo y solo principal fue por canal de 0,00076–0,00089 para SDV y 0,00116–0,00131 para SDI, según motor. No se conoce su efecto auditivo.

**Escucha:** los SDI float superan 0 dBFS. Para evitar saturación en la cadena de reproducción o al convertir a entero, utiliza reproducción con margen y atenuación antes de la etapa que recorta; los WAV entregados no se modificaron.

## Validación

- Siete pruebas sintéticas aprobaron: límites y residual, aislamiento de ramas, independencia de canales, bloques, entradas incompatibles, datos no finitos y silencio corto.
- Los dos ejecutables se verificaron con datos sintéticos y FFT 4096. Rechazaron el peso inválido de 2.
- Las cuatro corridas reales terminaron con código 0. Una comprobación separada verificó los hashes de 17 entradas, los hashes y geometría de 12 WAV de salida, y Mix−SDV−SDI−residual máximo menor que 0,000001.
- Los 17 hashes de entrada coincidieron después del procesamiento. Los archivos originales del laboratorio no se modificaron.
- El Python global carecía de NumPy; se creó un entorno aislado y se instalaron las versiones ya declaradas por los prototipos.

## Limitaciones y siguiente paso

No hay evaluación perceptual por parte del agente ni referencias de voz e instrumental aislados verificadas para medir calidad de separación. Las 17 entradas acordadas no incluyen los cuatro pares completos necesarios para reproducir exactamente la prueba anterior 9/10. Los datos sintéticos no prueban calidad musical. Android/Termux, otras canciones y condiciones concurrentes no se probaron.

Propuesta: Will escucha cada SDV y SDI, comparando con y sin apoyos en los mismos pasajes, y anota voz o instrumento residual, timbre, colas, transitorios e imagen estéreo. Después conviene probar más fragmentos y comparar con la prueba 9/10 usando sus parámetros y pares originales si están disponibles. No se selecciona un ganador ni se declara que el peso 75/25 sea óptimo.
