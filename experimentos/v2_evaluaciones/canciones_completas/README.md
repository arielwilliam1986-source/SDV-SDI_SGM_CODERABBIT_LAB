<!-- coderabbit-ai-generated:v1 -->

# SDV/SDI v2: canciones completas

`evaluar.py` es el punto de entrada compartido. Sustituye en nuevas corridas a los seis scripts de evidencia de Elis y Epica. Los originales se conservan como evidencia histórica.

## Entradas y comandos

Instala las dependencias declaradas del motor. Copia [el manifiesto de ejemplo](manifiesto_ejemplo.json) y adapta sus 17 rutas al Mix y sus 16 guías. Las rutas internas del manifiesto son relativas al directorio del JSON o pueden ser absolutas. Todos los archivos deben tener exactamente el mismo número positivo de muestras, dos canales y 44.100 Hz. Se comprueba el contenedor y subtipo: WAV/WAVEX/RF64 PCM o IEEE float admitidos por v2, o FLAC PCM de 8, 16 o 24 bits. No hay remuestreo ni ajustes.

Desde este directorio, con el entorno Python activado:

```sh
python -m pip install -r ../elis/motor/requirements.txt
python evaluar.py elis diagnosticar --manifiesto ../mis_datos/entrada.json > diagnostico.json
python evaluar.py elis ejecutar --manifiesto ../mis_datos/entrada.json --alineacion evidencia_externa.json --salida nueva_corrida
python evaluar.py elis verificar --mix ../mis_datos/audio/mix.wav --corrida nueva_corrida
```

Para Epica, usa `epica` en los tres comandos. Las rutas de argumentos se resuelven desde el directorio actual; el motor se localiza desde el propio script. La carpeta de salida debe ser nueva. Las salidas del motor y del verificador conservan el esquema v2 y los hashes; el verificador comprueba la corrida nueva con su subcarpeta `base/`. Si mueves la corrida, proporciona el mismo Mix mediante `--mix`: no se usan las rutas históricas del JSON para abrirlo. Conserva los 17 archivos de entrada sin cambios mientras se procesan; los hashes detectan modificaciones persistentes, pero no son un control de bloqueo contra escrituras concurrentes.

El diagnóstico entrega `plantilla_evidencia_externa` con hashes y offsets nulos. Guárdala separadamente y documenta método, referencia y offsets por canal **solo con evidencia externa comprobada**. No rellenes la plantilla con los máximos de correlación. El ejecutor conserva la validación original de v2, incluida la comprobación de contradicciones de sus tres ventanas, y no utiliza el diagnóstico ampliado como prueba de alineación.

## Diagnóstico reproducible

Analiza hasta 24 ventanas sin solapamiento de las porciones centrales comparadas, distribuidas desde el comienzo hasta el final; registra sus índices, el lag estimado en muestras, la correlación con signo y la ventaja del pico frente al segundo y frente a picos a más de 32 muestras. L y R se analizan por separado. Un lag positivo indica retraso de la guía respecto al Mix. Se usa correlación normalizada por energía y centrada por cada posición candidata, con un máximo absoluto para buscar el pico. Un pico cercano al límite, ambiguo, débil o sin energía queda marcado `UNKNOWN`; un pico informativo se marca `INDICIO`. El estado de alineación general siempre es `UNKNOWN` en este informe. En entradas extremadamente cortas (ventana menor de 256 muestras) no se estima retardo.

La inspección v2 lee hasta 65.536 muestras por canal por bloque y calcula SHA-256 por bloques de 1 MiB. El diagnóstico ampliado abre un Mix y una guía a la vez, con ventanas de hasta 16.384 muestras y un margen de hasta 2.048 por lado. El número de ventanas y la memoria de audio no crecen con la duración; sí crecen la lectura completa de integridad y la ejecución DSP. El diagnóstico local no descarta retardos fuera del rango, cambios entre ventanas ni diferencias de fase.

```sh
OPENBLAS_NUM_THREADS=1 python -B test_evaluar.py
```

[Auditoría y registro de cambios](AUDITORIA.md).
