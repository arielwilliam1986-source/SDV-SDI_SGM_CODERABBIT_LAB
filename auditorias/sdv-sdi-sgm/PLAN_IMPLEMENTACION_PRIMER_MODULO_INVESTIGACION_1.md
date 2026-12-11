<!-- coderabbit-ai-generated:v1 -->

# Plan de implementación: primer módulo de consenso de Investigación 1

**Para Cris y Will.** Plan documental sobre [el contrato de referencia][contract] y [la formulación de Investigación 1][inv1]. Alcance: `mask_stft`, `arithmetic` y `projected_real`. Las funciones y pruebas que se nombran abajo son propuestas para una autorización posterior.

## 1. Archivos y responsabilidades

Ubicación de referencia: `experimentos/v2_evaluaciones/elis/motor/` en el laboratorio. Mantener la ruta histórica sin cambios y reutilizar el DSP compartido desde una ruta explícita del mismo motor.

| Capa | Archivo y funciones | Límite |
|---|---|---|
| Contrato, admisión y linaje | Nuevo `consenso_inv1.py`: `load_manifest`, `validate_inputs`, `admit_estimates`. Reutilizar `digest` de `motor_dual.py`. | `ordered_inputs` obliga a 17 archivos y `verify_alignment` exige evidencia histórica; ninguno valida esta ruta nueva. |
| Infraestructura STFT/OLA | [`motor_base.py`][dsp]: `stft` y `OLA`, más la planificación de tramas de [`motor_dual.run`][render]. | `read_span` contiene un límite histórico de amplitud >1000. Reutilizar su lógica de lectura, ceros y finitud mediante un lector acotado a esta ruta que no herede ese límite. `OLA` usa la misma ventana en análisis/síntesis y necesita un escritor inyectado; no generalizarlo. |
| Estimación y reconstrucción | `consenso_inv1.py`: `projected_real`, `mean_removal_masks`, `render_consensus`. | No llamar a `own_mask` ni a `branch_masks`: no producen los votos proyectados. La nueva ruta usa dos instancias de `OLA`. |
| Procedencia y exportación | `consenso_inv1.py`: `verify_export`, `write_report`; lanzar desde una entrada explícita de consenso en `motor_dual_v2.main`, únicamente cuando se autorice implementarla. | Mantener las opciones y el comportamiento históricos. No invocar `finalize`, `render_finals` ni `measure_and_residual` desde el consenso. |
| Pruebas | Nuevo `test_consenso_inv1.py`: `unittest`, objetos temporales y fixtures controlados; sin dependencias nuevas. | Diseños de pruebas en §5; ninguna escrita ni ejecutada. |

## 2. Contratos y formatos del primer módulo

- **Manifiesto:** respetar los objetos y tipos del [contrato de estimaciones][contract]. `mix_original` identifica un WAV; `inst_estimates` y `voc_estimates` son listas de observaciones de retirada instrumental y vocal. Cada lista conserva el orden del manifiesto. Ambas ramas requieren `K≥2` votos admisibles en este piloto. `branch_sdv` y `branch_sdi` declaran explícitamente el mismo modo aritmético proyectado; no se aceptan pesos manuales, otro dominio ni transformaciones solicitadas.
- **Admisión:** cotejar cabeceras reales, SHA-256 y `source_mix_sha256`, finitud, silencio digital completo inesperado, estéreo L/R, frecuencia y longitud idénticas, alcance compatible con el rol y procedencia identificable. No atribuir alineación a la coincidencia de cabeceras ni imponer un certificado de la ruta histórica. Resolver progenitores sin ciclos. Si se presenta como voto una raíz duplicada/recodificada, un hash duplicado, un residuo, un complemento algebraico o un final v2, identificarlo con motivo y rechazar la lista conflictiva; el solicitante debe corregirla. No elegir un voto en silencio, inflar `K` o devolver una salida válida si una rama incumple. Diferentes nombres de modelo no prueban independencia estadística.
- **Mix:** piloto acotado a **WAV IEEE Float32 de 44.100 Hz**, dos canales, `N>0`. La frecuencia elegida conserva la referencia histórica para el piloto; no cambia el contrato documental de comparación con la frecuencia del Mix. **Estimaciones:** onda WAV IEEE Float32, PCM_16 o PCM_24 con igual frecuencia, longitud y canales. Los formatos distintos de WAV y los tensores externos quedan fuera de este primer lote; no declarar soporte hasta autorizarlo. No convertir el Mix para hacerlo admisible.
- **Tipos internos:** decodificar a Float64, con la escala nativa de decodificación PCM de SoundFile; esto representa las muestras PCM en unidades digitales, sin estimar ni aplicar una ganancia al archivo. Para PCM16/24 el escalado binario y sus muestras discretas caben exactamente en Float64. FFT en Complex128; máscaras y OLA en Float64. Registrar contenedor, subtipo, bits y hash reales de cada entrada, los tipos de cálculo y la versión del lector. No crear archivos de audio intermedios.
- **Exportación:** `SDV.wav` y `SDI.wav` en WAV IEEE Float32, el mismo subtipo del Mix admitido, con dos canales y exactamente `N` muestras por canal. Una sola conversión al subtipo de salida; rechazar valores no finitos o fuera del rango representable y no recortar a ±1. Sin dither, normalización, cambios de ganancia, limitación ni remuestreo. Los Mix PCM16/24 contemplados por Inv. 1 quedan fuera del piloto hasta definir su exportación entera; no alterar el contrato ni la base Float32 o los finales Float64 de v2.
- **Procedencia:** `report.json` con SHA-256 del Mix/manifiesto/configuración y de los WAV escritos; versión del motor y dependencias; parámetros DSP y pesos por rama; IDs/raíces, registros excluidos y motivos; formato/subtipo/bits observados; resultados de cobertura e identidad por canal; residual y correlación L/R diagnósticos. Para métricas indefinidas, razón y valor nulo. Revalidar hashes de entrada antes de confirmar ambos WAV y el informe en destino nuevo. No exportar RES como voto ni exigir cierre exacto.

## 3. Operaciones y precisión propuesta

Para cada rama `b` y canal `c` (L o R) calcular `X_c = STFT(Mix_c)`. De la lista de esa rama obtener `S[k,c] = STFT(estimación[k,c])` con idéntica rejilla y escala. Se extrae **una máscara de retirada por observación** según [Inv. 1 §2.2][proj]:

~~`ext
M[k,c] = clip(Re(S[k,c] · conj(X_c)) / (|X_c|² + epsilon), 0, 1)
W[b,k] = 1/K_b
M_b[c] = Σ_k W[b,k] · M[k,c]
SDV_c  = iSTFT(X_c · (1 − M_instrumental[c]))
SDI_c  = iSTFT(X_c · (1 − M_vocal[c]))
~~~

Usar la misma lista y el mismo escalar `1/K_b` para ambos canales en una rama, sin renormalización local ni suavizado añadido. Las máscaras L/R pueden diferir; las señales y las salidas nunca cruzan canales ni ramas. Agregar en orden del manifiesto, después de acotar cada voto. No confundir esta media con promediar las señales antes de proyectarlas. `own_mask` calcula razones de magnitudes de pares y suaviza frecuencias; no se usa.

**Epsilon para el piloto:** proponer `2⁻⁵²` en unidades de potencia espectral para la FFT directa con escala de NumPy sin normalización en análisis. Es un valor inicial fijo para reproducir el diseño, no calibrado acústicamente; registrar su valor y no reutilizarlo sin revisar la escala si cambia el análisis. Si `X_c=0`, numerador cero y denominador positivo: máscara y coeficiente de salida cero. Si la energía es baja pero no nula, aplicar la fórmula sin añadir pisos, umbrales o votos omitidos; cualquier resultado intermedio no finito es un fallo, no silencio. La proyección acotada no conserva toda la cuadratura de una fuente: es una propiedad del método, no un defecto de OLA.

## 4. STFT, OLA y comprobación de identidad

| Elemento | Lo que implementa la base | Decisión y verificación del piloto |
|---|---|---|
| FFT, salto y ventana | [`motor_dual.run`][render]: FFT 4096 por defecto; `H=FFT/4`; Hann periódica `w[j]=0,5−0,5cos(2πj/FFT)`. Bloques de 32 tramas por defecto. | Fijar FFT 4096, H=1024, misma Hann en análisis/síntesis y 32 tramas por bloque; otro tamaño solo para contrastar fronteras en pruebas. |
| Primer y último frame | Trama `k` centrada en `kH`. Empieza en `kH−2048`, con ceros fuera de `[0,N)`. Total `T=floor((N−1+2048)/H)+1`, inclusive `k=0…T−1`. | Conservar la misma grilla para Mix y estimaciones. El último centro puede quedar fuera del archivo y contribuir por solapamiento. No truncar una entrada para hacerla coincidir. |
| OLA y longitud | Análisis por `w`, iFFT ponderada otra vez por `w`; divide por `D[n]=Σ_k w[n−kH+2048]²` en el soporte real y controla `D[n]>10⁻¹²`. Arrastra acumuladores entre bloques, vacía la cola y verifica `N` muestras. | Verificar cobertura completa, ausencia de duplicación de tramas y recorte exacto del padding, incluidos extremos y cambios de bloque. |

**Demostración estática de NOLA para el piloto.** Para toda muestra real `n∈[0,N−1]` existe la trama `k=floor(n/H)` dentro del rango anterior. Su índice de ventana está entre 2048 y 3071, donde `w≥0,5`. Por esa sola trama, `D[n]≥0,25` en aritmética exacta. En el interior con cuatro traslaciones completas, la suma de cuadrados es `3/2`; en el borde no se presupone constancia. Esta síntesis ponderada divide por el denominador efectivo: con espectros sin modificar la contribución de cada trama es `x[n]·w²` y su suma dividida por `D[n]` recupera `x[n]` algebraicamente. Esto demuestra cobertura e identidad **para la formulación**, no el error flotante real ni la consistencia de un espectro enmascarado.

**Umbral de aceptación propuesto**, antes de escribir WAV y por canal: `max|x_reconstruida−x| ≤ 10⁻¹²·max(1,max|x|)` en los fixtures de identidad; registrar además RMS y mínimo de `D[n]`. El valor no se presenta como medido ni como umbral perceptual. En exportación verificar codificación y que las muestras releídas coincidan con la representación Float32 de las muestras entregadas al escritor, para distinguir error STFT de redondeo de salida.

## 5. Pruebas futuras y criterios

**Todas están `NOT_EXECUTED`.** La columna PASS describe una condición futura, no un resultado. Las pruebas DSP usarán números controlados, sin fuentes musicales. Las de formato usarán fixtures sintéticos solo cuando se autorice su creación.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:704cdd357bfadcca2b3b789b20953d006da1b907f6134b915d03a26704b237ea -->

| Nº / objetivo | Entrada controlada | Resultado esperado y condición PASS | Condición FAIL |
|---|---|---|---|
| 1. Formato | Mix WAV FLOAT; estimaciones WAV FLOAT/PCM16/PCM24; casos gemelos con subtipo falso o contenedor fuera del piloto. | Los admitidos se identifican por cabecera; las salidas son WAV FLOAT; informes conservan subtipo/bits reales. Las cabeceras falsas o fuera de alcance se rechazan. | Se admite por extensión, se declara otro subtipo o se convierte un archivo no admitido. |
| 2. Incompatibilidad | Casos separados: mono, tres canales, otra frecuencia, `N±1`, NaN/Inf, silencio digital inesperado y hash cambiado. | Motivo específico por caso y ninguna salida válida ante manifiesto que incumple. | Se procesa una entrada inválida, se ajusta su geometría o se deja una salida presentada como válida. |
| 3. Duplicados y derivados | Misma copia con otra ruta; mismo linaje con otro hash; RES, complemento y salida v2. | Todos identificados y fuera de `K`; propuesta con duplicados requiere resolverla, sin reponderación silenciosa. | Un hash nuevo o un nuevo nombre aumenta el recuento de esa raíz o de un derivado. |
| 4. Linaje y procedencia | Dos raíces documentadas; variante con progenitor ausente/ciclo, Mix ajeno o hash distinto. | Reporte admisible liga IDs, roles, raíces, hash y configuración; las variantes inválidas dejan motivo y ninguna salida válida. | Linaje sin resolver acreditado, vínculo incorrecto o parámetros/hash omitidos. |
| 5. Estéreo y ramas | L y R asimétricos; modificar solo una guía instrumental en L y conservar el resto. | Cambia SDV en L en un fixture con efecto no nulo; SDV en R y ambos canales de SDI quedan bit a bit iguales en entorno fijo. | Se mezcla L con R, se cambia SDI por una guía instrumental o no se observa el efecto previsto en L. |
| 6. Pesos compartidos | Tres observaciones con máscaras L/R distintas; configuración manual alternativa. | Mismo vector implícito `(1/3,1/3,1/3)` en ambos canales; suma unitaria dentro de redondeo y configuración manual rechazada. | Pesos por canal, descarte por celda que modifica `K` o aceptación de pesos manuales. |
| 7. Proyección y epsilon | Coeficientes analíticos: `X=1` con `S=0,5; −1; i; 2`; `X=0`; y `X²=epsilon con X real, S=X`. | Respectivamente `0,5/(1+epsilon), 0, 0, 1, 0, 1/2` dentro de `10⁻¹⁴` absoluto; todos finitos en `[0,1]`. | Resultado fuera de tolerancia, no finito o dependiente de la máscara histórica. |
| 8. Media y orientación | `X=1`, dos proyecciones crudas instrumentales −1 y 2 antes de acotar, y dos vocales con `S=0` para la prueba matemática aislada. | Acotar primero produce retirada 0,5 en instrumental y 0 en vocal; coeficientes conservados 0,5 en SDV y 1 en SDI. La media se verifica también con datos asimétricos por canal. | Se agrega antes de acotar, se usa la lista contraria o se fuerza complementariedad. |
| 9. Identidad STFT/OLA | Máscara cero; impulsos y señales finitas asimétricas controladas. | `D[n]>10⁻¹²` para toda muestra real, `N` exacto y error máximo por canal dentro del umbral de §4. | Denominador insuficiente, no finitud, longitud distinta o error superior al umbral. |
| 10. Bordes y longitud | `N=1, 1023, 1024, 1025, 4097 y 32769`; primer y último impulso, frontera de 32 tramas; bloques de prueba 1 y 32. | El padding no sale al WAV, no falta ni se duplica ninguna muestra y ambos tamaños cumplen identidad y concuerdan dentro del umbral de §4 en el fixture. | Fallo en un extremo/frontera, diferencia excesiva o longitud variable por tamaño del bloque. |
| 11. Reproducibilidad | Repeticiones con mismos bytes, manifiesto, orden, bloque y versiones, en destinos nuevos. | Muestras Float32 y sus huellas coinciden; configuración/linaje coinciden. Tiempos y rutas de salida del informe pueden diferir. | Diferencia de muestras en el mismo entorno o procedencia inconsistente. No se exige identidad entre plataformas o tamaños de bloque. |

<!-- /coderabbit-ai-generated:v1 -->

## 6. Orden de implementación y bloqueos

1. **Admisión y procedencia:** definir lista admitida sin derivados, identidad de Mix y subtipos. Autorizar desarrollo solo para los formatos piloto. Cerrar pruebas 1–4 antes de DSP.
2. **Primitivas matemáticas:** implementar proyección y media; comprobar pruebas 5–8 con matrices controladas antes de integrar archivo o finalización.
3. **Síntesis:** conectar STFT/OLA y verificar cobertura, longitud y tolerancia (9–10). Si falla, aislar planificación de tramas o arrastre; no corregir señales ni ampliar alcance.
4. **Salida y reproducibilidad:** exportar solo las dos ramas, revalidar y registrar procedencia; comprobar 11 y que la ruta histórica sigue intacta. Todo requiere autorización de ejecución.

**Decisiones para autorizar:** aceptar el perfil piloto WAV Float32 de 44,1 kHz para Mix/salidas, `epsilon=2⁻⁵²` en la escala fijada y la tolerancia de identidad de §4. La exportación PCM entera, los demás formatos y dominios y las Investigaciones 2–6 esperan. El mayor riesgo físico del primer módulo es proyectar estimaciones con fase o referencia temporal no comparable; ni el hash ni el roundtrip interno certifican esa correspondencia o calidad perceptual.

Solo se publica este informe. No se modificó código, no se crearon funciones y no se ejecutaron motores ni pruebas. No se descargó, generó ni procesó audio. **C7: `NOT_EXECUTED`.**

[contract]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/auditorias/sdv-sdi-sgm/CONTRATO_INTEGRACION_Y_PRIMER_MODULO_INVESTIGACION_1.md
[inv1]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md#L259-L317
[proj]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md#L93-L99
[dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L72-L141
[render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L133-L177
