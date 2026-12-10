<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — corrección puntual de CR6-03

**Estado:** propuesta para auditoría técnica. Investigación 6 sigue en investigación, sin aprobación documental, implementación, ejecución ni evaluación auditiva.

**Preimagen:** versión de Investigación 6 reconstruida desde `9af8b65773985fa6f3b6bec397250a28e540f57b`, con Bloque A, cierre H6-08 y [Bloque B en `8c232fd`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/8c232fd6d324654174f6a4a6b4bd386cde4baeca) aplicados en ese orden. El [diff incremental](./correccion_puntual_cr6_03.diff) incluye el texto anterior y el nuevo completos. Los números de línea corresponden a esa preimagen.

## Semántica de `max_cov_cond`

**Ubicación:** §3.2, línea 200, y §6.2, línea 310.

[Investigación 4 §§6.2–6.4](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L384-L415) define `max_cov_cond` como umbral de condición. Su regla operativa no vuelve a nombrar la matriz; la trazabilidad identifica explícitamente la condición de Ω regularizada. Por separado, la fórmula de [Inv. 4 Mod. 1B](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L215-L218) usa R regularizada en el QP.

**Antes:** se aplicaba el límite a R regularizada sin explicar el cambio de matriz respecto del control documentado en Investigación 4. **Ahora:** H2 declara que reutiliza la clave como especialización operativa para la condición en norma 2 de la matriz que entra en su QP, R regularizada. No se añade un segundo límite sobre Ω regularizada ni se inventa un umbral.

El objetivo del QP coincide cuando matriz y parámetros coinciden. La admisión de ventanas y el retorno al prior no son necesariamente equivalentes: una matriz diagonal positiva con escalas desiguales normaliza a la identidad, aunque el número de condición de la matriz original pueda ser alto. La equivalencia operativa requiere que las guardas de ambas rutas den la misma decisión, además de las condiciones de reducción ya acordadas.

## Propagación de fallos y desactivaciones

**Ubicación:** §3.2, líneas 204, 206 y 209.

**Antes:** la fórmula delegaba el retorno al indicador de fallo, sin exigir como condición positiva que el ESS y el QP hubieran resultado válidos para calcular el coeficiente. **Ahora:** solo se evalúa la expresión del coeficiente si pasaron las guardas, el ESS es finito, válido e inferior al umbral alto, y el QP convergió con pesos finitos y admisibles. Todo camino restante asigna coeficiente cero y retorna directamente al prior local, sin evaluar una razón con ESS inválido ni reutilizar pesos estructurales o descuentos anteriores.

| Situación | Diagnóstico | Resultado local |
| --- | --- | --- |
| Regularización o normalización inválida | Fallo estadístico: `invalid_correlation_input` | Desactivar y usar el prior |
| R regularizada no supera sus controles | Fallo estadístico: `r_reg_condition_failed` | Desactivar y usar el prior |
| ESS inválido o no finito | Fallo estadístico: `invalid_ess` | Desactivar y usar el prior; ESS `null` |
| QP falla, no converge o da pesos inválidos | Fallo de optimización: `qp_failed` | Descartar pesos, desactivar y usar el prior |
| Guardas previas satisfechas y ESS en el umbral alto o por encima | `ess_at_or_above_high`; QP omitido sin fallo | Desactivar y usar el prior |
| Discrepancia nula | `zero_discrepancy_consensus`; convención ESS de H6-08 intacta | Desactivar y usar el prior, sin diagnosticar fallo de optimización |

Se mantiene el orden de guardas del Bloque B y el estado del suavizador de CR6-01. La ausencia de una ejecución del QP tras una guarda fallida conserva el motivo original; un QP omitido por ESS alto tampoco se etiqueta como fallido.

## Alcance y verificación

El parche sustituye cinco líneas en el documento reconstruido. Verifiqué en una copia temporal que se aplica y que su reversión recupera exactamente la preimagen. Los únicos archivos añadidos al laboratorio son este informe y `correccion_puntual_cr6_03.diff`. No se modificó G-mini_v2, H6-08, los otros hallazgos ni las Investigaciones 1–5. No se implementó código ni se ejecutaron motores o audio.
