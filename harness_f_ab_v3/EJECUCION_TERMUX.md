<!-- coderabbit-ai-generated:v1 -->

# Ejecución futura en Termux

**No ejecutar todavía.** Esta entrega está pendiente de auditoría independiente de Cris. Las instrucciones describen el procedimiento posterior a esa auditoría y a la decisión de Will; no prueban compatibilidad ni autorizan una corrida ahora.

## Requisitos

Android 16 / Termux aarch64, Python 3.14.6, NumPy 2.5.4 y SoundFile 0.14.0. La ruta de salida WAV del propio v3 importa `scipy.signal.resample_poly`; requiere además una instalación funcional de SciPy y libsndfile. Las versiones de SciPy/libsndfile disponibles en Termux y la combinación completa no han sido verificadas. No se incluye ninguna instalación automática.

## Obtener fuentes sin sobrescribir

Después de la auditoría, crear una carpeta privada nueva fuera de repositorios. El siguiente bloque falla si ya existe; conserva todo lo producido y toma el baseline del commit exacto de GitHub. El nombre de rama indicado es la rama asignada a esta tarea.

```sh
set -eu
set -C
WORK_F="$HOME/sdv_f_ab_v3_auditoria"
mkdir -m 700 "$WORK_F"
git clone --branch coderabbit/respond-to-spanish-greeting/4e10c10e https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB.git "$WORK_F/laboratorio"
git clone --no-checkout https://github.com/arielwilliam1986-source/SDV-SDI_SGM.git "$WORK_F/fuente"
git -C "$WORK_F/fuente" show 'b64f15ae8b28e46eef3c024dc62c85fe27c69494:Proyecto SDV-SDI_SGM/MOTOR_SEP_SDV-SDI_v3.py' > "$WORK_F/MOTOR_SEP_SDV-SDI_v3.py"
sha256sum "$WORK_F/MOTOR_SEP_SDV-SDI_v3.py" "$WORK_F/laboratorio/harness_f_ab_v3/harness_f_ab_v3.py"
```

Comparar los hashes con `SHA256SUMS.txt`. El harness rechaza un motor distinto del SHA256 fijado. El SHA del script en el informe identifica los bytes realmente ejecutados. No se requiere modificar ni ejecutar el motor de forma independiente.

## Ejecución posterior a la revisión

Con el mismo `WORK_F` y dependencias verificadas, la primera corrida crea de forma exclusiva un directorio nuevo y guarda allí entradas sintéticas, salidas y `harness_report.json`:

```sh
python "$WORK_F/laboratorio/harness_f_ab_v3/harness_f_ab_v3.py" \
  --engine "$WORK_F/MOTOR_SEP_SDV-SDI_v3.py" \
  --run-dir "$WORK_F/corrida_1"
```

Para contrastar una retención en una segunda corrida independiente, tras conservar el primer informe:

```sh
python "$WORK_F/laboratorio/harness_f_ab_v3/harness_f_ab_v3.py" \
  --engine "$WORK_F/MOTOR_SEP_SDV-SDI_v3.py" \
  --run-dir "$WORK_F/corrida_2" \
  --confirm-report "$WORK_F/corrida_1/harness_report.json"
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3ff5084e0a1222026bb88792a04814f1fd59a3799e41f53a90095c49bf1f1a30 -->

Nunca reutilizar un directorio de corrida: el harness aborta si ya existe. No borrar los artefactos como parte de estas instrucciones. Revisar `execution`, `exit_code`, `stderr`, `observation`, `comparison` y los veredictos limitados en cada JSON; si la ejecución falla o las sondas son incompletas, preservar `UNKNOWN` o `NOT_EXECUTED`. El informe no autentica el origen de otro JSON usado para comparación. Un `PASS_LIMITADO` no aprueba el motor ni cierra el Hallazgo F. El proceso del harness devuelve 1 ante error de ejecución o comparación, 2 ante `FAIL` confirmado y 0 si terminó sin esos casos; 0 también puede acompañar `UNKNOWN` y no significa aprobación.

<!-- /coderabbit-ai-generated:v1 -->
