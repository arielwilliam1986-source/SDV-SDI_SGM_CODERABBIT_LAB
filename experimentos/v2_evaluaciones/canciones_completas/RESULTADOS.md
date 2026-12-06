<!-- coderabbit-ai-generated:v1 -->

# Resultados de las pruebas sintéticas

Entorno: Ubuntu 26.04.1, Python 3.14.4, NumPy 2.5.5 y soundfile 0.14.0. Comando desde la carpeta de esta entrega: `OPENBLAS_NUM_THREADS=1 python -B test_evaluar.py`. Resultado observado: **5 pruebas aprobadas (12,267 s; salida 0)**.

| Prueba | Cobertura |
|---|---|
| `test_long_geometry` | Distribución de ventanas en geometrías de 258,773 s, 540 s y una hora. Se comprueban los índices; no se genera ni procesa audio de esas duraciones. |
| `test_real_reads_bounded_deterministic_and_stereo` | Diagnóstico de audio sintético de 31 s + 17 muestras. Se limita cada lectura a 65.536 muestras, se comprueba la repetibilidad y se detecta un retardo de cinco muestras solo en R. Los hashes no cambian. |
| `test_short_and_silent` | Audio demasiado corto para estimar retardo y señal silenciosa. |
| `test_reject_geometry_and_format` | Rechazo de frecuencia, canales, longitud y contenedor incompatibles. |
| `test_both_profiles_and_stale_hashes` | Ambos perfiles ejecutan y verifican WAV sintéticos cruzando un límite de bloque. Se rechazan una plantilla sin evidencia, una guía alterada y WAV finales modificados. Se comprueba el uso de rutas relativas desde otro directorio. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e4e43e2060bf060b0b668adc08d6b87afd62c3102e6c08e498dfdbb06123a614 -->

## Revalidación después del cambio nativo

Con el mismo entorno y `OPENBLAS_NUM_THREADS=1`:

| Comando | Resultado |
|---|---|
| `python -B test_motor_completo.py` | 2 pruebas, salida 0, 50,755 s. Propio y Fusión se ejecutaron directamente con 31 y 61 segundos sintéticos, respectivamente, más 17 muestras en cada caso. Se releyeron los WAV completos por bloques y se verificaron longitud, hashes y cierre. También se detectó un retardo de cinco muestras en R en dos ventanas intermedias que las originales no cubrían. |
| `python -B test_evaluar.py` | 5 pruebas, salida 0, 14,570 s. |
| `python -B pruebas_duales_v2.py` (desde `elis/motor`) | 5 pruebas, salida 0, 5,696 s. Las copias del núcleo v2 y de la suite coinciden entre perfiles. |

Audio de Elis y Epica: **NOT_EXECUTED**. La prueba de arquitectura no determina la alineación real ni la calidad musical.

<!-- /coderabbit-ai-generated:v1 -->
