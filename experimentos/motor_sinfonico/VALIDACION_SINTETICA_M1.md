<!-- coderabbit-ai-generated:v1 -->

# M1 del motor sinfónico: implementación y validación sintética

**Estado:** implementado para evaluación experimental. **Canciones, archivos del usuario, escucha, Android/Termux y comparación de calidad sonora: NOT_EXECUTED.**

## Procedencia y alcance

- [Código base](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/tree/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico): `3a4a1ea3f93e9375082e6df650096892c70b9ffd`.
- Diseño: `9dc335923c53e62db579ae730429c03b4f84d97c`; revisión focalizada y padre de la implementación: `47ce072d6d0ba8745dd019b0fcfedab4bfa19720`.
- [Commit de implementación](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/0c788ecf194efa81d5990e9aaad53ad0b0974dd2): `0c788ecf194efa81d5990e9aaad53ad0b0974dd2`; rama experimental `coderabbit/use-preferred-name/68ba415c`.
- Nuevo: [mascara_m1.py](mascara_m1.py) y [test_mascara_m1.py](test_mascara_m1.py). Modificados: [motor_sinfonico.py](motor_sinfonico.py) (selección y procedencia), [test_motor_sinfonico.py](test_motor_sinfonico.py) (prueba integrada con WAV sintéticos). Este informe se publica en un commit documental posterior.

`ejecutar --estimador-base M1` selecciona M1. Si se omite esa opción, se aplica M0; también se puede indicar `--estimador-base M0`. Solo en una corrida M1 se añade `estimador_base: M1` a los metadatos existentes de procedencia. La base sigue siendo una sola máscara vocal con su complemento instrumental. No se tocaron `mascaras.py`, `audio_dsp.py`, requisitos ni las funciones históricas de Dual. M2 no se implementó. No hubo cambios en perfiles, apoyos, STFT/OLA, formato ni medición del residual.

## Fórmula que se ejecuta

Por canal, frecuencia y trama, vota el par si `a^1.8 + b^1.8 > 1e-10`, con a y b las magnitudes vocal e instrumental. Si hay votos, se calcula para cada uno `ell = ln(a + 1e-10) − ln(b + 1e-10)`. La mediana toma el valor central o la media de los dos centrales. Los pesos `w = 1/(1+abs(ell−mediana))` se normalizan al dividir `sum(w·ell)` por `sum(w)`. Después se aplica `h = 1/(1+exp(−clip(1.8·g, −40, 40)))`.

El suavizado solo recorre tres posiciones de frecuencia, con pesos 0,25/0,50/0,25 y borde replicado. Los vecinos sin evidencia se excluyen y solo se renormalizan esos coeficientes. Un centro inválido devuelve 0,5 exacto. NaN o Inf en un espectro se rechazan. La renormalización no modifica las ganancias ni los archivos de entrada.

## Pruebas ejecutadas

Directorio: `experimentos/motor_sinfonico`. Entorno: Ubuntu 26.04.1 LTS x86_64, kernel 6.18.56, glibc 2.43, Python 3.14.4, NumPy 2.5.5, SoundFile 0.14.0 y libsndfile 1.2.2. Se instalaron solo los requisitos ya declarados en un entorno virtual temporal.

```sh
OPENBLAS_NUM_THREADS=1 /tmp/sgm-m1-env/bin/python -B -m unittest -v test_mascara_m1 test_motor_sinfonico
```

| Grupo | Ejecutadas | PASS | FAIL | ERROR |
|---|---:|---:|---:|---:|
| Oráculos de máscara M1 | 7 | 7 | 0 | 0 |
| Motor sinfónico, incluidas regresiones M0 y corrida M1 con apoyos | 7 | 7 | 0 | 0 |

Salida 0 en 27,758 s. Los oráculos cubren los cinco tamaños de voto, mediana par e impar, pesos y centro con valores esperados independientes, borde, huecos y centro neutro, umbral estricto (incluida igualdad), saturación de la sigmoide, las 24 permutaciones, aislamiento entre L/R y entre tramas, rechazo de NaN/Inf y rango. La prueba de CLI M1 cruzó un límite de bloque, comprobó geometría y WAV Float32, recalculó el RMS residual y comparó los SHA-256 del Mix, guías, evidencia y manifiesto antes y después.

La comparación con [own_mask de Dual](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L58-L69) extrae la función original del objeto Git fijado y la usa sobre un tensor complejo sintético con los cuatro votos válidos en todos los bins. Pasó con tolerancia absoluta **1e-12**, relativa cero: margen para el redondeo Float64 en reducciones, logaritmos y exponenciales de estos casos. El límite inferior de la sigmoide se comprobó con tolerancia relativa de 1e-12 y sin tolerancia absoluta para distinguirlo de cero o de una sigmoide sin recorte. Neutro, validez y geometría se comprueban sin tolerancia. La cobertura parcial se comprobó contra las reglas sinfónicas autorizadas.

Controles adicionales: `git diff --cached --check` pasó antes del commit; `git diff --exit-code 3a4a1ea -- experimentos/motor_sinfonico/mascaras.py experimentos/motor_sinfonico/audio_dsp.py experimentos/motor_sinfonico/requirements.txt experimentos/v2_evaluaciones/elis/motor` confirmó que esos archivos quedaron intactos. En una comprobación puntual adicional sobre una misma señal sintética de 32.785 muestras, se ejecutaron ambas versiones de M0 con los tres perfiles: coincidieron los SHA-256 de muestras de SDV/SDI y el informe de métricas por canal. Se extrajo la referencia con `git archive 3a4a1ea3f93e9375082e6df650096892c70b9ffd experimentos/motor_sinfonico | tar -x -C /tmp/sgm-m1-baseline` y se usó el mismo Python con `OPENBLAS_NUM_THREADS=1`, invocando ambos ejecutores con `ejecutar --perfil <perfil> --evidencia <evidencia-sintética>` sobre el mismo manifiesto.

La primera comprobación del entorno detectó que el Python global no tenía NumPy. Se resolvió en el entorno temporal e instalaron las versiones ya fijadas; no hubo fallos en las pruebas ejecutadas. La comparación con Dual requiere acceso al objeto Git fijado. Las pruebas no establecen calidad de separación, superioridad de M1 ni rendimiento en otros dispositivos.
