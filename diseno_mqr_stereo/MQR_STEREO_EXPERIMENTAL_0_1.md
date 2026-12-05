<!-- coderabbit-ai-generated:v1 -->

# MQR Stereo Experimental 0.1 — diseño técnico independiente

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5ddfd8ee8fee75c4f18ae18abfaa8235a43af25b393328c3bbd527f7d93fa898 -->

**Estado: `DESIGN_COMPLETE — IMPLEMENTATION_NOT_EXECUTED`.** Documento para auditoría de Cris; no aprobado. Ningún motor ni prueba T1–T13 se ha ejecutado para este encargo; no se procesó audio. Los estados dinámicos son `NOT_EXECUTED`. La rama de entrega del laboratorio es `coderabbit/respond-to-spanish-greeting/4e10c10e`, separada de `main`; contiene también la entrega previa del harness.

<!-- /coderabbit-ai-generated:v1 -->

**Convenciones:** **HECHO** = comprobado por lectura del baseline citado; **PROPUESTA** = decisión de diseño; **HIPÓTESIS** = requiere medición; **RIESGO** = consecuencia posible; **NO VERIFICADO** = sin evidencia suficiente. Las referencias [S1]–[S12] apuntan al archivo del commit exacto, no a una rama móvil. El pseudocódigo expresa contratos, no es un parche.

## 1. Resumen ejecutivo

**HECHO.** MQR construye una máscara por par desde guías reducidas a mono, la difunde sobre los canales del STFT del Mix y aplica su complementaria a la salida instrumental. Calcula tres consensos por bloque. [S1] [S6] [S7]

**PROPUESTA.** Crear la variante separada `sdv_sdi_mqr_stereo_experimental_0_1.py` con `--mask-mode mono_shared|per_channel` y default `mono_shared`. El primer modo conserva la ruta histórica. En `per_channel`, Mix y guías son estéreo estrictos; cada canal calcula sus máscaras, confianza, desacuerdo y los tres consensos. Aplicar cada máscara únicamente a su canal. Conservar la FFT, hop, fórmula, `power`, `epsilon`, precisión, ponderaciones y demás parámetros existentes. [S2] [S5] [S6] [S7]

**RIESGO.** Máscaras L/R distintas pueden cambiar la relación de amplitudes y anchura estéreo de cada salida. Se preservan orden, temporización común, ausencia de mezcla cruzada y fase del Mix por canal en bins de salida no nula; no se promete idéntica anchura en cada salida. La suma conserva cada canal en STFT, sujeta a redondeo y reconstrucción. [S1] [S5] [S7]

## 2. Baseline y procedencia

**HECHO.** Fuente `arielwilliam1986-source/SDV-SDI_SGM`, `main` en `b64f15ae8b28e46eef3c024dc62c85fe27c69494`, archivo [`Proyecto SDV-SDI_SGM/sdv_sdi_mqr_engine.py`][SRC]. El SHA-256 del blob es `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a479` y **coincide** con el indicado. La referencia remota `main` apuntaba a ese commit. Se leyó el blob, sin ejecutar ni modificar el motor ni utilizar ZIP.

**HECHO.** El código identifica MQR v1.0.0 y spec v1.3.0; requiere NumPy, SciPy y SoundFile, con matplotlib opcional. El spec externo nombrado no se encontró en el árbol `main`: sus exigencias no se verifican aquí salvo las expresadas en código. [S1] [S2]

**RIESGO.** El encabezado menciona PCM_24 predeterminado, pero `OUTPUT_SUBTYPE` ejecutable es `FLOAT`. La propuesta preserva `FLOAT`; el comentario no demuestra el comportamiento. [S1] [S2]

## 3. Mapa de funciones afectadas

| Punto | HECHO | PROPUESTA para la copia experimental |
|---|---|---|
| `build_arg_parser`, `main`, `run_experiment`, `load_manifest` | `--mode` controla el flujo; `--consensus` selecciona el candidato principal, calculándose los tres. [S8] [S12] | Añadir selector independiente `--mask-mode`; resolver antes de validar sin cambiar `--mode` ni el manifest histórico. |
| `probe_file`, `validate_mix`, `validate_guide`, `compare_durations` | SR 44100, 1–2 canales, mono con warning; diferencias de duración se informan. [S3] | Preservar política en `mono_shared`; exigir 2 canales y duración exacta en `per_channel`. |
| `analyze_alignment`, `stream_level_stats`, `analyze_guide_scale` | Diagnóstico de alineación mono sin corrección; escala mono y factores por defecto 1. [S4] | Mantener diagnósticos y factores originales, identificados como mono; no agregar ganancia ni interpretar diagnóstico mono como prueba L/R. |
| `read_span`, `FramePlan`, `stft_span_frames`, `OlaStream` | Lectura `(samples,channels)`, STFT `(channels,bins,frames)` y OLA multicanal. [S5] | Mantener plan y orden; en modo nuevo pasar ambas columnas de guía a STFT. |
| `_run_core`, `compute_vocal_mask`, `apply_optional_smoothing` | Guías a mono, máscara TF, cobertura neutra y filtro opcional. [S5] [S7] | Procesar cada canal y conservar fórmula; tratamiento de halo definido en §5. |
| `confidence_and_disagreement`, `consensus_from_masks`, `PairwiseAccum`, `GlobalMaskAccum` | Fórmulas entre modelos y acumuladores que suponen mapas 2D. [S6] | Instancias por canal; conservar fórmulas y aproximaciones etiquetadas. |
| `CandidateRunner`, `CandidateMetrics`, `post_wav_identity` | OLA; métricas temporales y post-WAV usan downmix. [S9] [S10] | Agregar métricas L/R y estéreo; mantener identificadas las históricas. |
| `_open_memmap`, `_run_core`, `write_pngs` | Mapas float32 2D y visualizaciones que asumen 2D. [S7] [S8] [S12] | En ruta nueva mapas `(2,B,K)` y PNG separados por canal; `mono_shared` conserva formato 2D. |
| `write_reports`, `build_document_meta`, `build_validation_status`, `run_self_test` | 24 secciones JSON, metadatos y self-test. [S10] [S11] [S12] | Extender secciones y diseñar T1–T13; el self-test no se ejecuta en esta fase. |

## 4. Inventario de llamadas mono

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7f07232267ad35f243b1bf77db824a7b9c54eda25ce9c3c1022bbfd5df5de6bc -->

**HECHO.** Búsqueda literal del archivo: 11 llamadas a `mono_downmix` más su definición en L445. No hay llamadas directas en informes, visualización ni self-test; sí existen otras reducciones por eje que deben revisarse. [S3] [S4] [S7] [S9] [S10]

<!-- /coderabbit-ai-generated:v1 -->

| Ubicación | Clasificación | Uso y decisión |
|---|---|---|
| L885, L887 `analyze_alignment` | B alineación | Mix y guía para NCC; conservar como diagnóstico mono auxiliar, sin desplazar canales. [S4] |
| L952 `stream_level_stats` | C métricas; influye A si se activa compensación | RMS y energía mono alimentan `analyze_guide_scale`; mantener factores escalares originales por rol y default `none`. [S4] |
| L1805–1807 `CandidateMetrics.update_time` | C métricas/validación | Reduce Mix y salidas para energía, correlación e identidad. Mantener como auxiliar y agregar L/R. [S9] |
| L2325–2326 `_run_core` | A separación central | Reduce las dos guías antes de STFT. Mantener solo en `mono_shared`; omitir en `per_channel`. [S7] |
| L2556–2558 `post_wav_identity` | C validación | Reduce Mix, SDV y SDI al releer WAV. Conservar como auxiliar y agregar medición L/R. [S10] |
| Informes/PNG y self-test | D informes; E pruebas internas | No llaman directamente a `mono_downmix`; consumen datos 2D o métricas agregadas y necesitan adaptar contratos. [S11] [S12] |

**HECHO.** `CandidateMetrics.update_freq` promedia magnitudes por canal y suma energía entre canales; `IPDAccum` y `StereoAccum` reciben ambos canales. Esas reducciones son métricas agregadas y no reemplazan un desglose L/R. [S9]

## 5. Modos, arquitectura y máscaras

**PROPUESTA.** `mask_mode` se selecciona solo con `--mask-mode`; sin bandera = `mono_shared`. Valor inválido: error antes de crear salidas. `--mode` mantiene sus cuatro valores. Registrar en `document_meta`, `stft_configuration` y texto el modo, orden `L,R`, variante `MQR Stereo Experimental 0.1`, SHA del script realmente ejecutado, SHA de baseline de origen, parámetros efectivos, versiones, forma/dtype de mapas y hashes de entradas. [S8] [S10] [S12]

**PROPUESTA.** `mono_shared` conserva el orden de operaciones, reducción, validación, cobertura, suavizado por bloque, formas 2D, rutas de candidatos y campos históricos; añadir únicamente metadatos nuevos. Equivalencia byte a byte con baseline en mismo entorno es **HIPÓTESIS**, sujeta a T1. [S1] [S3] [S7]

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3aaeeae69adf54ac32c3e2ec6fc291f2ad85815eabd7978c37bfaaa4683723bb -->

**PROPUESTA.** En `per_channel`, Mix y cada guía vocal e instrumental deben tener 2 canales y exactamente el mismo número positivo de muestras; SR = 44100 Hz. Ante incompatibilidad, abortar antes de crear salida con par, rol, valor real y esperado. No convertir mono, recortar ni rellenar por duración; se conserva el padding STFT de [S5]. Esta política nueva es más estricta que los warnings de duración y la cobertura neutra histórica; `mono_shared` mantiene lo anterior. [S2] [S3] [S7]

<!-- /coderabbit-ai-generated:v1 -->

**PROPUESTA.** Sin smoothing, cálculo por trama igual que el baseline. Con smoothing activo en `per_channel`, calcular un halo de una trama por lado y la misma mediana 3×3 `nearest`, recortar y escribir `[f0,f1)`; en extremos globales usar `nearest`, después de la política de cobertura. Recalcular halo mantiene memoria acotada. **Diferencia explícita:** el baseline filtra cada bloque por separado; el halo puede cambiar valores en sus fronteras para `per_channel`. `mono_shared` conserva el filtro histórico. Es una decisión de continuidad del nuevo modo, no equivalencia con baseline ni cambio de parámetros. [S5] [S7]

```text
para cada bloque central [f0,f1):
    leer Mix y guías con el FramePlan y padding originales
    X = STFT(Mix)                                  # [2,B,F] complejo
    para cada par k y canal c en [L,R]:
        V, I = magnitudes STFT de la columna c de las guías
        M[k,c] = máscara original(V,I,power,epsilon)
        aplicar cobertura y, si corresponde, filtro con halo por canal
    para cada canal c:
        confianza[c], desacuerdo[c], c_k[c] = funciones originales(M[:,c])
        consenso[m,c] = método original m aplicado solo a M[:,c]
    para cada candidato y canal c:
        Vout[c] = X[c] * M_c; Iout[c] = X[c] * (1 - M_c)
    acumular métricas por canal, escribir mapas float32 y avanzar OLA
```

**PROPUESTA.** Máscaras `float64` en cómputo; cada mapa guardado individual/consenso `float32` de forma `(2,B,K)`, mismo nombre dentro de la corrida. Derivar `Mi=1-Mv` por canal tras suavizado para cada candidato. Medir cuantización de mapa guardado, que no sustituye a la máscara `float64` aplicada. No promediar máscaras L/R ni reconstruir desde guías. [S1] [S2] [S5] [S7]

## 6. Consenso, confianza y desacuerdo

**HECHO.** `weighted_mean` es media con pesos iniciales iguales; no hay pesos de familia configurados. `median` es mediana por bin. Para N≥2, `c[k]=1-mean(j≠k)|M[k]-M[j]|`, `w[k]=clip(c[k],floor,∞)^beta/sum_j(...)`, consenso `sum_k(w[k]*M[k])`; `beta=1`, `floor=1e-6`. Desacuerdo es desviación estándar poblacional entre modelos y confianza `clip(1-2*std,0,1)`. N=1: `c=1`, confianza 1 y desacuerdo 0. [S2] [S6]

**PROPUESTA.** Invocar las mismas funciones separadamente para L y R: conceptualmente `masks=(N,2,B,F)`, `c_k=(N,2,B,F)`, mapas `(2,B,F)`. Calcular siempre los tres métodos y elegir WAV principal con `--consensus`. Aplicar pairwise, MAD, estadísticas y diferencias entre consensos por canal. Si se activa la opción histórica `rms_match`, usar el mismo factor escalar histórico por guía calculado en mono en ambos canales, informándolo; no habilitarlo ni cambiar el default `none`. Sin nuevos pesos intercanal. [S4] [S6] [S7]

**RIESGO.** La confianza mide concordancia entre modelos, no verdad física; N=1 es degenerado y se rotula. [S6]

## 7. Alineación, fase y geometría

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1628bdb405db9083ae77ac1352ea2c009a02c077ea6b9eaf6deecc220cd5a8c0 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9d4dd8242aa6866a7fda1e38268b8744c5cf02c4cfeb34ab6274d521d3058657 -->

**PROPUESTA.** Conservar NCC mono por guía como diagnóstico con un único lag estimado común a ambos canales; aplicar **0 muestras de desplazamiento** tanto a L como a R. `--allow-misaligned` solo autoriza seguir con datos sin desplazar. Registrar lag, política y lag aplicado. Añadir diagnósticos L/R con el mismo criterio, sin corrección, y advertir si sus lags difieren en más de una muestra. Para esta variante, declarar diagnóstico `UNKNOWN` si hay menos de 4096 muestras comparables, varianza de cualquiera de las señales ≤1e-24, pico no finito, error o correlación pico <0.1; incluir los valores y umbrales en el informe. En `per_channel`, un diagnóstico `UNKNOWN` de cualquiera de las guías impide continuar; `--allow-misaligned` solo aplica a una clasificación `MISALIGNED` válida y no autoriza ignorar `UNKNOWN`. `mono_shared` conserva su comportamiento histórico. Un diagnóstico disponible no demuestra alineación verdadera. El baseline evalúa vocal e instrumental por separado. [S2] [S4] [S8]

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

**RIESGO.** Antifase L/R puede cancelar en mono; un lag mono satisfactorio no prueba alineación de ambos canales. Cero energía o correlación ambigua impiden concluir. [S4]

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c316a1513432381cc12600e4a29f052fe8f7099dacb3905f45ea67668b43ba24 -->

**PROPUESTA.** Mantener índice `0=L,1=R` de entrada a salida sin intercambios. La multiplicación pre-OLA por máscara real no negativa conserva la fase de `X_mix[c]` en bins no nulos; si señal o máscara es cero, fase indefinida. Distintas máscaras pueden cambiar amplitud relativa, correlación y energía mid/side: medir Mix, SDV y SDI, sin declarar preservación perceptual. [S5] [S7] [S9]

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:47bc7a2f22c50fb36154eb912617df7160858d895ddd1527290ada63e506ff31 -->

**NO VERIFICADO.** Un WAV estéreo no demuestra que sus canales estén correctamente etiquetados. Admitir en el manifest opcional `channel_order: ["L", "R"]` aplicable a todos los archivos; rechazar otro valor explícito en `per_channel`. Si falta, usar índices L,R y registrar `ASSUMED_UNVERIFIED`; sin permutar automáticamente. Una prueba con señales conocidas detecta intercambio de índices del programa, no garantiza la semántica de entradas externas. [S3] [S7]

<!-- /coderabbit-ai-generated:v1 -->

## 8. Memoria y recursos

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:815c03b07afd9d88d629c3e93c01363b8d44a1080a0b28afb88109f9743f961b -->

**HECHO.** `_run_core` crea `2N+8` mapas: dos por par, seis de consenso, confianza y desacuerdo; cada uno `(B,K)` float32. `pair_data`, `np.stack`, `c_k`, magnitudes, consensos y OLA coexisten por chunk. `PairwiseAccum` conserva perfiles por par y muestras para percentiles aproximados; sus perfiles suman O(N²×(B+K)) para N pares. [S2] [S6] [S7]

<!-- /coderabbit-ai-generated:v1 -->

**PROPUESTA.** Disco lógico de `.npy`, sin cabeceras: histórico `4×(2N+8)×B×K` bytes; nuevo `4×(2N+8)×2×B×K`. `B=n_fft/2+1`; `K=floor((n_fft/2+samples-1)/hop)+1`. Ejemplo 10 min a 44100 Hz, FFT 4096, hop 1024, N=3: B=2049, K=25842; aproximadamente 2.76 GiB históricos y 5.52 GiB nuevos, sin cabeceras, WAV ni margen. Es cálculo, no memoria medida. [S2] [S5] [S7]

**PROPUESTA.** Procesar L y R secuencialmente por bloque, conservando STFT estéreo del Mix y máscaras por modelo del canal activo; escribir slice, acumular y liberar temporales por alcance natural. No cargar mapas completos en RAM. Para B=2049, F=256, N=3, un STFT estéreo complex128 ocupa ~16.0 MiB y un stack conceptual `N×2×B×F` float64 ~24.0 MiB; no son el pico total. Medianas, pesos, `c_k`, magnitudes, OLA y FFT pueden coexistir. Evitar copias simultáneas innecesarias sin cambiar fórmulas. [S5] [S6] [S7]

**HECHO / RIESGO.** `analyze_alignment` acumula bloques mono, concatena señales completas, construye envolventes y FFT: su memoria puede crecer con duración aunque el núcleo sea por bloques. Las páginas de memmaps pueden afectar RSS. No se garantiza memoria total constante. [S4] [S7]

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bc882bc02dee255be3fe25aad7ac286b383c8a63856ead8769762e8ad434e9f5 -->

**PROPUESTA.** Calcular disco requerido con margen antes de abrir salidas; si no alcanza, abortar sin alterar archivos existentes ni cambiar parámetros. Crear directorio de corrida exclusivo, registrar propiedad y cerrar writers/mapas en éxito y excepciones; informar errores y conservar parciales, sin borrar máscaras. `flush` o `del` no prueban cierre. El baseline ejecuta `for arr in mm.values(): arr.flush(); del mm`, dejando `arr` hasta salir; su efecto requiere evidencia propia. La nueva ruta debe liberar vistas y referencias propietarias antes de concluir el ciclo natural; no forzar `_mmap.close()` con aliases vivos. Si no se acredita el estado, informar `UNKNOWN`. [S13]

<!-- /coderabbit-ai-generated:v1 -->

**PROPUESTA.** `memory_peak_bytes`: `VmHWM` de `/proc/self/status` ×1024 cuando lectura íntegra declare `kB`; registrar fuente, unidad, alcance de proceso y plataforma. Si es ilegible o falta, `null`/`UNKNOWN`; no inferir desde tamaños. Incluye inicialización y alineación. Medir tiempos con reloj monotónico y etiquetar intervalos de preflight, alineación, núcleo e informes. Android/Termux y RSS real: `NOT_EXECUTED`. [S8]

## 9. Métricas e informes

**HECHO.** `CandidateMetrics.update_time` y `post_wav_identity` suman errores tras downmix: errores opuestos en L/R pueden cancelarse. `peak_error` actual se deriva de picos de señales, no de `max(abs(Mix-SDV-SDI))`. Las métricas espectrales también incluyen reducciones de canal. [S9] [S10]

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1114dd1a969e96f2c527f87dfe8165b3b34857e0dc0205e8dcdbcf8187e5f628 -->

**PROPUESTA.** Por candidato, acumular en `float64` sobre muestras finales OLA y, si hay WAV, tras releerlos: `e_c[n]=mix_c[n]-sdv_c[n]-sdi_c[n]`, `E_c=sum(e_c²)`, `R_c=sum(mix_c²)`, `N_c`, `max_abs_error_c`, `rms_error_c=sqrt(E_c/N_c)` y `snr_c=10log10(R_c/E_c)`. Estéreo agregado usa `E_L+E_R`, `R_L+R_R` y `N_L+N_R`, sin downmix previo. Si `R=0,E=0`: `null/SILENT_REFERENCE`; `R>0,E=0`: `null/ZERO_ERROR`; `R=0,E>0`: `null/ZERO_REFERENCE_WITH_ERROR`. Sin frames o lectura fallida: `UNKNOWN`. Para `per_channel`, coordinar SDV y SDI por intervalo absoluto `[a,b)` emitido por OLA, exigir índices y longitudes iguales y leer Mix en ese mismo intervalo con `read_span`; incluir una única vez la cola `flush`, sin solapar ni omitir muestras. Mantener acumuladores separados para OLA y post-WAV. Conservar campos históricos mono y su significado. [S5] [S9] [S10]

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4f5598d89e4ab5be8c570ea48f896e9611acc5f7ff8ce12d10652ef5f410cd33 -->

**PROPUESTA.** Por canal registrar `max|Mv+Mi-1|`, rango, forma/dtype/orden de máscara, consenso, ponderaciones, confianza/desacuerdo, reconstrucción L/R/agregada, tiempo y pico de memoria. Identificar percentiles aproximados; si no hay muestra, `null/NOT_MEASURED`. WAV usa `FLOAT` del código. `analysis_only` registra post-WAV `NOT_EXECUTED`; IPD solo en bins donde ambas señales comparadas son no nulas. Mantener nombres de 24 secciones y añadir claves explícitas. Contrato propuesto: `document_meta.variant={name,version,script_sha256,baseline_sha256,mask_mode,channel_order}`; `stft_configuration.mask_axes=[channel,bin,frame]`, `mask_shape=[2,B,K]` en modo nuevo; `reconstruction_metrics[candidate].per_channel={L,R,stereo_aggregate}` con `{sample_count,sum_reference_sq,sum_error_sq,rms_error,max_abs_error,snr_db,snr_status}` y `domain` (`ola` o `post_wav`); `confidence_analysis.per_channel` y `model_disagreement.per_channel` con estadísticas y método de muestreo; `document_meta.resources={memory_peak_bytes,memory_peak_status,memory_source,processing_seconds}`. En `mono_shared` mantener mapas 2D e identificar la forma efectiva, sin reinterpretar campos históricos. [S2] [S6] [S9] [S10] [S11]

<!-- /coderabbit-ai-generated:v1 -->

**RIESGO.** `SDV+SDI≈Mix` comprueba complementariedad/camino numérico, no calidad de separación. Un resultado limitado de identidad no aprueba el motor. [S1]

## 10. Pruebas de aceptación propuestas — todas `NOT_EXECUTED`

Reglas comunes: audio solo sintético, sin pistas reales del proyecto, semilla y muestras registradas, plataforma/versiones iguales al comparar y directorios nuevos. Usar parámetros por defecto de [S2], `chunk_frames >= 8` [S12]. Reportar entrada/hash, modo, valores, tolerancia y motivo. Sin precondición o medición: `UNKNOWN`; no ejecutada: `NOT_EXECUTED`. Tolerancia interna float64: `abs(error) ≤ 1e-12×max(1,|referencia|)`; mapas float32: `≤1.2e-7`. Un caso aislado no aprueba el motor.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c45b2f3eedd6d464fa47065e08bef00b64c28db8d7392f00c51aa0dc568b0135 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b1c0bbe68f6488ba7b0f79e9ee128ec62dc74bd322c42e3f396e236e34a845b4 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:17391f03ce387a07cec933a8fba0af6060390d8892dc1f47ab7cb95e189b2d76 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8e405f97f1b4df385f5b09fcbccd05838325e926d875a4805c0241b7a4283ccc -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:67e0160931434cae746c3a6697604e9207f84742375d27c2279da821ddd7e24e -->

| ID / objetivo | Entrada y procedimiento | Resultado esperado / PASS | FAIL |
|---|---|---|---|
| T1 regresión | Ráfagas estéreo y 3 pares; además guía mono y diferencias de duración admitidas. Baseline y copia con mismas opciones/entorno en carpetas separadas. | Muestras WAV `FLOAT` decodificadas y `.npy` bit a bit idénticos; campos históricos/decisiones iguales excluyendo identidad nueva, rutas, fecha y tiempo. Comparar sin flag y con `mono_shared`. | Diferencia de muestras, máscaras, política o campos históricos pertinentes. |
| T2 geometría | Mix/3 pares estéreo, ≥8192 muestras, cola no múltiplo de bloque; inspeccionar mapas y metadata. | `2N+8` mapas `(2,B,K)` float32, orden L,R, todos los frames cubiertos. | Forma, orden, dtype, frames o metadata incorrectos. |
| T3 independencia | Señal acotada de banda ancha `a`; `V_L=0.8a,I_L=0.2a`, `V_R=0.2a,I_R=0.8a`. Comparar con fórmula escalar en bins con energía >100×epsilon; repetir alterando solo las guías R. | Oráculo por canal, L inalterado por el cambio en R y diferencia ≥0.1 en 100 bins elegibles; menos bins = `UNKNOWN` de fixture. | Oráculo incorrecto, máscara promediada o guía de un canal afectando al otro. |
| T4 complementariedad | T2 con cada método y máscara individual; inspeccionar float64 aplicado y `.npy` float32. | `Mi=1-Mv`, rango [0,1], suma dentro de tolerancia por canal, incluido último bloque. | Cálculo independiente de Mi, canales cruzados o error/rango fuera de tolerancia. |
| T5 aplicación | Mix con impulsos distintos L/R y guías T3; observar X, máscaras y espectros pre-OLA. Además, en unidad usar espectro L no nulo y R cero con máscaras conocidas. | Por c, `SDV=X[c]Mv[c]`, `SDI=X[c](1-Mv[c])`; el R cero permanece cero en la prueba unitaria. | Máscara compartida/promediada, índice cruzado, suma de guías o discrepancia. |
| T6 consensos | Máscaras analíticas, `[0.1,0.2,0.8]` en L y caso N=1; oráculo independiente. | L: media 0.366666…, mediana 0.2 y ponderada 0.29375 con beta 1/floor 1e-6; N=1 reproduce máscara en los tres; R independiente. | Método omitido, pesos alterados, mezcla L/R o discrepancia numérica. |
| T7 confianza | `[0.1,0.2,0.8]` en L y `[0.8,0.8,0.4]` en R; calcular std poblacional, confianza, `c_k` y pesos por oráculo. | Mapas y pesos concuerdan por canal; N=1 confianza 1/desacuerdo 0 y marca degenerada. | `ddof=1`, pesos compartidos, mezcla de canales o etiquetas incorrectas. |
| T8 reconstrucción | Canales distintos; variante con errores opuestos L/R y otra silenciosa; comparar OLA y WAV con cálculo directo. | Energías, RMS, picos y SNR por canal/agregado concuerdan; silencio tiene estado definido; error opuesto no se cancela. | Desacuerdo con oráculo, cancelación mono presentada como identidad estéreo o SNR silencioso inventado. |
| T9 continuidad | Impulsos en fronteras, longitud no múltiplo de hop; chunks 8,17,256; smoothing OFF/ON en `per_channel`, contra referencia de filtro global. | Sin pérdida/duplicación; diferencias internas ≤1e-12 y post-WAV ≤1e-6 escala completa; halo reproduce mediana global incluso en extremos. `mono_shared` contra baseline al mismo chunk. | Error de frontera, muestra omitida/duplicada o canal mezclado. |
| T10 guías mono | Mix estéreo con guía mono, par mixto y par estéreo; también Mix mono. Examinar ambos modos. | `per_channel` rechaza todo caso distinto de 2/2/2 antes de salida; `mono_shared` conserva warnings y conducta histórica. | Conversión automática, aceptación en modo nuevo o regresión histórica. |
| T11 validación | Fixtures 48000 Hz, ±1 frame, 3 canales, longitud cero y geometría exacta. | `per_channel` rechaza SR/canales/duración inválidos con rol y valores antes de salida; acepta geometría válida. `mono_shared` mantiene el umbral histórico: hasta una muestra se registra `ok`; más de una, `warning`. | Aceptación incompatible, conversión/truncamiento/relleno de entrada o divergencia histórica. |
| T12 recursos | Banco con ≥8 GiB libres y presupuesto de 1 GiB RSS: 10 min sintéticos, N=3, FFT 4096/hop 1024/chunk 256; además 1 min. Medir VmHWM, mapas, fases y cierres. | Ambas corridas sin OOM, pico ≤1 GiB y mapas según fórmula; registrar cierres y alineación por separado. Instrumentar creación y copias de arrays del núcleo con identidad y tamaños, distinguir vistas mapeadas de arrays residentes y verificar que no se materialice un mapa completo `(2,B,K)`; cobertura incompleta de la instrumentación = `UNKNOWN`. Es presupuesto de ensayo, no garantía para todo móvil. | OOM, pico superior, truncación, retención demostrada o carga completa en RAM. Sin espacio, permisos u observación completa: `UNKNOWN`. |
| T13 procedencia | Dos corridas sintéticas independientes en la misma plataforma; comparar SHA de entradas, script, baseline, parámetros, mapas y WAV, ignorando rutas, timestamps y tiempos. | Hashes corresponden a bytes; modo, versiones, forma y parámetros registrados; resultados reproducibles en plataforma fijada. | Identidad falsa, modo ausente o resultados/parámetros distintos. Plataforma distinta sin equivalencia: `UNKNOWN`. |

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

## 11. Riesgos y límites

| Estado | Riesgo | Tratamiento propuesto |
|---|---|---|
| RIESGO | `per_channel` altera imagen estéreo aunque conserve fase local. | Reportar correlación, mid/side y fase sin afirmar preservación perceptual. [S9] |
| RIESGO | Downmix de alineación cancela canales opuestos. | Diagnósticos mono y L/R; ambigüedad `UNKNOWN`; sin desplazamiento. [S4] |
| RIESGO | `np.stack`, medianas y alineación crecen en memoria; mapas afectan RSS. | Presupuesto, canal secuencial, medición y abortos; no prometer capacidad Android sin T12. [S4] [S6] [S7] |
| RIESGO | Cierre parcial y nombres de candidatos colisionantes. | Registro de propiedad, apertura exclusiva, errores; no borrar ni inferir cierre. [S7] [S8] |
| RIESGO | PNG y acumuladores suponen 2D. | Adaptadores explícitos por canal; no entregar 3D a código 2D. [S6] [S12] |
| NO VERIFICADO | Termux/Android, dependencias, precisión, picos, `rms_match` y T1–T13. | `NOT_EXECUTED` hasta autorización y ejecución. |

## 12. Alternativas consideradas

1. **RECOMENDADA:** copia experimental independiente con bifurcación explícita, salida 2D histórica y 3D para el modo nuevo. Permite auditar y proteger original; exige mantener dos rutas y probar divergencias. [S7]
2. **DESCARTADA:** modificar el baseline para agregar flag: contradice su protección. [S1]
3. **DESCARTADA:** promediar máscaras L/R antes de aplicarlas: contradice independencia. [S7]
4. **DESCARTADA:** duplicar automáticamente guía mono: no aporta información independiente y oculta incompatibilidad. [S3]
5. **DESCARTADA:** cargar todas las máscaras en RAM o cambiar FFT/hop/algoritmo para reducir carga. [S2] [S7]

## 13. Complejidad y recomendación

**PROPUESTA.** Complejidad **XL**: dimensiones, consenso, almacenamiento, métricas, recursos, validación y 13 familias de pruebas; no es plazo ni medición. Priorizar aislamiento histórico, oráculos independientes, cuantización y medición en entorno aprobado. La decisión de seleccionar o implementar corresponde a Cris y al usuario.

## 14. Archivos para una implementación futura

**PROPUESTA**, en rama experimental autorizada, sin modificar baseline ni documentación oficial:

- Nuevo `experimentos/mqr_stereo/sdv_sdi_mqr_stereo_experimental_0_1.py`: copia separada y adaptación de §3–9, con atribución y SHA de origen.
- Nuevo `experimentos/mqr_stereo/tests/test_mqr_stereo.py`: T1–T13 con fixtures sintéticos y oráculos independientes.
- Nuevo `experimentos/mqr_stereo/README.md`: requisitos, contratos, esquema y riesgos.
- Nuevo `experimentos/mqr_stereo/fixtures_manifest.json`: definiciones y semillas sintéticas, sin audio real.
- Nuevo `experimentos/mqr_stereo/SHA256SUMS.txt`: hashes de implementación una vez exista. Nada de esta lista se ha creado en esta entrega.

## Referencias del código inspeccionado

[SRC]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py
[S1]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1-L145
[S2]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L162-L285
[S3]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L445-L590
[S4]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L853-L1008
[S5]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1015-L1193
[S6]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1196-L1437
[S7]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2216-L2458
[S8]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2016-L2213
[S9]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1542-L2010
[S10]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2534-L2648
[S11]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2782-L2913
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6267bd9a1ba7c0a013c14254e6e4c69e92348a549ba34d624e11ea2562e47b98 -->

[S12]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3077-L3497
[S13]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2439-L2531

<!-- /coderabbit-ai-generated:v1 -->
