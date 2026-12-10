<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — integración documental de los Bloques A, B, C y D

**Para auditoría independiente de Cris.** Base: [G-mini_v2, `9af8b65773985fa6f3b6bec397250a28e540f57b`](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_6_Consensos_Hibridos.md). Entrega: [candidato completo](./CANDIDATO_INTEGRADO_INVESTIGACION_6.md) y [diff unificado contra la base](./integracion_bloques_abcd_investigacion_6.diff). El diff apunta a la ruta original y reproduce el candidato byte por byte, incluido su marcador de procedencia.

## Correcciones incorporadas y orden de aplicación

| Bloque | Revisiones del laboratorio aplicadas en orden | Ubicación y contenido |
| --- | --- | --- |
| A | `08e11d4`, `a57c97e` | §§1.1–1.3, 2.3, 3.2, 5.2, 6.3 y 7.1. CR6-04: ruptura de la mediana. CR6-06: alcance del ESS. CR6-07: resolución frente a espaciado de bins. CR6-10: varianza y evaluación fuera de muestra. H6-08: estados degenerados y suficiencia de observaciones sin mínimo calibrado. |
| B | `8c232fd`, `4064474`, `6911e4c`, `66eb913` | §§1.3, 2.1, 3.2, 4, 5.2, 6.2 y 6.3. CR6-01: reducción instantánea y memoria de H2. CR6-02: soporte y pesos efectivos de H3. CR6-03: admisión, guardas y retorno al prior; `max_cov_cond` de H2 sobre R regularizada con calibración propia pendiente. CR6-05: mejora estricta del objetivo de Huber y retorno a la inicialización en empate. |
| C | `096b6b1`, que contiene la versión corregida del diff inicial `cbca1a3` | §§1.3, 3.2, 4 y 5.2. CR6-09: piso del prior, alcance del softmax y distinción entre exclusión instantánea y pesos DES tras el suavizado; se conserva la proyección de H3. CR6-11: diagnóstico de pesos y contraste de la señal final mediante ablación. |
| D | `8682218` | §6.1. CR6-12: controles de integridad y compatibilidad sin certificación externa de alineación o polaridad. Se conserva la prohibición de correcciones automáticas y se remite a las condiciones de síntesis internas de H1 en §3.2. |

## Coherencia y referencias cruzadas

- **H2, §§3.2 y 6.3.** La aplicación de los parches situó «Matrices y QP» entre las guardas locales y el texto de evaluabilidad al que remitían. Se ordenaron como guardas → evaluabilidad y degeneraciones → matrices y QP. Las referencias se hacen por nombre y se quitó la frase redundante que podía sugerir resolver siempre el QP tras superar los diagnósticos. Sigue vigente la omisión por ESS alto y la distinción entre fallo, consenso nulo y desactivación. Se precisó en §6.3 el valor numérico `0` convencional frente al valor `null` cuando no se obtuvo un ESS válido.
- **H3, §3.2.** El texto y el cálculo de MAD usaban el soporte efectivo, pero el subíndice de la mediana todavía nombraba el subconjunto DES instantáneo. Se corrigió la etiqueta para que señale el soporte que ya usaba la fórmula. Se conservan el algoritmo, la escala y los parámetros.
- **§6.1 y referencias a entradas acreditadas.** Se aclaró que «acreditadas» remite al contrato de entrada de §6.1. No añade certificación de alineación o polaridad. Las condiciones NOLA, de *roundtrip* y de retardo diferencial entre bancos permanecen en §3.2 con su redacción acumulada intacta.

No fue necesario alterar decisiones técnicas auditadas ni dejar una corrección sin incorporar. La verificación fue documental: aplicación de los ocho parches, comprobación y reversión del diff unificado sobre la base, y nueva aplicación con comparación byte por byte. Se comprobó además que los encabezados, el estado administrativo, las condiciones internas de síntesis de H1 y el texto de complejidad señalado por CR6-13 se conservan.

## Pendientes y alcance de la entrega

- **CR6-08 (dominios y compatibilidad):** queda fuera de los Bloques A–D y no se reabre. Es distinto de H6-08, que sí está incorporado.
- **CR6-13:** permanece como observación no bloqueante. No se modifica su texto ni se añaden valores de rendimiento.
- Siguen pendientes la especificación operativa de suficiencia de observaciones de H6-08, las calibraciones, la comprobación experimental y auditiva futura y la auditoría global de Cris. Esta propuesta no autoriza ninguna de esas ejecuciones ni la incorporación a `main`.

**Estado:** en investigación, sin aprobación documental global, implementación, ejecución ni evaluación auditiva. G-mini_v2, Investigaciones 1–5, el Plan Maestro, las especificaciones y el código quedaron intactos. La publicación en el laboratorio se limita al informe, al candidato y al diff.
