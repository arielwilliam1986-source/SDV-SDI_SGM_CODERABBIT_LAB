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
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a431e4c099fe48eadf496a360364b6e1c6700e134477e2bdbed9e35d4c7c50b3 -->

- **Admisión:** cotejar cabeceras reales, SHA-256 y `source_mix_sha256`, finitud, silencio digital completo inesperado, estéreo L/R, frecuencia y longitud idénticas, alcance compatible con el rol y procedencia identificable. Aplicar también el estado de correspondencia temporal definido abajo; verificar frecuencia y número de muestras son controles separados de esta acreditación. Resolver progenitores sin ciclos. Si se presenta como voto una raíz duplicada/recodificada, un hash duplicado, un residuo, un complemento algebraico o un final v2, identificarlo con motivo y rechazar la lista conflictiva; el solicitante debe corregirla. No elegir un voto en silencio, inflar `K` o devolver una salida válida si una rama incumple. Diferentes nombres de modelo no prueban independencia estadística.
- **Mix:** piloto acotado a **WAV estéreo PCM Float32 (IEEE Float, subtipo `FLOAT`) de 44.100 Hz**, `N>0`. La frecuencia elegida conserva la referencia histórica para el piloto; no cambia el contrato documental de comparación con la frecuencia del Mix. **Estimaciones:** onda **WAV estéreo PCM Float32 (`FLOAT`), PCM24 (`PCM_24`) o PCM16 (`PCM_16`)**, con frecuencia y longitud coincidentes con el Mix, dos canales L/R y estado temporal `VERIFIED`. Este perfil inicial no cubre todos los formatos que contempla Investigación 1. Los formatos distintos de WAV y los tensores externos quedan fuera de este primer lote; no declarar soporte hasta autorizarlo. No convertir el Mix para hacerlo admisible.
- **Cálculo interno Float64:** decodificar a Float64, con la escala nativa de decodificación PCM de SoundFile; esto representa las muestras PCM en unidades digitales, sin estimar ni aplicar una ganancia al archivo. Para PCM16/24 el escalado binario y sus muestras discretas caben exactamente en Float64. FFT en Complex128; máscaras y OLA en Float64. Registrar contenedor, subtipo, bits y hash reales de cada entrada, los tipos de cálculo y la versión del lector. No crear archivos de audio intermedios.
- **Exportación:** `SDV.wav` y `SDI.wav` en WAV estéreo PCM Float32 (IEEE Float, subtipo `FLOAT`), el mismo subtipo del Mix admitido, con dos canales y exactamente `N` muestras por canal. Una sola conversión al subtipo de salida; rechazar valores no finitos o fuera del rango representable y no recortar a ±1. Sin dither, normalización, cambios de ganancia, limitación ni remuestreo. Los Mix PCM16/24 contemplados por Inv. 1 quedan fuera del piloto hasta definir su exportación entera; no alterar el contrato ni la base Float32 o los finales Float64 de v2.
- **Procedencia:** `report.json` con SHA-256 del Mix/manifiesto/configuración y de los WAV escritos; versión del motor y dependencias; parámetros DSP y pesos por rama; IDs/raíces, registros excluidos y motivos; estado de correspondencia temporal y referencia de la evidencia por estimación; formato/subtipo/bits observados; resultados de cobertura e identidad por canal; residual y correlación L/R diagnósticos. Para métricas indefinidas, razón y valor nulo. Revalidar hashes de entrada antes de confirmar ambos WAV y el informe en destino nuevo. No exportar RES como voto ni exigir cierre exacto.

### Correspondencia temporal de las estimaciones

La frecuencia coincidente indica igual escala temporal y el mismo número de muestras indica igual extensión. Ninguna condición demuestra que la muestra `n` de la estimación corresponda a la muestra `n` del Mix Original. El hash identifica el archivo de origen; por sí solo tampoco demuestra esa correspondencia.

| Estado | Evidencia y decisión en el piloto |
|---|---|
| `VERIFIED` | La procedencia verificable demuestra la correspondencia del eje de muestras para el Mix y la estimación exactos. La entrada puede admitirse si supera los demás controles. |
| `UNKNOWN` | No hay evidencia verificable, es insuficiente o no se puede vincular a esos archivos. Rechazar, aunque coincidan SR y longitud. |
| `INCOMPATIBLE` | Hay una discrepancia de correspondencia o una transformación temporal conocida que la invalida. Rechazar, aunque coincidan SR y longitud. |

Registrar por estimación el estado, la referencia a la procedencia o evidencia, los SHA-256 del Mix y de la estimación a los que corresponde, y la conclusión o causa. Una etiqueta declarada sin evidencia resoluble no basta para `VERIFIED`. Puede acreditarse mediante registros de generación o exportación que demuestren el índice de muestras común, u otra evidencia verificable admitida por el proyecto; no se exige herramienta, algoritmo ni certificado histórico concreto. No desplazar, remuestrear, estirar en el tiempo ni corregir fase o polaridad. Este control de admisión pertenece al perfil inicial descrito aquí.

<!-- /coderabbit-ai-generated:v1 -->

## 3. Operaciones y precisión propuesta

Para cada rama `b` y canal `c` (L o R) calcular `X_c = STFT(Mix_c)`. De la lista de esa rama obtener `S[k,c] = STFT(estimación[k,c])` con idéntica rejilla y escala. Se extrae **una máscara de retirada por observación** según [Inv. 1 §2.2][proj]:

```text
M[k,c] = clip(Re(S[k,c] · conj(X_c)) / (|X_c|² + epsilon), 0, 1)
W[b,k] = 1/K_b
M_b[c] = Σ_k W[b,k] · M[k,c]
SDV_c  = iSTFT(X_c · (1 − M_instrumental[c]))
SDI_c  = iSTFT(X_c · (1 − M_vocal[c]))
```

Usar la misma lista y el mismo escalar `1/K_b` para ambos canales en una rama, sin renormalización local ni suavizado añadido. Las máscaras L/R pueden diferir; las señales y las salidas nunca cruzan canales ni ramas. Agregar en orden del manifiesto, después de acotar cada voto. No confundir esta media con promediar las señales antes de proyectarlas. `own_mask` calcula razones de magnitudes de pares y suaviza frecuencias; no se usa.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:91771aaa601a73fd6ad7ac87a06bb0fd264fef8b2f7f40e4bc8184e8d8089c0e -->

**Epsilon para el piloto — candidato pendiente de validación numérica.** `2⁻⁵²` es la separación entre 1 y el siguiente número representable en Float64 (epsilon de máquina **relativo a 1**); esa coincidencia no justifica por sí sola un piso absoluto para cualquier STFT ni un umbral acústico. Aquí se estudia como un sumando positivo en unidades de magnitud espectral al cuadrado, con Hann periódica y FFT directa de NumPy sin normalización en el análisis. Si los coeficientes del Mix y de la estimación se reescalasen por un factor común `a`, los términos cuadráticos se reescalarían por `a²`; conservar el mismo epsilon cambiaría la fórmula efectiva. Registrar valor y escala.

Cuando `E = |X_c|²` es mucho mayor que epsilon, su efecto sobre el denominador es pequeño; cuando es comparable o menor, el sumando domina progresivamente y amortigua la proyección no acotada respecto de dividir por `E` (para `E>0`, el factor es `E/(E+epsilon)`). En `X_c=0`, numerador y máscara son cero y el coeficiente sintetizado también es cero. No tomar bins como inválidos ni cambiar votos por un umbral de silencio; tampoco importar el piso de `own_mask`. Un intermedio no finito sigue siendo un fallo. Se conserva la fórmula aprobada y su límite: la proyección acotada no conserva toda la cuadratura.

Antes de aceptar el módulo, comprobar con coeficientes controlados energía cero, menor, comparable y mayor que el candidato, signos y fases de referencia, finitud y acuerdo con la fórmula (prueba 7). Si el candidato no resulta defendible en esta escala, mantener el parámetro pendiente en vez de declararlo validado o cambiar la fórmula.

<!-- /coderabbit-ai-generated:v1 -->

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

<!-- coderabbit-ai-generated-section:v1:a78b1e79fc5e899eff1328f0acb339843984d57fa9557d4606d84542a24bfef4 -->

| Nº / objetivo | Entrada controlada | Resultado esperado y condición PASS | Condición FAIL |
|---|---|---|---|
| 1. Formato | Mix WAV FLOAT; estimaciones WAV FLOAT/PCM16/PCM24; casos gemelos con subtipo falso o contenedor fuera del piloto. | Los admitidos se identifican por cabecera; las salidas son WAV FLOAT; informes conservan subtipo/bits reales. Las cabeceras falsas o fuera de alcance se rechazan. | Se admite por extensión, se declara otro subtipo o se convierte un archivo no admitido. |
| 2. Incompatibilidad | Casos separados: mono, tres canales, otra frecuencia, `N±1`, NaN/Inf, silencio digital inesperado y hash cambiado; SR y longitud iguales con estados `UNKNOWN` o `INCOMPATIBLE`. | Motivo específico por caso; se rechazan `UNKNOWN` e `INCOMPATIBLE` aun con cabecera coincidente y no se produce una salida válida. | Se procesa una entrada inválida, se ajusta su geometría o se deja una salida presentada como válida. |
| 3. Duplicados y derivados | Misma copia con otra ruta; mismo linaje con otro hash; RES, complemento y salida v2. | Todos identificados y fuera de `K`; propuesta con duplicados requiere resolverla, sin reponderación silenciosa. | Un hash nuevo o un nuevo nombre aumenta el recuento de esa raíz o de un derivado. |
| 4. Linaje y procedencia | Dos raíces documentadas con evidencia `VERIFIED`; variantes con progenitor ausente/ciclo, Mix ajeno, hash distinto o evidencia temporal no vinculada. | Reporte admisible liga IDs, roles, raíces, hash, estado temporal, evidencia y configuración; las variantes inválidas dejan motivo y ninguna salida válida. | Linaje sin resolver acreditado, vínculo incorrecto o parámetros/hash omitidos. |
| 5. Estéreo y ramas | L y R asimétricos; modificar solo una guía instrumental en L y conservar el resto. | Cambia SDV en L en un fixture con efecto no nulo; SDV en R y ambos canales de SDI quedan bit a bit iguales en entorno fijo. | Se mezcla L con R, se cambia SDI por una guía instrumental o no se observa el efecto previsto en L. |
| 6. Pesos compartidos | Tres observaciones con máscaras L/R distintas; configuración manual alternativa. | Mismo vector implícito `(1/3,1/3,1/3)` en ambos canales; suma unitaria dentro de redondeo y configuración manual rechazada. | Pesos por canal, descarte por celda que modifica `K` o aceptación de pesos manuales. |
| 7. Proyección y epsilon | Coeficientes analíticos: `X=1` con `S=0,5; −1; i; 2`; `X=0`; y `S=X` con energía `E=q·epsilon` para `q=1/16, 1, 16`. | Respectivamente `0,5/(1+epsilon), 0, 0, 1, 0`; en el barrido de energía, `q/(q+1)` (`1/17, 1/2, 16/17`), dentro de `10⁻¹⁴` absoluto; todos finitos en `[0,1]`. | Resultado fuera de tolerancia, no finito o dependiente de la máscara histórica. |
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

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:fcd7e2e13a4c0ad5c7f7dad7aed1aa56f5628e2f890cfb6d6eb0f8b258135eb5 -->

**Decisiones para autorizar:** aceptar el perfil piloto WAV Float32 a 44,1 kHz para Mix/salidas, el requisito temporal `VERIFIED` y la tolerancia de identidad de §4. `2⁻⁵²` queda como candidato de epsilon pendiente de validación numérica en la escala indicada. La exportación PCM entera, los demás formatos y dominios y las Investigaciones 2–6 esperan. El mayor riesgo físico del primer módulo es proyectar estimaciones con fase o referencia temporal no comparable; ni el hash ni el roundtrip interno certifican esa correspondencia o calidad perceptual.

<!-- /coderabbit-ai-generated:v1 -->

Solo se publica este informe. No se modificó código, no se crearon funciones y no se ejecutaron motores ni pruebas. No se descargó, generó ni procesó audio. **C7: `NOT_EXECUTED`.**

[contract]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/auditorias/sdv-sdi-sgm/CONTRATO_INTEGRACION_Y_PRIMER_MODULO_INVESTIGACION_1.md
[inv1]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md#L259-L317
[proj]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md#L93-L99
[dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L72-L141
[render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9af9d8b435bc24d85192cc3eee02a2e3d872f959/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L133-L177
