<!-- coderabbit-ai-generated:v1 -->

# Informe completo — motor fusión dual SDV/SDI

**Versión:** 0.2.0 experimental. **Entrada:** `motor_fusion_dual.py`. Busca dos candidatas, SDV y SDI, usando familias especializadas y componentes de máscara inspirados en motores anteriores. Comparte infraestructura con el propio dual y utiliza la función `fusion_mask` del prototipo 0.1.0. No ejecuta todos los motores anteriores ni afirma que esta combinación sea la mejor.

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

## Ejecución del motor fusión

Después de instalar los requisitos y editar el manifiesto:

```sh
python motor_fusion_dual.py --manifiesto /ruta/manifiesto.json --out /ruta/salida_fusion
python motor_fusion_dual.py --manifiesto /ruta/manifiesto.json --out /ruta/salida_sin_apoyos --peso-principal 1
```

El primer comando usa 75 % de máscara de la familia principal y 25 % de apoyo. El segundo usa únicamente la máscara principal, aunque el programa sigue exigiendo y leyendo las 17 entradas. Cada destino debe ser distinto y nuevo.

## Funcionamiento paso a paso

En `branch_masks` de `motor_dual.py`, cada modelo Reverb genera dos pares espectrales `(X−B, B)` y `(X−A+D, A−D)`. Se calcula una máscara vocal para cada alternativa, se promedian las alternativas del modelo y después los dos modelos.

Para cada modelo Karaoke se preparan dos alternativas vocales, E y C+D, con su complemento instrumental X−vocal. Para cada alternativa se calcula `1 − máscara_vocal`; las alternativas se promedian dentro del modelo y luego se promedian los dos modelos. E no se suma a C+D. Los apoyos se construyen a partir del stem elegido y su complemento respecto al Mix.

### Componentes de la máscara de fusión

En `fusion_mask` de `motor_base.py` se calculan tres componentes por canal, frecuencia y trama:

1. **50 %: máscara de magnitudes tipo Wiener.** Se promedian las magnitudes vocales por separado de las instrumentales; se elevan a 1,8 y se divide la potencia vocal entre la suma vocal e instrumental. Si la suma es demasiado pequeña se usa 0,5.
2. **35 %: promedio ponderado de máscaras individuales.** Cada par genera su propia máscara tipo Wiener. El peso se basa en el acuerdo con las demás máscaras; se protege con un mínimo de 10⁻⁶.
3. **15 %: módulo de razón compleja.** Se promedian por separado los espectros vocales e instrumentales y se calcula `|Vc / (Vc + Ic + 0,001·(|Vc|+|Ic|) + 10⁻¹²)|`, limitando el módulo a 0…1. Ese término aporta información de fase relativa de las guías a una **máscara final real**.

El 50/35/15 es una combinación **heurística heredada**, sin ajuste perceptual que demuestre superioridad. En las alternativas principales se llama a la función con un único par: los dos primeros componentes coinciden y aportan conjuntamente 85 % de la misma máscara tipo Wiener. En los apoyos, con dos máscaras, las distancias de acuerdo son iguales, de modo que el componente ponderado se reduce a su media simple. No detecta de forma selectiva cuál de dos guías es atípica.

Cada rama combina después máscara principal y de apoyo con 75/25 por defecto; son pesos distintos del 50/35/15 interno. Se aplican las dos máscaras al espectro del Mix y se sintetiza por canal. El residual conserva la diferencia `Mix − SDV − SDI` sin repartirla automáticamente.

## Resultados registrados en Highlights

| Configuración | RMS residual L / R | Pico de muestra SDI |
|---|---:|---:|
| 75 % principal, 25 % apoyo | −63,29 / −62,84 dBFS | +0,89 dBFS |
| 100 % principal | −74,40 / −73,28 dBFS | +0,90 dBFS |

Son resultados de las corridas anteriores, no una evaluación de calidad. Con y sin apoyos cambiaron las señales; el RMS residual menor de una variante no demuestra que suene mejor. La suite sintética aprobó 7 pruebas y esta versión procesó Highlights en ambas configuraciones con código 0. En la última preparación de la rama local se repitieron esas 7 pruebas con código 0; no se repitió la escucha ni se ejecutaron nuevas pruebas de audio para este informe.

## Riesgos específicos

- La razón compleja puede verse afectada por diferencias de fase y cancelaciones en las guías; acotar su módulo no garantiza que su contribución sea perceptualmente correcta.
- Los complementos `Mix − instrumental` o `Mix − vocal` pueden contener errores de separación o efectos de desalineación. El modelo puede reforzar errores comunes de las guías.
- Con dos apoyos el acuerdo no distingue un modelo incorrecto; las alternativas E y C+D o B y A−D de un modelo no son evidencia independiente.
- La máscara final es real y está entre 0 y 1. Las máscaras diferentes entre canales pueden alterar la imagen estéreo; no hay garantía de fase idéntica al volver a calcular una STFT de la salida.
- Los pesos y promedios no se han optimizado con escucha, y todavía no se ha comparado este motor con una referencia aislada verificada ni se ha establecido que supere al propio.
