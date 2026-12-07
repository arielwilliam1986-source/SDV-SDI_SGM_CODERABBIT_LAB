<!-- coderabbit-ai-generated:v1 -->

# Especificación del banco sintético aislado para candidatas auxiliares M0/M1

Para Will y para auditoría independiente de Cris. **Estado: diseño documental. Implementación del banco: NOT_AUTHORIZED. Pruebas sintéticas del banco, motor, audio real, escucha y Termux: NOT_EXECUTED.** Los ejemplos son resultados esperados por álgebra, no resultados de ejecuciones. No hay candidata ganadora.

## 1. Alcance y arquitectura

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c31342013182239aefdeb203f707aa14740e8c784a9541b0f16bf14b7a0c35c0 -->

El banco propuesto sería un experimento independiente, sin importar ni llamar al motor en sus pruebas principales y sin leer canciones. Operaría sobre arreglos de valores complejos sintéticos por canal, frecuencia y trama, con fuentes conocidas. Su objetivo es medir condiciones en que una guía aislada, reconstruida, fusionada o descartada se aproxima al reparto de referencia. No se autoriza todavía crearlo ni ejecutarlo.

**Alcance metodológico.** Los coeficientes complejos elegidos de forma independiente por frecuencia y trama sirven para estudiar álgebra, orientación, fase, polaridad, contradicción, fusión y errores de candidatas. Esa elección no garantiza que el arreglo sea una STFT consistente: puede no existir una señal temporal que, analizada con la ventana y el salto correspondientes, produzca esos coeficientes. El banco puede validar propiedades matemáticas y comportamiento sintético; sus resultados no demuestran separación acústica ni calidad perceptual y no sustituyen pruebas posteriores con audio real autorizado.

<!-- /coderabbit-ai-generated:v1 -->

Base documental: [revisión de candidatas en el commit 2a766bee36c4ee46aabeeac7e5e636c0597b8938](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/2a766bee36c4ee46aabeeac7e5e636c0597b8938/experimentos/motor_sinfonico/REVISION_CANDIDATAS_AUXILIARES_M0_M1.md); [fórmula y perfiles actuales](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/2a766bee36c4ee46aabeeac7e5e636c0597b8938/experimentos/motor_sinfonico/mascaras.py); [ejecución actual](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/2a766bee36c4ee46aabeeac7e5e636c0597b8938/experimentos/motor_sinfonico/motor_sinfonico.py#L211-L238). Rama autorizada: coderabbit/use-preferred-name/68ba415c, misma base 2a766bee36c4ee46aabeeac7e5e636c0597b8938.

~~~mermaid
flowchart TD
    F[Fuentes sintéticas V e I por canal] --> X[Mix sintético X igual V más I]
    F --> Fixtures[Seis guías con errores definidos]
    Fixtures --> Cand[Candidatas individuales y reconstrucciones]
    X --> Cand
    X --> Oracle[Proyección y oráculo con fuentes verdaderas]
    F --> Oracle
    Cand --> Masks[Máscaras por orientación y estrategia]
    X --> Masks
    Masks --> Metrics[Métricas, cobertura y abstenciones]
    Oracle --> Metrics
    Metrics --> Report[Resultados por bin, región, canal y conjunto]
~~~

El oráculo tiene acceso a V e I **solo para evaluar**; una futura estrategia seleccionable no debe consultarlos. La comparación por proyección no es una capacidad del motor existente. Mantener intactos M0 y M1, perfiles, DSP, cuatro pares simples, formatos, resultados y control B/E; no implementar M2. El flujo propuesto de eliminación de evidencia externa obligatoria de alineación continúa como propuesta separada y no cambia en esta tarea.

## 2. Modelo de datos y escenarios reproducibles

Índices: canal c ∈ {L,R}, frecuencia f y trama t. En cada celda son complejos V[c,f,t] e I[c,f,t]; se define X=V+I exactamente en aritmética ideal. Las seis guías A, B, D_R, C, D_K y E también son complejas. D_R es voz seca de Reverb; D_K es lead de Karaoke. Cada familia pertenece a un modelo concreto; no se mezclan componentes de modelos distintos al formar reconstrucciones.

Se propone fijar fixtures explícitos como los de la sección 6 y, para ampliar cobertura, una batería determinista de amplitudes {0, 0,1, 0,5, 1} y fases {0, π/2, π, −π/2} para cada fuente, en combinaciones predefinidas y registradas. Las secuencias deben cubrir pares de fases diferentes y el caso de cancelación, sin afirmar que esa distribución representa canciones. Registrar índice, valores complejos, transformaciones de cada guía, versión del fixture y hash de sus datos serializados. No sumar magnitudes como sustituto de sumar complejos.

La representación propuesta es un arreglo [2 canales, frecuencias, tramas]; pruebas pequeñas pueden usar una celda y fixtures de cobertura usar al menos dos frecuencias y dos tramas. Dos canales se calculan de forma independiente, no hay downmix. Para escenarios que necesiten lead y coros de verdad, crear componentes sintéticos V_lead y V_back, definir V=V_lead+V_back, y observarlos también por separado; no asumir que cada componente llena todos los bins.

| Escenario | Ejemplo de fuentes o condición | Qué debe poder examinarse |
|---|---|---|
| Voz dominante | V=0,8; I=0,2 | Pérdida de voz y fuga instrumental con objetivos conocidos. |
| Instrumental dominante | V=0,2; I=0,8 | Fuga vocal y pérdida instrumental. |
| Equilibrio | V=I=0,5 | Comparación controlada de candidatas. |
| Diferencia de fase | V=0,5+0,25i; I=0,5−0,25i | Límite de una máscara real, aunque X=1. |
| Interferencia constructiva | V=0,5; I=0,5 | Suma coherente X=1. |
| Interferencia destructiva parcial | V=1; I=−0,75 | X=0,25, proyecciones fuera de [0,1]. |
| Cancelación total | V=1; I=−1 | X=0: fuentes presentes, pero oráculo no evaluable. |
| Dispersión y ausencia | V o I ausentes por celda; celda V=I=0 | Contrastar silencio de fuente con silencio de mezcla. |
| Cobertura y calidad variables | Por celda: guía exacta, ausente, parcial o degradada | No asignar calidad fija a una canción o familia. |
| Redundancia y contradicción | Copiar una guía; invertir el signo de otra | Probar fusión, polaridad y abstención. |

Una guía con amplitud cero puede representar ausencia genuina o un fallo de estimación; el banco debe marcar ambas condiciones de generación por separado. Esas etiquetas son verdad del fixture y no deben usarse secretamente por una estrategia futura.

## 3. Proyección, máscara acotada y estabilidad

Para X y G complejos, cuando |X|² es suficientemente grande, definir la proyección real:

p_X(G) = Re(G·conj(X)) / |X|².

Es el coeficiente real m que minimiza |G−mX|². Si G=V o G=I conocidos se obtiene un oráculo sintético para esa fuente. La versión acotada es p⁰¹_X(G)=min(1,max(0,p_X(G))); minimiza el mismo error sujeto a m∈[0,1]. No representa toda la fase compleja de G, no demuestra pureza y no es un juicio perceptual. Un valor fuera de [0,1] indica que la mejor proyección no acotada necesitaría inversión de signo o ganancia superior a uno; limitarla oculta ese valor. Registrar siempre tanto la proyección sin acotar como la acotada, cuántos bins fueron limitados y el error que permanece.

**Complementariedad:** para X no nulo y G finito, Re((X−G)conj(X))/|X|² = 1−p_X(G). También clip(1−p,0,1)=1−clip(p,0,1), incluso si p está fuera del intervalo. Esta identidad de coeficientes no prueba recuperación exacta de G ni calidad de separación. Con X=0, V=1 e I=−1, hay fuentes pero ninguna proyección es definible. Con X=0,25, V=1 e I=−0,75, las proyecciones no acotadas son 4 y −3; las acotadas son 1 y 0, y las dos fuentes quedan mal reconstruidas.

### Umbral de validez propuesto para el banco

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a0369672aa4a4f8309f26d10ece6802169968ac8719ab395b3c03a0947589c6f -->

En cada fixture y canal, primero clasificar X no finitos y magnitudes cuya energía desborde; no incluirlos al calcular E_ref ni dividirlos. Definir E_ref=max |X[c,f,t]|² sobre los bins restantes; si todos son cero, E_ref=0. Si no queda ningún bin con energía finita, el canal completo es NO_EVALUABLE. Elegir ε_X=max(10⁻²⁴, 10⁻¹²·E_ref) en unidades numéricas de energía de los coeficientes sintéticos.

<!-- /coderabbit-ai-generated:v1 --> Una celda es proyectable solo si |X|²>ε_X y X/G son finitos. El factor relativo da un margen de unas 4.500 veces la precisión de máquina float64 respecto al máximo del fixture; el piso absoluto corresponde a una magnitud de mezcla de 10⁻¹² en las unidades sintéticas propuestas. Son decisiones de estabilidad a auditar con barridos, no un umbral acústico ni un criterio universal. El piso rompe invariancia de escala cerca de cero; registrar E_ref, ε_X y validez, y repetir con escalas que crucen el piso.

Evaluar la división únicamente en las celdas válidas, evitando división anticipada; comprobar finitud de entradas y resultados y clasificar cualquier overflow como inválido explícito. Para celdas inválidas emitir estado NO_EVALUABLE y un valor ausente en el reporte, no cero, 0,5 ni NaN/Inf serializado como resultado válido. Registrar si falta energía, si hay valor no finito o si ocurrió overflow. Los valores inválidos no votan. El umbral es propio de este oráculo: **no reemplaza** el umbral 10⁻¹⁰ aplicado a |G|^1,8+|X−G|^1,8 por el motor actual, que tiene otra escala y se evalúa separadamente. Cubrir por debajo, igualdad y por encima de ambos límites.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:58bd6aadfe579daede7d85daee2c06fff830e5af8f832e64191f0f4a6de8e630 -->

### Estado de evaluación por canal

Aplicar las reglas existentes de validez a cada celda. Para el oráculo, cada canal se clasifica sobre la rejilla del fixture: **EVALUABLE** si todas las celdas son evaluables, **PARCIALMENTE_EVALUABLE** si solo una parte lo es y **NO_EVALUABLE** si ninguna lo es (o si no hay celdas). Informar el número de celdas evaluables y el total. La cobertura de una candidata o métrica puede ser menor: usar además sus condiciones de validez existentes y reportar su propio conjunto, sin cambiar retrospectivamente el estado del oráculo.

Si X es finito e idénticamente cero en todo el canal, E_ref=0 y ninguna celda satisface la desigualdad estricta existente. El canal queda **NO_EVALUABLE**, ya sea por silencio o por cancelación entre fuentes no nulas. No emitir proyección, máscara evaluada ni puntuación para ese canal: marcar los valores como ausentes. Aunque el denominador de W pudiera superar su umbral por energía de la guía, eso no aporta información evaluable sobre X. Esto no modifica la fórmula ni la validez matemática de W; distingue esa validez de la posibilidad de puntuar o reportar una máscara del canal en el banco. Informar cobertura nula y motivo, sin introducir valores ficticios en promedios o puntuaciones conjuntas. Si el otro canal tiene datos, el resumen declara que solo ese canal contribuye; si ninguno contribuye, el resumen también es NO_EVALUABLE.

## 4. Candidatas y orientación

<!-- /coderabbit-ai-generated:v1 -->

Para comparar con el control existente sin reinterpretar M0/M1, definir aparte W_X(G)=|G|^1,8/(|G|^1,8+|X−G|^1,8), válido únicamente con denominador estrictamente mayor que 10⁻¹⁰. W es la razón vigente para el apoyo; p_X es la proyección propuesta. Deben producirse resultados separados. La comparación justa primaria usa el **mismo método de máscara** para todas las candidatas orientadas. En bins inválidos W no aporta voto; su 0,5 provisional no es evidencia.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:55c24c3b919257e3fecac29cfa22d945687b3a33a03ce82c690608f2a67c0fc3 -->

Para un par aislado, m_V es la fracción de X que **se conserva en SDV**: SDV=m_V×X y SDI=(1−m_V)×X. m_I es la fracción que **se conserva en SDI**: SDI=m_I×X y SDV=(1−m_I)×X. Son dos formas de expresar el mismo reparto cuando una sola candidata define el par. Con apoyos independientes, cada rama usa su propia máscara; no se exige que las dos máscaras de conservación sumen uno.

Para traducir el apoyo a la convención de eliminación usada por el motor, entregar **m_I a la rama SDV** como fracción instrumental a retirar, y **m_V a la rama SDI** como fracción vocal a retirar. La rama aplica a X el complemento de la máscara de eliminación final, después de la mezcla con la base que corresponda. Si una candidata vocal se usa para orientar SDV, primero se expresa como eliminación instrumental 1−m_V; eso no cambia el signo de la guía. En la tabla, m(G) significa W_X(G) o p⁰¹_X(G), según el ensayo y únicamente en sus celdas válidas. El nombre o la procedencia de G no certifica su validez ni que represente la fuente indicada.

| Candidata | Hipótesis examinada | Orientación y referencia sintética |
|---|---|---|
| C | Guía parcial de voces de acompañamiento | m_V=m(C); retirar directamente de SDI. Evaluar contra V total y, aparte, V_back. |
| D_K | Guía parcial de voz principal | m_V=m(D_K); retirar directamente de SDI. Evaluar contra V y, aparte, V_lead. |
| E | Guía de voz completa estimada | m_V=m(E); retirar directamente de SDI. **Control histórico**, no verdad. |
| B | Guía instrumental estimada | m_I=m(B); retirar directamente de SDV. **Control histórico**, no verdad. |
| D_R | Guía vocal seca | Bajo la hipótesis vocal, m_V=m(D_R) y se entrega 1−m_V como eliminación instrumental en SDV. Evaluar omisión de colas. |
| A | Restored | Como indicio no clasificado, no produce máscara. Solo bajo la hipótesis local de que aproxima el complemento vocal: m_I=m(A), retirada instrumental de SDV. |
| A−B | Diferencia de A y B | Solo bajo la hipótesis local de indicio vocal: m_V=m(A−B) y se entrega 1−m_V como eliminación instrumental en SDV. Comparar contra V. |
| R₊=A−D_R | Reconstrucción instrumental hipotética | m_I=m(R₊); retirada instrumental de SDV en el ensayo. Comparar con I y B. |
| R₋=A+D_R | Alternativa diagnóstica con el signo opuesto de D_R | Misma orientación m_I=m(R₋) para contrastar con I y B; no selecciona ni corrige la polaridad. |
| K=C+D_K | Reconstrucción vocal | m_V=m(K); retirar directamente de SDI y comparar con V, C, D_K y E. |

La orientación indica qué fuente se intenta representar; la polaridad describe el signo de la **señal compleja**. Complementar una máscara (1−m) no equivale a cambiar el signo de su guía. La polaridad de D_R sigue **UNKNOWN**: D_R y −D_R son hipótesis de diagnóstico separadas, al igual que los signos de A−B cuando se prueba su interpretación vocal. Los ejemplos sintéticos pueden fijar un signo conocido, pero eso no valida la polaridad de una guía real. Ni el complemento ni el menor residual convierten una hipótesis de signo en una corrección automática.

<!-- /coderabbit-ai-generated:v1 -->

Las diferencias ΔK=E−K y ΔR±=R±−B son información sobre discrepancias, no voces o instrumentos automáticamente. Se evalúan por bin y región. Aunque un residuo sea pequeño, seleccionar el signo que lo minimiza no garantiza que R sea correcto: para detectar esto los fixtures deben incluir fuentes y sesgos conocidos. No se modifica ninguna señal de usuario ni se corrige su polaridad.

## 5. Estrategias propuestas y abstención

Comparar bajo un presupuesto de apoyo común: cada candidata individual; reconstrucciones; media de máscaras orientadas válidas; grupos relacionados con pesos fijos; y selección o híbrido en un experimento posterior. En las pruebas iniciales, una media 50/50 entre dos candidatas se usa **solo como control experimental**, sin pretensión de peso óptimo. Comparar repetir una candidata con dar un único voto al grupo; idénticas no representan evidencias independientes. No sumar máscaras sin controlar el peso exterior ni combinar C, D_K, K y E como cuatro opiniones independientes. Mezclar ondas antes de W y mezclar máscaras después de W son operaciones distintas: mantenerlas separadas en el reporte.

El banco registraría `ABSTENER` cuando no haya candidatas válidas, haya denominador inválido o una política experimental haya definido insuficiencia de evidencia. Sin un criterio de confianza justificado y aprobado, un desacuerdo entre guías se registra como `CONTRADICCION` y una decisión de selección **UNKNOWN**; no se crea un umbral arbitrario para resolverlo. Como control específico, probar una política de abstención predefinida en fixtures con contradicción marcada y comparar su cobertura y errores con B/E, sin convertir la etiqueta de verdad en entrada para un selector de uso real.

Si una propuesta futura usa selección local, confianza o suavizado, deberá declarar regla, parámetros y fuentes, fijarlos antes de medir y validarlos en fixtures y canciones diferentes. Probar sus límites y sensibilidad. El banco puede incluir una selección de referencia que conoce V/I para calcular un **límite ideal experimental**; etiquetarla `ORACULO_NO_DESPLEGABLE`, nunca como algoritmo realizable.

## 6. Fixtures concretos de arranque

Son casos esperados, no pruebas ejecutadas. En la tabla, salvo indicación contraria, usar X=1, V=0,5, I=0,5; las guías predeterminadas son A=0,8; B=0,5; D_R=0,3; C=0,25; D_K=0,25; E=0,5. La columna de cambios sustituye solo esos valores. Así todas las entradas quedan determinadas.

| ID y finalidad | Cambios sobre valores predeterminados | Condición objetiva a comprobar |
|---|---|---|
| F1 C aporta más que E | C=0,5; D_K=0; E=0,2 | C coincide con V y E difiere; contrastar también W y p. |
| F2 D_K aporta más que E | C=0; D_K=0,5; E=0,2 | D_K coincide con V y E difiere. |
| F3 E aporta más | C=0,1; D_K=0,2; E=0,5 | E coincide con V, K=0,3; C y D_K son parciales. |
| F4 K aporta complementariedad | C=0,25; D_K=0,25; E=0,2 | K=0,5 coincide con V; componentes y E no. |
| F5 A aporta relación útil | A=0,7; B=0,2; D_R=0,2 | A−B=0,5 coincide con V y R₊=0,5 coincide con I; B es incorrecto. No generalizar interpretación de A−B. |
| F6 D_R aporta información | A=0,7; B=0,2; D_R=0,5 | D_R coincide con V; su complemento apunta a I; B y R₊ son 0,2. |
| F7 B mejor que R | A=0,9; B=0,5; D_R=0,2 | B coincide con I y R₊=0,7 no coincide. |
| F8 R mejor que B | A=0,8; B=0,2; D_R=0,3 | R₊=0,5 coincide con I y B no. |
| F9 contradictorias | C=0,5; D_K=0; E=−0,5 | K=0,5, ΔK=−1; el desacuerdo no demuestra por sí solo cuál candidata es correcta. |
| F10 polaridad | A=0,8; B=0,5; comparar D_R=0,3 y −0,3 | ΔR₊/ΔR₋ son 0/0,6 en el primer caso y 0,6/0 en el segundo; no corregir signos automáticamente. |
| F11 duplicación perjudicial | G_buena=0,5 y G_mala=0,2, comparar una copia frente a tres copias idénticas de G_mala | Con W, media buena+mala ≈0,288093; buena+3 malas ≈0,182140; oráculo instrumental o vocal 0,5. Ambas son peores que la guía buena. |
| F12 igual y redundante | Valores predeterminados | R₊=B=0,5 y K=E=0,5; duplicar máscaras idénticas con pesos normalizados no debe cambiarlas. |

F11 demuestra que una media puede empeorar por repetir una señal equivocada; no demuestra que toda fusión de señales correlacionadas empeore. F1–F12 permiten comparar señales y reconstrucciones sin usar un residual como único criterio.

**Estéreo complejo y regiones:** fixture de 2 frecuencias × 2 tramas, con V_L=((0,5+0,25i, 0), (1, 0,2)), I_L=((0,5−0,25i, 1), (−0,75, 0,8)); V_R=((0,2, 0,5), (1, 0)), I_R=((0,8, 0,5), (−1, 0)). Las filas son frecuencias y columnas tramas. Calcular X por celda. En L primera celda X=1, proyecciones ideales 0,5/0,5, pero las salidas reales con esas máscaras no recuperan las componentes imaginarias de V e I; error absoluto de cada una 0,25. En L segunda frecuencia/primera trama X=0,25 y las proyecciones son 4/−3. En R misma región X=0 y el oráculo queda NO_EVALUABLE. Para guías de este fixture usar por defecto B=I, E=V, C=V/2, D_K=V/2, D_R=V y A=I+D_R; después sustituir de modo explícito una guía en una celda para probar error local y repetibilidad. Cambiar solo L no debe cambiar ningún resultado de R.

**Fase de guía:** con X=1, V=I=0,5, comparar G₁=0,5 y G₂=0,5i. Sus magnitudes son iguales; p_X(G₁)=0,5 y p_X(G₂)=0, mientras W_X(G₁)=0,5 y W_X(G₂)≈0,190233. Las dos formulaciones responden de forma distinta a la fase; comparar ambas contra la misma fuente conocida.

## 7. Métricas y límites

Definir previamente conjuntos de bins válidos para cada métrica y publicarlos junto con los denominadores. Para una candidata vocal m_V, la prueba aislada usa salida vocal estimada m_VX e instrumental (1−m_V)X; para candidata instrumental m_I usa (1−m_I)X y m_IX. Para dos ramas independientes, usar sus máscaras por separado y medir la discrepancia de suma sin forzar complementariedad. No atribuir a la fusión auxiliar cambios de M0/M1.

| Métrica | Definición / comparación | Límites |
|---|---|---|
| Error de máscara | |m_V−p⁰¹_X(V)| o |m_I−p⁰¹_X(I)|; media y máximo por canal/región. | Mide distancia a un óptimo real por bin, no percepción. No evaluar si el oráculo es inválido. |
| Error de fuente | Σ|m_VX−V|² y Σ|m_IX−I|²; RMS y razón frente a energía de la fuente cuando sea no nula. | Incluye errores irreducibles de fase; ratios con fuente nula: NO_EVALUABLE. |
| Fuga vocal hacia SDI | Σ|m_I V|² frente a Σ|V|²: contribución de V a SDI usando la máscara ya calculada. | Componente atribuible a V en el modelo sintético lineal; una máscara se calcula de la mezcla y la suma de energías no tiene por qué igualar energía total por términos cruzados. |
| Fuga instrumental hacia SDV | Σ|m_V I|² frente a Σ|I|². | Misma limitación; separar también pérdida de fuente propia: Σ|(1−m_V)V|² y Σ|(1−m_I)I|². |
| Cobertura y abstención | Conteos de celdas válidas, inválidas y abstenciones por motivo / total; también ponderados por energía de X con denominador no nulo. | Una cobertura alta no implica precisión; registrar contradicciones y causas. |
| Fase | arg(estimación·conj(fuente)) para salida frente a fuente; también guía frente a su objetivo, cuando ambas magnitudes superen umbral de fase declarado. | Fase de silencio o magnitud muy pequeña es NO_EVALUABLE; informar ángulos circulares y cobertura. No equivale por sí sola a audible. |
| Polaridad | Comparar métricas de G y −G en fixtures diseñados y R₊/R₋; reportar diferencias por canal. | Ninguna selección automática por residual menor. |
| Contradicción | Diferencias entre proyecciones, máscaras y espectros de guías, con su energía y cobertura. | El desacuerdo no determina quién es correcto. |
| Cierre de mezcla | Σ|X−(salida vocal+instrumental)|² por canal. | Una suma exacta puede coexistir con fuga y pérdida; no es métrica de separación. |

Para métricas relativas, un denominador inferior o igual al umbral definido para la magnitud correspondiente se informa NO_EVALUABLE; nunca crear ceros perfectos artificiales. Para fase proponer en fixtures una magnitud mínima de 10⁻¹² en unidades sintéticas, independiente del umbral de energía de X, con barrido y documentación; no extrapolar a audio real. El resumen conjunto se obtiene sumando numeradores y denominadores L/R antes de la razón, sin promediar señales, y se acompaña siempre de resultados por canal. Métricas de error no son métricas perceptuales; la escucha y referencias reales verificadas requieren una etapa posterior autorizada.

## 8. Criterios objetivos antes de autorizar implementación

1. Documento auditado por Cris y aprobado por Will, con esquema de datos, orientación, validez y límites aceptados.
2. Cada escenario documenta V, I, X y las seis guías por celda, junto con relaciones, parámetros y origen; mismas entradas y perfiles al comparar alternativas. Repeticiones deben poder regenerarse exactamente.
3. Separar oráculo con acceso a verdad, control histórico B/E, candidatas y estrategias sin acceso a verdad. Sin selección automática por residual ni regla adaptativa sin especificar.
4. En una implementación futura, verificar identidades de la sección 3 para valores finitos válidos, pérdida de exactitud al acotar y ausencia de divisiones inválidas. Casos deterministas en float64: tolerancia absoluta y relativa de 10⁻¹² para coeficientes de magnitud ordinaria; ampliar la prueba de extremos con cotas numéricas justificadas, no aplicar ese valor indiscriminadamente a cualquier escala.
5. Cubrir todos los escenarios, incertidumbre, control B/E, idénticas/duplicadas, ambos signos de D_R, regiones y dos canales. Ninguna prueba propuesta pasa hasta ejecutarse. Registrar comandos, versiones, datos, resultados, errores y abstenciones.
6. Confirmar por inspección y hashes que no se alteran motor, datos ni informes anteriores. El diseño solo prevé arrays sintéticos; cualquier evaluación posterior de audio o integración requiere autorización aparte.

## 9. Pendientes y UNKNOWN

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e7efa30c013a6eaefe491e248ad680c43f6a9470201c5176c78f4837267e0bcd -->

Son **UNKNOWN** la precisión real por canción o región, el contenido adicional de cada señal, polaridad efectiva de D_R, los indicadores que puedan seleccionar una candidata sin fuentes verdaderas, los pesos útiles, la sensibilidad de ε_X a otras escalas, recursos en Termux y cualquier efecto audible. Los ejemplos de este documento son señales artificiales elegidas para falsar hipótesis, no distribuciones musicales. Queda por decidir el formato definitivo de los fixtures y reportes, políticas de abstención, reglas de combinación y criterios de escucha. La limitación de consistencia STFT de la sección 1 debe figurar también en las conclusiones y en cualquier informe derivado: las propiedades algebraicas verificables con estos arreglos no demuestran separación acústica ni calidad perceptual y no sustituyen pruebas posteriores con audio real autorizado. La aprobación final corresponde a la auditoría independiente; estas aclaraciones no autorizan implementar ni modificar el motor.

<!-- /coderabbit-ai-generated:v1 -->
