<!-- coderabbit-ai-generated:v1 -->

# Inspección preliminar del motor baseline v3

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:af5646da48cfeb1ef54eabc0a44ab273b0eb34022ff5516e3d64468f43ed5577 -->

**Estado:** inspección estática preliminar; F-A y F-B `NOT_EXECUTED`. Will proporcionó posteriormente los criterios de trabajo en esta conversación. Esta nota no constituye aprobación ni cierre del Hallazgo F.

<!-- /coderabbit-ai-generated:v1 -->

## Identidad de la fuente

- Repositorio: `arielwilliam1986-source/SDV-SDI_SGM`, referencia `main` en el commit `b64f15ae8b28e46eef3c024dc62c85fe27c69494`.
- Ruta: `Proyecto SDV-SDI_SGM/MOTOR_SEP_SDV-SDI_v3.py`.
- SHA256: `a0550a01cefb1095a0086824e1accfe1d7909b717ff1804920ae6c24d8d8487e`.
- Esta identificación de fuente no verifica que sea el mismo ejemplar que se use en otra plataforma: comparar SHA256 antes de cualquier ejecución.

## Rutas y recursos identificados estáticamente

| Punto | Recurso y comportamiento observable en el código | Límite de la inspección |
|---|---|---|
| `load_manifest`, `sha256_file`, `write_reports`, `main` | `open` para lectura de manifiesto y hashes, y escritura de procedencia e informes; bloques `with`. | La inspección no prueba su cierre en todas las ejecuciones. |
| `init_tee`, `log`, `close_tee` | Archivo de log guardado globalmente en `_TEE_HANDLE`; cierre explícito en las rutas normales de `analysis_only` y de procesamiento completo. | El retorno por excepción de procesamiento o interrupción en `main` ocurre antes de `close_tee`; la persistencia efectiva y cualquier cierre implícito requieren medición. |
| `probe_file`, `check_degeneration`, auditorías de polaridad, alineación, geometría y calidad | `soundfile.info` y aperturas `SoundFile` de audio con context managers, antes del procesamiento. | Las aperturas y cierres de biblioteca deben observarse en tiempo real; `info` puede usar sus propios recursos. |
| `run_processing` | Abre mezcla, guías, referencias opcionales y dos escritores WAV si están habilitados; guarda handles en `opened_pre`. | Una excepción de apertura ordinaria recorre `opened_pre` y llama `close`; los errores de cierre en esa ruta se silencian. `BaseException` no está cubierta por `except Exception`. |
| `run_processing`, preparación y bucle | `FramePlan`, `OlaStream`, acumuladores y arrays NumPy para señales, STFT, ventanas, máscaras temporales, acarreo y métricas. | Son objetos en memoria; no puede inferirse su liberación completa solo por retorno o por cerrar archivos. La preparación posterior a las aperturas ocurre antes del `try/finally` del bucle. |
| `run_processing`, `finally` | Ejecuta primero `ola_v.flush(); ola_i.flush()` y luego los cierres secuenciales de entradas, referencias y escritores. | Una excepción en un `flush` o un cierre puede impedir ejecutar los cierres posteriores; no se ha comprobado dinámicamente. |
| `true_peak_wav` | Reabre cada WAV mediante `SoundFile` con `with`; importa `scipy.signal.resample_poly`. | La ruta completa con WAV requiere SciPy; `--no-wav` evita esta etapa y también los dos escritores. |
| `write_pngs` | Importación opcional de matplotlib y figura cerrada con `plt.close` en el camino normal. | Fuera del alcance de una ejecución sin `--png`; la inspección no demuestra el comportamiento ante fallo de creación o guardado. |

El texto del motor examinado no contiene llamadas a `memmap`, `mmap`, `unlink`, `rmdir`, `remove`, `rmtree` o `tempfile`. Esa búsqueda describe este archivo, no el comportamiento interno de bibliotecas. No se debe trasladar mecánicamente el esquema de máscaras mapeadas de otros motores a v3.

## Relación con documentación F existente

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0ac1cd9d7607dafe86a2dbae02aee04b0308f3c40e20ce4af43c3ea20e1480ac -->

La [especificación unificada de validación dinámica F](https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/f5fb1a5f82faa56c0a633d872ee2ec09885d7819/AUDITORIA_6G1_2026-11-27/17_especificacion_unificada_implementacion_F/ESPECIFICACION_UNIFICADA_VALIDACION_DINAMICA_F.md) aborda una Serie S aislada de memmaps para Hardened, EVO y MQR, separa observación de objetos, mapeos y descriptores, y no identifica criterios F-A/F-B para este v3. Su material describe otro alcance y no demuestra el comportamiento de v3. El encargo actual autoriza desarrollar un instrumento específico de v3, con sus propias restricciones explícitas de no borrar archivos ni usar `gc.collect()`.

<!-- /coderabbit-ai-generated:v1 -->

## Pendiente

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:23b031ab4906a544cece17227d2cd866f2f50c40e97f4bdcdb28eb82820217fe -->

- La definición F-A/F-B fue proporcionada por Will en esta conversación; véase el informe técnico de esta entrega.
- Las comprobaciones dinámicas y la ejecución en Android/Termux permanecen `NOT_EXECUTED` por instrucción de Will.
- El diseño y la implementación requieren la auditoría independiente de Cris antes de cualquier prueba en Termux.


<!-- /coderabbit-ai-generated:v1 -->