<!-- coderabbit-ai-generated:v1 -->

# Informe técnico: motor experimental para metal sinfónico 0.1.0

## Objetivo y alcance

Motor configurable independiente para investigar SDV y SDI desde el Mix estéreo. Los motores propio y fusión anteriores se conservan como alternativas. Esta versión acepta duraciones variables y procesa por bloques; no se ha validado con canciones completas reales en esta entrega.

## Entradas y funcionamiento

El manifiesto identifica el Mix y cuatro pares vocal/instrumental: BS-Roformer, Mel-Band, PolarFormer y Sub Roformer. Para los perfiles con apoyo recibe además una o dos guías `Instrument` de Reverb Removal y una o dos `Vocals Full` de Karaoke, en modo Extract Vocals First. Véanse `manifiesto.ejemplo.json` y `README.md` para las rutas, dependencias y comandos.

`mascaras.py` calcula una máscara vocal por par a partir de las magnitudes con exponente 1,8 y promedia las máscaras válidas. Su complemento sirve como máscara instrumental. Para SDV se combina la máscara instrumental base con la de Reverb Removal; para SDI, la máscara vocal base con la de Karaoke. El motor usa el Mix para obtener ambas salidas, por canal. La fase y el comportamiento al sintetizar son los de la transformación aplicada, no una garantía de recuperación exacta de fuentes aisladas.

| Perfil | Base/Reverb para SDV | Base/Karaoke para SDI |
| --- | --- | --- |
| `denso-duro` | 75/25 | 75/25 |
| `voces-multiples` | 75/25 | 2/3 y 1/3 |
| `base-sola` | 100/0 | 100/0 |

Son elecciones experimentales. El análisis STFT usa Hann periódica, FFT 4096, salto 1024 y bloques de 32 tramas. Las ramas son independientes al usar apoyos y se registra el residual de su suma respecto al Mix; no se redistribuye ni se exporta como WAV. Los anteriores motores y sus parámetros se mantienen aparte.

## Archivos y requisitos

Cada ejecución crea una carpeta nueva bajo la carpeta maestra. El nombre del archivo Mix sin extensión se usa como título: `Elis - Die Stadt.flac` produce `Elis - Die Stadt (SDV).wav` y `Elis - Die Stadt (SDI).wav`. Ambos son WAV IEEE Float32 estéreo, con la frecuencia y cantidad de muestras del Mix. `procedencia.json` identifica los nombres reales y registra hashes, parámetros, evidencia y métricas. El motor no normaliza, limita ni corrige automáticamente ganancia, polaridad o desplazamientos.

Las entradas deben ser estéreo, WAV sin pérdida o FLAC, a 44.100 Hz y con la misma cantidad de muestras. Un diagnóstico de correlación no demuestra la alineación; se exige evidencia externa por guía y canal. La Base Universal contempla preparación por remuestreo controlado para otras frecuencias; este motor no la implementa y rechaza esas entradas. La preparación, si corresponde, debe hacerse por separado y quedar documentada. Picos superiores a 0 dBFS se conservan en Float32 y requieren una cadena de reproducción con margen.

## Verificación y límites

El comando `OPENBLAS_NUM_THREADS=1 /tmp/sgm-motor3-env/bin/python -B test_motor_sinfonico.py` ejecutado en este directorio terminó con salida 0: **6 pruebas, 6 aprobadas, 0 fallos, 0 errores**. Usó Ubuntu 26.04.1 x86_64, Python 3.14.4, NumPy 2.5.5, SoundFile 0.14.0 y libsndfile 1.2.2. Se probaron los tres perfiles sobre señales sintéticas de algo más de 32 segundos, salida Float32, nombres con espacios y acentos, Mix FLAC, geometrías inválidas, alteración de guías y comportamiento por bloques. Son pruebas de infraestructura, no de calidad perceptual.

- **Canciones completas reales:** NOT_EXECUTED en esta entrega.
- **Termux/Android y Wave Editor Pro:** UNKNOWN; no se ejecutaron aquí.
- **Separación y calidad musical:** requieren referencias válidas y escucha de Will. No se ha demostrado que un perfil sea superior.
