<!-- coderabbit-ai-generated:v1 -->

# Informe completo — motor propio dual SDV/SDI

**Versión:** 0.2.0 experimental. **Entrada:** `motor_propio_dual.py`. Es una adaptación del motor propio 0.1.0 a dos ramas especializadas. Su objetivo es producir una candidata vocal (SDV) y otra instrumental (SDI) desde el mismo Mix. Es una herramienta de investigación; no garantiza calidad perceptual ni uso en producción.

## Entradas requeridas

Se necesita el Mix original y **16 stems**, indicados en un manifiesto JSON:

| Rama | Familia | Entradas por modelo | Modelos para Highlights |
|---|---|---|---|
| SDV | Reverb Removal EVF | A: Restored, B: Instrument, D: NoReverb | Anvuew v2 mt3 y Sucial mt4 |
| SDV | Apoyo | Un instrumental por modelo | BS-Roformer mt81 y Mel-Band mt4 |
| SDI | Karaoke EVF | C: Back, D: Lead, E: Vocals Full | MVSep Team mt8 y viperx/aufr33 mt0 |
| SDI | Apoyo | Una vocal por modelo | PolarFormer mt163 y Multichannel mt3 |

En el manifiesto, A/B/D de cada modelo deben permanecer juntos; lo mismo ocurre con C/D/E. EVF es la configuración indicada por Will: el programa no puede comprobarla leyendo los WAV. No se usan archivos SDV o SDI parciales preexistentes.

Todos los archivos deben existir, ser distintos, tener dos canales, la misma frecuencia y el mismo número de muestras. También se necesitan señales correspondientes al mismo Mix y alineadas: la coincidencia de longitud y frecuencia **no demuestra** esa alineación. El programa verifica geometría y datos finitos; no detecta ni corrige automáticamente desfase, polaridad o ganancia.

### Manifiesto

El paquete incluye `manifiesto_ejemplo.json` con la estructura real de carpetas de Highlights. Sus claves son `mix`, `reverb`, `karaoke`, `apoyo_sdv` y `apoyo_sdi`. Los cuatro grupos contienen exactamente dos elementos. Cada modelo Reverb lleva `nombre`, `A`, `B`, `D`; cada Karaoke lleva `nombre`, `C`, `D`, `E`. Las rutas relativas se interpretan desde la carpeta que contiene el manifiesto. Para otra canción, edita las rutas y los nombres para que describan sus archivos reales.

## Requisitos del entorno

El paquete contiene `motor_base.py`, `motor_dual.py`, `motor_cli.py`, las dos entradas de motor, `requirements.txt`, manifiesto de ejemplo y pruebas. Se comprobó en Ubuntu 26.04.1 x86_64, Python 3.14.4, NumPy 2.5.5 y soundfile 0.14.0. Los requisitos del paquete indican las versiones utilizadas. **Android/Termux no está verificado** y la instalación allí puede requerir pasos diferentes.

En una terminal situada en la carpeta descomprimida:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

El README de la entrega anterior contiene marcadores de procedencia dentro de su bloque de comandos; utiliza los comandos de este informe. Las rutas de ejemplo deben sustituirse por rutas reales.

## Parámetros, salidas y trazabilidad

Por defecto se usa FFT 4096, salto 1024, ventana Hann periódica, bloques de 32 tramas y exponente 1,8. Cada canal tiene su propia máscara. La interfaz permite ajustar `--peso-principal` entre 0 y 1; los demás valores indicados son los fijados por la interfaz de línea de comandos. El 0,75 por defecto y el promedio de alternativas son **heurísticos**: todavía no se ha demostrado cuál es el mejor ajuste.

La carpeta de salida debe ser **nueva** y su carpeta padre debe existir. Produce `SDV.wav`, `SDI.wav`, `residual.wav` y `procedencia.json`. Los WAV se escriben en formato flotante de 32 bits; el residual es `Mix − SDV − SDI`. Los hashes SHA-256 de entrada se calculan al comienzo y se vuelven a comprobar después del proceso; el informe también registra hashes de salida, parámetros, versión, geometría y bibliotecas. Los hashes no garantizan protección frente a cambios concurrentes maliciosos.

La STFT se calcula sobre el Mix y las guías; las máscaras se aplican al espectro complejo del Mix. La síntesis utiliza solapamiento y divide por la suma de ventanas al cuadrado. No hay reconciliación automática de las ramas. Un residual bajo o un cierre `Mix − SDV − SDI − residual` cercano a cero mide coherencia matemática, **no** pureza, timbre ni calidad de separación.

Las entradas no se normalizan, limitan, ecualizan, remuestrean, convierten a mono ni se les aplica dither o correcciones automáticas de fase, polaridad, ganancia o alineación. Las máscaras sí redistribuyen energía por tiempo, frecuencia y canal, como parte del algoritmo. Si el proceso falla, puede dejar salidas incompletas: considera terminada una corrida solo con código 0 y `procedencia.json`.

## Cómo validar y escuchar

Ejecuta `python -B pruebas_duales.py` desde la carpeta del paquete. La suite usa datos sintéticos; no mide calidad musical. En la ejecución real de Highlights, se verificaron formato y hashes de las 17 entradas y cierre de las cuatro corridas. Los datos de procedencia corresponden a los archivos y parámetros de cada corrida.

Los SDI float de Highlights superaron 0 dBFS en picos de muestra. Usa una cadena de reproducción que permita atenuar **antes** de una etapa que recorte o convierta a entero. Los archivos no fueron limitados; no se midió true peak.

Pendientes: escucha estéreo de Will, evaluación con referencias aisladas verificadas, comparación reproducida con las cuatro parejas y los parámetros de la prueba previa 9/10, más canciones y verificación en el entorno de destino. No se ha demostrado cuál motor o peso es mejor. En Highlights se observó correlación máxima a retardo cero dentro de ±2048 muestras por canal, lo que es un indicio pero no prueba sincronía exacta.

## Ejecución del motor propio

Después de instalar los requisitos y editar el manifiesto:

```sh
python motor_propio_dual.py --manifiesto /ruta/manifiesto.json --out /ruta/salida_propio
python motor_propio_dual.py --manifiesto /ruta/manifiesto.json --out /ruta/salida_sin_apoyos --peso-principal 1
```

El primer comando usa 75 % de máscara de la familia principal y 25 % de apoyo. El segundo usa únicamente la máscara principal, aunque el programa sigue exigiendo y leyendo las 17 entradas. Cada destino debe ser distinto y nuevo.

## Funcionamiento paso a paso

Para cada modelo Reverb, `branch_masks` en `motor_dual.py` construye en el dominio STFT dos pares de guías `(vocal, instrumental)`: `(X−B, B)` y `(X−A+D, A−D)`. Se calcula una máscara vocal para cada alternativa; sus dos máscaras se promedian dentro de su modelo y luego se promedian los dos modelos. A−D es una estimación instrumental, no una fuente aislada garantizada.

Para cada modelo Karaoke se utilizan como alternativas vocales E y C+D, cada una con su complemento X−vocal. La máscara instrumental de cada alternativa es `1 − máscara_vocal`; se promedian las alternativas dentro de cada modelo y después los modelos. E no se suma a C+D: comparten o pueden compartir información. Para cada par de apoyo se usa el stem disponible y su complemento respecto al Mix.

### Máscara del motor propio

`own_mask` en `motor_base.py` trabaja por canal, frecuencia y trama. Para la guía k calcula `l_k = log(|V_k| + 10⁻¹⁰) − log(|I_k| + 10⁻¹⁰)`. Después obtiene la mediana m de las log-razones, calcula `w_k = 1 / (1 + |l_k − m|)` y su media ponderada. Aplica una sigmoide al centro multiplicado por 1,8, limitando previamente el argumento a −40…40 para estabilidad numérica. Por último suaviza la máscara en frecuencia con pesos 0,25 / 0,50 / 0,25; no mezcla los canales ni suaviza entre tramas.

En este motor dual, cada alternativa principal se pasa individualmente a `own_mask`, por lo que su peso es 1; los dos apoyos se pasan juntos y, con dos log-razones finitas, tienen la misma distancia a la mediana y el centro es su media, salvo redondeo. **No hay discriminación selectiva de un modelo atípico en esos grupos de dos.** El promedio posterior de máscaras tampoco prueba que los modelos sean independientes.

Tras calcular la máscara principal y la de apoyo, cada rama obtiene `0,75 × principal + 0,25 × apoyo` por defecto. Se sintetiza SDV desde su máscara vocal y SDI desde su máscara instrumental. Dado que proceden de guías distintas, las salidas pueden duplicar o dejar sin asignar parte del Mix. El residual conserva esa diferencia como diagnóstico; no se redistribuye.

## Resultados registrados en Highlights

| Configuración | RMS residual L / R | Pico de muestra SDI |
|---|---:|---:|
| 75 % principal, 25 % apoyo | −63,59 / −63,32 dBFS | +0,81 dBFS |
| 100 % principal | −75,05 / −74,00 dBFS | +0,82 dBFS |

Son resultados de las corridas anteriores, no una evaluación de calidad. Con y sin apoyos cambiaron las señales; el RMS residual menor de una variante no demuestra que suene mejor. La suite sintética aprobó 7 pruebas y esta versión procesó Highlights en ambas configuraciones con código 0. En la última preparación de la rama local se repitieron esas 7 pruebas con código 0; no se repitió la escucha ni se ejecutaron nuevas pruebas de audio para este informe.

## Riesgos específicos

- Un instrumental contaminado de voz o desalineado puede hacer que el complemento `Mix − instrumental` pierda voz o contenga artefactos; una vocal con instrumentos puede afectar la guía de SDI.
- La máscara está acotada entre 0 y 1 y el suavizado puede reducir detalle. Una máscara real aplicada al espectro del Mix no garantiza que una STFT posterior de la señal sintetizada tenga exactamente la misma fase por bin.
- Los dos modelos Reverb pueden compartir el extractor inicial EVF y sus errores; sus alternativas tampoco son observaciones independientes. Karaoke E y C+D también pueden compartir información.
- La versión dual usa complementos derivados de una sola pista de cada apoyo. No es equivalente por definición al motor 0.1.0 alimentado con los cuatro pares completos de la prueba 9/10.
