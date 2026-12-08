<!-- coderabbit-ai-generated:v1 -->

# Resultados de las pruebas sintéticas SDV-SDI

**Código validado:** `f6170452e6f85222f1b18ab83f2d56edc9925e86`. Antes de ejecutar se confirmó que el HEAD local y remoto de `coderabbit/use-preferred-name/68ba415c` coincidían con ese SHA. El commit de publicación añade únicamente este informe.

## Resultado

| Suite | Pasaron | Fallos | Errores | Omitidas | Código de salida |
|---|---:|---:|---:|---:|---:|
| `test_auxiliares.py` | 3 | 0 | 0 | 0 | 0 |
| `test_motor_sinfonico.py` | 14 | 0 | 0 | 0 | 0 |

El caso `test_schema2_active_auxiliaries_for_m0_and_m1` comprobó S y M con ambas políticas para M0/M1: valores esperados de SDV y SDI, cobertura completa y parcial, y que cambiar R no altera L. `test_weight_zero_against_pinned_motor_per_stem_and_estimator` comparó muestras Float32 y SHA-256 por rama en `(0,0)`, `(0,k)` y `(r,0)` contra el motor fijado en el commit documental de referencia; también comprobó que no se calculó el apoyo de la rama con peso cero.

## Comandos y entorno

Directorio de ejecución: `experimentos/motor_sinfonico/`. Ubuntu 26.04.1 LTS x86_64, CPython 3.14.4 (GCC 15.2.0), NumPy 2.5.5, SoundFile 0.14.0 y libsndfile 1.2.2. El intérprete global no tenía NumPy; se crearon un entorno virtual temporal y una instalación local con `uv pip install --python "$task_env/venv/bin/python" -r requirements.txt`. No se instalaron paquetes globales. Se registraron estas invocaciones, en orden:

```sh
task_env=$(cat /tmp/sgm-synthetic-f617045-path)
OPENBLAS_NUM_THREADS=1 "$task_env/venv/bin/python" -B test_auxiliares.py -v -f > "$task_env/test_auxiliares.log" 2>&1
OPENBLAS_NUM_THREADS=1 "$task_env/venv/bin/python" -B test_motor_sinfonico.py -v -f > "$task_env/test_motor_sinfonico.log" 2>&1
```

Se configuró `-f` para detener la suite ante el primer fallo y la segunda invocación solo se lanzó tras confirmar el código 0 de la primera.

## Alcance y procedencia de los datos

- [test_auxiliares.py](test_auxiliares.py) crea arreglos complejos en memoria.
- [test_motor_sinfonico.py](test_motor_sinfonico.py) crea las entradas WAV/FLAC, manifiestos y salidas dentro de directorios temporales. Sus señales proceden de NumPy con semilla fija, impulsos, escalados y otras transformaciones de esas mismas señales. Los nombres musicales usados en algunos fixtures son etiquetas: el caso `test_full_song_cli_profiles_and_float32` genera su propia señal de 32 segundos.
- El oráculo histórico lee código versionado mediante `git show`, no archivos musicales. No se accedió a las carpetas musicales del usuario.
- Otras suites, escucha, Termux y audio musical real no se ejecutaron. Procesamiento musical real: **NOT_AUTHORIZED / NOT_EXECUTED**. Estos resultados no acreditan calidad perceptual. Pendientes la validación de Cris y la aprobación final de Will.

## Resultados individuales

### test_auxiliares.py

```text
test_complex_reconstruction_and_nonlinear_mean (__main__.AuxiliaryTest.test_complex_reconstruction_and_nonlinear_mean) ... ok
test_coverage_partial_and_cancellation_by_channel (__main__.AuxiliaryTest.test_coverage_partial_and_cancellation_by_channel) ... ok
test_threshold_and_nonfinite (__main__.AuxiliaryTest.test_threshold_and_nonfinite) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.032s

OK
```

### test_motor_sinfonico.py

```text
test_bounded_render_and_block_edges (__main__.MotorTest.test_bounded_render_and_block_edges) ... ok
test_complete_layout_matches_legacy_for_both_estimators (__main__.MotorTest.test_complete_layout_matches_legacy_for_both_estimators) ... ok
test_complete_layout_rejects_missing_and_incorrect_roles (__main__.MotorTest.test_complete_layout_rejects_missing_and_incorrect_roles) ... ok
test_entry_and_manifest_mutations_still_detected (__main__.MotorTest.test_entry_and_manifest_mutations_still_detected) ... ok
test_fresh_folders_for_same_profile (__main__.MotorTest.test_fresh_folders_for_same_profile) ... ok
test_full_song_cli_profiles_and_float32 (__main__.MotorTest.test_full_song_cli_profiles_and_float32) ... ok
test_m1_cli_with_supports_and_unchanged_sources (__main__.MotorTest.test_m1_cli_with_supports_and_unchanged_sources) ... ok
test_missing_evidence_in_single_bin (__main__.MotorTest.test_missing_evidence_in_single_bin) ... ok
test_no_alignment_gate (__main__.MotorTest.test_no_alignment_gate) ... ok
test_output_rejects_input_folders_and_escape (__main__.MotorTest.test_output_rejects_input_folders_and_escape) ... ok
test_reject_bad_geometry_and_nonfinite (__main__.MotorTest.test_reject_bad_geometry_and_nonfinite) ... ok
test_schema2_active_auxiliaries_for_m0_and_m1 (__main__.MotorTest.test_schema2_active_auxiliaries_for_m0_and_m1) ... ok
test_schema2_rejects_mixed_models (__main__.MotorTest.test_schema2_rejects_mixed_models) ... ok
test_weight_zero_against_pinned_motor_per_stem_and_estimator (__main__.MotorTest.test_weight_zero_against_pinned_motor_per_stem_and_estimator) ... ok

----------------------------------------------------------------------
Ran 14 tests in 27.871s

OK
```
