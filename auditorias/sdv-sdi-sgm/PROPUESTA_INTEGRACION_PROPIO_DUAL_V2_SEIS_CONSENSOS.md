<!-- coderabbit-ai-generated:v1 -->

# Propio Dual v2: integración mínima con las Investigaciones 1–6

**Para Cris, revisión independiente.** Propuesta estática sobre Propio Dual v2 (2.0.0-experimental), copia versionada del laboratorio en `7b01b3ae3b907138a52339f2e608b41f02ab4169`. Contratos: [Investigaciones 1–6][inv]. La arquitectura provisional es el separador de dos ramas de Propio Dual; el punto de integración está **antes de la agregación histórica y de la finalización con RES**.

## 1. Qué acepta y qué entrega hoy

| Ruta actual | Entradas | Salidas |
|---|---|---|
| Separación nueva | Manifiesto con 17 archivos distintos: Mix, dos ternas Reverb Removal A/B/D, dos ternas Karaoke C/D/E, dos instrumentales de apoyo para SDV y dos vocales de apoyo para SDI. WAV PCM/IEEE Float o FLAC compatible, estéreo 44,1 kHz, no vacíos y con el mismo número de muestras. La CLI exige `--alineacion`, `--out` y receta `--vocal` (peso principal opcional). | En `base/`: `SDV.wav`, `SDI.wav` y `residual.wav`, estéreo WAV IEEE Float32. En el directorio final: `SDV_F.wav`, `SDI_F.wav` y `SDI_F_dos_stems.wav`, estéreo WAV IEEE Float64. Ambas etapas registran `procedencia.json`. |
| Reutilización | Mix exacto, corrida base intacta (tres WAV y procedencia verificada), destino nuevo y receta vocal. No vuelve a separar ni pide el certificado de las guías. | Los tres WAV Float64 de finalización y su procedencia; no regenera la corrida base. |

Fuentes: [`ordered_inputs` y `branch_masks`][dual-branch], [render base][dual-render], [inventario y certificación][inventory], [exportación final][final], [reutilización][reuse] y [CLI][cli].

El motor **sí consume varias guías**, pero sus roles y cantidades son fijos. `branch_masks` agrega primero por alternativa y modelo, y devuelve solo dos máscaras finales. No hay listas variables de estimaciones individuales ni procedencia por voto accesible a los consensos. Rutas de archivo distintas tampoco demuestran independencia estadística. En la v2, ambos SDI finales se derivan del SDV final y, según la receta, del residual; no sirven como nuevas observaciones independientes.

## 2. Cambios obligatorios para conectar los consensos

1. **Usar dos listas variables y separadas.** Adoptar el contrato [Inv. 1 §6.1–6.3][inv1]: un `mix_original`, `inst_estimates` para **SDV** y `voc_estimates` para **SDI**. Seleccionar método y dominio por rama. Seguir validaciones y mínimos del método elegido: número de observaciones admisibles por rama, canal y región donde corresponda. La estructura histórica de 17 archivos puede seguir funcionando sin cambios; no debe imponerse a los nuevos consensos.
2. **Insertar el consenso donde hoy se llama a `branch_masks`.** En [`motor_dual.run`][dual-render], entregar observaciones individuales antes de las medias fijas. `branch_masks` y [`own_mask`][own] quedan como control histórico. Para máscaras, calcular la máscara de retirada de cada observación según el método aprobado; agregar y sintetizar `X·(1−máscara_consensuada)` por rama. Para señales complejas, estimar en su rejilla y restar tras sintetizar, o usar la resta espectral solo donde el contrato contempla equivalencia. Para onda, restar la estimación consensuada directamente por muestras. Reutilizar [`read_span`, `stft` y `OLA`][dsp] en rutas compatibles; no sustituir fórmulas aprobadas por las log-razones actuales.
3. **Mantener las dos salidas del consenso.** Exportar SDV y SDI como WAV estéreo Float32, con longitud y frecuencia del Mix admitido, y un informe de procedencia por rama. Calcular RES solo si se necesita un diagnóstico, después de obtener ambas salidas. No exigir cierre exacto ni pasar las candidatas nuevas por `finalize/render_finals`: haría depender un instrumental de la voz elegida. La receta v2 puede seguir disponible para corridas históricas.
4. **Separar canales de pesos.** Conservar L/R en las muestras y en cada representación, sin media de canales ni extracción de un único stem mono. Respetar la regla de cada método: **Inv. 1 prescribe pesos compartidos entre L/R**, aunque aplica esos pesos a estimaciones y máscaras distintas por canal. Cuando el método calcule pesos locales por canal, conservar también su validez, estado y diagnóstico separados. No reiniciar la memoria temporal solo por cambiar de bloque.

## 3. Procedencia y regla de admisión

Por observación, registrar ID, modelo/familia/versión, ejecución de origen, rol, `target_scope`, `source_mix_sha256` y hash de los datos, representación/rejilla, transformaciones y los ID de sus progenitores. Verificar geometría, finitud, coherencia de alcance por rama e integridad; conservar el método y los parámetros elegidos. Un hash identifica bytes: no prueba origen, calidad ni independencia.

Antes de calcular `K`, excluir RES, complementos `Mix−stem`, finales de v2 y agregaciones que duplicarían a sus propios progenitores. En un conjunto que exige observaciones distintas, contar una sola representación elegible por linaje de estimación y rama: `B` y `A−D` del mismo Reverb Removal, o `E` y `C+D` del mismo Karaoke, pueden compararse o agruparse según el método, pero no contar dos veces. Detectar duplicados por hash además de registrar el linaje: una recodificación o resta cambia los bytes sin crear una fuente nueva. Si el linaje no se puede justificar, registrar el caso y no contarlo como observación independiente. Si tras el filtro falta cardinalidad, aplicar únicamente la respuesta prevista por el método o declarar la configuración no admisible. La diversidad de arquitecturas por sí sola no acredita independencia estadística.

## 4. Bloqueos y orden mínimo

- **Primera conexión:** Inv. 1, una agregación simple por rama sobre observaciones trazables y un dominio documentado, reutilizando la síntesis existente cuando corresponda. Verificar el contrato sin activar automáticamente las otras familias.
- **Para habilitar las demás:** los agregadores y guardas no existen en Propio Dual v2. Inv. 2 requiere soporte y tratamiento robusto; Inv. 3, descriptores y estado temporal; Inv. 4, estadísticas y guardas de su variante; Inv. 5, conversiones y síntesis según la representación; Inv. 6, composición y dominios de su matriz normativa. **H1 no cabe en la STFT única actual**: necesita bancos con NOLA, ida y vuelta y control interno de retardo diferencial. H2/H3 necesitan sus estados y guardas; no equivalen a cambiar un peso.
- **Contrato de admisión:** la exigencia externa de la CLI histórica no puede convertirse en barrera común: [Inv. 6 §6.1][inv6] la excluye y las Investigaciones 3–5 contienen requisitos documentales de acreditación. Respetar el contrato de la ruta seleccionada; si alguno no puede satisfacerse, no anunciarla disponible ni resolverlo modificando investigaciones. No introducir corrección automática.
- **Puede posponerse:** migración del manifiesto histórico, rediseño de la CLI, optimización de FFT/caché, exportación de mapas completos y variantes de redistribución del RES. Los bancos de H1 pueden esperar para la primera conexión, pero son obligatorios antes de habilitar H1.

No se modificaron archivos existentes, motores, fórmulas ni investigaciones. No se ejecutaron motores, pruebas ni audio. **C7: `NOT_EXECUTED`.**

[inv]: https://github.com/arielwilliam1986-source/G-mini_v2/tree/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones
[inv1]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md#L259-L311
[inv6]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/333bff8add659e8e6994752cd15cb0f7c07022e7/public/investigaciones/Investigacion_6_Consensos_Hibridos.md#L345-L350
[dual-branch]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L30-L96
[dual-render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L133-L178
[inventory]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L137-L177
[final]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L180-L194
[reuse]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L256-L325
[cli]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L328-L361
[own]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L58-L69
[dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7b01b3ae3b907138a52339f2e608b41f02ab4169/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L72-L141
