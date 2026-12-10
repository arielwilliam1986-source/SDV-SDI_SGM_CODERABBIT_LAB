<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — aclaración final de `max_cov_cond` en H2

**Referencia:** [corrección puntual CR6-03, commit `4064474`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/4064474bc3946c1a481fe06f0aa438b58b47bf31). El [diff incremental](./aclaracion_calibracion_max_cov_cond.diff) parte del documento reconstruido con las propuestas del Bloque A, el cierre H6-08, el Bloque B y la corrección de CR6-03 aplicadas en ese orden sobre `9af8b65773985fa6f3b6bec397250a28e540f57b`.

- **§3.2, H2, línea 200:** «reutiliza la clave y el límite existente» se reemplaza por «conserva el nombre `max_cov_cond`». El límite sigue aplicándose exclusivamente al número de condición de $R_{\mathrm{reg},c}$. Se explicita que la calibración de H2 está pendiente, debe hacerse para esa matriz y es independiente de cualquier calibración para $\widehat{\Omega}_{\mathrm{reg},c}$ en Investigación 4.
- **§6.2, configuración de H2, línea 310:** la entrada `max_cov_cond` remite a la misma interpretación contextual y a su calibración propia pendiente.

La normalización puede cambiar el número de condición. Compartir el nombre del parámetro no justifica reutilizar un valor ni transferir su validación. No se propone ningún valor ni se modifica la guarda, su efecto o la decisión arquitectónica ya acordada.

Verifiqué que el parche cambia solo esas dos líneas, se aplica a la preimagen indicada y se revierte exactamente. Solo se publican este informe y el diff en el laboratorio. El documento principal de G-mini_v2, Investigación 4, los otros hallazgos y el estado administrativo permanecen intactos. No se realizó calibración experimental.
