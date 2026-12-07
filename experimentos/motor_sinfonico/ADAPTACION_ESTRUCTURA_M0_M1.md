<!-- coderabbit-ai-generated:v1 -->

# Adaptación de entradas y salidas del motor sinfónico M0/M1

**Rama experimental:** `coderabbit/use-preferred-name/68ba415c`. **Base:** `aa66907e2f9ea5bb720abc0aa8d4d5cd8a999c01`, que contiene M1 (`0c788ecf194efa81d5990e9aaad53ad0b0974dd2`). **Implementación:** `39308d0325877d1b7a165c86ee437995fdb596e1`. **Canciones reales, evaluación auditiva y Android/Termux: NOT_EXECUTED.**

## Contrato de entradas

El [esquema 2](manifiesto.sdv-sdi-sgm.ejemplo.json) exige 15 archivos: el Mix, cuatro pares (BS-Roformer, Mel-Band Roformer, PolarFormer y Sub-Roformer) y los seis archivos de abajo. El manifiesto identifica los roles explícitamente y las rutas se resuelven desde Carpeta_Maestra: no se deducen roles de los nombres ni se autentica el contenido musical que el usuario asigne a cada rol. MVSep Multichannel no es un quinto modelo. El [esquema 1](manifiesto.ejemplo.json) sigue admitido con sus listas de hasta dos guías por grupo; las puede omitir para base sola.

| Grupo EVF | Rol | Uso en el motor |
|---|---|---|
| Reverb Removal | A: restored | Referencia de la versión restaurada; registrado como tal, sin sumar ni restar su señal. |
| Reverb Removal | B: instrumental | Guía de la máscara auxiliar instrumental para SDV. |
| Reverb Removal | D: no-reverb vocal | Referencia de la voz seca; registrado como tal, sin reemplazar o modificar B. |
| MVSep Karaoke | C: vocals-back | Referencia de coros; registrada como tal, sin sumarla a E. |
| MVSep Karaoke | E: vocals-full | Guía de la máscara auxiliar vocal para SDI. |
| MVSep Karaoke | D: vocals-lead | Referencia de voz principal; registrada como tal, sin sumarla a E. |

El motor exige los seis roles en esquema 2. Verifica formato, geometría y finitud, lee y registra metadatos, métricas y SHA-256 de los seis, y coteja los hashes antes y después de la corrida. Las referencias no se someten a nuevos requisitos de alineación ni forman parte de la síntesis. Se conserva el diagnóstico y la evidencia externa existentes para las señales de proceso, incluidos B y E. No se remuestrea ni se desplazan señales.

### Activar los seis archivos en el cálculo requeriría otra decisión

La ruta actual de apoyo recibe la STFT de B o E y el complemento respecto al Mix. Usar también A/D de Reverb y C/D de Karaoke como señales exigiría definir nuevas guías, por ejemplo comparar A−D con B y C+D con E, y decidir si se sustituyen o se combinan y cómo. Aunque se derivaran al preparar la entrada, no sería un cambio de estructura neutro: cambiarían las máscaras auxiliares. En M0 y M1 las fórmulas base seguirían iguales, pero con peso de apoyo distinto de cero podrían cambiar SDV, SDI y el residual medido. Con los apoyos desactivados no entrarían al cálculo. No se activó esta variante. Mantener los cuatro archivos como referencias conserva la trazabilidad y la equivalencia; otra opción para una etapa aprobada es comparar las guías alternativas en corridas separadas. Si se requiere que los seis influyan en el audio, ese uso queda pendiente de aprobación.

## Salida y comparación del cálculo

La [guía de ejecución](README.md#ejecutar) muestra `--salida RESULTADOS_CODERABBIT_M0_M1`. La ruta puede ser absoluta o relativa a `--carpeta`; su destino efectivo debe estar en esa subcarpeta reservada o debajo de ella, nunca en carpetas de stems o fuera de Carpeta_Maestra. Antes, el motor creaba corridas directamente bajo la carpeta maestra. Ahora crea una carpeta única por ejecución con prefijo M0 o M1 y perfil, informa su ruta y la registra en `procedencia.json`. Los nombres y el formato de los WAV se conservan.

M0 sigue siendo el consenso aritmético original y predeterminado. M1 sigue usando las mismas parejas válidas, log-razones, mediana, pesos y suavizado de frecuencia. Los módulos de máscaras y DSP permanecen idénticos. Se conserva el complemento instrumental, los perfiles, ambos pesos auxiliares, la síntesis STFT/OLA y la medición del residual. No se implementó M2.

## Validación ejecutada

Ubuntu 26.04.1 x86_64, Python 3.14.4, NumPy 2.5.5, SoundFile 0.14.0, libsndfile 1.2.2. Se usaron los requisitos existentes en un entorno virtual temporal. Comando en `experimentos/motor_sinfonico`:

```sh
OPENBLAS_NUM_THREADS=1 /tmp/sgm-m01-env/bin/python -B -m unittest -v test_mascara_m1 test_motor_sinfonico
```

**Salida 0:** 17 pruebas en 47,235 s: 7 de máscara y 10 del motor, sin fallos ni errores. Las pruebas nuevas cubren los quince roles, roles faltantes o incorrectos, un archivo usado para dos roles, equivalencia entre esquemas para M0 y M1 con apoyos, rutas absolutas y relativas, rechazo de destinos fuera de la carpeta reservada incluso por enlaces simbólicos, preservación de archivos fuente y de corridas anteriores. La comparación usa SHA-256 de muestras, no de cabeceras WAV variables.

Control adicional, con salida 0: se extrajo el código base con `git archive aa66907e2f9ea5bb720abc0aa8d4d5cd8a999c01 experimentos/motor_sinfonico | tar -x -C /tmp/sgm-structure-base`. Se ejecutó desde `experimentos/motor_sinfonico` mediante `OPENBLAS_NUM_THREADS=1 PYTHONPATH=. /tmp/sgm-m01-env/bin/python -B /tmp/sgm-compare-structure.py` (comprobación temporal). Ambos CLI recibieron las mismas entradas del esquema 1, creadas con `MotorTest.fixture(32 * 1024 + 17)` y `MotorTest.evidence()`, y los mismos perfiles y estimadores: los SHA-256 de las muestras SDV/SDI y las métricas por canal coincidieron en las seis combinaciones. `git diff --cached --check` pasó antes del commit, y la verificación del ejemplo JSON confirmó quince rutas distintas. No se infiere calidad acústica de estos resultados.
