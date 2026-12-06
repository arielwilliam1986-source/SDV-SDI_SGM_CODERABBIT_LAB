<!-- coderabbit-ai-generated:v1 -->

# Auditoría de la infraestructura SDV/SDI v2

Base auditada: `b43f93c26127fe30c13b61a9001eb658f36344fb`. Rama local: `coderabbit/auditoria-v2-canciones-completas-68ba415c`.

| Archivos examinados en Elis y Epica | Discrepancia y resolución |
|---|---|
| `evidencia/{elis,epica}_canal_completo.py` | Ruta del sandbox, inventario antiguo, forma fija (1.323.000, 2), lectura íntegra y correlación global y por mitades. Sustituidos para nuevas pruebas por `diagnosticar`: manifiesto actual, bloques y ventanas distribuidas con resultados L/R. |
| `evidencia/{elis,epica}_ejecutar_v2.py` | Rutas y destino históricos; asignaban [0, 0] a partir de máximos de correlación. `ejecutar` pide manifiesto, evidencia externa y destino explícitos. Los perfiles conservan las fórmulas, 75/25 y el núcleo DSP. |
| `evidencia/{elis,epica}_verificar_resultado.py` | Rutas históricas, 1.323.000 muestras fijas y lectura íntegra para hashes. `verificar` deriva la longitud del Mix y comprueba procedencia, SHA-256, residual y cierres por bloques con validaciones que siguen activas bajo `python -O`. |
| `motor/motor_dual.py`, `motor_base.py`, `motor_dual_v2.py` y entradas v2 | Ya derivan la longitud del Mix, leen bloques STFT o de muestras y exigen geometría y formatos. La v2 mantiene 44,1 kHz y dos canales; sus tres ventanas siguen como control heredado independiente. No se modificaron fórmulas ni parámetros. |
| `motor/manifiesto_ejemplo.json` y JSON dentro de evidencia/resultados | El ejemplo anterior era específico de Highlights y no imponía duración. Se añade un ejemplo genérico con rutas relativas. Inventarios y hashes históricos identifican solo sus entradas originales. |
| `evidencia/extract_30s_aportado_por_will.py` | La duración corta es propia del recorte de fixtures. Lee el tramo seleccionado de un archivo, no forma parte del flujo nuevo y se conserva tal como fue entregado. |
| `motor/pruebas_duales*.py` | Lecturas completas de fixtures sintéticas pequeñas. Se conservan y se añade una suite separada para el flujo de duración variable. |

## Dictamen y estado

- **Corregido y probado:** ver resultados de `test_evaluar.py` en el registro adjunto. El flujo admite duración variable, usa bloques y preserva perfiles y canales. Se distingue estimación de evidencia de alineación.
- **Corregido pero no probado:** rendimiento y consumo máximo medido en dispositivos del usuario; no hay benchmark en Android. La memoria de las lecturas está acotada por diseño.
- **Pendiente:** aportar evidencia externa y entradas completas verificadas si se autoriza una ejecución futura.
- **UNKNOWN:** alineación y fase exactas de las entradas musicales completas.
- **NOT_EXECUTED:** procesamiento o diagnóstico de audio real en este encargo, y evaluación de calidad musical.
- **Conclusión:** infraestructura preparada para ambos perfiles dentro del contrato WAV/FLAC estéreo a 44.100 Hz. La geometría prevista se prueba en el planificador y la E/S se comprueba con audio sintético de más de 30 segundos; esto no valida las canciones completas ni los motores musicalmente.

## Registro de cambios

Se añadió una interfaz para diagnóstico, ejecución y verificación, un manifiesto de ejemplo, documentación y pruebas sintéticas. Los resultados, audios y scripts de referencia permanecen en su ubicación original.
