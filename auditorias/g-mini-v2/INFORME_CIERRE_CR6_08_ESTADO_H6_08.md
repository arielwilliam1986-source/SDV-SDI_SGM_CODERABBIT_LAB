<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — cierre puntual de CR6-08 y estado H6-08

**Base:** [candidato integrado, commit `41cd113`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/41cd11389d9cc2b72905084799618c95c3f776e4/auditorias/g-mini-v2/CANDIDATO_INTEGRADO_INVESTIGACION_6.md). Entrega: [candidato actualizado](./CANDIDATO_INTEGRADO_INVESTIGACION_6.md) y [diff unificado](./cierre_cr6_08_estado_h6_08.diff) contra esa base.

## Resolución de CR6-08

§2.2 pasa a ser la referencia normativa única. Las propuestas antiguas de `waveform` exterior para H2/H3 no tenían una ruta matemática completa: H2 describe una sola representación espectral y H3 define selección y agregación por celdas espectrales. Se excluyen de esas topologías. En H1 se conserva `waveform` como rama interna condicionada de H1a; no se extrapola a H1b la ponderación por trama. La antigua recomendación sobre `log_ratio_geom` no habilita H2 ni H1 y se mantiene la prohibición explícita tras DES en H3. Las rutas simples conservan sus contratos propios.

La tabla es la única matriz normativa de compatibilidad de H1–H3. El **dominio exterior** es la representación declarada en `stage_domain`; el **dominio interno** es el de los bancos o subbandas donde se calculan pesos o se agregan estimaciones. En H2 y H3, las bandas de una sola STFT no constituyen un banco exterior `multi_res_subband`.

| Topología y etapa | Dominio exterior | Dominio interno permitido | Condicionado o prohibido |
| --- | --- | --- | --- |
| H1a/H1b: análisis y síntesis de bancos, Inv. 5 | `multi_res_subband` | Bancos STFT con `soft_mask_proj` o `complex_stft` | `waveform` solo como rama interna de H1a, junto con bancos STFT, según §3.2. Toda configuración debe cumplir las condiciones internas de síntesis de H1. |
| H1a: ponderación estática por banda, Inv. 1 | `multi_res_subband` | `soft_mask_proj`, `complex_stft` | `waveform` interno condicionado a la rama temporal alineada con los demás bancos según §3.2; no es un dominio exterior. |
| H1b: ponderación contextual y agregación por banco, Inv. 3 | `multi_res_subband` | `soft_mask_proj`, `complex_stft` | `waveform` interno queda excluido hasta especificar cómo se definen y aplican los pesos por trama en esa rama. |
| H2: prior estructural (Inv. 4), pesos contextuales (Inv. 3) y agregación (Inv. 5) | `soft_mask_proj` o `complex_stft` | La misma representación exterior, por macroventana y banda en el prior y por trama/banda y bin en las etapas siguientes | `waveform`, `multi_res_subband`, `soft_mask_mag` y `log_ratio_geom` quedan excluidos de H2 hasta disponer de una formulación compatible. |
| H3: DES, seguido de agregación lineal o Huber | `soft_mask_proj`, `soft_mask_mag` o `complex_stft` | La misma representación exterior: selección por trama y banda, agregación por bin | Huber solo si se cumplen las condiciones de soporte y modo de §3.2; en caso contrario, ruta lineal. `log_ratio_geom` está prohibido tras DES, incluso en ruta lineal. `waveform` y `multi_res_subband` quedan excluidos hasta disponer de formulación suficiente. |

Para los híbridos, cualquier combinación no indicada como permitida o condicionada queda excluida. Esto incluye `soft_mask_mag` y `log_ratio_geom` dentro de H1: no se incorporan por aparecer en la antigua tabla exploratoria. Las rutas simples (`none_single_family`) se rigen por su propia investigación y por §6.1; la especialización asimétrica selecciona una ruta por rama y no añade dominios. La tabla define el alcance documental; no acredita implementación, ejecución ni validación.

## Secciones, estado y alcance

- §1.3 remite a §2.2 para la representación única de H2; §5.3, E1, distingue la alternativa temporal interna de H1a de los bancos STFT de H1b. §6.2 deriva de la matriz los valores admisibles de `stage_domain` por topología y la usa en la validación estática.
- El encabezado, §8.1 y la nota final pasan a indicar «correcciones H6-01 a H6-08 aplicadas». El estado sigue **en investigación**, sin aprobación documental, implementación, ejecución ni evaluación auditiva. C7 se registra como `NOT_EXECUTED`.
- Permanecen intactas las soluciones de los Bloques A–D, incluidos los cálculos de H2 y H3, el contrato de §6.1 y las condiciones de síntesis de H1. Solo se publica el candidato actualizado, el diff y este informe en el laboratorio. G-mini_v2, Investigaciones 1–5, Plan Maestro, índices, código y configuraciones no se modificaron.
- Se verificó la aplicación del diff sobre `41cd113`, la identidad byte por byte con el candidato y su reversión exacta. No se ejecutaron motores, pruebas experimentales ni procesamiento de audio.
