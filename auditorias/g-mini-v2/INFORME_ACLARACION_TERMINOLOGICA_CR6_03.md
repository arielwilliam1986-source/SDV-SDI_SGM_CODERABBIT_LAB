<!-- coderabbit-ai-generated:v1 -->

# CR6-03 — aclaración terminológica de `stage_structural`

**Ubicación:** Investigación 6, §6.2, línea 310 de la propuesta reconstruida hasta el [commit `6911e4c`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/6911e4cc4e02cf5427ffe2c796087d05f5e71ad3).

Se retira `max_cov_cond` de la lista de parámetros heredados. H2 reutiliza únicamente la clave para su propio umbral de condición de $R_{\mathrm{reg},c}$; ni el valor ni la calibración se heredan de Investigación 4. La calibración de H2 sigue pendiente y es independiente, según §3.2.

El [diff incremental](./aclaracion_terminologica_cr6_03.diff) contiene el texto anterior y el propuesto. Verifiqué que cambia una sola línea, se aplica sobre la propuesta de referencia y se revierte exactamente. Los demás parámetros, la arquitectura y los otros hallazgos permanecen intactos. No se fijan valores ni se presentan resultados experimentales. No se modificó el documento principal de G-mini_v2 ni ninguna otra investigación.
