<!-- coderabbit-ai-generated:v1 -->

# Auditoría de la infraestructura SDV/SDI v2

Base auditada: `b43f93c26127fe30c13b61a9001eb658f36344fb`. Rama local: `coderabbit/auditoria-v2-canciones-completas-68ba415c`.

| Archivos examinados en Elis y Epica | Discrepancia y resolución |
|---|---|
| `evidencia/{elis,epica}_canal_completo.py` | Ruta del sandbox, inventario antiguo, forma fija (1.323.000, 2), lectura íntegra y correlación global y por mitades. Sustituidos para nuevas pruebas por `diagnosticar`: manifiesto actual, bloques y ventanas distribuidas con resultados L/R. |
| `evidencia/{elis,epica}_ejecutar_v2.py` | Rutas y destino históricos; asignaban [0, 0] a partir de máximos de correlación. `ejecutar` pide manifiesto, evidencia externa y destino explícitos. Los perfiles conservan las fórmulas, 75/25 y el núcleo DSP. |
| `evidencia/{elis,epica}_verificar_resultado.py` | Rutas históricas, 1.323.000 muestras fijas y lectura íntegra para hashes. `verificar` deriva la longitud del Mix y comprueba procedencia, SHA-256, residual y cierres por bloques con validaciones que siguen activas bajo `python -O`. |
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6b9a2a1ad64e5f5a019358192c5180a6a04abd0d69b816d9fc5820c1fd2776f5 -->

| `motor/motor_dual.py`, `motor_base.py`, `motor_dual_v2.py` y entradas v2 | La separación ya derivaba la longitud del Mix y leía bloques. Se amplió el control nativo de alineación de tres a 23 ventanas como máximo, sin cambiar fórmulas ni parámetros DSP. Con más ventanas puede bloquear evidencia contradicha que antes no se detectaba. |

<!-- /coderabbit-ai-generated:v1 -->
| `motor/manifiesto_ejemplo.json` y JSON dentro de evidencia/resultados | El ejemplo anterior era específico de Highlights y no imponía duración. Se añade un ejemplo genérico con rutas relativas. Inventarios y hashes históricos identifican solo sus entradas originales. |
| `evidencia/extract_30s_aportado_por_will.py` | La duración corta es propia del recorte de fixtures. Lee el tramo seleccionado de un archivo, no forma parte del flujo nuevo y se conserva tal como fue entregado. |
| `motor/pruebas_duales*.py` | Lecturas completas de fixtures sintéticas pequeñas. Se conservan y se añade una suite separada para el flujo de duración variable. |

## Dictamen y estado

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6c8d2e2c6b8f9b6f71d4de896476a6a479e684da16dc86446e53c708dd991051 -->

- **Corregido y probado:** ambos ejecutables nativos procesaron audio sintético mayor de 30 segundos y se verificaron los WAV exportados. La nueva cobertura de alineación detectó un retardo localizado en un solo canal. Véase [RESULTADOS.md](RESULTADOS.md).

<!-- /coderabbit-ai-generated:v1 -->
- **Corregido pero no probado:** rendimiento y consumo máximo medido en dispositivos del usuario; no hay benchmark en Android. La memoria de las lecturas está acotada por diseño.
- **Pendiente:** aportar evidencia externa y entradas completas verificadas si se autoriza una ejecución futura.
- **UNKNOWN:** alineación y fase exactas de las entradas musicales completas.
- **NOT_EXECUTED:** procesamiento o diagnóstico de audio real en este encargo, y evaluación de calidad musical.
- **Conclusión:** infraestructura preparada para ambos perfiles dentro del contrato WAV/FLAC estéreo a 44.100 Hz. La geometría prevista se prueba en el planificador y la E/S se comprueba con audio sintético de más de 30 segundos; esto no valida las canciones completas ni los motores musicalmente.

## Registro de cambios

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:47d033a670bc3801d8dda2fd23024dcc4b3151deb000fb58dd84a477d7c60e23 -->

Se añadió una interfaz para diagnóstico, ejecución y verificación, un manifiesto de ejemplo, documentación y pruebas sintéticas. Los resultados, audios y scripts de referencia permanecen en su ubicación original.

## Instrucciones y autorización de Will

Will confirmó que los clips de 30 segundos eran únicamente material de prueba y autorizó corregir ambos ejecutables y publicar en la rama disponible. Esto sustituye el requisito anterior de publicar en una rama independiente. No se encontró ni se descartó ninguna instrucción concreta de ChatGPT por contradicción durante esta implementación. Si surgiera una, se registraría la contradicción y se seguiría la instrucción de Will conforme a su autorización. Se mantiene la restricción de no procesar audio musical real.


<!-- /coderabbit-ai-generated:v1 -->
