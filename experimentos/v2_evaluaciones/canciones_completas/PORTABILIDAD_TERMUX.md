<!-- coderabbit-ai-generated:v1 -->

# Portabilidad de las pruebas SDV/SDI v2

Base: `4b9618c09913a82180498c1188e51fc1bccf6849`. Rama experimental: `coderabbit/portabilidad-v2-termux-68ba415c`.

## Causa y cambio

- Termux reportó `pathlib.UnsupportedOperation` al crear enlaces físicos para los WAV sintéticos; cuatro pruebas de `test_evaluar.py` se detuvieron durante la preparación. Solo pasó la prueba de planificación que no crea esos archivos.
- `test_evaluar.py` y `test_motor_completo.py` tenían un uso de `Path.hardlink_to()` cada uno. La búsqueda en archivos Python y shell versionados no encontró otros usos ni enlaces simbólicos. Ambas suites crean ahora copias byte por byte mediante `shutil.copyfile()`, de la biblioteca estándar, con las mismas rutas, contenidos y hashes. Cada copia ocupa espacio temporal en disco; esto no cambia cómo leen el audio los motores.
- Se conservan las aserciones y los casos de ambos perfiles: SHA-256, lecturas acotadas, determinismo, estéreo independiente, geometrías válidas e inválidas, silencio, entradas cortas, formatos y ejecuciones sintéticas de 31 y 61 segundos más 17 muestras. Las fórmulas, parámetros DSP, convenciones de residual y contratos de alineación permanecen intactos.

## Validación

Desde `experimentos/v2_evaluaciones/canciones_completas`, con el entorno virtual activo:

```sh
OPENBLAS_NUM_THREADS=1 python -B test_evaluar.py
OPENBLAS_NUM_THREADS=1 python -B test_motor_completo.py
```

| Suite | Ejecutadas | PASS | FAIL | ERROR | Tiempo | Salida |
|---|---:|---:|---:|---:|---:|---:|
| `test_evaluar.py` | 5 | 5 | 0 | 0 | 17,123 s | 0 |
| `test_motor_completo.py` | 2 | 2 | 0 | 0 | 52,759 s | 0 |

Entorno de estas ejecuciones: Ubuntu 26.04.1 LTS, Linux 6.18.56 x86_64, glibc 2.43, CPython 3.14.4, NumPy 2.5.5, SoundFile 0.14.0 y libsndfile 1.2.2. SciPy no está instalado y no se necesita para estas suites. Las pruebas generan sus WAV temporales y no usan servicios externos.

- **Android / Termux: `UNKNOWN`.** Sin dispositivo ni emulador disponible. Queda por repetir las dos suites en el entorno indicado: Python 3.14.6, NumPy 2.5.4, SoundFile 0.14.0 y SciPy 1.18.1.
- **Procesamiento musical real: `NOT_EXECUTED`.**
