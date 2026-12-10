<!-- coderabbit-ai-generated:v1 -->

# Cierre de H6-08 — suficiencia de observaciones en H2

**Estado:** propuesta documental para auditoría técnica independiente. Investigación 6 sigue **en investigación**, sin aprobación documental, implementación, ejecución ni evaluación auditiva.

## Resultado de la revisión

La [Investigación 4, §3.2, líneas 165–186](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L165-L186) define el conteo de puntos tiempo-frecuencia de una ventana, la condición de energía y la guarda para normalizar la matriz. El conteo de puntos disponibles no determina cuántas observaciones válidas hacen fiable la estimación. El mínimo de entradas de [§6.1, líneas 378–382](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L378-L382) se refiere a modelos. Las [§§6.2–6.3, líneas 384–409](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L384-L409) configuran la duración de la ventana y las salvaguardas numéricas, sin definir un criterio operativo de suficiencia aplicable a H2. Por tanto, la suficiencia sigue pendiente de especificación. No se introduce un mínimo arbitrario ni se presenta un umbral como validado.

## Cambio exacto

**Ubicación:** `public/investigaciones/Investigacion_6_Consensos_Hibridos.md`, §3.2 → H2 → Etapa 1, línea 199 tras aplicar la [propuesta del Bloque A](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/08e11d4389d5ace7bcb31dfd2320e02776a6970f) sobre la base `9af8b65773985fa6f3b6bec397250a28e540f57b`.

| Punto | Texto anterior | Texto nuevo |
| --- | --- | --- |
| Comprobación previa | «se comprueban muestras suficientes y finitud de los datos y de» | «se comprueba la finitud de los datos y de» |
| Motivo de no evaluabilidad | «Con estadísticas no evaluables se registra» | «Si no hay observaciones válidas suficientes para estimar de forma fiable las estadísticas requeridas en esa ventana o si los datos o la matriz no son finitos, se registra» |
| Criterio operativo | Sin aclaración | «La Investigación 4 (§§3.2 y 6.2–6.3) define el número de puntos de la ventana, pero no un criterio operativo de suficiencia de observaciones válidas para este cálculo. Ese criterio queda pendiente de especificación; no se fija un mínimo ni se presupone un umbral validado.» |
| Número de estados | «En los tres estados» | «En todos estos estados» |

El [diff exacto](./cierre_h6_08.diff) es incremental: la preimagen es el documento con el parche del Bloque A aplicado, no el original de `main`. Registra el párrafo completo antes y después.

Los cuatro diagnósticos siguen separados: `zero_discrepancy_consensus`, `near_zero_discrepancy`, `degenerate_marginal_variance` y `statistics_not_evaluable`. El retorno conservador `alpha_red=0` es una decisión operativa común y no equipara las causas estadísticas.

## Alcance y verificación

En una copia temporal comprobé que el parche se aplica y que al revertirlo se recupera exactamente el documento con el Bloque A. El diff cambia una sola línea de ese documento. No se alteró ningún apartado fuera de H6-08, ningún otro hallazgo, fórmula ni parámetro, ni las Investigaciones 1–5. El documento principal de G-mini_v2 quedó intacto y solo se publican el informe y el diff en el laboratorio. No se implementó código ni se ejecutaron motores o pruebas de audio.
