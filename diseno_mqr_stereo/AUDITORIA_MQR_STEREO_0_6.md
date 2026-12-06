<!-- coderabbit-ai-generated:v1 -->

# Auditoría documental independiente — MQR Stereo Experimental 0.6

**Dictamen: `NOT_READY_FOR_DOCUMENTARY_APPROVAL`.** El borrador resuelve varias ambigüedades de 0.5, pero todavía permite implementaciones divergentes en el cálculo de máscaras, la admisión de pares, la validez del diagnóstico y la verificación del manifiesto. La auditoría es una entrega para adjudicación de Cris y Will.

## Identidad y fuentes

- **Documento auditado:** adjunto `MQR STEREO EXPERIMENTAL v3.md`, encabezado interno «MQR STEREO EXPERIMENTAL 0.6». SHA-256 de los bytes recibidos, incluida la sección de encargo: `40636b870ea0538595c87167095a830c4fa744c84cf498234d44080b88c79fd9`. «v3» en el nombre externo no identifica el motor v3 ni cambia la versión interna.
- **Baseline:** [sdv_sdi_mqr_engine.py][B] en `arielwilliam1986-source/SDV-SDI_SGM`, commit `b64f15ae8b28e46eef3c024dc62c85fe27c69494`. SHA-256 recalculado: `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a479`; coincide. El motor y los documentos anteriores permanecen intactos.
- **Antecedentes cotejados:** [especificación Arena 0.3][A3], [evaluación Arena 0.4][A4], [evaluación Arena 0.5][A5] y auditorías CodeRabbit [0.3][C3], [0.4][C4] y [0.5][C5]. Se usa el plan 0.3, §16, como fuente de T1–T13 porque 0.6 §15 lo identifica expresamente. No se encontró en el material suministrado una aprobación expresa de la política propuesta en §§4–5 ni una autorización de implementación; no se presume ninguna.
- **Publicación:** `arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB`, rama `coderabbit/respond-to-spanish-greeting/4e10c10e`, padre directo `170783b48e3fd61d38f955047f79d3be79d14d07`, único archivo nuevo `diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_6.md`. El mensaje de entrega registra commit, SHA-256 del informe y enlaces fijos para evitar autorreferencias.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f5b16799d5b8b2ffe582e3dc35e66e98d17cf924872da24a35c8620cbee50657 -->

## Hallazgos y correcciones documentales

Frente a los informes de 0.5, el borrador añade la precedencia de ERROR, el bloqueo sin excepción para ese estado, D1 por pareja, la condición de máscara positiva y la referencia al plan 0.3. Son avances documentales. La fórmula general de máscaras desaparece respecto de 0.5; la distinción ERROR/UNKNOWN, el esquema por activo y el contrato de recursos siguen pendientes. Las correcciones que siguen no modifican la especificación.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a7b724c3ba539186ae19724d99913a7cc23bf9a29f2b84b1251e88660b628102 -->

| ID / severidad | Ubicación y evidencia | Evaluación | Corrección propuesta y decisión del propietario |
|---|---|---|---|
| H01 · Alta | §§2, 9 y 16. `_run_core` calcula desde guías mono y difunde `mv_c[None,:,:]`; `stft_span_frames` conserva el eje de canal del Mix [Core] [Plan] [Apply]. | **HECHO COMPROBADO:** `PER_CHANNEL_ONLY` excluye esa difusión a nivel de requisitos. **RIESGO:** el texto no fija ejes, índices ni los puntos de comprobación; dos WAV estéreo no prueban independencia. | Fijar lectura `[muestra,canal]`, STFT y máscaras `[canal,bin,trama]`, conjunto de modelos `[par,canal,bin,trama]` como contrato lógico sin imponer materialización; reducir solo el eje par y aplicar a L/R por índice. Separar guía estimadora de Mix fuente. Cubrir preparación, selección de pares, buffers/OLA y escritura con perturbación unilateral en ambos sentidos. **Propietario: sí**, cerrar contrato dimensional. |
| H02 · Alta | §§4, 6, 9. `compute_vocal_mask` usa `vp/(vp+ip+epsilon)`, con potencias de las magnitudes; `_run_core` obtiene magnitudes con `np.abs` y forma el complemento al aplicar [Mask] [Core] [Apply] [Const] [CLI]. | **HECHO COMPROBADO:** 0.6 pide conservar las constantes, pero omite la ecuación general que 0.5 sí incluía y no distingue el símbolo `M_i` del instrumental. | Restaurar `Mv[p,c,b,f]=V^power/(V^power+I^power+epsilon)` para magnitudes reales del STFT de las dos guías; `Mi=1−Mv` individual y de consenso. Fijar referencia `power=2.0`, `epsilon=1e-9` como defaults, declarar valores efectivos, finitos y positivos, y aplicar ambas máscaras al STFT complejo del Mix correspondiente antes de ISTFT/OLA. **Propietario: sí**, adjudicar contrato efectivo. |
| H03 · Alta | §4. `confidence_and_disagreement` usa std poblacional, `clip(1−2σ,0,1)` y acuerdo local; `consensus_from_masks` usa media igualitaria, mediana, `w/sum(w)` y piso/beta indicados. `run_experiment` rechaza ejecución si no hay pares o hay guía inválida [Consensus] [Validate] [Const]. | **HECHO COMPROBADO:** métodos y pesos propuestos concuerdan para varios pares válidos; el default ponderado también es histórico, aunque adoptarlo en 0.6 sigue pendiente. **RIESGO:** «rechazo de esa entrada o ejecución» permite reducir el conjunto, y el caso degenerado no tiene salida definida. | Fijar conjunto validado común, rechazo explícito ante cero pares o par inválido sin filtrar automáticamente; no finitos en magnitudes, pesos o máscaras deben quedar como error, no como silencio ni neutralización. Para un par, los tres métodos devuelven su máscara, desacuerdo 0, confianza global/local 1, peso efectivo 1. Definir mapa global separado del peso, no cambiar de método. **Propietario: sí**, confirmar default, admisión y contingencias. |
| H04 · Alta | §§5.1–5.2. L909–923 de `analyze_alignment`: clasifica con `abs(int(round(sub)))`, en muestras, no con ms fraccionales. `_refine_alignment` omite solapes <4096; `_pearson` devuelve cero si no hay varianza. La compuerta histórica solo recoge MISALIGNED [Align] [Estimator] [Gate]. | **HECHO COMPROBADO:** a 44100 Hz: ≤1, 2–441, ≥442; el empate de `round` se resuelve al entero par. 0.6 resuelve la precedencia de 0.5 y propone que ERROR nunca admita excepción. **RIESGO:** «error de cálculo» e «imposibilidad de calcular» se solapan, y «por pareja» no aclara evaluación independiente vocal e instrumental. | Aplicar la precedencia a todos los diagnósticos por par/rol/canal, conservar resultados parciales, causas y lag aplicado cero. Diferenciar fallo operativo (lectura/excepción/cálculo inválido) de insuficiencia de evidencia (silencio/solape/estimación ambigua); documentar validez y convención de signo. Mantener mono histórico auxiliar para T7, sin alimentar admisión ni máscaras. Confirmar WARNING no certificable; ALIGNED solo elegible; toda excepción MISALIGNED/UNKNOWN documentada, exploratoria y no certificable, nunca ante ERROR. T7 debe cubrir ±1,5 y ±441,5, fronteras vecinas y estados simultáneos. **Propietario: sí**, validar precedencia, causas y permisos. |
| H05 · Alta | §6. `FramePlan` usa `last_needed=pad+N−1`; `read_span` rellena fuera de `[0,N)`; `_run_core` impone 0,5 si el índice global alcanza la K de cualquiera de las guías, antes de filtro y consenso [Plan] [Coverage] [Core]. | **HECHO COMPROBADO:** fórmula y mínimo por par concuerdan para N>0. El rechazo de N=0 es un cambio deliberado: la fórmula histórica puede producir cobertura positiva. **RIESGO:** «frames completamente fuera» puede interpretarse por solape de ventana, que no es el criterio histórico. | Fijar `f∈[0,K_mix)`, base cero, D1 si `f≥min(K_v,K_i)` para ambos canales independientemente de energía, incluso si la ventana solapa la guía corta. Ventana centrada `[f·hop−pad, f·hop−pad+n_fft)`; leer solo su intersección con muestra real y rellenar el resto. Las guías largas no amplían el Mix. V=I=0 en trama cubierta da Mv=0 si ε>0, Mi=1; fuera de cobertura, Mv=Mi=0,5, y el par sigue en todos los consensos. Con 4096/1024: K(1023)=K(1024)=3, K(1025)=4; para ese último par de longitudes y Mix de K≥5, f=2 cubierta y f=3 neutra pese al solape. **Propietario: sí**, aprobar definición y fronteras. |
| H06 · Alta | §§3 y 11. `validate_mix` y `validate_guide` rechazan SR distinto de 44100 y admiten mono con advertencia; `load_manifest` no define esquema ni valida orientación [Input] [Manifest]. | **HECHO COMPROBADO:** estéreo exacto y rechazo de orientación no acreditada son nuevas restricciones. **RIESGO:** la lista mínima no es un esquema ni resuelve rol duplicado, hash cambiado, discrepancia declaración/decodificación, fuente falsa o excepción ante UNKNOWN de procedencia. | Versionar esquema con Mix y pares únicos, exactamente una guía por rol, identificador del Mix común, SHA-256 y evidencia de orden por activo, orden exacto `["L","R"]`, frames, SR, canales, formato, parámetros y reglas de cotejo. Definir rechazo de inválidos y distinguir UNKNOWN de procedencia frente a UNKNOWN de alineación; no extender excepciones por analogía. Separar registro previo vinculado a bytes de resultados y certificación posteriores. Un hash no prueba orientación física. **Propietario: sí**, adjudicar esquema, evidencia y acciones. |
| H07 · Media | §§3, 7, 8. `none` aplica factores 1, `rms_match` usa RMS mono; el histórico declara filtro apagado, mediana 3×3 y opción `--smoothing` [Scale] [Const] [Mask] [CLI]. | **HECHO COMPROBADO:** se excluyen escala automática y halo. **RIESGO:** «por defecto» deja abierta una ruta opcional que contradice exigir una variante separada para suavizado. | Declarar que en 0.6 no existe modo operativo de suavizado, halo, resampling, downmix central, compensación o ganancias automáticas. Reportes mono solo auxiliares. Distinguir opcional histórico de experimental prohibido. **Propietario: sí**, ratificar exclusión operativa. |
| H08 · Media | §§9–10. L232–241 y L273 declaran tres precisiones y FLOAT; la lectura y OLA usan float64, STFT compleja, y el guardado convierte a float32 antes de escribir mapas [Const] [Plan] [Core] [Writer]. | **HECHO COMPROBADO:** las cuatro constantes coinciden, pese al encabezado obsoleto PCM_24 de L73. **HIPÓTESIS:** tolerancia de la variante por etapa aún sin justificar. La fase solo se conserva pre-OLA con coeficiente original no nulo **y** multiplicador positivo. Si ambos productos están definidos, el argumento de L·conj(R) se conserva en ese mismo bin; no se deduce IPD del WAV reanalizado, correlación ni espacialidad perceptual [Apply] [Phase]. | Explicitar precisión por etapa y no usar mapas cuantizados como entradas DSP; fijar protocolo de error de fórmula, STFT, OLA, mapas y WAV releído antes de implementar. Registrar bins excluidos y medir espacialidad por separado, sin presentar identidad como calidad. **Propietario: sí**, fijar tolerancias y alcance de evaluación. |
| H09 · Alta | §13. `analyze_alignment` concatena señales; `confidence_and_disagreement` y consenso crean stacks; `CandidateRunner` abre writers sucesivamente y silencia errores de cierre; `_run_core` protege solo parte de las adquisiciones y el nombre `arr` queda ligado después de `del mm` [Align] [Consensus] [Writer] [Maps] [Close]. | **RIESGO:** una estrategia secuencial no implica menor RSS si quedan vistas/raíces y no se define el orden de liberación. Si se mantienen 2N+8 mapas float32 de dos planos, su tamaño lógico sin cabeceras es `8(2N+8)BK` bytes, no RSS; stack por canal `8NBF`, STFT complex128 por canal `16BF` para F tramas. **NO VERIFICADO:** coste incremental y cierre de recursos nativos. | Definir lectores, writers, mapas y dueño de vistas/iteradores; registrar cada adquisición, liberar consumidores antes que raíces, aislar errores de lectura/cálculo/escritura/flush/cierre e interrupción cooperativa, conservar fallo primario y errores de limpieza, no certificar parcial ni forzar cierre con vistas vivas. Definir buffers/copies y fases de medición de RSS real, sin techo universal. **Propietario: sí**, aprobar contrato y plan de observación. |
| H10 · Media | §14. `CandidateMetrics.update_time` y `post_wav_identity` calculan identidad tras downmix [Metrics] [Wav]. | **RIESGO:** errores opuestos pueden cancelarse; agregados podrían ocultar UNKNOWN. | Requerir RMS/energía, pico de error, RMS de residual, SNR y validez L/R; para agregado calcular con suma de energías, no media de dB ni de señales, y hacer visible la causa y no aprobar un resultado agregado si falta evidencia de un canal. Definir silencio, no finito, fallo parcial y dominio pre/post WAV. **Propietario: sí**, adjudicar contrato de reporte. |
| H11 · Alta | §§15–18 y plan versionado 0.3 §16 [A3]. | **HECHO COMPROBADO:** 0.6 ya identifica el antecedente correcto, solucionando la referencia ambigua de 0.5. **NO VERIFICADO:** el borrador exige una matriz pero no la incorpora; adopción de criterios actualizados, especialmente T7, T8 y T12, sigue pendiente. | Incorporar el cotejo siguiente al documento aprobado, sin remapear IDs ni confundirlos con `run_self_test` [Self]; resolver criterios que dependen de decisiones. Preservar UNKNOWN y NOT_EXECUTED, y no convertir auditoría documental en autorización. **Propietario: sí**, adoptar criterios. |

<!-- /coderabbit-ai-generated:v1 -->

## Inventario individual: 11 invocaciones en cinco zonas

Todas las líneas refieren al [archivo baseline][B]. Categorías del §12: 1 lectura, 2 máscara, 3 alineación, 4 métricas, 5 validación, 6 escala/auxiliar. No hay llamada adicional directa de categoría 1: la lectura conserva ejes y los downmix posteriores tienen consumidor más específico. Informes y self-test pueden consumirlos indirectamente [Plan] [Self].

| Línea | Función | Categoría | Entrada → resultado y destino propuesto |
|---|---|---|---|
| 885 | analyze_alignment | 3 | Bloque Mix → vector mono; conservar solo diagnóstico auxiliar, fuera de la compuerta L/R. |
| 887 | analyze_alignment | 3 | Bloque guía → vector mono; conservar solo diagnóstico auxiliar por rol. |
| 952 | stream_level_stats | 6 | Bloque → mono para RMS; mantener solo como diagnóstico, sin `rms_match`. |
| 1805 | CandidateMetrics.update_time | 4 | Mix → mono para métricas; sustituir en métricas principales por L/R. |
| 1806 | CandidateMetrics.update_time | 4 | SDV → mono para métricas; mismo destino. |
| 1807 | CandidateMetrics.update_time | 4 | SDI → mono para métricas; mismo destino. |
| 2325 | _run_core | 2 | Span vocal → mono para STFT/máscara; sustituir por canal nativo. |
| 2326 | _run_core | 2 | Span instrumental → mono para STFT/máscara; sustituir por canal nativo. |
| 2556 | post_wav_identity | 5 | Mix releído → mono para identidad; comparar por canal. |
| 2557 | post_wav_identity | 5 | SDV releído → mono para identidad; comparar por canal. |
| 2558 | post_wav_identity | 5 | SDI releído → mono para identidad; comparar por canal. |

## Trazabilidad T1–T13

Títulos exactos del [plan 0.3, L403–523][A3]. Los criterios siguientes son **PROPUESTAS** de evidencia para 0.6; la columna estado indica cierre documental, no resultado de ejecución. Las 13 pruebas están `NOT_EXECUTED`. Un requisito localizado no se considera cumplido.

| ID · requisito 0.3 | §0.6 / componente | Evidencia necesaria y criterio futuro | Estado documental |
|---|---|---|---|
| T1 · Integridad del baseline y aislamiento | §§1,17; Git y archivos | SHA exacto antes/después, rutas aisladas, diff sin MQR/EVO/v3/main; sin PASS atribuido a pruebas sin ejecutar. | Vinculado |
| T2 · Comparación con MQR histórico | §§1–2,10,14; comparador | Mismos inputs asimétricos y parámetros compatibles, hashes e informes separados; diferencias descriptivas registradas, sin exigir igualdad de resultados ni declarar ganador. | Vinculado |
| T3 · Independencia efectiva L/R | §§2,4; STFT, máscara, pesos | Guías con relaciones opuestas y perturbación unilateral en ambos sentidos; oráculo y valores intermedios del otro canal invariantes dentro del contrato. | UNKNOWN: H01–H03 |
| T4 · Correspondencia de máscaras y Mix | §§2,9,11; aplicación, OLA y WAV | Coeficientes complejos/máscaras distintos y orden declarado; índices L→L/R→R y producto/complemento correctos hasta escritura; ausencia de difusión. | UNKNOWN: H01,H02,H06 |
| T5 · Conservación de geometría estéreo | §§2,9,14; fase y métricas | Bins no nulos y máscaras positiva/cero; medir fase por bin, IPD, correlación y Mid/Side, explicando exclusiones y sin reclamar espacialidad invariante. | UNKNOWN: H08,H10 |
| T6 · Validación de los tres consensos | §4; reducción y pesos | Oráculo de tres o más pares y N=1: métodos presentes, beta/piso/normalización y degeneración correctos sin cruzar canales. | UNKNOWN: H03,H08 |
| T7 · Alineación y D1 | §§5–6; diagnóstico y K | Lags conocidos comunes/dispares, fronteras enteras/empates, estados mixtos y casos D1; mismo plan, neutralización reproducible, cero desplazamiento aplicado y ningún permiso convertido en certificación. | UNKNOWN: H04,H05 |
| T8 · Complementariedad y precisión | §§6,9–10; fórmula, mapas, OLA y WAV | Oráculos por etapa, rango, finitud y errores separados; no finitos visibles, complemento y cast/roundtrip dentro del contrato. Las cotas 0.3 no son resultados ni cotas 0.6 aprobadas. | UNKNOWN: H02,H08 |
| T9 · Métricas L/R y agregadas | §14; reporte | Errores opuestos, canal silencioso, SNR no calculable y agregado por energía; ningún resultado agregado oculta canal inválido. | UNKNOWN: H10 |
| T10 · Silencios y casos límite | §§3–4,6,10; preflight y potencia | Mix cero, V/I cubiertas cero, guía activa/inactiva, N=0/1, overflow/NaN/Inf; 0 en silencio cubierto, D1 solo donde corresponde y errores localizados. | UNKNOWN: H02,H03,H05 |
| T11 · Procesamiento por bloques | §§2,6,8,13; plan, carry y flush | Comparar particiones con transitorios y último bloque parcial; rangos sin huecos ni duplicados, dentro de T8, sin halo ni smoothing experimental. | UNKNOWN: H01,H07–H09 |
| T12 · Memoria, disco y liberación | §§13–14; observación de proceso/recursos | En entorno objetivo medir incremento con configuración comparable, RSS y disco; observar éxito, apertura parcial, excepción e interrupción. Sin techo universal ni afirmar cierre sin evidencia. | UNKNOWN: H09 |
| T13 · Procedencia y trazabilidad | §§11,14–17; esquema y metadatos | Repetición controlada y manifiestos adversos (orden ausente/invertido/contradictorio, hash distinto); vincular versión, parámetros, hashes y estados sin certificar sin evidencia. | UNKNOWN: H06,H10,H11 |

## Condiciones para volver a revisión

1. Cerrar ecuaciones, ejes, complementos y tratamiento de pares, incluido el caso degenerado.
2. Validar precedencia, causas de ERROR/UNKNOWN, acciones por rol/canal y certificación; fijar fronteras D1 preconsenso.
3. Entregar el esquema versionado y protocolo de cotejo de identidad y orden por activo.
4. Definir precisión y tolerancias por dominio, métricas por canal, propiedad de recursos y evidencia requerida por ruta.
5. Adoptar la matriz T1–T13 con criterios adjudicados, conservando UNKNOWN donde no exista evidencia.

**Estado:** auditoría documental entregada; `DRAFT_PENDING_OWNER_VALIDATION`. Implementación, motores, scripts del proyecto, pruebas, oráculos, benchmarks y procesamiento de audio: `NOT_EXECUTED`. Certificación: `NOT_GRANTED`. No se modificó código ni ningún baseline y esta entrega no autoriza corregir, implementar ni ejecutar.

## Referencias fijas

[B]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py
[Core]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2313-L2393
[Plan]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1015-L1144
[Apply]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2395-L2432
[Mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1166-L1193
[Const]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L218-L278
[CLI]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3348-L3385
[Consensus]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1350-L1412
[Validate]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2040-L2079
[Align]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L853-L931
[Estimator]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L757-L850
[Gate]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2102-L2133
[Coverage]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2148-L2159
[Input]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L489-L590
[Manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L623-L658
[Scale]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L938-L1008
[Writer]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1970-L2010
[Phase]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1542-L1609
[Maps]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2216-L2311
[Close]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2439-L2505
[Metrics]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1698-L1967
[Wav]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2534-L2591
[Self]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3085-L3342
[A3]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b288fc3ed1d10a23692e203ba7af2b260464c5a5/Proyecto%20SDV-SDI_SGM/experimental_design/MQR_STEREO_EXPERIMENTAL_0_3_ESPECIFICACION_TECNICA.md#L403-L523
[A4]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b288fc3ed1d10a23692e203ba7af2b260464c5a5/Proyecto%20SDV-SDI_SGM/experimental_design/MQR_STEREO_EXPERIMENTAL_0_4_AUDITORIA_INDEPENDIENTE.md
[A5]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b288fc3ed1d10a23692e203ba7af2b260464c5a5/Proyecto%20SDV-SDI_SGM/experimental_design/MQR_STEREO_EXPERIMENTAL_0_5_AUDITORIA_INDEPENDIENTE.md
[C3]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/0ebfeef9cf6ab80d38bf4e9799b4e79b127127f8/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_3.md
[C4]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/70546e5daec256223fe1df76c7a0b6f3ba9b1f35/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_4.md
[C5]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/170783b48e3fd61d38f955047f79d3be79d14d07/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_5.md
