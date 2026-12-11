<!-- coderabbit-ai-generated:v1 -->

# Auditoría estática comparativa de arquitecturas SDV/SDI

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2df4fe47e3a527a528f5d8f74362d0317ed62bcb954e173ecb1d7d168dd16bab -->

- **Destinatario técnico:** Cris (ChatGPT), para revisión independiente.
- **Alcance:** estructura, flujo de datos y contratos; no evaluación experimental ni perceptual.
- **Rama objeto del encargo:** `arena/4da09b39-sdv-sdi-sgm` en `arielwilliam1986-source/SDV-SDI_SGM`.
- **Revisión congelada de Arena:** [`e6b4a6471c9314f99cdb2979b77691b826348fc5`][arena].
- **Revisión de las copias comparativas:** [`ecb42eb543d30ca182d521f792e2ab7f002ebfd1`][lab].
- **Contratos de consenso:** [Investigaciones 1–6 de G-mini_v2, `333bff8add659e8e6994752cd15cb0f7c07022e7`][inv].

<!-- /coderabbit-ai-generated:v1 -->

## 1. Resultado de localización y dictamen

La referencia de Arena se resolvió por Git y se cotejó con el árbol recursivo de su commit: **128 entradas, 113 blobs y listado sin truncar**. Los tres archivos solicitados están **ausentes de esa revisión**. El árbol contiene motores EVO, Hardened, v3 y MQR, junto con documentación y herramientas de auditoría; ninguno se usó como sustituto. Tampoco se utilizaron copias locales sin versionar.

| Motor solicitado | Estado en Arena | Copia del laboratorio analizada |
|---|---|---|
| `motor_propio_dual_v2` | Ausente | [Entrada Propio][propio]; versión compartida `2.0.0-experimental`. |
| `motor_fusion_dual_v2` | Ausente | [Entrada Fusión][fusion]; versión compartida `2.0.0-experimental`. |
| `motor_sinfonico.py` | Ausente | [Sinfónico 0.2.0][sin-head]. |

Las copias publicadas en `experimentos/v2_evaluaciones/{elis,epica}/motor/` tienen los mismos identificadores de blob Git para ambas entradas v2 y sus dependencias. Se usa `elis/motor/` en las referencias de línea. Para Sinfónico se usa `experimentos/motor_sinfonico/`.

**Dictamen:** no hay evidencia de código que permita escoger un motor de la rama Arena. Para las versiones del laboratorio, el **separador base de Propio Dual, antes de la finalización v2**, es el primer candidato técnico para comparar dos ramas especializadas. Fusión sirve de control porque cambia el estimador dentro del mismo flujo. Sinfónico aporta controles de integridad, cobertura y procedencia útiles como referencia. Esta recomendación no establece superioridad de separación ni calidad auditiva.

## 2. Matriz comparativa A–G

| Área | Propio Dual v2 | Fusión Dual v2 | Sinfónico 0.2.0 |
|---|---|---|---|
| **A. Arquitectura** | Entrada delgada → inventario → separación base → cálculo del RES → finalización diferencial. Manifiesto de 17 archivos para separar; ruta alternativa para reutilizar una corrida. | Misma arquitectura, archivos compartidos y flujo, con otra función de máscara. | Inventario, DSP, estimadores y auxiliares separados por módulo. Esquema 2 de 15 archivos y soporte del esquema 1. El estimador base es común; cada rama configura su peso auxiliar. |
| **B. SDV/SDI** | La base obtiene máscaras distintas de guías especializadas. La v2 deriva los SDI finales del SDV final. | Mismo reparto entre estimaciones base y complementos calculados por la finalización. | Una máscara base define ambas orientaciones. Los apoyos se calculan por separado; con peso cero las salidas base se complementan, salvo error numérico. |
| **C. Estéreo** | L/R separados y pesos locales por celda; peso principal escalar común a ramas y canales. | Acuerdo por celda y canal; coeficientes 50/35/15 y peso principal compartidos. | Votos, máscaras, pesos locales de M1 y cobertura por canal; peso auxiliar escalar por rama, común a L/R. |
| **D. Señales** | Base y RES en Float32; finales Float64. Una separación nueva exige evidencia de alineación. | Mismo tratamiento; la razón compleja añade una vía sensible a cancelaciones entre guías. | Dos salidas Float32 y residual medido en el informe, sin tercer WAV ni reparto del residual. Inventario sin barrera de alineación. |
| **E. Máscaras y STFT** | Log-razones, mediana, pesos por distancia, sigmoide y suavizado frecuencial. STFT única con OLA. | Wiener sobre magnitudes medias, consenso por acuerdo y módulo de una razón compleja. Misma STFT y OLA. | M0: media de votos válidos. M1: consenso de log-razones con validez local. S/M: cobertura estricta o renormalizada dentro de una rejilla STFT. |
| **F. Consensos 1–6** | Las guías y máscaras previas al render son los puntos de comparación. Sus variantes con RES no aportan nuevas observaciones. | Estimador alternativo sobre las mismas guías. Sus tres componentes no son tres modelos independientes. | Reutilizable como referencia de DSP y trazabilidad. S/M no implementan las seis familias ni seleccionan un estimador base diferente por rama. |
| **G. Viabilidad** | Procesamiento por bloques; mantiene 17 espectros por bloque y realiza varias pasadas de lectura y escritura. | Misma estructura de I/O; añade temporales complejos y comparaciones entre máscaras. | Consume pares base sucesivamente; M1 reúne votos para ordenarlos. No calcula auxiliares con peso cero durante el render, aunque los incluye en el inventario y los valida. |

## 3. Evidencia de flujo y fórmulas

### 3.1. Propio y Fusión: independencia en la base, dependencia en los finales

Los dos ejecutables seleccionan `propio` o `fusion` y delegan en `motor_dual_v2.main`. La dependencia real para separar es `motor_dual_v2.py → motor_dual.py → motor_base.py`. NumPy realiza el DSP y SoundFile la lectura/escritura. `ordered_inputs` exige 17 rutas distintas: Mix, dos grupos Reverb Removal A/B/D, dos grupos Karaoke C/D/E y dos apoyos por rama. El [manifiesto de ejemplo][dual-manifest] usa BS-Roformer y Mel-Band instrumentales para SDV, y PolarFormer y Multichannel vocales para SDI. La validación estructural del manifiesto no certifica el origen acústico. [Código de inventario y ramas, líneas 30–96][dual-branch].

- **SDV base:** para cada Reverb Removal, forma guías instrumentales `B` y `A−D`; los complementos vocales son `X−B` y `X−(A−D)`. Construye máscaras por alternativa y las promedia primero dentro de cada modelo. Luego incorpora los dos instrumentales de apoyo.
- **SDI base:** usa `E` y `C+D`, por separado, como guías vocales y calcula sus complementos respecto a `X`. Promedia por alternativa y modelo e incorpora los dos apoyos vocales.
- **Síntesis:** `X=STFT(Mix)`. El render sintetiza `X·m_v` y `X·m_i`. Esto equivale, dentro de la precisión de análisis/síntesis, a retirar la estimación complementaria de la rama. No resta un WAV de guía intacto, ni fuerza `m_v+m_i=1`. Comparte el Mix, pero ninguna salida base se usa como entrada de la otra. Sobre los WAV escritos calcula `R=Mix−V−I`. [Render y residual, líneas 99–177][dual-render].

`render_finals` usa `s∈{−1,0,+1}` y produce:

~~`ext
V_F             = Mix − I + s·R
I_F             = Mix − V_F − R
I_F_dos_stems   = Mix − V_F
~~~

Salvo redondeo, `V_F≈V+(1+s)·R`, `I_F≈I−(1+s)·R` e `I_F_dos_stems≈I−s·R`. La v2 comprueba sobre los archivos escritos los cierres correspondientes. Cerrar no demuestra pureza del stem: el contenido asignado de más a la voz se puede restar del instrumental sin mejorar la separación. Las variantes con RES son transformaciones algebraicas de la misma corrida. [`render_finals` y `measure_finals`, líneas 180–232][dual-final].

### 3.2. Diferencia efectiva entre las máscaras de Propio y Fusión

- **Propio:** `own_mask` calcula `log(|V|+10⁻¹⁰)−log(|I|+10⁻¹⁰)`, mediana por celda, peso inverso `1/(1+distancia)`, centro ponderado y sigmoide. Suaviza tres bins de frecuencia con coeficientes 0,25/0,50/0,25. Cada alternativa principal usa una sola pareja. En los apoyos se usan dos: la mediana es su punto medio y las distancias son iguales, salvo redondeo. En esta configuración la ponderación no distingue un apoyo atípico. [`own_mask`, líneas 58–69][own-mask].
- **Fusión:** `fusion_mask` combina 50 % de máscara tipo Wiener calculada sobre magnitudes medias, 35 % de consenso por acuerdo y 15 % del módulo acotado de una razón compleja. Con dos modelos el desacuerdo mutuo es igual para ambos, por lo que el componente del 35 % es la media simple de sus máscaras. La razón compleja puede reaccionar a refuerzos y cancelaciones entre guías; el resultado aplicado al Mix sigue siendo real. El número de componentes no constituye evidencia de calidad. [`fusion_mask`, líneas 30–55][fusion-mask].
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bbe7cdbc5c8d49a29548e5f409ab7739b2c881d2379628336dfb9cad4f7e36bc -->

- **Ambos:** 75/25 es el peso principal/apoyo predeterminado, compartido por ramas. Con peso principal 1, los apoyos dejan de contribuir a la salida, pero el código todavía los lee y calcula sus máscaras. [`branch_masks`, líneas 68–96][dual-branch] y [`run`, líneas 133–165][dual-render].

<!-- /coderabbit-ai-generated:v1 -->

### 3.3. Sinfónico: estimador base común y apoyos independientes

El [inventario][sin-inventory] acepta los esquemas 1 y 2; el segundo exige Mix, cuatro pares base (BS-Roformer, Mel-Band, PolarFormer y Sub-Roformer) y una terna por familia auxiliar. `render` calcula una sola máscara vocal `b`: parte de una retirada instrumental `1−b` para producir SDV y de una retirada vocal `b` para producir SDI. Con un apoyo válido actualiza cada retirada por separado y aplica al Mix el complemento de la nueva máscara. Ninguna salida final se usa para obtener la otra, aunque las estimaciones comparten `b`. [`render`, líneas 160–209][sin-render].

- [`M0`][m0] usa la media de razones de magnitud elevadas a 1,8, excluye los votos sin evidencia suficiente y retorna 0,5 si no hay votos.
- [`M1`][m1] pondera log-razones según su distancia a la mediana de votos válidos y excluye vecinos sin evidencia en el suavizado frecuencial. Está emparentado con Propio Dual, pero usa cuatro pares base y reglas de validez distintas.
- [`S/M`][aux]: las dos representaciones de Reverb son `B` y `A−D_R`; las de Karaoke, `E` y `C+D_K`. S combina representaciones complejas antes de convertirlas en máscara y reevalúa la validez de la señal resultante; M combina las máscaras calculadas. Estricta exige las dos representaciones válidas; renormalizada admite una sola. Si no hay apoyo válido se conserva la base de esa celda. La cobertura conserva conteos y porcentajes separados por canal.
- [`measure` y `run`][sin-measure] miden `Mix−SDV−SDI` sobre los WAV exportados. Distinguen SHA-256 del WAV y de sus muestras Float32. No fuerzan que el residual sea cero. Usan un directorio nuevo, nombres pendientes y revalidación de entradas; hay limpieza de las salidas propias si falla el proceso.

## 4. Estéreo, fase, ganancias, bloques e integridad

**No se encontró downmix L+R en las rutas auditadas.** Las FFT y las iFFT preservan el eje de canal, y los estimadores reducen el eje de modelos, no el de canales. La comprobación de retardo de los duales ejecuta correlación sobre un vector mono de L y luego sobre uno de R: son dos mediciones auxiliares independientes. El máximo global de error de cierre de la base también reduce los dos canales a un escalar, pero no sintetiza una señal mono. Compartir la ventana y su denominador de OLA no mezcla los canales. Las máscaras distintas pueden alterar imagen estéreo; no hay medición perceptual de ese efecto. [STFT y OLA dual][dual-dsp] · [STFT y OLA sinfónico][sin-dsp].

**Parámetros.** Las rutas completas comparadas usan 44,1 kHz, FFT 4096, salto 1024, Hann periódica y 32 tramas por bloque: 92,9 ms de ventana, 23,2 ms por salto y 10,77 Hz entre bins. El espaciado no es una garantía de resolución entre tonos. Los lectores rellenan los bordes con ceros y la síntesis arrastra acumuladores de solapamiento entre bloques, divide por la suma de ventanas al cuadrado, verifica cobertura y recorta a la extensión original. Esto evita reiniciar el OLA en cada bloque; no demuestra invariancia bit a bit con otro tamaño de bloque ni ausencia de artefactos. Una ventana centrada requiere contexto temporal; no se midió latencia operativa.

**Fase, retrasos y niveles.** Una máscara real no negativa conserva el ángulo de los coeficientes no nulos del Mix antes de resintetizar. No garantiza la fase de una fuente aislada ni la fase de una STFT recalculada. `A−D`, `C+D`, `Mix−guía` y una media compleja pueden reforzar o cancelar según fase, escala y correspondencia temporal. Incluso el estimador que usa magnitudes puede ser sensible a un cambio de polaridad aplicado antes de formar `Mix−guía`. No se observaron correcciones automáticas de ganancia, polaridad, fase o retardo, ni remuestreo. Pueden existir picos por encima del rango nominal sin recorte en archivos flotantes.

**Contrato de alineación.** En una separación nueva, ambos duales v2 exigen evidencia externa ligada a hashes, offsets L/R declarados en cero, y pueden bloquear si se repite en un canal un retardo indicativo no nulo. La correlación absoluta no certifica polaridad ni un resultado sin retardo certifica alineación. `--corrida-base` comprueba hashes, formato, finitud y correspondencia exacta con el residual cuantizado de la corrida; no vuelve a validar las guías como señales alineadas. Sinfónico valida integridad y geometría de entrada sin ese bloqueo. Su inventario opcional no funciona como certificación. [Diagnóstico y guardas v2][dual-align] · [Reutilización y finalización][dual-reuse] · [CLI sinfónica][sin-cli].

## 5. Compatibilidad conceptual con las Investigaciones 1–6

| Investigación | Reutilización posible | Límite observado |
|---|---|---|
| **1. Promedios y ponderaciones** | Conservar guías por rama, ponderación fija y malla común. S/M ilustra el efecto de agregar antes o después de calcular máscaras. | Un WAV estimado admite un nuevo análisis, pero no recupera los votos ni la máscara original. Diferenciar fusión directa de señales y fusión de máscaras. |
| **2. Consensos robustos** | Propio y M1 ofrecen un punto de contraste basado en distancia a un centro. | No implementan por ello Huber, Tukey, recortes ni medianas geométricas. Debe comprobarse cuántas observaciones utilizables hay por rama, no cuántos archivos o recetas existen. |
| **3. Adaptación y selección** | Ya hay pesos por celda y nociones de validez. | No se implementa el contrato de compuertas contextuales, DES, suavizado temporal de pesos o selección por segmentos. El suavizado triangular observado es frecuencial. |
| **4. Estadística y probabilidad** | Las observaciones por modelo antes de agregarlas serían candidatas estructurales a alimentar diagnósticos estadísticos. | No se implementan ESS, GLS, EM ni covarianzas. La familia de procedencia y los errores comunes importan; el residual no sustituye una referencia de error individual. |
| **5. Fusiones de audio** | Hay STFT simple, mezcla compleja local y síntesis por solapamiento. | La fase de la razón de Fusión no se exporta; S acaba en una máscara real. No existe un banco operativo multirresolución ni fusión directa de ondas configurable por rama. |
| **6. Híbridos** | El render estéreo y parte de la procedencia pueden reutilizarse conceptualmente. | H1 exige sus propios bancos y condiciones internas de reconstrucción; H2, prior estructural y guardas; H3, soporte efectivo de DES y agregación posterior. Ninguno está implementado por estos motores. |

**Procedencia mínima para comparar observaciones:** identidad del Mix (`source_mix_sha256`), `target_scope` homogéneo por rama, familia/modelo/versión, hash de cada estimación, rol, transformaciones previas, geometría estéreo, dominio, rejilla DSP y linaje de complementos y agregaciones. Un hash de archivo verifica identidad; no acredita por sí mismo su alcance acústico ni su vínculo con el Mix. `B` y `A−D_R` de un modelo, `E` y `C+D_K`, las variantes con RES y los componentes de Fusión no deben contarse como modelos independientes. Propio y Fusión comparten las guías: sus resultados son comparables como estimadores, no confirmaciones estadísticamente independientes.

**Diferencia entre contratos:** las Investigaciones 3–5 mantienen referencias a acreditar alineación. [Investigación 6, §6.1][inv6] distingue la entrada de archivos sin certificación externa obligatoria de la integridad interna de H1 (NOLA, ida y vuelta y retardo diferencial entre bancos). La diferencia debe quedar explícita en una futura integración; no se resolvió reescribiendo ninguna investigación. C7 conserva `NOT_EXECUTED`.

## 6. Viabilidad, prioridades y decisión pendiente

Los [requisitos publicados de los duales][dual-req] y del [Sinfónico][sin-req] fijan Python como entorno y NumPy/SoundFile como dependencias de ejecución, con versiones de paquetes comprobadas allí en Ubuntu. SoundFile depende de libsndfile. En Termux Android aarch64 hay que verificar la compatibilidad real de versiones, acceso a almacenamiento, soporte de los formatos y capacidad con archivos largos; la disponibilidad de [NumPy][termux-np] y [libsndfile][termux-sf] como paquetes de Termux no prueba que el conjunto exacto del laboratorio funcione en un dispositivo.

La memoria de cómputo por bloque depende de FFT, tramas, canales, número de espectros activos y temporales. En Fusión el cálculo de diferencias entre máscaras crece cuadráticamente con el número de máscaras por llamada; el flujo inspeccionado le pasa una o dos. CPU, I/O y almacenamiento de resultados aumentan con la duración. Las pasadas de hashes, inventario, correlación, lectura solapada, escritura y medición suman coste; no hay benchmark en esta auditoría. **Memoria pico, tiempos, latencia en Termux, comportamiento ante archivos largos e interrupciones, bleeding, timbre, transitorios y estabilidad espacial: `UNKNOWN — requiere validación experimental`.**

| Prioridad | Hallazgo | Próximo paso propuesto para revisión |
|---|---|---|
| **Alta** | Los tres motores están ausentes de Arena. | Obtener una referencia versionada de los candidatos que se pretenda introducir y verificar identidad antes de trasladar este dictamen. |
| **Alta** | Los SDI de finalización v2 dependen del SDV final; Sinfónico comparte una única máscara base. | Comparar primero las ramas base de Propio/Fusión como estimadores y clasificar la finalización como transformación posterior. Evaluar Sinfónico como control con base común y apoyo independiente por rama. |
| **Alta** | Las variantes algebraicas y los modelos con guías compartidas pueden inflar la cardinalidad aparente. | Preservar identidades, objetivos acústicos y linaje antes de evaluar robustez, covarianzas e híbridos. |
| **Media** | El consenso de dos apoyos no discrimina atípicos por los pesos declarados; la barrera v2 difiere del contrato de H6. | Documentar el comportamiento real y conservar el contraste de estimadores. Separar la discusión de certificación externa de los controles de integridad y reconstrucción interna. |
| **Media** | Los duales hacen varias pasadas y pueden dejar un directorio parcial ante un fallo. | Conservar `ExitStack` y el solapamiento; tomar de Sinfónico los nombres pendientes, la revalidación, las métricas por canal, los hashes de muestras y la limpieza de salidas propias. |

**Recomendación:** si Will y Cris confirman las copias del laboratorio como referencia, empezar por **Propio Dual base** por su separación explícita de guías y máscaras de SDV/SDI. Mantener **Fusión** como control con las mismas entradas, y estudiar los **componentes de integridad y cobertura de Sinfónico** sin fusionar las arquitecturas por defecto. La decisión final requiere comparar con insumos y condiciones equivalentes y verificar después calidad por rama, capacidad operativa y escucha estéreo. No se exige complementariedad ni se usa SNR de reconstrucción como sustituto de separación.

## 7. Registro de inspección y límites

- **Arena:** árbol íntegro del commit fijado; revisión del README raíz, «Estado y continuidad», auditoría y anexo de `HALLAZGO_F`, informe y referencias del harness `HARNESS_F_AB_V3`, más README, `SOURCE_AUDIT.md`, adaptadores e inventarios de `SDV-SDI_FASE_1B_ENTREGA`. Los tres motores y sus dependencias no pudieron localizarse en esa revisión.
- **Laboratorio:** `motor_propio_dual_v2.py`, `motor_fusion_dual_v2.py`, `motor_dual_v2.py`, `motor_dual.py`, `motor_base.py`, `README_v2.md`, `manifiesto_ejemplo.json` y `requirements.txt`; para Sinfónico, `motor_sinfonico.py`, `audio_dsp.py`, `mascaras.py`, `mascara_m1.py`, `auxiliares.py`, `README.md`, `requirements.txt` y la especificación final de medias auxiliares.
- **Investigaciones:** secciones pertinentes de 1–6 de `G-mini_v2` a la revisión indicada.
- **Ejecución:** exclusivamente inspección estática. No se ejecutaron motores, pruebas ni benchmarks, no se descargó ni procesó audio y no se cambió ningún repositorio de referencia. El único cambio autorizado para publicar este trabajo es este informe en el laboratorio.

[arena]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM/tree/e6b4a6471c9314f99cdb2979b77691b826348fc5
[lab]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/tree/ecb42eb543d30ca182d521f792e2ab7f002ebfd1
[inv]: https://github.com/arielwilliam1986-source/G-mini_v2/tree/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones
[inv6]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_6_Consensos_Hibridos.md#L345-L350
[propio]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_propio_dual_v2.py#L1-L6
[fusion]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_fusion_dual_v2.py#L1-L6
[dual-manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/manifiesto_ejemplo.json
[dual-branch]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L30-L96
[dual-render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L99-L177
[dual-final]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L180-L232
[dual-align]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L89-L177
[dual-reuse]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L256-L324
[dual-dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L72-L141
[own-mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L58-L69
[fusion-mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L30-L55
[dual-req]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/v2_evaluaciones/elis/motor/requirements.txt
[sin-head]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/motor_sinfonico.py#L15-L33
[sin-inventory]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/motor_sinfonico.py#L40-L122
[sin-render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/motor_sinfonico.py#L160-L209
[sin-measure]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/motor_sinfonico.py#L212-L309
[sin-cli]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/motor_sinfonico.py#L321-L361
[m0]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/mascaras.py#L4-L37
[m1]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/mascara_m1.py#L10-L49
[aux]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/auxiliares.py#L11-L62
[sin-dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/audio_dsp.py#L25-L94
[sin-req]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/ecb42eb543d30ca182d521f792e2ab7f002ebfd1/experimentos/motor_sinfonico/requirements.txt
[termux-np]: https://github.com/termux/termux-packages/blob/master/packages/python-numpy/build.sh
[termux-sf]: https://github.com/termux/termux-packages/blob/master/packages/libsndfile/build.sh
