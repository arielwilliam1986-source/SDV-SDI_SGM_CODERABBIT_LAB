<!-- coderabbit-ai-generated:v1 -->

# Investigación 2 — Primera verificación técnica sintética

**Resultado de la corrida final:** **95 PASS, 0 FAIL, 2 NOT_TESTED y 1 BLOCKED**. Son dictámenes por caso: 63 numéricos/de configuración, 16 integrales y 16 rechazos de admisión. **C7: `NOT_EXECUTED`**. La verificación no acredita calidad perceptual, comportamiento con canciones ni calibración para uso real.

## Identidad y entrega

- **Commit verificado:** [`2b1c38e98a5b5cb395a4ff5b25b8a4a578da9a64`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/2b1c38e98a5b5cb395a4ff5b25b8a4a578da9a64).
- **Plan:** [versión `95683be`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/95683bec08d3c1f38cc9c5a60045fa64363618af/auditorias/sdv-sdi-sgm/PLAN_IMPLEMENTACION_MODULO_INVESTIGACION_2.md).
- **Únicos archivos de entrega:** `auditorias/sdv-sdi-sgm/verificar_inv2_sintetico.py` y `auditorias/sdv-sdi-sgm/INFORME_VERIFICACION_SINTETICA_INV2.md`. El [historial de este informe en la rama del laboratorio](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commits/coderabbit/use-preferred-name/68ba415c/auditorias/sdv-sdi-sgm/INFORME_VERIFICACION_SINTETICA_INV2.md) muestra el SHA del commit de publicación. El SHA de ese commit se proporciona también en la entrega del agente: incrustarlo en el mismo informe cambiaría el SHA.
- El banco extrae el código por SHA de Git y verifica la identidad de los archivos e importaciones. Archivos bajo `experimentos/v2_evaluaciones/elis/motor/`:

| Archivo | SHA-256 |
|---|---|
| `consenso_inv2.py` | `6bc8e57d3fab3b1275b634883444fda9de50ccfe5a4b48a66496dbc98f459cf7` |
| `consenso_inv1.py` | `582de4bdecfd307ef8919a05b70083f3a6ac497029c0866ab0ae23eb573447f7` |
| `motor_base.py` | `2c5253aac223eebef59ededfd949375862dda20419b08f4d2bed4e7069c06673` |
| `motor_dual.py` | `7f8ad79e17ee2e62b95094e2fc502f26f364e1361801a051b4fd6e1a86b70376` |
| `requirements.txt` | `23a142002ce6142bae2558393a595950808266a836a75b1882ecafd433dc8463` |

## Reproducción y tolerancias

Versiones observadas: Ubuntu 26.04.1, Python 3.14.4, NumPy 2.5.5, SoundFile 0.14.0, libsndfile 1.2.2. Desde la raíz de un clon que contenga el commit probado, con Python 3.14 y `uv`:

```bash
t=$(mktemp -d)
git show 2b1c38e98a5b5cb395a4ff5b25b8a4a578da9a64:experimentos/v2_evaluaciones/elis/motor/requirements.txt > "$t/requirements.txt"
uv venv --python python3.14 "$t/venv"
uv pip install --python "$t/venv/bin/python" -r "$t/requirements.txt"
"$t/venv/bin/python" -B "auditorias/sdv-sdi-sgm/verificar_inv2_sintetico.py" --repo "$PWD"
```

El banco crea y elimina su propio directorio temporal; emite JSON por stdout y devuelve 1 si algún caso falla. El entorno de dependencias del ejemplo queda en `$t` para poder repetir la corrida. La ejecución final devolvió **0**.

- **Datos:** semilla `20261211`; 32.769 muestras por canal a 44.100 Hz. L y R se generan por separado, con primer y último valor no nulos. Las guías tienen ganancias binarias positivas conocidas por canal y rama. Se generan WAV Float32, PCM24 y PCM16. El Mix y las salidas son WAV IEEE Float32. FFT 4096, salto 1024 y Hann periódica en las vías espectrales.
- **Oráculos:** mediana y medias con valores calculados, simetría compleja para Weiszfeld, distancias radiales y pérdida Huber calculadas aparte, y alternativa analítica `Mix × (1 − centro de las ganancias)` para cada salida. Los casos de objetivo empatado, peor o no finito y el agotamiento sin mejora aíslan la decisión con una inyección de pérdida; no se presentan como resultados espontáneos de esas señales.
- **Tolerancias absolutas:** `1e-12` para comparaciones numéricas y roundtrip (en esta escala coincide con el límite declarado por el módulo), `2e-7` al comparar muestras WAV para admitir redondeo Float32 y pequeñas diferencias de proyección/síntesis. Igualdad exacta para estados, hashes, geometría y algunos casos de control. Son tolerancias de esta prueba, no umbrales acústicos.
- **Errores máximos observados en las 16 integraciones:** WAV contra referencia **1,24 × 10⁻¹⁶**; roundtrip STFT/OLA **2,78 × 10⁻¹⁶**. Valores por rama, cobertura, RMS, tolerancias y contadores: inventario inferior.

## Alcance por método

| Dominio | Ejecuciones integrales con SDV como rama bajo estudio |
|---|---|
| `mask_stft` | Las cinco combinaciones autorizadas con proyección real y con razón de magnitud. Huber y Tukey también en modo conjunto con proyección real. |
| `complex_stft` | Mediana geométrica y Huber complejo; Huber también en modo conjunto. |
| `waveform` | Mediana. |

SDI usa un dominio de control distinto del de SDV, con sus propias estimaciones y ganancias. Las comprobaciones abarcan ambas WAV, hashes de archivo y muestras, procedencia, reporte persistido, geometría, independencia de canales, residual recalculado y entradas intactas. El rechazo de registros contradictorios de latencia, polaridad, fase o rejilla no implica que el módulo pueda medir esas propiedades físicamente. El residual y los diagnósticos MAD, IQR y de pesos no son indicadores perceptuales.

## Inventario por caso

**N**: numérico o configuración. **I**: integración, reconstrucción y trazabilidad. **A**: admisión. Los valores `<TEMP>` identifican rutas temporales. `null` en roundtrip indica que el dominio waveform no usa STFT.

| Caso | Estado | Esperado | Observado |
|---|---|---|---|
| N mask_stft/median K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N mask_stft/median idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/median idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/trimmed_mean K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N mask_stft/trimmed_mean idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/trimmed_mean idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/winsorized_mean K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N mask_stft/winsorized_mean idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/winsorized_mean idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/huber_irls K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N mask_stft/huber_irls idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/huber_irls idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/tukey_biweight_irls K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N mask_stft/tukey_biweight_irls idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N mask_stft/tukey_biweight_irls idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N waveform/median K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N waveform/median idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N waveform/median idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N complex_stft/geometric_median K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N complex_stft/geometric_median idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N complex_stft/geometric_median idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N complex_stft/huber_complex K2 | PASS | Rechazo K < 3 | {error:"Investigación 2 requiere K >= 3 votos admisibles por rama.",diagnostics:{}} |
| N complex_stft/huber_complex idénticos K3 | PASS | Centro idéntico y finito | {max_error:0} |
| N complex_stft/huber_complex idénticos K4 | PASS | Centro idéntico y finito | {max_error:0} |
| N prohibido mask_stft/geometric_median | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido mask_stft/huber_complex | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/geometric_median | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/huber_complex | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/huber_irls | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/trimmed_mean | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/tukey_biweight_irls | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido waveform/winsorized_mean | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido complex_stft/huber_irls | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido complex_stft/median | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido complex_stft/trimmed_mean | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido complex_stft/tukey_biweight_irls | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N prohibido complex_stft/winsorized_mean | PASS | Rechazo método/dominio | {error:"Método/dominio no autorizado por Investigación 2.",diagnostics:{}} |
| N trimmed_mean K4 colas 1/1 [0, 0.125, 0.375, 1] | PASS | centro=0.25; descarte=0.5; winsorización efectiva=0 | {center:[0.25,0.25],discarded:0.5,winsorized:0} |
| N trimmed_mean K3 colas 0/1 [0, 0.25, 1] | PASS | centro=0.125; descarte=0.3333333333333333; winsorización efectiva=0 | {center:[0.125,0.125],discarded:0.3333333333333333,winsorized:0} |
| N trimmed_mean K5 colas 1/2 [0, 0.25, 0.5, 0.75, 1] | PASS | centro=0.375; descarte=0.6; winsorización efectiva=0 | {center:[0.375,0.375],discarded:0.6,winsorized:0} |
| N trimmed_mean K3 colas 0/1 [0, 0.5, 0.5] | PASS | centro=0.25; descarte=0.3333333333333333; winsorización efectiva=0 | {center:[0.25,0.25],discarded:0.3333333333333333,winsorized:0} |
| N trimmed_mean K3 bilateral | PASS | Rechazo por núcleo menor que dos | {error:"Las colas dejan menos de dos votos en el núcleo.",diagnostics:{}} |
| N winsorized_mean K4 colas 1/1 [0, 0.125, 0.375, 1] | PASS | centro=0.25; descarte=0; winsorización efectiva=0.5 | {center:[0.25,0.25],discarded:0,winsorized:0.5} |
| N winsorized_mean K3 colas 0/1 [0, 0.25, 1] | PASS | centro=0.16666666666666666; descarte=0; winsorización efectiva=0.3333333333333333 | {center:[0.16666666666666666,0.16666666666666666],discarded:0,winsorized:0.3333333333333333} |
| N winsorized_mean K5 colas 1/2 [0, 0.25, 0.5, 0.75, 1] | PASS | centro=0.4; descarte=0; winsorización efectiva=0.6 | {center:[0.4,0.4],discarded:0,winsorized:0.6} |
| N winsorized_mean K3 colas 0/1 [0, 0.5, 0.5] | PASS | centro=0.3333333333333333; descarte=0; winsorización efectiva=0 | {center:[0.3333333333333333,0.3333333333333333],discarded:0,winsorized:0} |
| N winsorized_mean K3 bilateral | PASS | Rechazo por núcleo menor que dos | {error:"Las colas dejan menos de dos votos en el núcleo.",diagnostics:{}} |
| N Weiszfeld triángulo equilátero complejo | PASS | Centro en 0 por simetría | {max_error:0,counts:{weiszfeld_fallback_denominator:0,weiszfeld_converged:2}} |
| N Weiszfeld denominador insuficiente | PASS | Media 3+1j y contador de fallback | {max_error:0,counts:{weiszfeld_fallback_denominator:2,weiszfeld_converged:0}} |
| N Weiszfeld agotamiento | PASS | weiszfeld_non_converged | {error:"Weiszfeld agotó el presupuesto sin converger.",diagnostics:{weiszfeld_fallback_denominator:0,weiszfeld_converged:0,weiszfeld_non_converged:2}} |
| N Weiszfeld no finito | PASS | weiszfeld_invalid_iterate | {error:"Iterado Weiszfeld no finito.",diagnostics:{weiszfeld_invalid_iterate:2}} |
| N Weiszfeld sin respaldo | PASS | Rechazo antes de habilitar la vía | {error:"Weiszfeld pendiente de habilitación.",diagnostics:{calibration:"NOT_VALIDATED"}} |
| N IRLS celda convergida improvement | PASS | Convergencia 2; mejora estricta o semilla según objetivo | {center:[0.2618058338430388,0.2618058338430388],counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:2}} |
| N IRLS celda convergida tie | PASS | Convergencia 2; mejora estricta o semilla según objetivo | {max_error:0,counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N IRLS celda convergida worse | PASS | Convergencia 2; mejora estricta o semilla según objetivo | {max_error:0,counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N IRLS celda convergida nonfinite | PASS | Convergencia 2; mejora estricta o semilla según objetivo | {max_error:0,counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N Tukey todos los pesos nulos | PASS | Semilla 0.5 y dos fallbacks | {max_error:0,counts:{irls_fallback_zero_weight:2,irls_converged:0,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N Huber denominador bajo el piso | PASS | Semilla 0.25 y dos fallbacks | {max_error:0,counts:{irls_fallback_zero_weight:2,irls_converged:0,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N Tukey pesos nulos parciales | PASS | Dos votos de cuatro descartados por celda aceptada | {center_lr:[0.20274340047704004,0.20274340047704004],counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:2},discarded_fraction_lr:[[0.5],[0.5]]} |
| N Huber agotamiento sin mejora | PASS | Semilla y contador de no convergencia (empate inyectado) | {max_error:0,counts:{irls_fallback_zero_weight:0,irls_converged:0,irls_non_converged:2,irls_invalid_iterate:0,irls_retained_lower_objective:0}} |
| N estéreo independent_lr | PASS | Separación de señales y acoplamiento solo estadístico | {center_lr:[0.20839624999998002,0.40419812499990715],counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:2}} |
| N estéreo joint_lr_distance | PASS | Separación de señales y acoplamiento solo estadístico | {center_lr:[0.20839624999998002,0.40419812499998997],counts:{irls_fallback_zero_weight:0,irls_converged:1,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:1}} |
| N Huber complejo radial | PASS | Candidato y objetivo de referencia euclídeos por fasor | {max_error:5.721958498152797e-17,counts:{irls_fallback_zero_weight:0,irls_converged:2,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:2}} |
| I mask_stft/median/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.1688731740798204e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/trimmed_mean/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.1688731740798204e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/winsorized_mean/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.0763545445780913e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/huber_irls/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.2133270513385022e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:143430,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:14377},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/tukey_biweight_irls/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.237020548106675e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:143430,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:8459},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I waveform/median/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:9.307863077642745e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I complex_stft/geometric_median/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:5.333656619274982e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{weiszfeld_fallback_denominator:0,weiszfeld_converged:143430,irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I complex_stft/huber_complex/independent_lr | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:5.630513212274543e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:143430,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:30516},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/huber_irls/joint_lr_distance | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.1685421694859012e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:71715,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:15692},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/tukey_biweight_irls/joint_lr_distance | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:1.1582247787927518e-16,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:71715,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:6924},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I complex_stft/huber_complex/joint_lr_distance | PASS | Dos WAV y reporte, oráculo por canal, cobertura y huellas | {sdv:{error_max:5.661411386003603e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:71715,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:19949},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/median/magnitude_ratio | PASS | Oráculo por canal con extracción de magnitud | {sdv:{error_max:9.318765318116194e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/trimmed_mean/magnitude_ratio | PASS | Oráculo por canal con extracción de magnitud | {sdv:{error_max:9.318765318116194e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/winsorized_mean/magnitude_ratio | PASS | Oráculo por canal con extracción de magnitud | {sdv:{error_max:9.467037112044079e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/huber_irls/magnitude_ratio | PASS | Oráculo por canal con extracción de magnitud | {sdv:{error_max:9.318765318116194e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:143430,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:21177},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| I mask_stft/tukey_biweight_irls/magnitude_ratio | PASS | Oráculo por canal con extracción de magnitud | {sdv:{error_max:8.930308729315981e-17,roundtrip:{max_error_lr:[2.220446049250313e-16,2.7755575615628914e-16],rms_error_lr:[5.049458376868375e-17,5.043215815828098e-17],min_ola_denominator_lr:[1.25,1.25],tolerance_lr:[1e-12,1e-12],sample_count:32769},counts:{irls_fallback_zero_weight:0,irls_converged:143430,irls_non_converged:0,irls_invalid_iterate:0,irls_retained_lower_objective:11093},gain_lr:[0.25,0.625]},sdi:{error_max:0,roundtrip:null,counts:{irls_fallback_zero_weight:0,irls_non_converged:0},gain_lr:[0.5625,0.1875]}} |
| A sr/waveform | PASS | Rechazo por 44.100; sin salida ni modificación de entradas | {error:"<TEMP>/tmpxpjetvgj/fixtures/instrumental0.wav: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A mono/waveform | PASS | Rechazo por estéreo; sin salida ni modificación de entradas | {error:"<TEMP>/tmpje66ph8i/fixtures/instrumental0.wav: se requiere WAV estéreo de 44.100 Hz y un subtipo del piloto.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A length/waveform | PASS | Rechazo por longitud; sin salida ni modificación de entradas | {error:"<TEMP>/tmpwz4814z9/fixtures/instrumental0.wav: longitud distinta de la del Mix.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A nan/waveform | PASS | Rechazo por no finitas; sin salida ni modificación de entradas | {error:"Lectura estéreo incompleta o con muestras no finitas.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A inf/waveform | PASS | Rechazo por no finitas; sin salida ni modificación de entradas | {error:"Lectura estéreo incompleta o con muestras no finitas.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A sha/waveform | PASS | Rechazo por SHA-256; sin salida ni modificación de entradas | {error:"<TEMP>/tmpvslu8zy9/fixtures/instrumental0.wav: SHA-256 no coincide.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A origin/waveform | PASS | Rechazo por otra corrida; sin salida ni modificación de entradas | {error:"Registro de origen de otra corrida o Mix.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A binding/waveform | PASS | Rechazo por no vinculada; sin salida ni modificación de entradas | {error:"instrumental0: evidencia temporal no vinculada a ambos archivos.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A ref/waveform | PASS | Rechazo por directorio autorizado; sin salida ni modificación de entradas | {error:"L timing_ref: la ruta sale del directorio autorizado del manifiesto.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A status/waveform | PASS | Rechazo por VERIFIED; sin salida ni modificación de entradas | {error:"instrumental0: alineación 'UNKNOWN'; se requiere VERIFIED.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A lag/waveform | PASS | Rechazo por correspondencia; sin salida ni modificación de entradas | {error:"L: correspondencia, fase o polaridad insuficiente.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A polarity/waveform | PASS | Rechazo por polaridad; sin salida ni modificación de entradas | {error:"R: correspondencia, fase o polaridad insuficiente.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A phase/waveform | PASS | Rechazo por fase; sin salida ni modificación de entradas | {error:"L: correspondencia, fase o polaridad insuficiente.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A latency/waveform | PASS | Rechazo por latencia; sin salida ni modificación de entradas | {error:"R: latencia de origen sin compensación acreditada.",diagnostics:{branch:"sdv",role:"instrumental",domain:"waveform",estimate_id:"instrumental0",status:"REJECTED"}} |
| A root/waveform | PASS | Rechazo por raíz duplicada; sin salida ni modificación de entradas | {error:"ID, SHA-256 o raíz duplicada.",diagnostics:{branch:"sdi",role:"vocal",domain:"mask_stft",estimate_id:"vocal0",status:"REJECTED"}} |
| A grid/complex_stft | PASS | Rechazo por rejilla STFT común; sin salida ni modificación de entradas | {error:"La evidencia no acredita la rejilla STFT común.",diagnostics:{branch:"sdv",role:"instrumental",domain:"complex_stft",estimate_id:"instrumental0",status:"REJECTED"}} |
| C7 | NOT_TESTED | Fuera de esta verificación | Excluido expresamente: NOT_EXECUTED. |
| Evaluación real o auditiva | NOT_TESTED | Fuera de esta verificación | Solo señales sintéticas. |
| Habilitación de Weiszfeld para uso real | BLOCKED | Fuera de esta verificación | Falta calibración autorizada; el respaldo es una fixture. |

## Incidencias y límites

- **Primera corrida: salida 1.** Tres inyecciones de objetivo IRLS generaron `ValueError: operands could not be broadcast together with shapes (3,1,1) (3,2,1,1)`; la fixture usaba el rango de los votos antes de aplanar las celdas. El caso de ruta externa recibió `FileNotFoundError`: la referencia apuntaba fuera, pero el archivo no existía, por lo que no ejercitaba la comprobación de contención. Se corrigieron las fixtures y se repitió.
- **Segunda corrida: salida 1.** La nueva prueba de descarte parcial de Tukey esperaba una mejora a partir de un par central simétrico con priors iguales. El objetivo empató y se conservó la inicialización. Se ajustaron solo los priors de esa fixture para producir el descenso que permite medir el descarte de un candidato aceptado.
- **Corrida final:** el caso de Weiszfeld con un iterado no finito produjo `RuntimeWarning: invalid value encountered in divide` de NumPy antes del rechazo controlado `weiszfeld_invalid_iterate`. El banco verifica el rechazo; la advertencia se conserva como incidencia observada.
- El registro marcado `VALIDATED` para mediana geométrica es una **fixture sintética de admisión**, con parámetros explícitos y sin alcance fuera del banco. La habilitación para uso real permanece **BLOCKED** por falta de calibración autorizada. No se prueban todas las permutaciones de parámetros, combinaciones entre ramas ni perturbaciones físicas; no hubo audio real, sesiones largas ni escucha.
- No se modificó Inv2, Inv1, Inv3, ningún motor ni el plan; no hubo integración al motor principal. Solo se usaron señales sintéticas generadas y descartadas en temporal. No hubo validación experimental formal ni auditiva. **C7: `NOT_EXECUTED`**.
