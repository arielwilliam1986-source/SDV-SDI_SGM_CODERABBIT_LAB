<!-- coderabbit-ai-generated:v1 -->

# Investigación 1 — Verificación técnica con señales sintéticas

**Dictamen:** 43 PASS, 0 FAIL y 0 NOT_EXECUTED entre los 43 casos de esta verificación. **C7: NOT_EXECUTED.** Investigación 2, Investigación 3, audio real, evaluación perceptual y aptitud de producción quedaron fuera del alcance.

## Identidad y entorno

Repositorio: `arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB`. Revisión exacta: `184d5b33ec886a99844e7235d30a42f432b2d1f3`. Se extrajeron únicamente los cuatro archivos siguientes de `experimentos/v2_evaluaciones/elis/motor/`. Se cotejaron sus bytes con `git show` y se confirmó que los tres módulos se importaron desde el directorio original dentro de la copia temporal.

| Archivo | SHA-256 |
|---|---|
| `consenso_inv1.py` | `582de4bdecfd307ef8919a05b70083f3a6ac497029c0866ab0ae23eb573447f7` |
| `motor_base.py` | `2c5253aac223eebef59ededfd949375862dda20419b08f4d2bed4e7069c06673` |
| `motor_dual.py` | `7f8ad79e17ee2e62b95094e2fc502f26f364e1361801a051b4fd6e1a86b70376` |
| `requirements.txt` | `23a142002ce6142bae2558393a595950808266a836a75b1882ecafd433dc8463` |

Ubuntu 26.04.1. Versiones observadas: Python **3.14.4**, NumPy **2.5.5**, SoundFile **0.14.0** y libsndfile **1.2.2**. El Python global no tenía NumPy (`ModuleNotFoundError` durante el sondeo previo); se instalaron en un entorno temporal las dos dependencias fijadas en `requirements.txt`: `numpy==2.5.5` y `soundfile==0.14.0`. El error de preparación no fue un fallo del módulo.

## Diseño de la corrida integral

El Mix fue un WAV IEEE Float32 de **32.769 muestras por canal**, **44.100 Hz**, con secuencias deterministas diferentes en L y R y extremos no nulos. Se usó FFT 4096, salto 1024, Hann periódica, bloques de 32 tramas y `epsilon = 2**-52`. Cada rama recibió dos guías creadas mediante factores binarios por canal. Los factores (L, R) fueron (0,25; 0,75) y (0,5; 0,25) para las instrumentales, y (0,125; 0,25) y (0,25; 0,125) para las vocales. Se verificaron pesos por voto de 0,5 en los dos canales. La referencia analítica fue el Mix multiplicado, por canal, por uno menos la media de los dos factores de la rama. La tolerancia para esa comparación de WAV fue absoluta: `1e-7`.

Se realizó **una sola llamada integral con entradas válidas** a `render_consensus()`. Se reabrieron `SDV.wav` y `SDI.wav` para comprobar que eran estéreo IEEE Float32, finitos y con SR y número de muestras idénticos al Mix. Se cotejaron los SHA-256 de archivos y muestras con `report.json`, y se comprobó la identidad de todas las entradas antes y después. Para los casos negativos de admisión, se exigió el `ValueError` esperado y que no se creara la salida ni su directorio provisional.

## Resultados por caso

| Caso | Estado | Evidencia o excepción esperada |
|---|---|---|
| N01 Proyección conocida con fase | **PASS** | Aserciones numéricas satisfechas. |
| N02 Mix nulo y recorte de ambos extremos | **PASS** | Aserciones numéricas satisfechas. |
| N03 Dimensiones incompatibles | **PASS** | ValueError: Espectros de proyección incompatibles o no finitos. |
| N04 NaN en Mix | **PASS** | ValueError: Espectros de proyección incompatibles o no finitos. |
| N05 NaN en estimación | **PASS** | ValueError: Espectros de proyección incompatibles o no finitos. |
| N04 infinito en Mix | **PASS** | ValueError: Espectros de proyección incompatibles o no finitos. |
| N05 infinito en estimación | **PASS** | ValueError: Espectros de proyección incompatibles o no finitos. |
| N06 Epsilon cero | **PASS** | ValueError: epsilon debe ser un número positivo y finito. |
| N06 Epsilon negativo | **PASS** | ValueError: epsilon debe ser un número positivo y finito. |
| N06 Epsilon NaN | **PASS** | ValueError: epsilon debe ser un número positivo y finito. |
| N06 Epsilon infinito | **PASS** | ValueError: epsilon debe ser un número positivo y finito. |
| N07 Media de máscaras acotadas | **PASS** | Aserciones numéricas satisfechas. |
| N08 Cada estimación aporta 1/K | **PASS** | Aserciones numéricas satisfechas. |
| N09 K menor que dos | **PASS** | ValueError: El consenso aritmético requiere dos o más votos. |
| N10 Declaradas 3, recibidas 2 | **PASS** | ValueError: La cantidad de espectros no coincide con los votos admitidos. |
| N10 Declaradas 2, recibidas 3 | **PASS** | ValueError: La cantidad de espectros no coincide con los votos admitidos. |
| N11 Finitud, cotas y perturbación aislada de L | **PASS** | Aserciones numéricas satisfechas. |
| A01 Admisión válida del perfil | **PASS** | Mix FLOAT, estimaciones FLOAT / PCM_24 / PCM_16; dos entradas por rama. |
| A02 Longitud distinta | **PASS** | ValueError: <sintético>/A02/inputs/i1.wav: longitud distinta de la del Mix. Sin salida ni staging. |
| A03 Frecuencia distinta | **PASS** | ValueError: <sintético>/A03/inputs/i1.wav: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto. Sin salida ni staging. |
| A04 Mono | **PASS** | ValueError: <sintético>/A04/inputs/i1.wav: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto. Sin salida ni staging. |
| A05 Silencio digital | **PASS** | ValueError: <sintético>/A05/inputs/i1.wav: silencio digital completo. Sin salida ni staging. |
| A06 Mix con hash incorrecto | **PASS** | ValueError: <sintético>/A06/inputs/mix.wav: SHA-256 no coincide. Sin salida ni staging. |
| A07 ID repetido | **PASS** | ValueError: ID repetido en procedencia: i1. Sin salida ni staging. |
| A08 Hash de voto duplicado | **PASS** | ValueError: i2: ID, SHA-256 o raíz duplicada. Sin salida ni staging. |
| A09 Raíz duplicada en rama | **PASS** | ValueError: i2: ID, SHA-256 o raíz duplicada. Sin salida ni staging. |
| A10 Raíz duplicada entre ramas | **PASS** | ValueError: v1: ID, SHA-256 o raíz duplicada. Sin salida ni staging. |
| A11 Estimación de otro Mix | **PASS** | ValueError: i1: procede de otro Mix. Sin salida ni staging. |
| A12 Registro de origen sin vínculo | **PASS** | ValueError: i1: procedencia de corrida o Mix inconsistente. Sin salida ni staging. |
| A13 Evidencia con hash de otra estimación | **PASS** | ValueError: i1: evidencia temporal no vinculada a ambos archivos. Sin salida ni staging. |
| A14 Estado UNKNOWN | **PASS** | ValueError: i1: alineación 'UNKNOWN'; se requiere VERIFIED. Sin salida ni staging. |
| A15 Estado INCOMPATIBLE | **PASS** | ValueError: i1: alineación 'INCOMPATIBLE'; se requiere VERIFIED. Sin salida ni staging. |
| A16 WAV por ruta absoluta externa | **PASS** | ValueError: file_path: la ruta sale del directorio autorizado del manifiesto. Sin salida ni staging. |
| A17 Procedencia por .. | **PASS** | ValueError: source_ref: la ruta sale del directorio autorizado del manifiesto. Sin salida ni staging. |
| A18 Evidencia por enlace simbólico | **PASS** | ValueError: evidence_ref: la ruta sale del directorio autorizado del manifiesto. Sin salida ni staging. |
| A19 Configuración de dominio inválida | **PASS** | ValueError: sdv: configuración ajena al piloto. Sin salida ni staging. |
| A20 Epsilon erróneo en manifiesto | **PASS** | ValueError: epsilon debe ser un número positivo y finito. Sin salida ni staging. |
| A21 Un voto instrumental | **PASS** | ValueError: instrumental: el consenso requiere dos o más votos admisibles. Sin salida ni staging. |
| A22 Un voto vocal | **PASS** | ValueError: vocal: el consenso requiere dos o más votos admisibles. Sin salida ni staging. |
| A23 Entrada con NaN | **PASS** | ValueError: Lectura estéreo incompleta o con muestras no finitas. Sin salida ni staging. |
| A24 Entrada con infinito | **PASS** | ValueError: Lectura estéreo incompleta o con muestras no finitas. Sin salida ni staging. |
| A25 Mix PCM24 fuera del perfil | **PASS** | ValueError: <sintético>/A25/inputs/mix.wav: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto. Sin salida ni staging. |
| I01 Ejecución integral válida única | **PASS** | Formatos, ramas, referencia analítica por canal, hashes, OLA y residual cotejados. |
| C7 | **NOT_EXECUTED** | No autorizado; el informe de la corrida también conserva este estado. |
| Investigaciones 2 y 3 | **NOT_EXECUTED** | Fuera del alcance. |
| Audio real y evaluación perceptual | **NOT_EXECUTED** | Solo se utilizaron datos sintéticos. |

No hubo trazas de fallo en los casos ejecutados; las excepciones esperadas de rechazo se detallan en la tabla.

## Resultados numéricos

- Proyección conocida: `[0.33333333333333326, 0.5]`; referencia `[1/3, 1/2]`.
- Mix nulo y recorte inferior y superior: `[0, 0, 1]`, exacto.
- Media: `L = [0.5, 0.5]`, `R = [0.3333333333333333, 0.6666666666666666]`.
- En N11, las máscaras fueron finitas y acotadas. Al perturbar solo las estimaciones en L, la máscara L cambió y R permaneció idéntica elemento a elemento. Los rangos mínimos y máximos antes de la perturbación fueron `[0.5833333333333324, 0.5833333333333335]` en L y `[0.5833333333333297, 0.5833333333333335]` en R.

| Medida | L | R |
|---|---:|---:|
| Pico de error del roundtrip STFT/OLA | 1.38777878e-16 | 1.11022302e-16 |
| RMS del error del roundtrip | 3.13915470e-17 | 2.38538560e-17 |
| Tolerancia absoluta de roundtrip | 1.00000000e-12 | 1.00000000e-12 |
| Denominador OLA mínimo | 1.25000000 | 1.25000000 |
| Error pico de SDV frente a referencia analítica | 5.29373637e-14 | 1.42001423e-14 |
| Error pico de SDI frente a referencia analítica | 2.64703200e-14 | 5.31135144e-15 |
| Pico del residual, recalculado desde los WAV | 0.109375000 | 0.0585937500 |
| RMS del residual, recalculado desde los WAV | 0.0626571391 | 0.0341797361 |

El residual es `Mix − SDV − SDI`. En esta prueba no tenía por qué ser cero: las ramas usaron factores distintos. Es una medida de discrepancia respecto al Mix, no de calidad de separación.

## Alcance y cierre

Estos resultados cubren las entradas y configuraciones indicadas. Los registros de alineación se construyeron para señales generadas sobre los mismos índices; los rechazos prueban el vínculo documental, no la capacidad de medir alineación acústica en otros archivos. El uso de `epsilon` en estas pruebas no calibra un umbral acústico. La prueba integral cubrió un Mix corto y una sola combinación de guías; no verifica rendimiento con archivos largos, escucha ni uso en producción.

La ejecución del verificador devolvió código 0. Solo se utilizaron señales sintéticas generadas en un directorio aislado. No se modificaron archivos versionados, no hubo integración ni publicación, y no se hicieron correcciones automáticas al módulo. El informe se guarda fuera del repositorio.
