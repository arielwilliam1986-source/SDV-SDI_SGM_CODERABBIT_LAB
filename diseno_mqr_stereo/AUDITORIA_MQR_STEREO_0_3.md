<!-- coderabbit-ai-generated:v1 -->

# Auditoría documental independiente — MQR Stereo Experimental 0.3

**Dictamen:** arquitectura viable como diseño; **requiere cerrar decisiones antes de implementar**. Esta revisión se limita a inspección estática y razonamiento. La especificación 0.3 recibida sustituye las propuestas 0.1 y 0.2 a efectos de diseño; el documento 0.1 publicado permanece como antecedente. Este informe propone cierres; la aprobación corresponde a Cris y a Will.

| Elemento | Estado |
|---|---|
| Revisión documental CodeRabbit del adjunto 0.3 | COMPLETED_WITH_FINDINGS |
| Baseline histórico | VERIFIED_SHA256 / PROTECTED |
| Implementación y T1–T13 | NOT_EXECUTED |
| Aprobación de implementación | NOT_APPROVED |
| Evaluación acústica | NOT_EVALUATED |

## Evidencia y cambios respecto de 0.1

- Adjunto `corrección_MQR_Stereo.md`, SHA-256 de los bytes recibidos: `d6ff06820ba3b474914561e48791635ef45dd61b2880c349cb3e723be89af2d5`.
- Baseline: [sdv_sdi_mqr_engine.py][src], repositorio `arielwilliam1986-source/SDV-SDI_SGM`, commit `b64f15ae8b28e46eef3c024dc62c85fe27c69494`. SHA-256 recalculado del blob: `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a479`. **Coincide** con la referencia.
- La variante es **PER_CHANNEL_ONLY**. T2 compara contra el ejecutable histórico congelado, que conserva D6 y su ruta mono de siempre. Se retiran del alcance 0.3 el modo interno `mono_shared`, la igualdad obligatoria de duración, el halo, los umbrales nuevos de alineación y el límite universal de 1 GiB de RSS propuestos en 0.1. No se cambia el código de referencia.

## Hallazgos y decisiones pendientes

| ID | Hecho comprobado / contradicción | Cierre propuesto para Cris |
|---|---|---|
| A1 · frecuencia | El baseline fija `REQUIRED_SAMPLE_RATE = 44100`. Tanto `validate_mix` como `validate_guide` rechazan otra frecuencia aunque todas las entradas coincidan entre sí. Escritura, lags y bandas usan esa misma constante. [SR] [validators] [AL] [IO] [bands] | En 0.3 adoptar 44.100 Hz como restricción de compatibilidad, no por necesidad matemática de STFT. Rechazar 48 kHz incluso si todo el conjunto usa 48 kHz. Generalizar SR sería un cambio separado y exigiría parametrizar toda esa cadena; no hay resampling. |
| A2 · alineación | `analyze_alignment` estima lag con downmix. `run_experiment` usa su clasificación `MISALIGNED` para bloquear salvo autorización; por eso ese uso mono no es hoy puramente informativo. [AL] [gate] | Conservar el diagnóstico histórico rotulado como auxiliar. Para conservar una barrera sin dependencia mono, proponer que una estimación L o R disponible que cruce el umbral **histórico** de 10 ms active una autorización común de corrida; un diagnóstico no calculable se informa y no se convierte en «alineado» ni en rechazo por umbral inventado. Documentar que esta regla cambia qué corridas se admiten. Nunca aplicar lag: cero muestras de desplazamiento en ambos canales. |
| A3 · escala | Con `none`, ambos factores aplicados son 1. Con `rms_match`, un factor por rol se calcula sobre RMS mono y se aplica a las magnitudes de guía antes de la máscara. Alterar R puede cambiar ese factor y con ello la máscara de L. El numerador usa RMS del **Mix completo**, el denominador RMS de la guía limitado a la extensión común; el comentario «región común» no describe ambos cálculos. [scale] [mask] | 0.3 ejecutable futuro limitado a `none`; preservar la semántica histórica de `rms_match` como referencia documentada, sin habilitarla ni sustituirla por factores L/R. Cualquier activación futura que conserve el escalar histórico rompe la independencia estricta y necesita especificación y autorización propias. |
| A4 · D1 | `FramePlan` cubre la rejilla centrada del Mix; `read_span` rellena ceros fuera del archivo. Para cada par, `_run_core` asigna 0.5 cuando cualquiera de las guías queda fuera de su **cobertura de tramas**, antes del filtro y consenso. No es un test de silencio. [frames] [mask] | Para archivos de longitud positiva, usar `K(N)=1+floor((n_fft/2+N-1)/hop)`. Para cada par y ambos canales: si `f >= min(K(N_v),K(N_i))` entonces máscara vocal individual 0.5 para todos los bins. Conservar ventanas parcialmente cubiertas con padding cero; guías más largas no amplían el plan del Mix. Mantener las máscaras neutras como contribuciones ordinarias al consenso. Registrar diferencias en muestras, intervalos válidos por rol, tramas D1 y padding. Rechazar archivos vacíos explícitamente, distinguiéndolos de guías no vacías más cortas o silenciosas. |
| A5 · orden L/R | `load_manifest` lee `mix_original`, `pairs` y metadatos con rutas relativas; no interpreta `channel_order`. Dos canales decodificados solo acreditan índices, no etiquetado físico de las guías. [manifest] [SR] | Mantener el esquema histórico; usar índices 0=L y 1=R y registrar la fuente de la declaración de orden. Para acreditar correspondencia semántica, exigir evidencia de origen (exportación o declaración del operador por entrada); si falta, marcarla `UNKNOWN` y no certificar el conjunto. No permutar ni duplicar. Cris debe decidir si ese estado impide una futura corrida o solo la aceptación de T5. |
| A6 · fase y bloques | Máscaras reales positivas conservan fase de los coeficientes STFT por canal; el producto cruzado L·conj(R) se multiplica por un real positivo allí donde ambas máscaras son positivas, por lo que también conserva el ángulo en ese bin. Esto no garantiza IPD en la STFT reanalizada tras OLA ni una imagen estéreo idéntica. El filtro opcional histórico es mediana 3×3 por bloque, apagado por defecto y posterior a D1. [frames] [mask] [phase] | Medir fase circular en bins definidos, informar cobertura y distinguir pre-OLA de salida reanalizada. Mantener el orden D1 → filtro histórico opcional por canal → consenso, sin halo. Comparar resultados con igual partición si se activa el filtro: la invariancia absoluta a tamaño de bloque no es un criterio con el filtro activo. |
| A7 · recursos | Writers y handles se construyen antes de que toda adquisición esté protegida; el cierre de writers llega después del procesamiento, y `flush` más `del mm` deja la referencia local `arr`. [IO] [end] | Registrar cada adquisición al producirse y sus consumidores. Proteger aperturas parciales; cerrar writers y lectores según propiedad, conservar el fallo primario y reportar fallos de cierre. Liberar vistas y referencias antes de comprobar el mapping; no forzar cierres con aliases activos. Observar éxito, error e interrupción por separado sin borrar parciales. Estado incompleto = `UNKNOWN`. |

## Inventario estático de mono y dependencias

Se identificaron **11 llamadas**, además de la definición L445.

| Categoría | Ubicación / dependencia | Tratamiento 0.3 |
|---|---|---|
| A | `_run_core` L2325–2326: downmix → STFT de cada guía → magnitudes → máscara, confianza, pesos y consenso. [mask] | Sustituir por las columnas nativas; preservar fórmula y orden de operaciones. |
| B | `analyze_alignment` L885 y L887: downmix → envolvente/NCC → clasificación → barrera de `run_experiment`. [AL] [gate] | Conservar registro mono auxiliar; explicitar política de admisión independiente en A2. |
| C → A | `stream_level_stats` L952 → `analyze_guide_scale` → `scale_factors` → magnitudes en `_run_core`. [scale] [mask] | Diagnóstico con `none`; dependencia activa solo en `rms_match`, fuera de operación 0.3 según A3. |
| C | `CandidateMetrics.update_time` L1805–1807: Mix, SDV y SDI para energía, identidad y correlación. `post_wav_identity` L2556–2558: lo mismo tras releer WAV. [metrics] [wav] | Métricas principales por canal y agregado de energías. Los valores mono se etiquetan como auxiliares. |
| D / E | No hay llamadas directas en reportes, PNG ni self-test. Consumidores sí esperan mapas 2D o métricas antiguas; `update_freq` también reduce magnitudes sin llamar a `mono_downmix`. [metrics] [outputs] | PNG por canal, campos con ejes explícitos y oráculos propios. No equiparar reducción de informe con reducción de separación. |

## Contrato numérico propuesto para revisión

- **Mantener** lectura y buffers OLA float64, STFT complex128, máscaras, acumuladores y consensos float64; mapas persistidos float32 solo para análisis; aplicación con la máscara calculada, sin releer el mapa cuantizado. Salida WAV `FLOAT` según la [constante efectiva](https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L272-L275), aunque el [encabezado histórico](https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L68-L74) mencione PCM_24. No introducir saturación, normalización ni dither. [frames] [mask] [IO]
- Conservar `V^p/(V^p+I^p+epsilon)`, `Mi=1-Mv`, default `confidence_weighted_mean`, media de pesos iguales, mediana, desviación estándar poblacional y confianza/pesos históricos calculados sobre modelos **del canal**. Con ambos términos cero en una trama cubierta, la fórmula da 0, no D1. No admitir magnitudes/valores no finitos ni parámetros no finitos o no positivos; registrar fallo si denominador o potencias no son finitos. No reemplazar errores por 0.5. [mask] [consensus]
- **Umbrales candidatos**, pendientes de aprobación y medición: para fixtures acotados a escala completa, `max(abs(SDV_STFT+SDI_STFT-X)) ≤ 1e-12 × max(1,max(abs(X)))`; error OLA por muestra ≤ `1e-12 × max(1,pico Mix)`. Complemento en float64 ≤ `1e-14`; verificar mapa float32 contra cada valor redondeado y complemento con error ≤ `1.2e-7`. Para salida FLOAT comparar cada stem con su cast float32 y la identidad releída con la cota OLA más los dos errores de redondeo por muestra (verificados en cada stem). No usar la cota post-WAV para justificar un error anterior. Fijar antes de T5 el umbral de magnitud del oráculo de fase y excluir/contabilizar bins sin fase calculable.
- Por candidato y dominio (STFT, OLA, WAV), registrar longitud, error pico, RMS del error e identidad por L/R. Para el agregado sumar energías de señal y error antes de calcular SNR, nunca promediar dB ni señales. Cuando energía de referencia o error sea cero no inventar SNR finito: valor nulo con causa explícita; reportar error cero por separado. Usar estados `VALID`, `NOT_APPLICABLE`, `NOT_CALCULABLE`, `ERROR`, `UNKNOWN` además de `NOT_EXECUTED`. Reconstrucción y evaluación acústica son resultados distintos. [metrics] [wav]

## Memoria, disco y evidencia futura

El baseline crea `2N+8` mapas float32 de `(B,K)`, con N pares y B bins; conservar cardinalidad y añadir eje `(2,B,K)` duplica el tamaño lógico a `8(2N+8)BK` bytes sin cabeceras. Es una estimación de disco, no RSS. Con N=3, 10 min, 44.100 Hz, FFT 4096 y hop 1024: 2.76 → 5.52 GiB de mapas; presupuestar aparte WAV FLOAT, metadatos y cualquier temporal. [maps]

Para F tramas por bloque, estimar por separado cada STFT complex128 (`16BF` por canal), stack de máscaras/consenso/pesos float64 (`8NBF` por stack y canal), buffers FFT/OLA, perfiles pairwise y alineación. Esta última concatena señales de archivo y no tiene memoria acotada al chunk. Proponer L/R secuencial dentro del mismo bloque, reutilizar buffers solo tras liberar sus consumidores y conservar el orden OLA. Registrar planificación, espacio libre real en el destino y errores de E/S; no inferir duración viable desde la RAM instalada. En el Poco X6 Pro medir incremento frente al baseline en procesos comparables: pico RSS si disponible, tiempos por fase, mapas, disco temporal y recursos. Los ~100 GB libres son un dato histórico comunicado, no una medición actual ni un criterio universal. [AL] [frames] [consensus] [maps]

Procedencia: guardar SHA de ejecutable, baseline, manifest si existe, entradas y artefactos completos; metadatos de versión, parámetros, estructura, decisiones de orden y duración, método, estado, métricas, estimación vs observación, errores y advertencias. Excluir de comparaciones byte a byte campos volátiles de ruta, reloj y tiempos; documentar versiones y plataforma.

## Preparación de T1–T13 — todos NOT_EXECUTED

Los criterios siguientes son propuestas. Las tolerancias numéricas y los límites del banco deben quedar acordados antes de ejecutar; datos insuficientes dan `UNKNOWN`, incumplimientos observados dan `FAIL`.

| ID | Fixture, procedimiento y condición de aceptación |
|---|---|
| T1 · aislamiento | Comparar bytes y SHA del baseline antes/después y comprobar que variante y salidas usen rutas propias. Cualquier cambio de baseline o escritura en su árbol falla. |
| T2 · comparador | Estéreo idéntico en ambas columnas de cada guía, `none`, mismo plan; contrastar máscaras del histórico contra ambos canales con la tolerancia de cálculo/almacenamiento. Añadir caso asimétrico y verificar que no se exige identidad histórica de sus máscaras. |
| T3 · independencia | Cambiar solo R de una guía con amplitudes distintas por canal; comparar magnitudes de L, máscara, confianza, desacuerdo, pesos, los tres consensos y espectro aplicado. Cualquier cambio de L fuera de tolerancia de cálculo falla. |
| T4 · correspondencia | Mix con marcadores distintos L/R y máscaras analíticas; comprobar multiplicación pre-OLA y que un canal Mix nulo no reciba señal del otro. |
| T5 · geometría | Marcas con polaridad, instantes y fases distintos por canal; comprobar posiciones e índices, fase circular e IPD en bins válidos contra el oráculo y registrar exclusiones. Falla cualquier cruce o desplazamiento introducido. |
| T6 · consensos | Tensores conocidos de 1, 2 y 3 pares, incluido desacuerdo alto y caso de piso de pesos; contrastar cada método y pesos de cada canal con cálculo escalar independiente. |
| T7 · alineación/D1 | Impulsos con lag conocido, guía corta, larga, diferencia de una muestra y ventana de borde; verificar cero lag aplicado, intervalos, 0.5 solo donde fija D1 y política de admisión aprobada. Añadir caso antifase y diagnóstico mono no calculable. |
| T8 · complemento | Comparar máscara aplicada, mapas y suma STFT/OLA/WAV por canal con el contrato numérico separado por dominio; falla si hay error fuera de cota o una complementaria optimizada por separado. |
| T9 · métricas | Inyectar errores opuestos L/R en el oráculo y un canal silencioso; comprobar errores por canal, agregado por energías y estados de SNR. La cancelación mono no puede dar PASS estéreo. |
| T10 · límites | Silencio cubierto, energía casi cero, NaN/Inf, cero frames, mono, 3 canales y SR no admitido; verificar fórmula finita en silencio, estados de error para entrada inválida y diagnóstico por archivo. |
| T11 · bloques | Impulsos cerca de fronteras y último bloque parcial; comprobar cobertura exacta, ausencia de huecos/duplicados y comparación entre particiones con filtro apagado. Con filtro activo comparar con oráculo del filtro histórico para la **misma** partición. |
| T12 · recursos | Repetir tamaños y cardinalidad acordados en el banco objetivo; comparar estimado/observado, relectura de mapas, adquisición parcial, escritura fallida e interrupción. Falla cobertura truncada, error no informado o retención demostrada; observación incompleta impide PASS. |
| T13 · procedencia | Repetir fixture en entorno fijado; contrastar hashes, formas, parámetros y resultados estables, excluyendo metadatos volátiles; cualquier discrepancia sin explicación impide PASS. |

**Recomendación:** aprobar primero las decisiones A2, A3 y A5 y fijar umbrales del contrato numérico. Mantener 0.3 como propuesta documental; esta revisión no cambia los estados de implementación ni pruebas.

[src]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py
[SR]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L218-L278
[AL]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L853-L931
[gate]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2102-L2133
[IO]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1970-L2010
[scale]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L938-L1008
[mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2313-L2393
[frames]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1015-L1193
[phase]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1542-L1609
[end]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2439-L2478
[manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L623-L658
[metrics]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1698-L1967
[wav]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2534-L2591
[outputs]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3077-L3342
[consensus]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1238-L1412
[maps]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2216-L2262
[validators]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L518-L590
[bands]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2148-L2159
