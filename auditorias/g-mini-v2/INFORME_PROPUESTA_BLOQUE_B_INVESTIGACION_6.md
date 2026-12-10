<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — propuesta de corrección del Bloque B

**Estado:** en investigación; sin aprobación documental, implementación, ejecución experimental ni evaluación auditiva. Propuesta para revisión técnica.

**Preimagen:** [Investigación 6 en `9af8b65`](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_6_Consensos_Hibridos.md), con la [propuesta del Bloque A](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/08e11d4389d5ace7bcb31dfd2320e02776a6970f) y el [cierre H6-08](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/a57c97e85b7785dceddefb92657908a760d01c64), en ese orden. [Auditoría independiente](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/commit/61c5a8423c127536368c04b5d577686e56448d39). El [diff exacto](./propuesta_bloque_b_investigacion_6.diff) contiene el texto anterior y el corregido completos. Las líneas indicadas abajo corresponden a la preimagen.

## CR6-01 — H2: reducción y transición

**Ubicación:** §§1.3, 3.2, 4, 5.2 y 6.2, líneas 91, 210, 217–220, 254, 282 y 312.

**Antes:** se afirmaba «reduciéndose exactamente a Inv. 3 puro» al desactivar el descuento local. Un apartado calificaba de opcional el suavizado entre macroventanas y otro de obligatorio.

**Propuesta:** con `alpha_red=0` se recupera el prior de la banda y ventana, y por tanto el peso instantáneo de Inv. 3 al mantener sus descriptores y parámetros. H2 aplica una sola vez el operador contextual de [Inv. 3 §3.3](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_3_Consensos_Adaptativos_y_Seleccion.md#L221-L248). No hay suavizado adicional del prior ni reinicio al cambiar de estado. Para afirmar identidad se cotejan soporte temporal y frecuencial, estados de entrada a cada pasada, filtros, bordes, normalización, interpolación y operador final. Si la referencia carece de un operador, hay que demostrar invariancia de los pesos a ese operador. Se aplica esta distinción también a Inv. 1 con `beta=0` e Inv. 4 Mod. 1B con `beta=0` y `alpha_red=1`.

**Justificación:** con el mismo peso instantáneo 0,5 y coeficiente EMA 0,5, estados previos de 0,8 y 0,5 producen 0,65 y 0,5. El filtro de bandas y la interpolación pueden mezclar aportes de una banda aún activa; la EMA bidireccional también depende de la pasada inversa. La desactivación cambia el prior local y deja que el operador declarado determine la transición.

## CR6-02 — H3: soporte, pesos y rutas

**Ubicación:** §§1.3, 2.1, 3.2, 4, 5.2 y 6.2–6.3, líneas 97, 121, 228–239, 253–254, 282, 313 y 321.

**Antes:** la ruta lineal usaba pesos suavizados, mientras inicialización, objetivo e iteraciones Huber usaban pesos DES instantáneos. Se afirmaba que el retorno a la media reproducía la ruta lineal.

**Propuesta:** conservar DES como decisión de elegibilidad. Suavizar el vector completo de pesos instantáneos, interpolarlo y proyectar sobre el conjunto actual de la banda del bin. Normalizar la masa admisible; si es cero, usar el vector DES instantáneo de esa banda. El soporte efectivo es el de los pesos positivos tras esa operación. El peso de salida de quien deja el conjunto es cero desde ese bin. Las entradas y reentradas toman el peso suavizado correspondiente; el estado interno sigue continuo y la proyección no se realimenta. Ambas rutas y la inicialización por media usan los mismos pesos efectivos; Huber los multiplica por sus factores IRLS y renormaliza en cada paso. Soporte, pesos base y escala se mantienen fijos durante IRLS.

**Justificación:** el mismo vector normalizado da la misma media, con el mismo orden de suma. La proyección evita que el suavizado reincorpore un modelo excluido y puede causar un salto de soporte; esta decisión específica de H3 puede diferir de Inv. 3 Var. 2. La inicialización por mediana de la ablación no tiene garantizada la identidad con la ruta lineal.

## CR6-03 — H2: configuración, matrices y fallos

**Ubicación:** §§1.3, 3.2 y 6.2–6.3, líneas 91, 196, 198–207, 312 y 321. El párrafo aceptado de H6-08 (línea 199) queda intacto.

**Antes:** coexistían rechazo y retorno al prior para `K<4`. El límite de condición aparecía referido tanto a Omega regularizada como a la correlación regularizada.

**Propuesta:** rechazar antes de procesar la configuración H2 con `K<4`. Para una configuración admitida, detener solo la etapa local ante el primer fallo aplicable: datos o energía no finitos; energía finita insuficiente; observaciones insuficientes; matriz no finita o diagnóstico degenerado de H6-08; regularización o normalización inválida; correlación regularizada mal condicionada; ESS inválido; QP inválido o no convergente. Comprobar denominadores antes de dividir. El ESS usa la correlación de discrepancias sin regularizar; el QP usa la regularizada, que debe ser finita, simétrica, definida positiva y cumplir `max_cov_cond` en norma 2. ESS alto omite el QP sin marcar fallo. Los motivos y el retorno directo al prior quedan separados.

**Justificación:** [Inv. 4 §3.2–3.3](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_4_Consensos_Estadisticos_y_Probabilisticos.md#L165-L220) distingue las matrices. Por ejemplo, una matriz diagonal positiva con diagonales de escalas distintas puede tener condición alta y dar la identidad al normalizar. En H2 se verifican la finitud y las diagonales de Omega regularizada para construir la correlación con seguridad; un segundo límite de condición descartaría casos por escala aunque la matriz que entra al QP sea apta. No se introducen umbrales numéricos ni nuevas cardinalidades.

## CR6-05 — Huber IRLS: empate y terminación

**Ubicación:** §§3.2 y 6.2–6.3, líneas 240–242, 313 y 321.

**Antes:** §3.2 permitía igualdad tras converger mediante «o ≤ tras convergencia»; §6.2 exigía mejora estricta.

**Propuesta:** para cualquier candidato final válido exigir `J(candidato) < J(inicialización)`, con el mismo objetivo y escala. Si empata, empeora o el cálculo es inválido, conservar la inicialización y registrar la causa. La terminación por tolerancia del iterado se distingue del agotamiento de iteraciones; una mejora al agotar el presupuesto puede aceptarse sin declarar convergencia. Un empate no permite declarar meseta ni estimaciones idénticas.

**Justificación:** con pesos equilibrados y observaciones suficientemente separadas, dos residuos pueden permanecer en las colas lineales con pendientes opuestas y objetivo constante pese a estimaciones distintas. Retener la inicialización define un único resultado ante empate. Se conserva la protección de [Inv. 2 §6.3A](https://github.com/arielwilliam1986-source/G-mini_v2/blob/9af8b65773985fa6f3b6bec397250a28e540f57b/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L260-L273) al agotar iteraciones y se declara explícitamente su extensión a H3 también cuando se cumple la tolerancia.

## Alcance y dependencias

- La suficiencia operativa pendiente de H6-08, los parámetros heredados y los perfiles de las comparaciones futuras siguen abiertos. La equivalencia aquí es matemática y está condicionada por el operador y su configuración; no es una garantía de identidad binaria entre programas. Los algoritmos numéricos y tolerancias pendientes no se fijan en este bloque.
- No se modifica H6-08 ni CR6-04, 06, 07 o 10; tampoco los hallazgos reservados, Investigaciones 1–5, H1, H4 ni el estado del documento. Los cambios en las referencias internas se limitan a aplicar las cuatro reglas de H2/H3.
- Archivos añadidos al laboratorio: `INFORME_PROPUESTA_BLOQUE_B_INVESTIGACION_6.md` y `propuesta_bloque_b_investigacion_6.diff`, ambos en `auditorias/g-mini-v2/`. El parche afecta solo a `public/investigaciones/Investigacion_6_Consensos_Hibridos.md` en una copia temporal. No se modifica ni se publica el documento de G-mini_v2.
- Comprobación documental: el diff pasa la comprobación de aplicación sobre la preimagen y la reversión reproduce esa preimagen. No se implementaron ni ejecutaron motores, pruebas o audio.
