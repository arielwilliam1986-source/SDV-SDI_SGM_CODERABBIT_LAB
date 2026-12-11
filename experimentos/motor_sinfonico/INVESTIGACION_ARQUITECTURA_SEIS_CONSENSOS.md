<!-- coderabbit-ai-generated:v1 -->

# Investigación arquitectónica: uno o varios motores para los seis consensos

## 1. Respuesta para Will y Cris

**Recomiendo investigar una infraestructura común con ejecutores especializados seleccionables.** Se presentaría como una herramienta configurable para el usuario, con una ruta de cálculo apropiada para cada método y dominio. Las rutas SDV y SDI podrían configurarse por separado. Es una propuesta para revisar: no significa que los seis consensos deban ejecutarse juntos ni que todas las combinaciones sean válidas.

El Plan Maestro aplaza la decisión definitiva sobre uno, dos o tres motores hasta conocer las dependencias y compatibilidades. La recomendación de este informe es **provisional**, pendiente de diseño detallado y validación posterior. Tampoco predice cuál método sonará mejor.

El motor sinfónico 0.2.0 sirve como **referencia de experiencia y diseño** para esa infraestructura. El Plan Maestro lo conserva archivado junto con Propio Dual v2 y Fusión Dual v2. Corrijo la ambigüedad de mi informe anterior: «adaptar el sinfónico» no debe entenderse como modificar el motor archivado ni copiarlo automáticamente. La reutilización concreta de piezas debe evaluarse y aprobarse antes de una implementación.

## 2. Fuentes y estado

- Requisitos de Will: documento adjunto motor_base.md, SHA-256 ee28b8e288a4ba8afc1bed20e0be02a1f2f89240c33573f8b3b339273165c3d0.
- [Plan Maestro, §§2–3 y 6–7](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/assets/aistudio/Plan_Investigacion_Consensos_SDV_SDI_d52510ea.md), revisión de G-mini_v2 en main 56ba7a8c583a884748159483eed0e42727d50a49.
- [Investigación 1](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_1_Promedios_y_Ponderaciones.md), [2](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_2_Consensos_Robustos.md), [3](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_3_Consensos_Adaptativos_y_Seleccion.md), [4](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md), [5](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_5_Fusiones_Especificas_para_Audio.md) y [6](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/Investigacion_6_Consensos_Hibridos.md).
- [Motor sinfónico 0.2.0](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/81b253ab49d2f44cf39cc7ee7a4d442b86b4e5f8/experimentos/motor_sinfonico/motor_sinfonico.py), [DSP](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/81b253ab49d2f44cf39cc7ee7a4d442b86b4e5f8/experimentos/motor_sinfonico/audio_dsp.py) y [evaluación anterior](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/81b253ab49d2f44cf39cc7ee7a4d442b86b4e5f8/experimentos/motor_sinfonico/EVALUACION_MOTOR_BASE_CONSENSOS.md). Laboratorio base 81b253ab49d2f44cf39cc7ee7a4d442b86b4e5f8.

La incorporación documental de Investigación 6 ya figura en main, en el commit 56ba7a8; su texto y el índice coinciden con los preparados en la incorporación local anterior. El [índice](https://github.com/arielwilliam1986-source/G-mini_v2/blob/56ba7a8c583a884748159483eed0e42727d50a49/public/investigaciones/README.md) marca aprobadas documentalmente las seis líneas. **Observación administrativa:** la cabecera y §8.1 de Investigación 2 todavía dicen «en investigación» y contienen referencias históricas a Investigación 3 como pendiente. No corresponde corregirlas aquí. La aprobación documental no prueba implementación ni calidad auditiva. C7 de Investigación 6 sigue NOT_EXECUTED.

Las consultas a documentación externa realizadas para esta investigación devolvieron HTTP 404; la evaluación se basa en los documentos del proyecto y el código inspeccionado.

## 3. Qué exige cada línea de la arquitectura

| Investigación | Necesidad conceptual | Qué exige al diseño propuesto |
|---|---|---|
| 1. Promedios | Media y ponderación estática, por frecuencia, tiempo o ambas; fusión en onda, STFT compleja o máscaras, según variante. | Aceptar cantidades y roles variables por rama y distinguir señal, espectro y máscara. La versión M0 actual es una media específica de máscaras, no todas las variantes de Inv. 1. |
| 2. Robustez | Medianas, medias recortadas o estimadores como Huber; tratamiento de baja energía y convergencia. | Validar cardinalidad y dominio de cada variante, registrar límites y fallback; mediana o Huber complejos requieren reglas propias. M1 actual usa log-razones y no implementa toda Inv. 2. Con dos estimaciones la mediana no identifica cuál es atípica. |
| 3. Adaptación | Pesos por región, selección, suavizado temporal y algunas variantes fuera de línea. | Mantener estado entre bloques y bordes definidos. El modo bidireccional y Viterbi requieren información futura; pueden necesitar múltiples pasadas o almacenamiento, cuya factibilidad debe medirse. |
| 4. Estadística | Matrices de desacuerdo/covarianza, optimización y variantes probabilísticas. | Acumulación por región, comprobaciones de validez, degeneración y fallbacks; distinguir incertidumbre de calidad real. Algunas variantes supervisadas necesitan datos de calibración independientes; no deben simularse con el propio audio sin justificación. |
| 5. Fusión de audio | Compara onda, STFT compleja, máscaras, ratios y multiresolución. | Proveer rutas de procesamiento y síntesis por dominio, con criterios de compatibilidad, bordes y fase. Una máscara real sobre el Mix y una fusión compleja son operaciones diferentes. |
| 6. Híbridos | Composición limitada de etapas ya definidas: H1, H2 y H3. | Seleccionar explícitamente topología, entradas, dominios y etapas permitidas por la matriz de Inv. 6; validar sus condiciones antes de ejecutar. H1a y H1b tienen reglas distintas para su posible rama temporal. |

Ejemplos de condiciones específicas, sujetos al contrato completo de cada investigación: para los híbridos de Inv. 6, H2 requiere al menos cuatro estimaciones por rama; H3 admite tres con condiciones y su ruta lineal se usa cuando no se cumplen las condiciones de Huber. La matriz de §2.2 restringe H2/H3 a dominios concretos y prohíbe log_ratio_geom después de DES. No hay que combinar todos los métodos por defecto ni reinterpretar estas condiciones como parámetros ya calibrados.

## 4. Comparación de organizaciones

| Organización | Ventajas | Costes y riesgos | Valoración provisional |
|---|---|---|---|
| Un único motor monolítico con todas las fórmulas dentro de un flujo | Una interfaz y despliegue posibles. | Muchas condiciones y estados entrelazados; difícil aislar errores, conservar variantes y comparar algoritmos. Adaptar un flujo fijo de STFT a todos los dominios puede cambiar su semántica. | No lo recomendaría como primer diseño. |
| Una infraestructura común y rutas ejecutoras especializadas | Unifica inventario, integridad, salida y procedencia; cada ruta conserva sus contratos de dominio y estado. Permite una interfaz coherente y comparación por método. | Hay que diseñar límites claros entre rutas y verificar que el código compartido no introduzca dependencias entre ramas o canales. La cantidad de componentes no garantiza menor memoria o mayor calidad. | **Opción recomendada para especificar y evaluar primero.** |
| Varios motores autónomos desde cero | Cada algoritmo puede elegir su flujo y evolucionar por separado; un aislamiento fuerte puede simplificar algunos experimentos. | Duplicar lectores, manejo de errores, reportes y validaciones aumenta el trabajo y puede producir diferencias accidentales en comparaciones. | Útil si un dominio necesita aislamiento que no sea práctico dentro de la infraestructura común; todavía no hay evidencia para exigirlo. |

Un «ejecutor especializado» aquí es una responsabilidad técnica delimitada; no se ha decidido que deba ser un archivo, proceso o programa distinto. Una misma interfaz podría invocar componentes separados y ejecutar solo lo elegido, sin cargar todos los algoritmos en memoria. Eso sigue siendo una hipótesis de diseño, no una medición.

## 5. Propuesta conceptual: una infraestructura, dos ramas y rutas especializadas

1. **Entrada común de solo lectura:** Mix y estimaciones declaradas, con roles, procedencia, formato, frecuencia, L/R, longitud, finitud y hashes. La infraestructura futura deberá admitir cantidades variables, sin convertir las 15 entradas históricas en requisito universal.
2. **Dos ramas configurables:** la instrumental estima lo que se retirará del Mix para obtener SDV; la vocal estima lo que se retirará del Mix para obtener SDI. Cada rama puede elegir sus modelos, cantidad, familia y dominio cuando el contrato elegido lo permita.
3. **Ruta seleccionada por rama:** preparar la representación requerida, ejecutar solo el método o híbrido permitido, y mantener su estado y validaciones propias. Por ejemplo, onda directa no debe convertirse silenciosamente en una máscara STFT; una ruta compleja no debe perder su componente imaginaria por adaptar la interfaz.
4. **Salida:** restar cada estimación del Mix en su dominio compatible y generar la salida elegida con su propia síntesis cuando corresponda. No calcular una rama a partir de la otra ni imponer complementariedad exacta. El residual puede medirse o guardarse cuando corresponda, sin convertirlo en una medida de calidad.
5. **Entrega y registro:** salidas Float32 estéreo nombradas con la canción, en una subcarpeta nueva de su carpeta maestra; documentar entradas, versión, configuración por rama, cobertura, límites, estado, errores y hashes. El mecanismo exacto se especificará más adelante sin cambiar rutas existentes.

El bloque común compartiría **procedimientos**, no el estado mutable de SDV con SDI. Mantendría L/R separados sin downmix. Cuando una investigación proponga pesos compartidos o una métrica conjunta L/R, deberá declararse explícitamente: compartir una señal de decisión puede hacer que un canal influya en el otro aunque no se mezclen sus muestras. La compatibilidad de esas variantes con la instrucción de Will de no obligar a compartir pesos debe resolverse antes de implementarlas; no debe presentarse como independencia total por defecto.

## 6. Qué aporta y qué no permite todavía el sinfónico 0.2.0

**Experiencia que puede orientar el diseño:** lectura estéreo por bloques, integridad y hashes, comprobación de geometría y finitud, síntesis OLA, selección M0/M1, pesos auxiliares, exportación Float32, directorios separados y procedencia.

**Brechas observables en el código:**

- El esquema 2 fija cuatro parejas y seis señales auxiliares; no es un contrato de entradas variables para todas las investigaciones.
- La STFT, el salto y el bloque de la CLI son fijos; la rutina actual calcula una máscara base compartida para las dos ramas antes de sus apoyos. No selecciona libremente dominio, estimador principal y cantidad de entradas por rama.
- Se producen ambas salidas en una corrida. El residual se mide, pero no se exporta como WAV. El diagnóstico de interfaz inventaría integridad y no ejecuta el estimador de retardo que existe en el módulo DSP.
- M0 y M1 actuales, así como el formato de sus salidas, son referencias concretas; no equivale a disponer de todas las variantes de Inv. 1 y 2. Las investigaciones 3–6 no están implementadas por seleccionar M0/M1.

Los motores previos permanecen archivados. Determinar si alguna pieza puede reutilizarse literalmente sin romper contratos, o si es preferible diseñar un componente equivalente, exige una revisión posterior. No hay base para prometer una adaptación mínima ni para afirmar que reconstruir todo es inevitable.

## 7. Riesgos y decisiones pendientes

### Alineación y documentación anterior

La decisión más reciente de Will y el documento adjunto permiten **diagnósticos opcionales** y no exigen certificados externos de alineación ni bloqueo por correlación. Sin embargo, las secciones 6.1 de Inv. 3 y 2.3 de Inv. 5, y las referencias heredadas de Inv. 4, todavía describen acreditación obligatoria o rechazos por metadatos. Inv. 6 §6.1 ya distingue esa política de las condiciones internas de síntesis de H1.

Esto es una **contradicción documental pendiente**. No debe traducirse en un bloqueo de alineación que Will ya retiró ni corregirse silenciosamente en las investigaciones aprobadas. La autorización posterior y la revisión documental deberán establecer cómo armonizarla. La alineación y la fase siguen siendo físicamente relevantes; un diagnóstico inconcluso no las demuestra. Las condiciones internas de H1, incluyendo cobertura NOLA, roundtrip y ausencia o compensación del retardo entre bancos, son un problema distinto de certificar los archivos de entrada.

### Otros riesgos

- Un consenso puede eliminar una voz o cola que solo conserva una guía; que varios modelos coincidan no prueba que sean independientes ni correctos.
- Fusionar ondas o espectros complejos con fases distintas puede cancelar contenido. La máscara real tiene otras limitaciones; ninguna ruta está demostrada superior aquí.
- Ventanas, solapes, memoria temporal y límites de bloques deben quedar especificados para cada método; filtros multirresolución requieren controles internos de síntesis.
- El trabajo por bloques no garantiza memoria constante para todas las variantes: la pasada inversa o la optimización global pueden necesitar varias pasadas o archivos temporales. Tamaño real, duración, almacenamiento y consumo en Termux siguen UNKNOWN.
- Es posible ofrecer configuraciones por canción sin crear un motor por género ni afirmar que un perfil funcionará para todas. Los perfiles solo se establecerían tras comparar y escuchar.

## 8. Plan posterior para decidir con evidencia

1. Resolver con Will y Cris las contradicciones documentales de entrada, pesos L/R y estado de Inv. 2; registrar qué contratos se mantienen. No cambiar fórmulas ni calibrar valores en esta etapa.
2. Especificar la interfaz común, sus rutas y la matriz familia × dominio × cardinalidad × rama × estado; identificar explícitamente las combinaciones rechazadas o todavía sin definir.
3. Si se autoriza una implementación futura, comenzar con una ruta simple y reproducible, compararla con las referencias originales y añadir gradualmente rutas o ejecutores. No modificar los motores archivados. Cubrir casos sintéticos, bordes, silencio, NaN/Inf, canales, datos insuficientes, bloques, fallbacks y protección de entradas.
4. Con autorización para audio, comparar las variantes en las mismas canciones y pasajes sin modificar el Mix, manteniendo separados reconstrucción, separación y escucha estéreo. Contrastar los híbridos con sus componentes simples por ablación. Medir tiempo y pico de memoria en Termux con archivos completos y configuraciones registradas.
5. Volver a la pregunta de Will con la evidencia: si una ruta requiere dependencias, memoria o contratos incompatibles con la infraestructura común, evaluar un motor separado; si las rutas comparten bien la infraestructura y conservan resultados comparables, considerar una sola herramienta configurable.

**Estado de esta investigación:** recomendación arquitectónica documental; no se implementaron motores, no se ejecutaron pruebas experimentales ni procesamiento de audio. Calidad perceptual, rendimiento y decisión definitiva sobre cantidad de motores: UNKNOWN / NOT_EXECUTED.