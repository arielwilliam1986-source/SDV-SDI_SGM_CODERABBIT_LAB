<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — Bloque C: CR6-09 y CR6-11

**Estado:** propuesta para auditoría independiente. Investigación 6 sigue en investigación, sin aprobación documental conjunta, implementación, ejecución ni evaluación auditiva.

El [diff incremental](./propuesta_bloque_c_investigacion_6.diff) parte de Investigación 6 en `9af8b65773985fa6f3b6bec397250a28e540f57b` con los parches publicados, en orden: Bloque A (`08e11d4`), H6-08 (`a57c97e`), Bloque B (`8c232fd`), corrección CR6-03 (`4064474`), calibración (`6911e4c`) y terminología (`66eb913`). El diff muestra el antes y después completos. Las líneas citadas corresponden a esa preimagen.

## CR6-09 — El piso del prior no se transfiere a los pesos finales

**Ubicación:** §3.2, H2, líneas 212 y 216; §4, riesgo 1, línea 255; y referencia cruzada imprescindible en §1.3, resumen de DES, línea 96.

**Hecho matemático.** Con pesos de suma uno, un piso uniforme requiere $K w_{\min}\le1$. La mezcla convexa del prior base y el vector estructural admisible conserva un piso común: cada componente de ambos vectores es al menos $w_{\min}$. Volver al prior base conserva su propio piso. La regularización del objetivo no aporta esa garantía por sí sola: aquí importa la restricción del simplex del QP.

**Contraejemplo.** Si el prior efectivo de un modelo es justo $w_{\min}>0$ y su factor exponencial es menor que el de los demás, la media ponderada de los factores supera el suyo. Por tanto, el softmax da a ese modelo un peso menor que $w_{\min}$ pese a mantenerlo positivo en aritmética exacta. Un promedio convexo posterior conserva las cotas que ya cumplen todas sus entradas y estados; no restaura la cota anterior al softmax. La normalización a suma uno tampoco impone ese mínimo.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:2116fa80f2db18c7869f5fba572a7f8f3b8634d8d3833cef965d4752050300fc -->

**Corrección propuesta.** Sustituir la alusión a un piso final por las garantías concretas del prior y del simplex final. En DES (Inv. 3, Variante 2), los modelos fuera del subconjunto actual reciben peso cero en el softmax instantáneo. Tras el suavizado temporal y la renormalización, un modelo excluido puede conservar temporalmente peso del estado anterior. En H3, la proyección posterior sobre el subconjunto actual, ya definida en §3.2, pone ese peso final a cero. La exclusión depende del puntaje total, que incluye el prior, y del margen de competencia; por sí sola no demuestra incompatibilidad física con el Mix. Por ejemplo, con descriptores iguales, una diferencia en el logaritmo del prior puede superar el margen. La referencia del resumen de DES se corrige para evitar esa contradicción sin cambiar su procedimiento, soporte ni parámetros. Un peso positivo tampoco garantiza preservar un detalle: pueden intervenir la amplitud, la fase y las transformaciones posteriores.

<!-- /coderabbit-ai-generated:v1 -->

**Coherencia documental.** Se conserva la combinación de Inv. 1, y no se trasladan los pisos de escala de Inv. 2 a pesos. Se mantiene el softmax y DES de Inv. 3, la restricción del vector estructural de Inv. 4 y la distinción entre pesos y resultado físico de Inv. 5. No se añade un piso final ni una proyección.

## CR6-11 — Una distancia entre pesos no mide el efecto de una etapa

**Ubicación:** §5.2, líneas 283–284, con una aclaración inmediatamente después del indicador.

**Antes:** una distancia media de pesos casi nula se trataba como motivo suficiente para declarar inerte y suprimir una etapa. **Propuesta:** conservar el indicador como diagnóstico y evaluar por separado la diferencia de salida.

**Deducción matemática.** Con las mismas entradas $Y_k$ y una combinación lineal, $\Delta Y=\sum_k \Delta w_kY_k$. Cuando ambos vectores suman uno, transferir un peso $\varepsilon$ del componente 2 al 1 da $\Delta Y=\varepsilon(Y_1-Y_2)$. Si ambos componentes son idénticos, la salida no cambia por esa transferencia. Si difieren mucho localmente en magnitud o fase, la misma transferencia puede producir una diferencia mayor. Una media global pequeña puede diluir un cambio en una consonante o un ataque breve. En rutas con otras transformaciones, esa identidad no sustituye la comparación de la salida final. Con el mismo Mix, la resta final invierte el signo de la diferencia del consenso, pero no su magnitud.

**Evidencia futura.** Comparación pareada con y sin la etapa, conservando los factores ajenos a la ablación y su alcance por rama, canal y región. La diferencia de señal y su energía informan sobre el cambio medido; una conclusión perceptual requeriría escucha controlada. La identidad exacta requiere una demostración bajo condiciones explícitas o igualdad verificada para las entradas evaluadas. Si se quiere declarar despreciable un efecto, deben definirse antes el alcance y los criterios pertinentes. No se fijan umbrales ni se presentan resultados.

## Alcance y verificación

El parche cambia exclusivamente las afirmaciones de CR6-09 y CR6-11 en la copia temporal. Se verificaron su aplicación, su reversión exacta y la ausencia de cambios fuera de los puntos indicados. Ningún otro hallazgo, arquitectura, investigación aprobada ni estado administrativo fue modificado. Las ablaciones y su evaluación quedan pendientes; no hubo implementación, pruebas experimentales, motores ni audio. Solo se publican este informe y su diff en el laboratorio; G-mini_v2 permanece intacto.
