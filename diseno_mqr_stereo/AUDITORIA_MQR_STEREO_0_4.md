<!-- coderabbit-ai-generated:v1 -->

# Auditoría independiente — MQR Stereo Experimental 0.4

**Dictamen: `NOT_READY_FOR_DOCUMENTARY_APPROVAL`.** La arquitectura propuesta es compatible con un MQR estéreo independiente, pero la especificación todavía no define un resultado único para algunos casos de alineación ni fija el criterio de certificación, las fronteras de D1 y la cobertura verificable de T1–T13. Este dictamen corresponde a la revisión de CodeRabbit y no reemplaza la reconciliación ni la decisión del propietario.

- `REVIEW_COMPLETE — IMPLEMENTATION_NOT_EXECUTED`
- `AUDIO_NOT_PROCESSED`
- `TESTS_NOT_EXECUTED`
- `NOT_AUTHORIZED_FOR_IMPLEMENTATION`

## Identidad y alcance

**HECHO COMPROBADO.** La fuente auditada es el texto «MQR STEREO EXPERIMENTAL 0.4 — Especificación técnica consolidada» remitido por Will en la conversación, secciones 1–15. No se atribuye al texto un commit ni un hash de archivo: se recibió como mensaje. La [auditoría 0.3](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/0ebfeef9cf6ab80d38bf4e9799b4e79b127127f8/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_3.md) se usa para cotejar la propuesta T1–T13, no como fuente normativa de 0.4.

**HECHO COMPROBADO.** Baseline: [`sdv_sdi_mqr_engine.py`][src], repositorio `arielwilliam1986-source/SDV-SDI_SGM`, commit `b64f15ae8b28e46eef3c024dc62c85fe27c69494`. El SHA-256 del blob, verificado por lectura estática, es `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a479` y coincide con la referencia. No se modificó el baseline.

**HECHO COMPROBADO.** Publicación en `arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB`, rama `coderabbit/respond-to-spanish-greeting/4e10c10e`; commit padre `0ebfeef9cf6ab80d38bf4e9799b4e79b127127f8`; ruta `diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_4.md`. El SHA del commit publicado, el SHA-256 del archivo y los enlaces permanentes se entregan en el mensaje de publicación para evitar autorreferencia.

## Hallazgos numerados

| ID / alcance | Clasificación | Evidencia y resolución |
|---|---|---|
| 01 · Fidelidad | HECHO COMPROBADO | 0.4 conserva como diseño las máscaras complementarias, tres consensos y aplicación al Mix. La diferencia intencional es sustituir solo en la variante la máscara compartida histórica. El original usa STFT multicanal del Mix, pero calcula las máscaras desde guías reducidas a mono. [núcleo] [aplicación] |
| 02 · Arquitectura | HECHO COMPROBADO | §2 define `PER_CHANNEL_ONLY` y excluye `MONO_SHARED`, mezcla de canales y duplicación silenciosa. El comparador debe ser el ejecutable histórico intacto, no una ruta nueva de emulación. [núcleo] [aplicación] |
| 03 · Independencia | NO VERIFICADO | No hay ejecución que demuestre independencia. Especificar que el eje de reducción es únicamente el de modelos, por canal y bin/trama: confianza global `clip(1−2σ,0,1)`, σ poblacional, acuerdo individual leave-one-out, media equiponderada, mediana y normalización de pesos por canal (β=1, piso=1e-6; N=1 degenerado). Mantener el default ponderado por confianza. Las decisiones de admisión comunes pueden impedir una corrida, pero no deben alimentar máscaras de uno u otro canal. T3 debe perturbar ambos sentidos y observar los intermedios, no solo el WAV. [constantes] [consenso] |
| 04 · Fórmulas | CORRECCIÓN NECESARIA | En §§2.2 y 3 se usa `p` como índice de canal en una expresión que también parece potencia. Usar `c ∈ {L,R}` y exponente `q = power`: `Mv[c]=V[c]^q/(V[c]^q+I[c]^q+ε)`, donde V e I son magnitudes STFT; `Mi[c]=1−Mv[c]`. Aplicar ambas al **STFT complejo** `X_mix[c]`, y luego ISTFT/OLA. Sin potencia explícita la fórmula puede inducir a implementar un ratio diferente. [máscara] [aplicación] |
| 05 · Inventario mono | HECHO COMPROBADO | Se cuentan 11 llamadas directas más la definición L445. La tabla siguiente clasifica sus dependencias; el diagnóstico mono histórico tiene efectos de admisión en el baseline, por lo que no puede copiarse sin una decisión. [mono] [admisión] |
| 06 · Umbral | HECHO COMPROBADO | `analyze_alignment` clasifica usando `abs(int(round(sub)))` en muestras, no el valor fraccional informado en ms. A 44.100 Hz: ≤1 muestra `ALIGNED`; 2–441 inclusive `WARNING`; ≥442 `MISALIGNED`. El histórico captura excepciones como `ERROR` y su barrera mira `MISALIGNED`; no define el actual `UNKNOWN` de la variante. [alineación] [admisión] |
| 07 · Estados y admisión | DECISIÓN PENDIENTE DEL PROPIETARIO | Las frases «si cualquiera … MISALIGNED» y «si alguna estimación no puede calcularse … UNKNOWN» se solapan. Falta precedencia, tratamiento de `WARNING`, agregación guía/par/corrida y condiciones de estimación válida. La matriz de abajo propone un cierre sin presumir autorización. [alineación] [admisión] |
| 08 · D1 y K(N) | CORRECCIÓN NECESARIA | K(N) coincide con `FramePlan.K` para FFT admitidas; falta precisar índices, padding, longitud cero y etapa de sustitución. Es cobertura de la rejilla, no detección de silencio ni de solape de una ventana. Véanse las fronteras abajo. [plan] [cobertura] [núcleo] |
| 09 · Escala | HECHO COMPROBADO | §7 excluye la ruta histórica `rms_match`, que obtendría factores por rol desde RMS mono y los aplicaría antes de enmascarar. Con `none` los factores históricos aplicados valen 1. La exclusión evita que R cambie el factor que recibe L; ningún valor de diagnóstico debe reinyectarse. [escala] [núcleo] |
| 10 · SR y entradas | HECHO COMPROBADO | `REQUIRED_SAMPLE_RATE=44100`; ambos validadores históricos rechazan cualquier otra frecuencia aunque todas coincidan entre sí. Dos canales exactos es una restricción nueva de la variante: el original admite mono con advertencia. Definir códigos/razones para archivos ilegibles, cero frames, >2 canales o SR inválido; no resamplear ni exigir duración idéntica por defecto. [constantes] [entradas] |
| 11 · Manifiesto | CORRECCIÓN NECESARIA | El parser histórico no interpreta orden L/R. Definir una declaración experimental por activo (por ejemplo `["L","R"]`), versión del esquema, tratamiento de orden invertido o inválido, y cómo vincular declaración, hash y activo. Dos columnas o una declaración documentan un orden; no prueban que la fuente etiqueta correctamente la escena. Falta de declaración impide certificar según §8; admisión de una corrida incompleta requiere política explícita. No cambiar el parser histórico. [manifest] |
| 12 · Memoria y alineación | RIESGO | El histórico acumula/concatena series mono completas para NCC. Duplicar esa estrategia para L/R eleva RSS. Procesar diagnósticos secuencialmente, liberar señales/temporales de un canal antes del otro y definir qué se relee; acotar por ventanas exigiría justificar el efecto sobre el estimador y cubrirlo en T7. Con B bins, F tramas, N pares, un STFT complex128 cuesta `16BF` bytes/canal y un stack float64 `8NBF`; contar copias y buffers vivos, no solo el tamaño de un stack. Si se conserva el conjunto de mapas histórico, sus `2N+8` archivos de `(2,B,K)` float32 ocupan `8(2N+8)BK` bytes lógicos sin cabeceras. Separar RSS medido, espacio temporal y tamaño lógico. Sin techo universal. [alineación] [consenso] [recursos] |
| 13 · Precisión | HIPÓTESIS | Complex128 para STFT, float64 para aplicación/cómputo y float32 solo para mapas persistidos son una propuesta compatible con la ruta de referencia; la salida efectiva es WAV `FLOAT` y no PCM_24 aunque el encabezado lo mencione. La suficiencia no está demostrada. Fijar antes de ejecutar un protocolo que separe error de máscara/complemento, STFT compleja, OLA, cast de mapas y WAV releído; registrar cero energía, NaN/Inf y tolerancia absoluta/relativa por dominio. No usar mapas cuantizados para aplicar máscaras sin justificar el cambio. No se fijan tolerancias definitivas en esta revisión. [constantes] [plan] [máscara] [WAV] |
| 14 · Fase y espacialidad | HECHO COMPROBADO | Pre-OLA, multiplicar por un real estrictamente positivo conserva la fase del coeficiente no nulo. Si ambos canales tienen coeficientes y máscaras no nulos, el producto cruzado se escala por un real positivo y conserva su ángulo en ese bin. Con ceros la fase no está definida; contar exclusiones. La STFT reanalizada tras OLA, la correlación, niveles L/R y espacialidad perceptual no quedan garantizados por esa identidad. [aplicación] [fase] |
| 15 · Recursos | RIESGO | Hay aperturas en etapas previas a la protección del bucle y cierres de writer posteriores; `flush` seguido de `del mm` no demuestra liberación (el iterador deja el nombre local `arr`). Diseñar registro desde cada adquisición, cleanup por propiedad en éxito, error, fallo parcial e interrupción cooperativa; conservar error primario y reportar fallos de cierre. No forzar el cierre de mappings con vistas vivas ni inferir cobertura para terminación abrupta. [writer] [recursos] [cierre] |
| 16 · T1–T13 | CORRECCIÓN NECESARIA | §13 enumera temas, pero no fija la revisión de la matriz heredada, sus oráculos ni qué resultados permiten PASS. La tabla posterior propone trazabilidad por ID a partir de la auditoría 0.3; ningún caso se ejecutó. |
| 17 · Gobernanza | HECHO COMPROBADO | §§14–15 separan diseño, revisión independiente, reconciliación, resoluciones y aprobación. El estado de revisión de CodeRabbit no acredita revisión de Arena, resolución de hallazgos, autorización experimental ni certificación. Se conserva la 0.3 y sus auditorías; esta entrega solo agrega un informe Markdown. |

### Inventario de mono_downmix()

| Clase | Llamadas y consumidores | Tratamiento en la variante |
|---|---|---|
| A | `_run_core` L2325–2326: guías V/I → STFT, magnitudes, máscaras y consenso. [núcleo] | Reemplazar por análisis de cada canal nativo. |
| B | `analyze_alignment` L885 y L887: Mix/guía → NCC → clasificación → barrera de `run_experiment`. [alineación] [admisión] | Preservar diagnóstico mono rotulado; retirar esa señal de las decisiones de separación y resolver la admisión conforme a la política explícita del propietario. |
| C → A | `stream_level_stats` L952 → `analyze_guide_scale` → factores de máscara cuando se activa `rms_match`. [escala] | Auxiliar de informe si se mantiene; excluir toda compensación operativa. |
| C | `CandidateMetrics.update_time` L1805–1807 y `post_wav_identity` L2556–2558: Mix y dos salidas. [métricas] [WAV] | Identidad, residual y energía por canal; agregado suma energías, no señales ni dB. Mono solo auxiliar. |
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:dc37e93e81fe84245edc6c8a6f5915a02efa1e8ee9410d511bab11e2492d4546 -->

| D / E | Ninguna llamada directa en informes, PNG o self-test. `update_freq` también reduce magnitudes sin llamar al helper; los informes consumen métricas y los PNG esperan mapas 2D. [métricas] [reportes] [PNG y self-test](https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3085-L3342) | Separar estadísticas por canal, rotular las agregadas y seleccionar planos L/R en gráficos y oráculos. |

### Alineación: diagnóstico, permiso y certificación

<!-- /coderabbit-ai-generated:v1 -->

**CORRECCIÓN NECESARIA.** La política de §5 **no está suficientemente definida**. El NCC histórico puede entregar un candidato no informativo: región sin energía/varianza, solape insuficiente o candidatos ambiguos. Definir validez del estimador y motivo por guía/rol/canal, sin añadir umbrales arbitrarios como si fueran históricos. Registrar lag estimado y lag aplicado por separado; el aplicado es cero. [estimador] [alineación]

**DECISIÓN PENDIENTE DEL PROPIETARIO.** Propuesta de agregación sobre todas las guías vocales e instrumentales: si algún diagnóstico válido es `MISALIGNED`, etiquetar la corrida así y conservar también los `UNKNOWN` parciales; si ninguno es `MISALIGNED` y falta estimación válida, `UNKNOWN`; solo con todos válidos y ≤1 muestra, `ALIGNED`. Con valores de 2–441 conservar `WARNING` agregado o un estado explícito equivalente aprobado. Ejemplos clave: `MISALIGNED + UNKNOWN` no debe perder ninguna evidencia; `ALIGNED + UNKNOWN` debe quedar `UNKNOWN`. Preservar diagnóstico mono sin usarlo para desempatar.

| Diagnóstico | Permiso de futura corrida experimental — propuesta | Certificación para evaluación estéreo — propuesta |
|---|---|---|
| MISALIGNED | Bloquear por defecto. Solo continuar con autorización explícita del propietario registrada para esa corrida, sin corregir desplazamientos. | No certificar con esta evidencia. La excepción permite obtener datos experimentales; el estado sigue siendo MISALIGNED. |
| UNKNOWN | Bloquear por defecto hasta resolver la observabilidad o recibir autorización explícita para un experimento con evidencia incompleta. | No certificar mientras no se resuelva la falta de evidencia. Nunca reclasificar como ALIGNED por haber obtenido salidas. |
| WARNING / ALIGNED | Definir el tratamiento de WARNING; en ambos casos sigue siendo necesaria autorización para ejecutar en la fase futura. | El diagnóstico por sí solo no certifica. También se necesita procedencia por activo, validación de entradas y resultados medidos conforme a criterios aprobados. |

**DECISIÓN PENDIENTE DEL PROPIETARIO.** La matriz es una recomendación, no una autorización. Ningún flag histórico autoriza esta fase de diseño ni sustituye la futura decisión de alcance.

### D1: fronteras que deben quedar normadas

**HECHO COMPROBADO.** Para guía no vacía, `pad=n_fft//2`; K(N) es número de tramas. Para `0 ≤ f < K(N_mix)`, con índice global base cero, la individual vale 0,5 antes del filtro/consenso cuando `f ≥ min(K(N_v),K(N_i))`. La última cubierta es `min(K_v,K_i)−1` si pertenece a la rejilla del Mix. `read_span` rellena fuera de `[0,N)` para formar la ventana centrada; una ventana parcialmente rellena no activa D1 por ese solo hecho. No se amplía la salida por guías largas. Dentro de la cobertura, magnitudes V=I=0 producen Mv=0 al evaluar la fórmula con ε>0. Los valores neutros siguen participando en el consenso; el mapa consensuado no tiene por qué valer 0,5 si otro modelo tiene cobertura. [plan] [cobertura] [núcleo] [consenso]

**CORRECCIÓN NECESARIA.** Documentar qué se considera una entrada de longitud cero (propuesta: rechazo explícito; la expresión del baseline puede dar K(0)>0). Definir si se conserva el suavizado histórico opcional, apagado por defecto, y distinguir máscara bruta de máscara posterior al filtro. No introducir halo. Oráculos aritméticos propuestos con FFT=4096 y hop=1024: K(1024)=3, K(1025)=4; con guías de esas longitudes y Mix de K≥5, trama 2 cubierta y 3 primera neutra del par, aun si la ventana de trama 3 solapa la guía corta. Probar también una diferencia de longitud que mantiene K (N=1023 y 1024), padding inicial/final, un par corto entre otros cubiertos y corte de cobertura justo en frontera de bloque. Son casos de papel, sin ejecución. [plan] [núcleo]

## Matriz documental propuesta para T1–T13

**CORRECCIÓN NECESARIA.** Confirmar la matriz por versión antes de implementar. Para cada caso fijar entradas sintéticas, parámetros, oráculo, tolerancia según dominio y evidencia conservada; ausencia de una precondición o medición = `UNKNOWN`, incumplimiento medido = `FAIL`. Esta tabla especifica los controles que faltan o deben mantenerse.

| Prueba | Control y condición a comprobar |
|---|---|
| T1 | Identidad SHA del comparador antes/después y rutas aisladas; ninguna modificación de baseline o histórico. |
| T2 | Con guías de L/R idénticos, mismo plan y escala desactivada, comparar ambas máscaras con la histórica incluyendo zona D1. Con guías asimétricas, usar oráculos separados y no exigir igualdad al histórico. |
| T3 | Perturbar alternativamente solo L y solo R; en el otro canal observar magnitudes, máscaras, confianza, desacuerdo, pesos, tres consensos y espectro aplicado. |
| T4 | Mix con marcadores de canal y un canal cero; verificar productos complejos y ausencia de cruce. |
| T5 | Marcadores desfasados y niveles distintos; contrastar orden, magnitud, fase e IPD pre-OLA y salida reanalizada, incluyendo bins nulos y medida estéreo agregada. |
| T6 | Máscaras conocidas con un par, desacuerdo extremo y varios pares; verificar los tres métodos por canal, valores exactos del oráculo, piso y normalización de pesos. |
| T7 | Lags positivos y negativos de 1, 2, 441 y 442 muestras redondeadas, estimación no calculable y estado mixto MISALIGNED/UNKNOWN; comprobar regla aprobada, cero corrección, separación permiso/certificación y fronteras D1 anteriores. |
| T8 | Verificar complemento individual y de consenso, residual STFT, OLA, mapas cuantizados y WAV releído, con error separado por dominio y canal. |
| T9 | Errores de signo opuesto L/R y canal silencioso; verificar RMS, pico, SNR definido y agregado por energía, sin cancelación mono. |
| T10 | Guías cubiertas silenciosas, no finitos, cero frames, mono/3 canales y conjunto homogéneo a 48 kHz; verificar comportamiento y diagnóstico por causa. |
| T11 | Último bloque parcial, múltiples tamaños de bloque, tramas de frontera y ventanas centradas; verificar cobertura y muestras sin huecos/duplicaciones. Si se mantiene el filtro histórico, compararlo con el oráculo a igual partición. |
| T12 | Medir RSS, tiempo, mapas y temporales; observar propiedad y cierre en éxito, apertura parcial, escritura fallida, fallo de cierre e interrupción cooperativa. La ausencia de un evento observado no prueba que el recurso se liberó. |
| T13 | Contrastar hashes, parámetros, forma y repetibilidad; manifiesto completo, ausente por un activo, invertido e inválido. Un resultado medido nunca sustituye procedencia ni certificación. |

**Recomendación final.** Resolver 04, 07, 08, 11 y 16 antes de declarar la especificación lista para aprobación documental. Registrar también las decisiones sobre precisión, política ante errores de recursos y límites de evidencia. Esta auditoría no modifica ningún estado de implementación, pruebas, audio ni aprobación.

## Referencias ancladas al baseline

[src]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py
[núcleo]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2313-L2393
[aplicación]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2395-L2432
[constantes]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L218-L278
[consenso]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1350-L1412
[máscara]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1166-L1193
[mono]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L445-L453
[admisión]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2102-L2133
[alineación]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L853-L931
[estimador]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L757-L850
[plan]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1015-L1144
[cobertura]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2148-L2159
[escala]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L938-L1008
[entradas]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L489-L590
[manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L623-L658
[recursos]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2216-L2311
[WAV]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2534-L2591
[fase]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1542-L1609
[writer]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1970-L2010
[cierre]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2439-L2478
[métricas]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1698-L1967
[reportes]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2782-L2913
