<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — Bloque D: propuesta CR6-12

**Referencias:** [Investigación 6, §6.1, commit `9af8b65`](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_6_Consensos_Hibridos.md#L298-L299) y [especificación del motor sinfónico, §8, commit `d163d13`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d163d135f3f5fb364b2570e1262419ca9124a0ac/experimentos/motor_sinfonico/ESPECIFICACION_FINAL_MEDIAS_AUXILIARES_SDV_SDI.md#L179-L181).

## Contradicción y justificación

§6.1 exige acreditación previa de alineación temporal y polaridad por procedencia. La especificación del motor sinfónico elimina esa acreditación como condición de entrada y conserva las comprobaciones de integridad. La propuesta armoniza ambos textos sin inferir que admitir archivos garantice que estén alineados ni que su combinación sea correcta. La NCC queda como indicio auxiliar, sin valor de certificación o bloqueo.

El retardo diferencial de H1 es una propiedad de sus bancos internos, distinta de un desplazamiento relativo entre los archivos de entrada. Se mantienen [las condiciones de síntesis de H1 en §3.2](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_6_Consensos_Hibridos.md#L183-L186): NOLA con cobertura completa, comprobación de ida y vuelta y ausencia o compensación exacta del retardo diferencial entre bancos. También permanecen intactas las demás condiciones de síntesis de ese apartado.

## Texto anterior

§6.1 heredaba los controles de entrada de Investigaciones 1–5 y exigía acreditación previa de alineación y polaridad por procedencia, con `declared_offset_samples == 0`, `declared_trim_samples == 0` y `known_residual_lag_samples == 0`. La NCC era auxiliar y las alteraciones automáticas estaban prohibidas. El [diff exacto](./propuesta_cr6_12_seccion_6_1.diff) contiene el texto anterior literal y su sustitución.

## Texto propuesto para §6.1

**Entrada de archivos.** Se conservan los controles de integridad, formato y codificación de los archivos, la frecuencia de muestreo idéntica a la del Mix, el estéreo real de dos canales independientes L/R, la longitud exacta $N$ exigida por el contrato, la finitud de las muestras (sin `NaN` ni `Inf`), la trazabilidad mediante `source_mix_sha256` y la homogeneidad de `target_scope` por rama.

No se exige certificación externa de alineación temporal o polaridad, ni manifiestos o archivos de evidencia adicionales para acreditarlas. La NCC, los desplazamientos declarados y la polaridad no son condiciones de bloqueo. `declared_offset_samples`, `declared_trim_samples` y `known_residual_lag_samples` no son requisitos de certificación; su ausencia o valor no bloquea la ejecución. La NCC, si se reporta, es un indicio auxiliar y no prueba alineación, desalineación ni polaridad. La admisión de los archivos no garantiza la corrección del resultado: las diferencias temporales y de polaridad pueden afectar la combinación. No se introducen mecanismos obligatorios de detección ni se aplican desplazamientos de archivos, inversiones de polaridad, correcciones de fase, ajustes de ganancia, normalización ni remuestreo automáticos.

**Integridad interna de H1.** Se mantienen las condiciones de síntesis de §3.2: NOLA con cobertura completa, comprobación de ida y vuelta (*roundtrip*) con la señal sin modificar y ausencia o compensación exacta del retardo diferencial de grupo entre bancos del análisis y la síntesis. Estas comprobaciones se refieren a los bancos internos y no certifican ni corrigen la alineación de los archivos de entrada.

## Alcance, publicación y estado

El parche sustituye únicamente el párrafo de §6.1. Su aplicación y reversión se comprobaron contra la referencia en una copia temporal. No se modificaron el documento principal de G-mini_v2, §6.2, §6.3, la especificación, el código ni las Investigaciones 1–5.

En el laboratorio se añaden únicamente `INFORME_PROPUESTA_CR6_12.md` y `propuesta_cr6_12_seccion_6_1.diff` en `auditorias/g-mini-v2/`. El commit de publicación es el que introduce ambos archivos en la rama `coderabbit/use-preferred-name/68ba415c`, sobre `096b6b15265b712b1e12d61f0cdc95b9cd3e7473`.

Investigación 6 sigue **en investigación**: no está aprobada documentalmente en conjunto, implementada, ejecutada ni evaluada auditivamente. Esta propuesta no autoriza experimentos.
