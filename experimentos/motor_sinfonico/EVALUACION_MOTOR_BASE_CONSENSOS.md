<!-- coderabbit-ai-generated:v1 -->

# Evaluación de motores existentes frente a «motor_base.md»

## Dictamen para Will y Cris

**Motor sinfónico 0.2.0: APTO CON MODIFICACIONES como candidato de arquitectura.** Es la base existente más cercana entre los motores revisados: separa buena parte de las tareas, procesa por bloques y dispone de dos estimadores de máscara. La conclusión es de diseño e inspección estática; no afirma que esté listo para integrar las seis investigaciones sin revisar su arquitectura.

**Propio Dual v2 y Fusión Dual v2: APTOS PARCIALMENTE como alternativas y fuentes de técnicas.** Procesan señales por bloques y usan ramas separadas, pero la interfaz v2 impone condiciones que el documento ya no desea y sus archivos finales son Float64. Los prototipos iniciales también son antecedentes útiles, aunque generan ambas salidas desde una sola máscara complementaria.

**¿Se puede diseñar una base que cumpla los requisitos?** Sí, es técnicamente viable plantearla, empezando por adaptar el sinfónico y evaluando después si las investigaciones requieren cambios mayores. No es posible asegurar de antemano que los seis consensos se integrarán sin modificar partes centrales: especialmente las arquitecturas temporales, multirresolución, probabilísticas e híbridas aún requieren contratos de datos, estado y síntesis. Este informe no autoriza ni ejecuta una implementación.

## Alcance y fuentes

Se revisó motor_base.md adjuntado por Will, SHA-256 ee28b8e288a4ba8afc1bed20e0be02a1f2f89240c33573f8b3b339273165c3d0. Laboratorio examinado en commit 7d706b70fa8ad2c630847e0067f06e1a5e5c3bea.

- Sinfónico: [motor 0.2.0](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/motor_sinfonico.py), [DSP](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/audio_dsp.py), [M0](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/mascaras.py) y [M1](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/mascara_m1.py).
- Duales: [finalización v2](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py), [motor compartido](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/v2_evaluaciones/elis/motor/motor_dual.py) y [máscaras](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/v2_evaluaciones/elis/motor/motor_base.py).
- Prototipos iniciales: [motor compartido propio/fusión 0.1](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/sdv_sdi_prototipos/motor_comun.py).

La inspección determina lo que el código expresa; no reproduce los resultados ni demuestra que todas sus comprobaciones sean infalibles. El documento de Will admite que una base candidata tenga requisitos pendientes.

## A. Capacidades presentes en el sinfónico

| Criterio | Evidencia y alcance |
|---|---|
| Lectura e integridad | [add_entry e inventory](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/motor_sinfonico.py#L40-L116) registran formato, codificación, frecuencia, canales, frames y hashes; rechazan faltantes, formas y geometrías inadmisibles. [scan y read_span](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/audio_dsp.py#L25-L38) comprueban muestras finitas y lectura por bloques. La detección de corrupción depende también de la biblioteca. |
| Conservación | Exige estéreo y no aplica remuestreo, normalización ni corrección automática de fase, polaridad o retardo. Compara hashes antes y después; esto no garantiza protección contra todo cambio concurrente. |
| L/R y resultados | La STFT conserva dos canales y las máscaras se calculan por canal. Hay pesos auxiliares separados por rama. El motor no obliga a que su suma reconstruya el Mix: calcula la diferencia y sus métricas. |
| Modularidad | Hay módulos separados para DSP, M0, M1 y auxiliares; la función [render](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/motor_sinfonico.py#L160-L209) admite un estimador de máscara. M0 es media y M1 usa mediana y ponderaciones de log-razones; esto no equivale a implementar todas las investigaciones. |
| Salida y procedencia | Crea una subcarpeta nueva en la carpeta maestra; guarda dos WAV estéreo Float32 con el título del Mix, y JSON con parámetros, hashes, versiones y métricas. [run y measure](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/motor_sinfonico.py#L212-L311). |
| Duración y recursos | No hay un límite fijo de 30 segundos; lee y procesa en bloques. Eso es una propiedad del código, no una medición de memoria ni una validación de canción completa en Termux. |

## B. Capacidades ampliables y vacíos

1. **Diagnóstico temporal opcional:** las funciones estimate y regions_for existen en audio_dsp.py, pero la acción diagnosticar actual solo inventaría y verifica integridad. No llama a esas funciones: por tanto, el sinfónico no ofrece actualmente un diagnóstico de desplazamiento a través de su interfaz. Podría añadirse por canal como indicio opcional, con UNKNOWN cuando proceda, sin bloquear por correlación y sin corregir señales. La correlación entre un stem y un Mix no demuestra sincronía exacta.
2. **Selección y generación de ramas:** ambas salidas se calculan y escriben en la misma ejecución. Sus apoyos son independientes, pero la máscara principal es compartida y se usa complementariamente antes de aplicar esos apoyos. No existe actualmente una selección de estimadores y pesos principales por rama ni un modo CLI para generar únicamente SDV o únicamente SDI.
3. **Seis investigaciones:** el selector CLI admite exclusivamente M0 y M1; no hay una interfaz general de métodos o etapas que abarque los dominios y las arquitecturas 1–6. M0/M1 son piezas relacionadas con media y robustez, no pruebas de cumplimiento completo de esas investigaciones. Hay que diseñar contratos explícitos de entradas, cobertura, dominio, estado, canal, errores y salida; compatibilidad de cada combinación aún UNKNOWN.
4. **Residual y registro:** el residual Mix − SDV − SDI se calcula para estadísticas, pero la versión actual no exporta residual.wav. procedencia.json guarda una corrida exitosa; la interfaz muestra errores, pero no proporciona un registro JSON completo de fallos y estados UNKNOWN por comprobación. La duración se puede calcular con frames y Hz, pero no se registra explícitamente en segundos.
5. **Geometría e identificación:** el motor exige exactamente 44.100 Hz, dos canales y el mismo número de frames; no hay límite fijo de duración. El esquema 2 requiere 15 entradas concretas; el esquema 1 es histórico. Los modelos y servicios declarados no prueban que una guía proceda realmente del Mix ni que el rol declarado sea correcto. Identificación física por contenido y procedencia real: UNKNOWN.
6. **Uso móvil:** el bloque STFT tiene valor interno fijo de 32 tramas en la CLI, aunque render admite un argumento de bloque en código. No se observó un indicador de progreso durante esa ejecución. Deben medirse tiempo y pico de memoria en Termux antes de afirmar viabilidad móvil o fijar tamaños.
7. **Formato y límites:** acepta WAV PCM/IEEE Float, WAVEX, RF64 y determinados FLAC que identifica la biblioteca. La salida Float32 cumple la preferencia de Will para escuchar; no verifica por sí sola qué hará su aplicación de edición con picos superiores a 1. La validación de datos depende del decoder y no demuestra que una señal no haya sido modificada previamente.

## C. Qué puede exigir cambios estructurales

El flujo actual construye una STFT con FFT y salto fijos, cuatro parejas de entrada, un estimador primario y dos apoyos. Para métodos de Inv. 3–6 que requieran historial, selección de subconjuntos, segmentos temporales, dominios distintos o varios bancos con síntesis propia, no basta con añadir un nombre a la CLI. Sería necesario verificar si se puede conservar el lector, la validación y el registro mientras se refactorizan el procesado y los contratos de etapa. Aún no se ha demostrado que baste un cambio pequeño ni que sea necesario rehacer todo el motor.

Los modelos y los pesos deben poder elegirse de forma independiente por rama cuando el método lo requiera, respetando las condiciones documentadas de cada investigación. Los resultados experimentales y la escucha decidirán su conveniencia.

## D. Comparación con los motores anteriores

| Motor | Aporta | Diferencias frente al objetivo |
|---|---|---|
| Propio/Fusión iniciales | STFT, máscaras por canal, bloques y trazabilidad; de uno a ocho pares. | La misma máscara y su complemento producen ambas salidas. La arquitectura no expone las seis familias de consensos ni un diagnóstico opcional completo. |
| Propio/Fusión Dual v2 | Ramas especializadas, diagnósticos de retardo por canal y residual guardado; se conservan como referencias. | [verify_alignment](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L158-L177) exige evidencia externa y puede bloquear por correlaciones, en contradicción con la política actual del usuario. Sus salidas finales se escriben [en Float64](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L180-L194), frente a la preferencia Float32 de Will. |
| Sinfónico 0.2.0 | Mejor punto de partida documental para las 15 entradas actuales, M0/M1, Float32 y la política sin certificación. | Requiere las ampliaciones descritas arriba y una evaluación de arquitectura antes de integrar otros dominios. |

El documento adjunto no exige que todo consenso esté implementado para aceptar una base. Tampoco se puede afirmar por ello que uno de los motores ya cumple íntegramente todos los requisitos.

## Siguiente etapa propuesta, pendiente de decisión

1. Auditar los contratos de los seis documentos aprobados y trazar qué datos, dominios, memoria, variantes y restricciones necesita cada método, sin modificar sus fórmulas.
2. Diseñar un motor ampliable sobre el sinfónico, con ramas y selección de etapas explícitas, diagnóstico opcional, salida Float32 y procedencia; identificar previamente qué módulos podrían reutilizarse y cuáles necesitarían refactorización.
3. Tras la aprobación correspondiente, verificar mediante pruebas sintéticas, pruebas autorizadas con audio y mediciones reales de recursos en Termux. No tratar una reconstrucción cercana al Mix como medida de calidad de separación.

**Evidencia previa reutilizada:** en el commit f617045 se documentaron 17 pruebas sintéticas aprobadas en Ubuntu en [RESULTADOS_SINTETICOS_F617045.md](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/7d706b70fa8ad2c630847e0067f06e1a5e5c3bea/experimentos/motor_sinfonico/RESULTADOS_SINTETICOS_F617045.md). No se volvieron a ejecutar para esta evaluación y no validan la integración de las seis investigaciones, la escucha ni Termux.

**En esta evaluación:** inspección estática y documentación únicamente. No se modificaron motores ni fórmulas, no se ejecutaron pruebas ni procesamiento de audio. Integración de los seis consensos, rendimiento en Termux y calidad auditiva: UNKNOWN / NOT_EXECUTED.
