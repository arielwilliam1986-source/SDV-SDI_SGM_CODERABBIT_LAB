<!-- coderabbit-ai-generated:v1 -->

# Diseño comparativo de máscaras M0, M1 y M2

**Proyecto:** SDV-SDI_SGM · **Repositorio:** SDV-SDI_SGM_CODERABBIT_LAB
**Diseño documental:** ENTREGADO PARA AUDITORÍA DE CRIS · **Implementación:** `NOT_AUTHORIZED` · **Ejecución de audio y pruebas:** `NOT_EXECUTED`.

## 1. Qué se compara

La pregunta es si, con los mismos cuatro pares de guías y el mismo Mix, cambiar solamente el cálculo de la **máscara vocal base** cambia de forma útil el SDV y el SDI. Los candidatos son M0 (media actual), M1 (log-razones robustas de Propio) y M2 (mezcla de tres componentes de Fusión). No se comparan corridas completas de los tres motores históricos, ni se infiere un ganador.

### Fuentes del código

| Referencia fijada | Qué se cotejó |
| --- | --- |
| Sinfónico, `3a4a1ea3f93e9375082e6df650096892c70b9ffd` | [Máscaras, umbral y perfiles][sin-mask]; [lectura por bloques, STFT y síntesis][sin-dsp]; [manifestación de roles][sin-manifest]; [cálculo base, apoyos, exportación y residual][sin-run]. |
| Dual v2, `9b8e7909042b79000efd336e6c888cb77c1ebf3c`, copia de Elis | [Lanzador Propio][own-cli] y [lanzador Fusión][fusion-cli] seleccionan el modo; el [ejecutor v2][dual-v2] invoca el [motor Dual de base][dual], que selecciona `own_mask` o `fusion_mask` de [motor_base.py][shared]. |
| Continuidad documental | [Investigación de las cuatro familias][families]: describe parentesco y diferencias arquitectónicas. Por sí sola no acredita independencia ni complementariedad en estas mezclas. |

En el Dual original, las parejas artificiales para Reverb Removal son vocal/instrumental `(X−B, B)` y `(X−(A−D), A−D)`; para Karaoke son `(E, X−E)` y `(C+D, X−(C+D))`. Cada alternativa principal se estima con **una sola pareja**; se promedian alternativas y modelos por rama. Distintos pares de apoyo usan dos modelos: instrumental y su complemento para SDV, vocal y su complemento para SDI. [branch_masks][dual]. El 75 % de Dual da prioridad a esas ramas de Reverb/Karaoke; en el sinfónico la prioridad corresponde a la base de cuatro familias. Los porcentajes externos de Dual no se trasladan. Tampoco se traslada la [finalización de Dual v2][finals]: `SDV_F = Mix − SDI_base + signo·RES_base`, con `SDI_F = Mix − SDV_F − RES_base` o `Mix − SDV_F`. La evaluación propuesta usa el DSP y los WAV Float32 del sinfónico.

## 2. Contrato común

Sea $X$ la STFT compleja del Mix y $V_j,I_j$ las STFT de los pares vocal/instrumental **exportados** por BS-Roformer, Mel-Band Roformer, BS PolarFormer y Sub-RoFormer, en ese orden. No son las máscaras internas de esos modelos. Se opera en un punto $(c,f,t)$ (canal, bin de frecuencia y trama) salvo cuando M1 toma vecinos de frecuencia. Definir $a_j=|V_j|$, $b_j=|I_j|$, $p=1{,}8$, $d_j=a_j^p+b_j^p$ y $J=\{j:d_j>10^{-10}\}$, con $n=|J|$. Este umbral es sobre la **suma de magnitudes elevadas a p** en la STFT del motor; no es potencia física, dBFS ni el umbral de un bin del Mix. Cero guías válidas en un punto equivale a **máscara base 0,5** ahí. Archivos faltantes, entradas no finitas o incompatibles no se convierten en votos ausentes: se rechazan conforme al contrato de entrada. La abstención es local a un par presente.

Cada método entrega una máscara vocal real $B\in[0,1]$; la base instrumental es $1-B$. Se calcula una sola vez y se comparte entre ramas. Se impone la complementariedad en esta **base**, aunque M2 no sea simétrico al intercambiar voz e instrumental; no se debe volver a ejecutar M2 con entradas invertidas para obtener la otra base.

| Variable | Valor que se congela por comparación |
| --- | --- |
| Mix, guías y procedencia | Mismos bytes y SHA-256 de Mix, ocho guías base, auxiliares, manifiesto y evidencia; mismos roles, orden, versiones de modelos, opciones y preparación previa. Si se desconoce la versión, registrar UNKNOWN y conservar el hash del WAV/FLAC. Registrar guías duplicadas aunque el nombre difiera; no eliminarlas ni cambiar sus pesos durante el A/B/C. |
| Alineación y canales | Misma geometría, evidencia externa de desplazamiento nulo por canal y diagnóstico indicativo del sinfónico. Igual número de muestras por sí solo no demuestra alineación. Sin corrección automática de ganancia, EQ, polaridad, retardo, downmix ni remuestreo dentro del motor. Procesamiento L/R independiente; no se promedian máscaras entre canales. |
| DSP y salida | 44.100 Hz, FFT 4096 (2049 bins), salto 1024, Hann periódica, centrado y relleno con ceros fuera de la entrada, bloque de 32 tramas, misma OLA con suma de ventanas al cuadrado y mismo exponente. Misma longitud de la canción, cálculo Float64/Complex128, conversión final WAV IEEE Float32 estéreo y nombres establecidos. Fijar versiones de Python, NumPy y libsndfile por lote comparable. |
| Apoyos y perfiles | Reverb Removal EVF (`Instrument`) para retirar instrumental; Karaoke EVF (`Vocals Full`) para retirar voz. Mismo cálculo actual y mismos pesos efectivos. Comparar M0/M1/M2 primero dentro de `base-sola`; repetir dentro de cada perfil vigente en lotes separados. No cambiar método y perfil en la misma comparación. |
| Residual, métricas y publicación de corridas | Misma fórmula, medición sobre WAV finales y sin reconciliación. Si se autoriza implementar, registrar identificador del estimador, revisión y hashes con la salida; usar subcarpetas nuevas. |

Los perfiles listan pesos **base / auxiliar**, por rama:

| Perfil | SDV · Reverb Removal | SDI · Karaoke |
| --- | --- | --- |
| `base-sola` | 100 / 0 | 100 / 0 |
| `denso-duro` | 75 / 25 | 75 / 25 |
| `voces-multiples` | 75 / 25 | 2/3 y 1/3 |

Para cada apoyo $G$, se conserva el cálculo de M0 para el par objetivo/resto $(G,X-G)$, y se promedian los apoyos válidos del grupo. Denominar $A_R,A_K$ a las máscaras de retirada instrumental y vocal de ambos grupos, y $r,k$ a los pesos auxiliares **locales**: los del perfil donde hay apoyo válido y cero donde falta. En un punto, SDV conserva $u=B+r(1-A_R-B)$; SDI conserva $v=1-B+k(B-A_K)$. Los espectros de síntesis son $uX$ y $vX$. Algebraicamente, antes de síntesis:

$$
X-uX-vX=[r(B+A_R-1)+k(A_K-B)]X.
$$

Con base sola, el residual espectral es cero; con pesos locales iguales, la contribución de $B$ se cancela en la suma, aunque cambien los stems. Con pesos distintos o un hueco de evidencia auxiliar, cambiar $B$ puede cambiar el residual aunque su fórmula siga intacta. El motor mide `Mix − SDV − SDI` al releer los WAV Float32; considerar allí el redondeo. Una reconstrucción excelente no demuestra ni limpieza ni fidelidad de cada stem.

## 3. M0 — Consenso aritmético actual

Para $j\in J$, $m_j=a_j^p/d_j$. Si $n>0$, $B_0=\sum_{j\in J}m_j/n$; si $n=0$, $B_0=0{,}5$. El código aplica el umbral estricto, excluye los inválidos del numerador y del conteo y no suaviza ni pondera por fase. Con $n=4$, cada par tiene un cuarto de peso. Promediar máscaras después del cociente no equivale a calcular un cociente después de promediar magnitudes, ni a promediar WAV. La escala común de un par no cambia su cociente si no cruza el umbral, pero un desequilibrio de ganancia entre los dos stems sí lo cambia. [ratio y consensus][sin-mask].

## 4. M1 — Propio Dual adaptado

**Original.** [own_mask][own] toma todos los pares entregados; no descarta bins de baja evidencia antes de estimar. Calcula logaritmos naturales con piso aditivo $\epsilon_L=10^{-10}$ en unidades de magnitud:

$$
\ell_j=\ln(a_j+\epsilon_L)-\ln(b_j+\epsilon_L),\qquad
\mu=\operatorname{mediana}(\ell_j),\qquad
w_j=\frac{1}{1+|\ell_j-\mu|},\qquad
g=\frac{\sum w_j\ell_j}{\sum w_j}.
$$

Luego $h=1/(1+\exp[-\operatorname{clip}(p g,-40,40)])$. Suaviza **después** de la sigmoide, solo en frecuencia y con bordes replicados:
$$
B_1(f)=\operatorname{clip}[0{,}25h(f-1)+0{,}50h(f)+0{,}25h(f+1),0,1].
$$
Sin el piso ni el recorte, para un solo par la sigmoide de $p\log(a/b)$ equivale al cociente de M0 **antes del suavizado**. La media ponderada de log-razones combina razones de forma geométrica, por lo que no equivale a promediar cocientes.

**Adaptación propuesta.** Aplicar mediana y pesos solo a $J$; con número par, la mediana es la media de las dos observaciones centrales. Mantener las constantes, el orden de operaciones, el eje de suavizado, los coeficientes y el borde. En un bin central sin evidencia devolver 0,5, aun con vecinos informativos. En un bin central válido eliminar las posiciones vecinas sin evidencia y dividir por la suma de coeficientes válidos restantes. En los extremos, tanto el valor como su indicador se replican. Si los cuatro pares son válidos en el bin y sus vecinos, coincide con el núcleo original alimentado con cuatro pares; con huecos, la adaptación evita propagar evidencia al bin vacío y que el 0,5 artificial diluya al válido. Se mantiene la misma ventana STFT/OLA; el suavizado es **parte de M1** y se registra como tal. Una comparación posterior con el suavizado aislado podría atribuir su efecto, pero no pertenece a la matriz inicial.

**Comportamiento esperado.** Con dos log-razones válidas, ambas distancias a la mediana son iguales y $g$ es su media. Con cuatro, un único valor lejano suele pesar menos; con dos grupos de dos bien separados no se identifica cuál fuente es correcta. Guías correlacionadas pueden desplazar la mediana, y una guía atípica que conserva una voz real también puede perder peso. Cerca del piso, el término aditivo encoge log-razones hacia cero; suavizar puede difuminar armónicos o pequeños detalles próximos a un bin dominado por voz o instrumento. Magnitudes invariantes a rotaciones unitarias por par y bin con geometría fija, sin que ello legitime invertir polaridad o modificar una entrada.

## 5. M2 — Fusión Dual adaptada

**Original.** [fusion_mask][fusion] usa tres estimadores; los pesos internos son 50/35/15, distintos de los porcentajes exteriores del perfil. $W(a,b)$ es $a^p/(a^p+b^p)$ cuando el denominador supera el `EPS` de **Dual**, $10^{-20}$, y 0,5 en caso contrario.

1. **Magnitudes primero:** $P=W(\operatorname{media}(a),\operatorname{media}(b))$. Si un modelo tiene magnitudes mucho mayores, puede dominar esta parte aun con el mismo número de votos.
2. **Acuerdo de máscaras:** $m_j=W(a_j,b_j)$. Para más de un par, $q_j=\max[10^{-6},1-\sum_{h\ne j}|m_j-m_h|/(n-1)]$ y $Q=\sum q_j m_j/\sum q_j$. Para un par, $Q=m_1$. Con dos, los pesos son iguales por simetría; con cuatro, los duplicados o el error común pueden fabricar acuerdo. El suelo $10^{-6}$ evita una suma nula, no mide fiabilidad.
3. **Módulo acotado de una razón compleja:** $V_c=\operatorname{media}(V)$, $I_c=\operatorname{media}(I)$, $D=V_c+I_c+10^{-3}(|V_c|+|I_c|)+10^{-12}$. Con $|D|>10^{-20}$, $C=\operatorname{clip}(|V_c/D|,0,1)$; en otro caso, $C=0$, como en la división con salida cero del código. Los dos términos sumados a $D$ son **reales positivos**, no una regularización alineada con la fase del denominador.

Salida original: $B_2=\operatorname{clip}(0{,}50P+0{,}35Q+0{,}15C,0,1)$. $p=1{,}8$ interviene en $P,Q$, no en $C$. No hay suavizado entre bins.

**Adaptación propuesta.** Usar solo $J$ en los tres componentes; $n$ es local. Para $n=0$, devolver 0,5 sin calcularlos (el original, con parejas todas nulas, da 0,425: $P=Q=0{,}5$ y $C=0$). Para $n>0$, conservar fórmulas, pesos internos y guardas de la rutina. Los cocientes por modelo usan $J$ de sinfónico para participar; el $10^{-20}$ de Dual pertenece a sus guardas internas y no redefine la evidencia. Con cuatro votos válidos coincide con el núcleo original sobre esos pares. Con uno, $P=Q=m_j$ pero M2 aún puede diferir de M0 por $C$. La adaptación mantiene $1-B_2$ como base instrumental; no importa la mezcla independiente de las ramas Dual.

### Riesgos propios del componente complejo

- $V_c+I_c$ puede ser pequeño por cancelación vocal/instrumental; $V_c$ también puede cancelarse entre familias aun si todas detectan voz. La suma real del denominador puede aumentar o **reducir** su módulo según la fase. Superar $10^{-20}$ no implica que el cociente sea estable: un denominador pequeño puede saturar $C$ a 1, o activar la salida 0 si cae por debajo de la guarda. Incluso rotar conjuntamente ambas estimaciones puede cambiar $C$ por los sumandos reales.
- Si $V_c$ e $I_c$ no se comportan como contribuciones coherentes del mismo Mix, su cociente no mide proporción física. La fase puede variar con el modelo, con recortes o por retardos pequeños que la correlación de ventanas no resuelve por completo. La máscara resultante sigue siendo **real** y aplicada a $X$: M2 no transfiere una fase compleja al Mix ni promete reconstruir una fuente aislada. Fase de cada coeficiente no nulo antes de iSTFT no equivale a fase idéntica tras volver a analizar el WAV.
- Con $P,Q$ fijos, recorrer todo el rango de $C$ cambia $B_2$ hasta **0,15** (menos en la rama cuando el apoyo toma parte del peso). Aun diferencias de ese tamaño pueden concentrarse en zonas audibles o aparecer como modulación. Registrar, para la futura evaluación, tasa de guarda, saturación, y cuantiles de $|D|/(|V_c|+|I_c|)$ donde el denominador de ese diagnóstico sea positivo; mirar también energía del Mix afectada por canal. Son indicadores, no umbrales de aceptación calibrados.
- Un suelo relativo o sustituir $C$ por un valor neutro cuando se cancela son **variantes nuevas**. Alterarían la definición heredada y no se incorporan silenciosamente a M2. Si aparecen valores no finitos o problemas de representabilidad, detener y diagnosticar; no esconderlos mediante el recorte.

## 6. Arquitectura y pseudocódigo documental

**Flujo:** validación única de entradas y alineación → bloque STFT común → estimador base M0/M1/M2 → dos complementos base → fusión con apoyos actuales → síntesis OLA y WAV → métricas y procedencia.

Pseudocódigo por etapas, sin interfaz nueva ni implementación propuesta en el repositorio:

1. Leer, verificar la evidencia de alineación y cotejar los hashes según el flujo actual; si hay incompatibilidad, detener. El motor no desplaza audio. Fijar perfil y método para toda la corrida.
2. En cada bloque, calcular $X$ y obtener los cuatro pares en el orden fijo sobre la misma rejilla. En cada canal/bin/trama identificar $J$. Para M0 acumular cocientes y conteos. Para M1 calcular $\ell$, mediana, pesos, sigmoide y suavizado solo por frecuencia. Para M2 acumular magnitudes y espectros, obtener $P,Q,C$, y combinarlos. Aplicar el caso de ausencia de evidencia en el estimador elegido.
3. Usar $B$ y $1-B$ como base vocal e instrumental. Evaluar los apoyos con el mismo `consensus` actual. Aplicar exactamente `blend` por rama; si el apoyo local se abstiene, conservar la base. No sustituir los estimadores dentro de `blend`.
4. Sintetizar y medir ambas salidas con el mismo flujo. Registrar la versión exacta de la definición evaluada y sus diagnósticos por bloque de forma agregada, sin almacenar espectrogramas de la canción en memoria. En esta etapa no se crea selector de método ni se ejecuta el flujo.

## 7. Plan de pruebas sintéticas — NOT_EXECUTED

Primero probar tensores pequeños con expectativa calculada a mano y oráculo independiente; después fixtures estéreo generadas, con señales aisladas conocidas, y recorrido completo en una autorización posterior. Las pruebas propuestas no sustituyen la escucha.

| Caso | Aserción propuesta o diferencia esperada |
| --- | --- |
| Umbral y finitud | Todos nulos: 0,5 en los tres adaptados; con el original Dual Fusión como oráculo separado, 0,425. Probar por debajo, exactamente en y por encima de $10^{-10}$ con un oráculo del denominador; probar $n=0,1,2,3,4$ en un mismo bloque y NaN/Inf como rechazo. |
| Cociente y orden de operaciones | Con par vocal puro e instrumental puro de igual escala, M0 da 0,5; pares vocales idénticos válidos dan M0=1 cuando (b=0). Usar magnitudes desiguales para distinguir (P) de la media de cocientes. Validar M1 antes y después de suavizar, incluido el recorte de su argumento, y M2 por componentes con un caso $n=1$ distinto de M0. Con todos los pares válidos, cotejar M1 y M2 con las funciones Dual fijadas sobre el mismo tensor. |
| Discrepancia y dependencia | Cuatro votos incluyendo un aislado; repetir con dos grupos de dos y con copia de tres guías sesgadas. Comprobar la fórmula del peso, no exigir superioridad perceptual. Comprobar permutaciones de guías dentro de tolerancia de redondeo y que duplicar archivos en roles válidos no se interprete como independencia estadística. |
| Fase y saturación | Contrastar $V_c=1,I_c=1$ con $V_c=1,I_c=-1$ en una rejilla controlada. Las magnitudes coinciden para M0/M1; en M2 $C$ pasa de $1/(2+0{,}002+10^{-12})$ a 1. Construir también cancelación de $V_c$ entre guías de igual magnitud, y un $D$ nulo/casi nulo con el caso de guarda como test unitario del cociente. Verificar rango, finitud y que no se altera $X$. |
| Suavizado y estéreo | Máscara previa a suavizado ([0,1,0]) en tres bins todos válidos: resultado ([0,25;0,50;0,25]) con borde replicado. Probar huecos de evidencia con renormalización, un solo bin, impulso en límites, diferentes tramas y L/R asimétricos; sin suavizado temporal ni mezcla de canales. |
| Síntesis y perfiles | Comparar mismo tensor partido en distintos bloques para detectar discontinuidades y fugas de estado; en la comparación principal el bloque sigue siendo 32. Probar longitudes inferiores a una ventana, no múltiplos del salto, bordes y archivos sintéticos mayores de 30 s. Comparar la base complementaria, la ecuación del residual con y sin apoyos y el caso con apoyo sin evidencia. Una guía de apoyo debe generar la misma máscara para los tres métodos. Verificar WAV final, geometría, ausencia de ajustes y hashes de entrada estables. |

En pruebas de máscara de Float64 de magnitud moderada, proponer tolerancia absoluta `1e-12` lejos de fronteras; en fronteras comprobar separadamente la rama de decisión con entradas representables. Para cierre de síntesis sin apoyo y fixtures con pico del Mix y de stems no superior a 1, proponer error máximo por canal `≤ 1e-6` al releer Float32. En escalas distintas pactar una tolerancia según cuantización y magnitud; no aplicar el mismo absoluto a cualquier amplitud. Para perfiles con apoyo no exigir cierre cero: contrastar con síntesis de la máscara residual esperada y su error de redondeo.

## 8. Escucha y evaluación futura — NOT_EXECUTED

- Diseñar comparaciones ciegas por canción, perfil y stem, en los mismos tiempos y con orden aleatorio y repeticiones. Fijar monitorización con margen, sin normalizar, limitar ni reexportar WAV. Conservar Mix como referencia de contexto y anotar las diferencias de nivel como posible factor de preferencia. Abrir primero base sola; evaluar después la interacción con apoyos por perfil. Separar pruebas de discriminación (por ejemplo ABX) de preferencia y descripción del defecto. [ITU-R BS.1116][itu] sirve como referencia de control de escucha; este diseño no proclama conformidad formal.
- En SDV, anotar naturalidad de consonantes y respiraciones, **intimidad vocal** (cercanía sin endurecer el timbre ni volver seca la cola), continuidad de guturales y coros, reverberación, música residual y estabilidad de centro/anchura. En SDI, anotar voz residual audible y BVFM, ataques, cuerpo de guitarras y bajo, continuidad de violín o sintetizadores y estabilidad estéreo. Escuchar también suma SDV+SDI frente al Mix como control distinto.
- Reservar pasajes de poca energía, entradas vocales, colas largas y zonas densas. Si se autorizan referencias, considerar los cuatro temas de trabajo y mezclas estéreo con stems aislados verificables. Medir picos, RMS y residual en ambos canales, niveles por pasaje y energía de ataques o colas. Con referencias aisladas verificadas, medir SI-SDR por canal junto con una métrica sensible a escala y el nivel de fuga en segmentos donde se conoce qué fuente está ausente. SI-SDR por sí sola permite cambios de escala; una guía de MVSep no es verdad de referencia. [Artículo SI-SDR][sisdr].
- Cuantificar desacuerdo por bin con peso de energía del Mix; con referencias, comparar la correlación de **errores**, no solo la similitud de salidas. Sin referencia, anotar repetición de guías por hash y coincidencias por pasaje como pistas. Reservar repeticiones y canciones para comprobar estabilidad; cualquier estudio de omisión de una familia se hace después, como contraste separado. No ajustar pesos escuchando el material reservado para evaluación.

## 9. Android/Termux: recursos y límites

Estimación analítica, no medición de rendimiento. Para un bloque lleno, cada plano estéreo por frecuencia/trama tiene $2\times2049\times32=131\,136$ elementos: **~1,00 MiB** por plano Float64 y **~2,00 MiB** por plano Complex128. Las ocho STFT de guías se calculan igualmente una vez por bloque en los tres métodos. No se necesita ejecutar los modelos RoFormer ni incorporar SciPy o un runtime de inferencia. Conservar NumPy y SoundFile ya previstos por el sinfónico.

| Método | Coste extra dentro del bloque | Forma de limitar memoria si se autoriza implementar |
| --- | --- | --- |
| M0 | Una pasada por pares: magnitud, potencia, división, acumulador Float64 y conteo. | Consumir pares de forma secuencial como en el motor actual. No retener las ocho STFT simultáneamente. |
| M1 | Logaritmos por par, mediana sobre hasta cuatro valores, pesos, exponencial y tres bins vecinos. Una pila de cuatro logits cuesta ~4,00 MiB; el arreglo de pesos y la selección de mediana suman temporales. | Retener logits e indicadores, liberar espectros por par, reducir y suavizar por el eje de frecuencia en el bloque. No conservar historial temporal. |
| M2 | Magnitudes, dos sumas complejas, cocientes, acuerdo y división compleja. Copiar literalmente el tensor de distancias `(4,4,2,2049,32)` ocupa ~16,01 MiB para ese temporal; retener las ocho STFT aporta ~16,01 MiB por separado, antes de otras matrices. | Acumular sumas de magnitud y complejas por par, conservar cuatro máscaras e indicadores, y acumular por separado las seis distancias únicas de cuatro guías. Reusar temporales; mantener el mismo resultado dentro de tolerancia. |

Las cifras son carga útil de arreglos, no RSS ni incremento neto: FFT, OLA, conversiones, allocador y lecturas también ocupan memoria. Con bloque fijo, los recursos de estas operaciones no crecen con la duración, pero tiempo de lectura y tamaño de WAV sí. Antes de aceptar en Termux, medir tiempo total, tiempo por bloque, pico de RSS, tamaño y caudal de salidas en un dispositivo objetivo identificado, versiones anotadas y condiciones comparables de almacenamiento, hilos y temperatura. Medir por separado diagnóstico, cálculo y exportación; repetir para estimar variación. Definir presupuesto de memoria y tiempo antes de la prueba en el equipo de Will. Rendimiento, temperatura y compatibilidad en Android/Termux: **UNKNOWN**.

## 10. Criterios de aceptación y decisiones pendientes

| Etapa | Criterio |
| --- | --- |
| Diseño documental | Trazabilidad a los dos commits, fórmulas contrastadas, desviaciones de adaptación visibles, un único factor de comparación y plan reproducible. Cris puede revisar especialmente la política de huecos de M1 y la guarda de M2. |
| Implementación posterior | Solo con autorización. Reproducir M0 sin deriva de muestras para el mismo entorno y entradas; no usar hash de WAV como único oráculo si cambian metadatos del contenedor. Acuerdo de M1/M2 con el código fuente Dual sobre casos totalmente válidos; oráculo independiente para cobertura parcial. Sin valores no finitos, cruces de canales ni cambios de formato, apoyos, residual o entradas. Pasar controles de recursos y invariantes documentados antes de usar audio musical. |
| Comparación posterior | Preacordar margen tolerable para timbre, espacialidad, voz residual y ataques, y registrar diferencias consistentes en más de un pasaje y canción. Informar resultados contrapuestos y límites de las referencias. No deducir calidad de separación del residual o del acuerdo entre guías, ni preferencia general a partir de un solo resultado. |

La correlación de errores de las familias, la utilidad auditiva de cada adaptación, la frecuencia real de cancelaciones de M2 y el coste en el Android de Will siguen **UNKNOWN**. El experimento queda propuesto para auditoría técnica independiente; ni la implementación ni el procesamiento forman parte de esta entrega.

[sin-mask]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/mascaras.py#L4-L37
[sin-dsp]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/audio_dsp.py#L9-L94
[sin-manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/motor_sinfonico.py#L67-L96
[sin-run]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/motor_sinfonico.py#L170-L229
[own-cli]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_propio_dual_v2.py
[fusion-cli]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_fusion_dual_v2.py
[dual-v2]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L235-L253
[dual]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_dual.py#L68-L167
[shared]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L18-L69
[own]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L58-L69
[fusion]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_base.py#L30-L55
[finals]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_dual_v2.py#L180-L194
[families]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/motor_sinfonico/INVESTIGACION_COMPARATIVA_CUATRO_FAMILIAS_ROFORMER.md
[itu]: https://www.itu.int/rec/R-REC-BS.1116/en
[sisdr]: https://arxiv.org/abs/1811.02508
