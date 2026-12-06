<!-- coderabbit-ai-generated:v1 -->

# Auditoría documental independiente — MQR Stereo 0.7

**Dictamen: `NOT_READY_FOR_DOCUMENTARY_APPROVAL`.**

La revisión estática confirma que la 0.7 recupera la fórmula vocal individual, aplica las máscaras al espectro complejo del canal correspondiente y reduce el consenso solo sobre parejas. Hay bloqueos documentales que afectan la identidad, el resultado matemático o la elegibilidad de una corrida: SHA de referencia inválido, complemento consensuado implícito, cobertura D1 incompleta, admisión de parejas indeterminada y manifiesto sin contrato verificable. Ninguno requiere ejecutar audio para corregirse.

## Identidad y alcance

- **Documento auditado:** adjunto de Will `MQR STEREO EXPERIMENTAL v7.md`, título interno «MQR STEREO 0.7 — ESPECIFICACIÓN TÉCNICA CONSOLIDADA», 20.420 bytes, SHA-256 `95e092e60ce788ccbabe84fe574213db2ce1358ee91218c15d806eb1d4546a15`. Las referencias «0.7» señalan secciones y líneas de esos bytes; no se atribuye un commit de origen al adjunto.
- **Comparador histórico inspeccionado:** [`Proyecto SDV-SDI_SGM/sdv_sdi_mqr_engine.py` en `b64f15ae8b28e46eef3c024dc62c85fe27c69494`][base], repositorio `arielwilliam1986-source/SDV-SDI_SGM`. Su SHA-256 real tiene 64 caracteres: `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a479`. Los cotejos se refieren a ese blob fijo. La identidad declarada por 0.7 no coincide.
- **Historial consultado:** [plan 0.3, §16][plan]; informes del laboratorio [0.3][a03], [0.4][a04], [0.5][a05] y [0.6][a06]; [auditoría 0.6 de Arena][arena06] como antecedente documental. Las auditorías anteriores no sustituyen el código ni prueban aprobación del propietario.
- **Publicación:** `arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB`, rama `coderabbit/respond-to-spanish-greeting/4e10c10e`, padre `c4aeda341b50e7f68ddb8d6a4ea4fa343848d9f6`. Único archivo añadido: `diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_7.md`. El commit del informe, su enlace fijo y el SHA-256 de los bytes finales se registran en la entrega; incorporarlos al mismo archivo alteraría la identidad que se quiere registrar.

## Hallazgos y correcciones mínimas

### H01 · Bloqueante — Identidad del baseline

**Hecho comprobado.** La cabecera (L6) y el encargo (L409) declaran `5990ebe41177b62c57290a7b95a4a0408774878a7217341c40ab87d53737a4795`: 65 dígitos hexadecimales, longitud inválida para un SHA-256. El blob inspeccionado termina en `a479`, coincide con el histórico de 0.3–0.6 y permanece intacto. Esto no verifica la identidad declarada en 0.7.

**Corrección mínima:** confirmar con el propietario el blob objetivo y revisar las dos referencias en una futura revisión documental versionada. No cambiar el motor ni tratar la discrepancia como coincidencia.

### H02 · Alta — Independencia L/R y dimensiones

**Hecho comprobado.** §§3–4 definen L/R, `X[c]` y reducción en (P) exclusivamente. El baseline obtiene STFT del Mix multicanal pero construye las máscaras de las guías mono y las difunde con un eje singleton al aplicar cada candidato ([`_run_core`, L2313–2329, L2395–2432][core]). Salida de dos canales por sí sola no prueba independencia.

**Corrección mínima:** declarar `PER_CHANNEL_ONLY`, dos canales por activo, sin duplicar mono ni permutar índices. La forma de guías temporales `[P,N,2]` de §3.2 contradice su longitud variable en §5 si (N) es común: representar `G[p,rol]: [N[p,rol],2]`; solo espectros/máscaras calculados sobre la rejilla del Mix tienen (K=K_{mix}). Permitir geometría, parámetros y política de admisión comunes; no alimentar pesos, normalización, selección de candidatos ni máscaras de un canal con muestras del otro. Acotar la independencia a un conjunto de parejas y parámetros fijados: la admisión global puede depender de ambos canales, pero no debe filtrar parejas silenciosamente y cambiar la máscara del lado intacto.

### H03 · Alta — Fórmula individual correcta; falta fijar el complemento consensuado

**Hecho comprobado.** §4.3 reproduce `compute_vocal_mask`: magnitudes reales no negativas `abs(STFT(guía))` por rol, potencia aplicada antes del cociente, `epsilon` en el denominador, valores históricos `2.0` y `1e-9`. La referencia no sustituye con magnitudes el espectro que se separa ([L228–240][constants], [L1166–1174][mask], [L2325–2335, L2380–2414][core]). Desactivar escala de guías en §13 es coherente con la opción histórica `none`; el baseline también ofrece `rms_match`, que se excluye de 0.7 ([L938–1008][scale]).

**Corrección mínima:** en §§4.4/6 definir `Mi_consensus[c] = 1 - Mv_consensus[c]` para cada método, después del consenso, sin calcular un consenso instrumental aparte. Aplicar ambos a `X[c]` complejo del mismo canal, antes de OLA. Exigir parámetros y resultados finitos además de positividad/rango; el signo solo no descarta `+inf`, y las comparaciones históricas no son un validador de finitud ([`main`, L3404–3427][cli]). Reportar datos no válidos como error conforme a política explícita, sin convertirlos en máscara neutral D1.

### H04 · Alta — D1: fórmula correcta para N positivo; la regla por par quedó abierta

**Hecho comprobado.** `FramePlan` y `run_experiment` calculan cobertura con `pad=n_fft//2` y `K(N)=1+(pad+N−1)//hop`. El baseline trabaja con índices globales desde cero y en `_run_core` neutraliza cuando se supera **cualquiera** de las dos coberturas, antes de consenso. `read_span` rellena ventanas parciales por separado; el soporte parcial o el nivel de señal no redefinen D1 ([L1015–1073][stft], [L2150–2159][coverage], [L2335–2374][d1]). Rechazar (N=0) es un requisito de admisión de §5; sustituirlo en la fórmula no caracteriza una guía válida.

**Corrección mínima:** recuperar la precisión ya presente en 0.6: para (0≤k<K_{mix}), `K_pair=min(K(N_v),K(N_i))`; si (k≥K_{pair}), fijar la máscara vocal individual a 0,5 y mantenerla en todas las estadísticas y consensos sobre (P); no descartar la pareja en ese frame. Si (k<K_{pair}), calcular con padding normal, incluso con una ventana parcial: ambos ceros cubiertos producen 0/1. Las guías largas no amplían la rejilla. Como frontera aritmética con 4096/1024: (K(1024)=3), (K(1025)=4); con esas longitudes y un Mix más largo, el frame 2 está cubierto y el 3 queda neutral para el par. Una máscara cubierta también puede valer 0,5 por cálculo; lo exclusivo de la falta de cobertura es **forzar** el valor neutral.

### H05 · Media — Consenso, desacuerdo y una sola pareja

**Hecho comprobado.** §6 acierta en la media de pesos iguales, mediana por bin y acuerdo leave-one-out (c_k). El código usa `np.clip(c_k, floor, None)**beta` normalizado por bin, con `beta=1.0` y `floor=1e-6`; `std(ddof=0)` es el desacuerdo y `clip(1−2*std,0,1)` la confianza global diagnóstica, distinta de los pesos. Con (P=1) los tres métodos devuelven la misma máscara y el baseline genera confianza 1 / desacuerdo 0 por construcción ([L1350–1412][consensus], [L2359–2393][d1]). 0.7 propone informar N/A para la evidencia entre parejas: es un cambio de reporte, no una discrepancia de la máscara.

**Corrección mínima:** escribir el límite inferior como `max(c_k,floor)`, añadir ambas fórmulas diagnósticas por canal y fijar `NOT_APPLICABLE` para evidencia entre parejas con (P=1), sin simular confianza constatada. Rechazar (P=0); declarar método solicitado y efectivo, sin inferir un ganador ni copiar el predeterminado histórico como decisión experimental.

### H06 · Alta — Alineación: umbrales y regla de admisión incompletos

**Hecho comprobado.** §7.1 dice «10 ms», pero `analyze_alignment` clasifica por `abs(int(round(sub)))`, mientras el campo ms conserva `sub` sin redondear. A 44.100 Hz, el corte entero es 441 muestras: ≤1 `ALIGNED`, 2–441 `WARNING`, ≥442 `MISALIGNED`. En empates Python redondea al entero par, p. ej. ±1,5 → ±2, ±441,5 → ±442. El histórico calcula mono, captura excepciones como `ERROR` y no implementa diagnóstico independiente L/R. `run_experiment` solo recoge `MISALIGNED` para ese bloqueo histórico, con excepción por CLI/confirmación interactiva; `ERROR` no entra en esa lista. La regla propuesta de bloquear `ERROR` es propia de la variante ([`_refine_alignment` y `analyze_alignment`, L824–931][align], [`run_experiment`, L2079–2136][admit]). §7.2 ya no enuncia la precedencia propuesta en 0.6; el texto de §7 no basta para resolver dos roles y dos canales con estados distintos.

**Corrección mínima:** especificar el redondeo antes de comparar y registrar muestras redondeadas y ms no redondeados. Si se conserva la convención histórica, un valor positivo significa que el contenido de la guía aparece después en el Mix (`mix[t] ≈ guide[t − offset]`); emitir diagnóstico por pareja × rol × canal, con mono histórico auxiliar sin voto. Separar `UNKNOWN` (sin evidencia interpretable, p. ej. silencio o correlación no discriminante) de `ERROR` (falla de lectura/cálculo); el baseline no acredita por sí solo los criterios de fiabilidad. Conservar los estados originales y resolver pareja y corrida mediante tabla explícita. Punto de partida para adjudicar, no autorización: `ERROR > MISALIGNED > UNKNOWN > WARNING > ALIGNED`, `ERROR` bloqueante sin excepción; definir `WARNING`, tratamiento de activos ausentes y si el bloqueo afecta a toda la corrida. La excepción expresa permite solo exploración dentro de su alcance, conserva el motivo y jamás produce certificación; `ALIGNED` solo hace elegible. Ninguna clasificación desplaza ni corrige señales.

### H07 · Alta — Manifiesto: campos enumerados sin esquema comprobable

**Hecho comprobado.** §§3/8 enumeran SR, geometría, roles, orden y método, pero faltan hash por activo, evidencia de orientación, reglas de discrepancia y el propio esquema. Declaración L/R y dos columnas no prueban orientación efectiva. El histórico exige 44.100 Hz pero contempla mono; exigir dos canales en cada activo es una restricción nueva ([`validate_mix`, `validate_guide`, L515–570][inputs]).

**Corrección mínima:** definir versión y campos/tipos obligatorios, IDs únicos, dos roles por pareja, orden exacto `["L","R"]` por activo, (N>0), SR=44100 sin remuestreo, dos canales, formatos/subtipos admitidos explícitos (el histórico diferencia WAV para Mix y WAV/FLAC para guías), hash de bytes, vínculo de guías con el Mix y evidencia de origen. Separar validez estructural, contraste con metadatos observados y certificabilidad semántica: valores invertidos, ausentes o contradictorios bloquean admisión normal; orden declarado sin evidencia deja la correspondencia `UNKNOWN` para certificación. Fijar esquema y ejemplos positivos/negativos como artefacto documental futuro, sin asumir detección automática de un intercambio real.

### H08 · Media — STFT y precisión: separar condiciones de reconstrucción de mediciones

**Hecho comprobado.** §4.1 acierta en SR, FFT admitidas y predeterminada, hop predeterminado, Hann periódica, centrado y WAV FLOAT. `main` exige que el hop divida FFT; esa guarda no verifica COLA. `OlaStream` hace IRFFT, aplica la ventana y normaliza por suma de ventanas al cuadrado donde supera su guarda; el comentario de suma 1,5 describe Hann con `hop=n_fft/4` en el interior, no cualquier múltiplo ni todos los bordes. Históricamente hay cálculo de doble precisión, espectro complejo, mapas en float32 y WAV FLOAT, no almacenamiento y cálculo uniformemente float64 ([L218–276][constants], [L1015–1144][stft], [L1970–1997][writers], [L2379–2393][d1], [L3413–3427][cli]).

**Corrección mínima:** fijar combinaciones iniciales autorizadas en la especificación y no atribuir al histórico un chequeo COLA que no hace. Describir dtype en lectura, STFT (referencia `complex128`), máscara/OLA, mapas y relectura WAV; decidir si los mapas float32 son artefacto o entrada posterior a síntesis. Mantener longitud del Mix, convergencia por chunks y validez de normalización en muestras emitidas. Tolerancias definitivas y error de cuantización siguen sin verificación dinámica; no exigir exactitud bit a bit entre rutas de precisión distintas.

### H09 · Media — Métricas y fase: faltan oráculos de reconstrucción

**Hecho comprobado.** §4.4 protege fase por bin antes de OLA bajo condiciones; para (X[c]≠0) y máscara real positiva, `arg(X[c]*M[c])=arg(X[c])`; con entrada o salida nula la fase no está definida. La diferencia de fase intercanal en ese mismo bin existe y se conserva solo si ambos coeficientes resultantes son no nulos. Diferencias de nivel, coherencia y correlación del resultado o percepción espacial no quedan garantizadas por esa igualdad. §11 no explicita los residuos, RMS y SNR del T9, y `CandidateMetrics.update_time` y `post_wav_identity` históricos reducen a mono en sus rutas de identidad ([L1792–1844][metrics], [L2534–2583][wav]).

**Corrección mínima:** exigir por canal antes y después de escribir/releer según T8–T9: `e=Mix−(SDV+SDI)`, pico absoluto, RMS de señal y residual, energías y SNR; agregar por energías L+R, no por downmix o promedio de dB. Definir resultados ante energía o residual nulos, valores no finitos y longitudes distintas, preservando estado por canal. Distinguir la fase de los bins STFT multiplicados de la reestimación tras OLA y de la calidad de separación.

### H10 · Media — Memoria y recursos: requisitos bien acotados, falta contrato de operación

**Hecho comprobado.** `_run_core` asigna en disco (2P+8) mapas float32 por corrida histórica (individuales, seis de consenso y dos diagnósticos); mantener ambos canales duplicaría ese almacenamiento: (8(2P+8)FK) bytes lógicos de payload, sin cabeceras, temporales ni audio. Con (B) frames por bloque, un espectro complex128 por canal ocupa (16FB) bytes y una pila float64 de (P) máscaras (8PFB); no son picos y no incluyen ventanas, pilas repetidas, pesos (c_k), `pair_data` ni acumuladores por pares. El alineador concatena tramos mono ([L873–898][align], [L2222–2260][maps], [L2349–2393][d1], [L1350–1412][consensus]). §§9/12 distinguen correctamente estimaciones de RSS y liberación observada de cierre aparente.

**Riesgo comprobable por flujo, sin medir fugas.** Adquisición parcial de escritores/lectores antes de cobertura completa, cierre de lectores secuencial dentro de `finally`, y flush/manejo de writers posteriores; un fallo temprano puede saltar otros cierres. `CandidateRunner.close` descarta excepciones; `arr` retiene la última referencia local tras `del mm` y `OlaStream` también guarda writer ([L1970–2010][writers], [L2298–2313][core], [L2440–2474][close]). Flush no demuestra que un mapping o sus vistas hayan dejado de existir.

**Corrección mínima:** decidir qué recursos, copias y mapas necesita cada fase; limitar memoria de diagnóstico conservando el estimador o documentando el cambio, p. ej. procesar un canal/activo cada vez sin duplicar historiales completos. Especificar propietario desde la adquisición, préstamo de vistas, vida de búferes y escritores, orden de flush/cierre, excepciones de cleanup, interrupción controlada y artefactos parciales. No prometer limpieza dentro del proceso tras una terminación forzada. T12 debe verificar por separado éxito, error e interrupción autorizada y medir RSS real en el entorno objetivo. El Hallazgo F histórico conserva su estado y no es precondición de aprobación documental.

### H11 · Alta — Inventario y pruebas ausentes en el borrador, aunque recuperables

**Hecho comprobado.** §§10/14 requieren las tablas, pero el adjunto solo anuncia su contenido. Esta auditoría las reconstruye de las fuentes fijadas abajo. §13 además deja «desactivado por defecto» frente a «fuera del alcance inicial»; el código histórico sí tiene mediana opcional 3×3 ([`apply_optional_smoothing`, L1177–1193][mask]).

**Corrección mínima:** incorporar o referenciar de forma versionada ambas tablas y vincular los oráculos a los contratos cerrados, sin trasladar automáticamente cifras de aceptación de 0.3. Aclarar que 0.7 inicial no ofrece activar suavizado ni halo; cualquier investigación posterior queda separada. No añadir un algoritmo de alineación, optimización de rendimiento ni modificación acústica sin criterio técnico y autorización.

## Inventario individual de mono_downmix()

Fuente única: [baseline fijado][base]. Se excluye la definición (L445). A: separación; B: alineación/diagnóstico; C: métricas/validación; D: informes/visualización directos; E: pruebas internas directas. No se encontraron llamadas directas D/E; recibir métricas o invocar el flujo de forma indirecta no añade llamadas.

| N.º | Línea y función | Clase y efecto actual | Recomendación en 0.7; coste o riesgo |
|---|---|---|---|
| 1 | [885, `analyze_alignment`][align]: `mx` | B: serie Mix de referencia. | Mono auxiliar; evaluar L/R aparte. Media por bloque y concatenación; el contenido en contrafase puede cancelarse. |
| 2 | [887, `analyze_alignment`][align]: `gx` | B: serie de la guía para correlación. | Igual que Mix por guía y rol. Evitar retener tres historias completas a la vez; el mono puede ocultar retrasos distintos. |
| 3 | [952, `stream_level_stats`][scale]: `block` | B/C diagnóstico de nivel; A si el RMS alimenta `rms_match`. | Eliminar el camino de escala en 0.7; solo retener diagnóstico explícito. Media temporal por bloque, posible cancelación y acople si se usa como factor. |
| 4 | [1805, `CandidateMetrics.update_time`][metrics]: `mix_reg` | C: referencia regional de identidad. | Sustituir métricas primarias por L/R y energías, sin reducir previamente; buffers por región. |
| 5 | [1806, `CandidateMetrics.update_time`][metrics]: `sdv_reg` | C: contribución vocal de identidad. | Medir por canal; al reducir puede ocultar un error vocal de signo opuesto. |
| 6 | [1807, `CandidateMetrics.update_time`][metrics]: `sdi_reg` | C: contribución instrumental de identidad. | Medir por canal; la suma mono puede esconder error instrumental por cancelación. |
| 7 | [2325, `_run_core`][core]: `v_span` | A: guía vocal usada por STFT y máscara del par. | Sustituir por selección L/R explícita y búfer acotado al bloque. Evitar pérdida de diferencias vocales o copia completa. |
| 8 | [2326, `_run_core`][core]: `i_span` | A: guía instrumental usada por STFT y máscara del par. | Sustituir por canal; evitar acoplamiento instrumental y retención del bloque de otros canales. |
| 9 | [2556, `post_wav_identity`][wav]: `m` | C: referencia del Mix al releer WAV. | Restar e integrar por L/R en bloques; mono no detecta ciertos intercambios. |
| 10 | [2557, `post_wav_identity`][wav]: `v` | C: vocal releída para residual. | Comparar columna correspondiente; media oculta errores opuestos de escritura en los canales. |
| 11 | [2558, `post_wav_identity`][wav]: `i` | C: instrumental releída para residual. | Comparar columna correspondiente; media oculta errores opuestos, aun con residual mono pequeño. |

## Matriz T1–T13

Las tres primeras columnas citan literalmente títulos, objetivos y procedimientos del [plan 0.3, §16, L407–523][plan]. Las referencias a 0.3 en las citas se conservan. La cuarta columna identifica evidencia futura para la 0.7; el cotejo estático no valida resultados dinámicos. La falta de un criterio o evidencia de la variante queda `UNKNOWN`, sin cambiar el estado de ejecución.

| Identificador y nombre histórico | Objetivo histórico | Procedimiento histórico | Sección 0.7 y evidencia futura necesaria | Estado |
|---|---|---|---|---|
| T1. Integridad del baseline y aislamiento | demostrar protección del archivo histórico y separación de archivos de implementación. | hashear baseline antes y después de preparar/ejecutar la variante; comprobar archivo/versionado nuevo y diff de rutas. | §§1, 16: hashes antes/después y diff; el digest 0.7 mal formado bloquea la identidad declarada (H01). | `NOT_EXECUTED` |
| T2. Comparación con MQR histórico | comparar comportamiento sin modificar artificialmente el baseline ni asumir ganador. | ejecutar en el futuro el baseline protegido y MQR Stereo 0.3 en carpetas separadas, misma configuración cuando sea aplicable; comparar máscaras, candidatos y métricas descriptivas. | §§1, 4, 6, 11: comparación autorizada, variantes aisladas, diferencias explicadas por canal; calidad comparativa UNKNOWN. | `NOT_EXECUTED` |
| T3. Independencia efectiva L/R | verificar que distintos datos guía por canal generan decisiones distintas. | inspeccionar magnitudes, máscaras individuales, pesos, confianza, desacuerdo y consensos antes de aplicación. | §§3–4, 6: perturbar solo una guía/canal con pares fijos; conservar magnitudes, pesos y máscaras del otro; evidencia dinámica UNKNOWN. | `NOT_EXECUTED` |
| T4. Correspondencia de máscaras y Mix | probar el mapeo L→L y R→R extremo a extremo. | seguir cada canal desde la lectura al STFT, memmap, aplicación, OLA y WAV. | §§3–4, 9, 11: rastrear índices, productos complejos y WAV L/R con marcas distintas por canal; validar complemento final (H03). | `NOT_EXECUTED` |
| T5. Conservación de geometría estéreo | auditar fase individual, relación intercanal y correspondencia espacial. | comparar fase por bin antes/después, métricas IPD/coherencia, correlación y energía Mid/Side. | §§3–4, 11: fase solo en bins válidos, IPD/coherencia y energía Mid/Side; equivalencia perceptual UNKNOWN. | `NOT_EXECUTED` |
| T6. Validación de los tres consensos | preservar semántica y cálculo separado por canal. | calcular oráculos de media igualitaria, mediana y media ponderada por confianza con beta/floor históricos. | §6: oráculos por bin para los tres métodos, pares discordantes, caso P=1 y concordancia diagnóstica distinta del peso (H05). | `NOT_EXECUTED` |
| T7. Alineación y D1 | preservar una referencia temporal común y validar regiones de guía incompletas. | medir alineación mono histórica y L/R; verificar que no se desplaza ninguna señal. Forzar cobertura corta para confirmar D1. | §§5, 7: oráculos de redondeo, roles y canales mixtos, bloqueos, cobertura parcial y frontera K; agregación y excepciones aún UNKNOWN (H04/H06). | `NOT_EXECUTED` |
| T8. Complementariedad y precisión | comprobar rango, finitud, redondeo y contrato numérico en todos los pasos. | comparar fórmula con oráculo float64; inspeccionar máscara en memoria, complemento, memmap float32, OLA y WAV re-leído. | §§4–5, 9: comparar precisión/rango y residuo tras float32 y WAV; tolerancias y error efectivo UNKNOWN. | `NOT_EXECUTED` |
| T9. Métricas L/R y agregadas | evitar cancelación mono y validar resultados agregados. | comparar RMS, error máximo, error RMS, SNR y energía por canal con fórmulas independientes; verificar agregado por energía. | §11: comprobar pico, RMS, energías y SNR por canal y su agregado ante señales que se cancelan en mono; completar contrato (H09). | `NOT_EXECUTED` |
| T10. Silencios y casos límite | hacer explícito el comportamiento de silencios, epsilon, valores inválidos y máscaras límite. | comparar fórmula teórica, guardas de finitud/rango, estados de métricas y reportes. | §§4–5, 7, 9: distinguir silencio cubierto, N=0, N corto, falta de cobertura, NaN/inf y ausencia de evidencia de alineación; mapear fallos (H03/H04/H06). | `NOT_EXECUTED` |
| T11. Procesamiento por bloques | comprobar continuidad y consistencia del flujo L/R sin añadir halo/interpolación/smoothing. | comparar la misma señal procesada como bloque único y en varios chunks, comprobar frame/sample indices, carry y flush por canal. | §§4–5, 9, 13: comparar mismos índices con particiones distintas incluidos primer/último bloque, carry y flush, sin suavizado/halo. | `NOT_EXECUTED` |
| T12. Memoria, disco y liberación | medir coste incremental de MQR Stereo y comprobar recursos en el entorno informado. | en Poco X6 Pro/Termux cuando esté disponible, medir RSS máximo, memoria estimada, espacio temporal, mapas, tiempo y recursos liberados; comparar delta 0.3-baseline. Mantener iguales versiones/runtime para la comparación. | §§9, 12: medir RSS, espacio, tiempo y ciclo de vida en éxito, error e interrupción en entorno objetivo; estado dinámico UNKNOWN. | `NOT_EXECUTED` |
| T13. Procedencia y trazabilidad | reproducir e identificar inequívocamente la ejecución. | repetir la misma configuración en directorios separados y comprobar manifiesto/reporte/artefactos, excluyendo timestamp y rutas temporales de igualdad literal. | §§8, 11, 16: identidad, hashes, parámetros efectivos, autorización, metadatos observados y reproducibilidad; esquema/procedencia completos aún UNKNOWN (H07). | `NOT_EXECUTED` |

## Decisiones del propietario, separadas de los hechos

- **Confirmar identidad:** adjudicar la discrepancia H01; ningún motor ni hash oficial se modifica en esta auditoría.
- **Alineación y admisión:** §7.2 registra como ya aprobados el bloqueo de certificación para `MISALIGNED`/`UNKNOWN`, exploración solo con autorización expresa y sin certificación, y ausencia de corrección automática. Es una atribución del adjunto, sin acta independiente verificada aquí. Precedencia completa, `WARNING`, separación de `ERROR`/`UNKNOWN` y autoridad/alcance de excepciones siguen por adjudicar.
- **Consenso:** el borrador reserva la decisión de fijar un predeterminado para el propietario. La selección explícita por corrida es suficiente como propuesta; no se designa estrategia ganadora.
- **Criterios experimentales:** cerrar el esquema y el contrato de medición; tolerancias con evidencia futura autorizada. La aprobación del documento y la autorización posterior de implementación o pruebas son actos separados.

**Cierre:** `REVIEW_COMPLETE — IMPLEMENTATION_NOT_EXECUTED` · `TESTS_NOT_EXECUTED` · `AUDIO_NOT_PROCESSED` · `NOT_AUTHORIZED_FOR_IMPLEMENTATION`. Se realizaron únicamente lecturas, cotejos y comprobaciones de identidad/alcance documentales. No se modificaron baselines, hashes oficiales, EVO, v3, código ni documentos históricos; no se ejecutaron motores, self-tests, T1–T13, benchmarks ni audio. La entrega se somete a adjudicación de Cris y del propietario.

[base]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py
[constants]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L218-L276
[inputs]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L515-L570
[align]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L824-L931
[scale]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L938-L1008
[stft]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1015-L1144
[mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1166-L1193
[consensus]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1350-L1412
[metrics]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1792-L1844
[writers]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L1970-L2010
[admit]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2079-L2136
[coverage]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2150-L2159
[maps]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2222-L2260
[core]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2298-L2432
[d1]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2335-L2393
[close]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2440-L2474
[wav]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L2534-L2583
[cli]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b64f15ae8b28e46eef3c024dc62c85fe27c69494/Proyecto%20SDV-SDI_SGM/sdv_sdi_mqr_engine.py#L3404-L3427
[plan]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/b288fc3ed1d10a23692e203ba7af2b260464c5a5/Proyecto%20SDV-SDI_SGM/experimental_design/MQR_STEREO_EXPERIMENTAL_0_3_ESPECIFICACION_TECNICA.md#L403-L523
[arena06]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/blob/1d953cdec96c225c5ec32f223a4a6a879bf01fd5/Proyecto%20SDV-SDI_SGM/experimental_design/MQR_STEREO_EXPERIMENTAL_0_6_AUDITORIA_INDEPENDIENTE.md
[a03]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/0ebfeef9cf6ab80d38bf4e9799b4e79b127127f8/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_3.md
[a04]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/70546e5daec256223fe1df76c7a0b6f3ba9b1f35/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_4.md
[a05]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/170783b48e3fd61d38f955047f79d3be79d14d07/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_5.md
[a06]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c4aeda341b50e7f68ddb8d6a4ea4fa343848d9f6/diseno_mqr_stereo/AUDITORIA_MQR_STEREO_0_6.md
