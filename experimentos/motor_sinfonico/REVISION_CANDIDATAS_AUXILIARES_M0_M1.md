<!-- coderabbit-ai-generated:v1 -->

# Revisión del estudio: candidatas auxiliares individuales para M0/M1

Dirigido a Will y Cris. **Diseño documental, pendiente de auditoría y aprobación.** Implementación de las alternativas, pruebas sintéticas del motor, audio real, escucha y Termux: **NOT_EXECUTED**. Se calcularon únicamente los valores aritméticos de los ejemplos de la sección 7 con Python; no son pruebas del motor ni validación acústica.

## 1. Qué amplía esta revisión

El [estudio anterior](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/ESTUDIO_SENALES_AUXILIARES_M0_M1.md) centró la comparación en B frente a A−D_R y E frente a C+D_K. Eso dejó insuficientemente estudiado el uso directo de los componentes. Esta revisión **amplía** ese diseño: C y D_K pueden ser candidatas vocales individuales, y A y D_R pueden generar propuestas orientadas a la máscara de SDV bajo hipótesis explícitas. También se estudian como información complementaria. Ninguna candidata es obligatoria ni permanentemente privilegiada.

El criterio es local: una señal incompleta puede ser la mejor guía para una región de tiempo, frecuencia y canal, mientras otra puede funcionar mejor en otra región. El nombre del stem, una diferencia pequeña o una coincidencia entre modelos no demuestran por sí solos que una candidata sea mejor. La utilidad real, su selección y los efectos audibles son **UNKNOWN**.

Rama inspeccionada: coderabbit/use-preferred-name/68ba415c; base **c9d22e7b1dad051eb4fca85ed98c58867533945e**. El informe anterior se conserva intacto. El estado de esta revisión es exclusivamente documental: no se altera ni ejecuta el motor.

## 2. Punto de partida comprobado

El [inventario actual](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/motor_sinfonico.py#L74-L124) exige, en el esquema 2, las cuatro parejas simples y los seis apoyos. B y E alimentan actualmente los apoyos; A, D_R, C y D_K se inventarían como referencias. El [cálculo de máscaras](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/mascaras.py) usa potencia 1,8, umbral 10⁻¹⁰ y perfiles existentes. [Render](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/motor_sinfonico.py#L211-L238) aplica máscaras al Mix mediante STFT/OLA. M0 es predeterminado y [M1](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/mascara_m1.py) es explícito.

**Control histórico:** usar B como guía instrumental para SDV y E como guía vocal para SDI, tal como está implementado. Mantener las cuatro parejas, los perfiles, pesos exteriores, salida en Carpeta_Maestra/RESULTADOS_CODERABBIT_M0_M1/, formato, fórmulas M0/M1, DSP y residual. Las propuestas siguientes afectarían exclusivamente la obtención de máscaras auxiliares y pueden cambiar el sonido y los valores del residual aunque no cambie la fórmula del residual.

La decisión previa de Will sobre eliminar la obligación de evidencia externa de alineación y los bloqueos por correlación sigue siendo **propuesta documental pendiente de implementación**. Se apartaría de la sección 3 de Base_universal_sdv-sdi.md, que exige verificar la alineación antes de combinar stems. Se mantendrían integridad, formato, geometría y hashes; en ausencia de evidencia fiable, alineación **UNKNOWN**, sin desplazamientos automáticos, resampling ni correcciones. Hoy el requisito anterior sigue vigente en el [código](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/c9d22e7b1dad051eb4fca85ed98c58867533945e/experimentos/motor_sinfonico/motor_sinfonico.py#L273-L307).

## 3. Orientación matemática de las candidatas

Para un bin, canal y trama, X representa el Mix complejo y G una guía compleja. Definimos q_X(G) como la máscara existente que se obtendría con el par (G, X−G):

q_X(G) = |G|^1,8 / (|G|^1,8 + |X−G|^1,8).

Si el denominador no supera 10⁻¹⁰, la candidata es inválida para la fusión: el valor provisional 0,5 no debe convertirse en evidencia. Los coeficientes son estimaciones de reparto del Mix, no audio separado. Si G representa voz, q_X(G) es una **candidata vocal**; si G representa instrumental, q_X(G) es una **candidata instrumental**. Los nombres de archivo no garantizan la pureza de G. En la región válida, q_X(X−G) = 1−q_X(G).

Sea m_base la máscara vocal producida por M0 o M1, y sean a_I la máscara auxiliar instrumental y a_V la vocal elegidas experimentalmente. Con los pesos exteriores actuales w_R y w_K:

- SDV: máscara de instrumental a retirar = (1−w_R)(1−m_base) + w_R·a_I; se aplica su complemento al Mix.
- SDI: máscara de voz a retirar = (1−w_K)m_base + w_K·a_V; se aplica su complemento al Mix.

Cuando el apoyo es inválido, el comportamiento actual conserva la base. En los perfiles actuales w_R y w_K son, respectivamente: base-sola 0/0; denso-duro 1/4 y 1/4; voces-multiples 1/4 y 1/3. Las expresiones describen el cálculo actual si a_I=q_X(B) y a_V=q_X(E). Cualquier selección nueva es una posible extensión de la máscara auxiliar, no una modificación de M0/M1.

## 4. MVSep Karaoke: uso individual y conjunto

C es vocals-back, D_K es vocals-lead y E es vocals-full. K=C+D_K; ΔK=E−K. Se trabaja con espectros complejos del mismo modelo y canal: sumar magnitudes no equivale a sumar señales. Will ha observado C+D_K≈E; el grado de similitud real por región es **UNKNOWN** en este estudio.

| Candidata o relación | Orientación para SDI | Cuándo podría ser útil y riesgo |
|---|---|---|
| C individual | a_V=q_X(C), como voz de acompañamiento parcial | Un coro puede estar mejor capturado en C que en E. Si hay lead que C omite, puede permanecer en SDI; C no se convierte por ello en voz completa. |
| D_K individual | a_V=q_X(D_K), como voz principal parcial | Puede captar mejor un ataque o timbre de lead. Puede omitir coros y colas que permanecerían en SDI. |
| E individual | a_V=q_X(E), control actual de voz completa estimada | Puede integrar voces y detalles que falten en C o D_K; puede contener instrumentos o fallar localmente. |
| K=C+D_K | a_V=q_X(K), candidata vocal reconstruida | Puede recuperar conjuntamente lead y coros; puede amplificar contaminación o cancelarse por fase. No asumir K=E. |
| ΔK=E−K | Indicador complejo o fuente de candidatas experimentales condicionadas | Una diferencia puede revelar desacuerdo regional. No es automáticamente voz, instrumento ni corrección que deba sumarse. |

Los componentes también pueden ajustar una **decisión local** sobre E o K; por ejemplo, una región sintética donde C es la única guía con un coro conocido permite evaluar C directamente. Una fusión experimental puede combinar q_X(C), q_X(D_K), q_X(E) y q_X(K) con pesos normalizados, pero debe tratarse como mezcla de estimaciones correlacionadas, no como cuatro observaciones independientes. Alternativamente, una jerarquía puede asignar un presupuesto fijo a esta familia y seleccionar o fusionar dentro de ese presupuesto. Evitar que añadir K vuelva a contar automáticamente las mismas contribuciones de C y D_K. El presupuesto fijo limita el peso total, pero no elimina sesgos compartidos.

## 5. Reverb Removal: señales, orientación y polaridad

A es restored, B instrumental y D_R voz seca; **D_R es diferente de D_K**. R=A−D_R y ΔR=R−B son una hipótesis de reconstrucción y su diferencia, no identidades. No se conoce la polaridad efectiva ni la pureza de estas señales para cada canción.

| Señal o relación | Candidata para SDV | Sentido e hipótesis |
|---|---|---|
| B individual | a_I=q_X(B) | Control actual: tratar B como estimación instrumental a retirar. El bleeding vocal en B puede quitar voz del SDV. |
| R=A−D_R | a_I=q_X(R) | Tratar la reconstrucción como instrumental estimado; su utilidad depende de que A y D_R tengan contenido, escala y fase adecuados. No presuponer R=B. |
| D_R individual | a_I=1−q_X(D_R), equivalente a q_X(X−D_R) en bins válidos | D_R se usa **como guía vocal**, para favorecer la conservación de esa voz en SDV; la máscara instrumental es su complemento. No se declara instrumental a D_R. Una voz seca puede omitir reverberación, coros o voz con otros timbres. |
| A individual | a_I=q_X(A), **solo como hipótesis local a evaluar** de que A se comporta aproximadamente como el complemento de la voz que se pretende conservar | Algebraicamente equivale a suponer que X−A es un indicio vocal y usar 1−q_X(X−A). A es restored, no instrumental por definición; si esa hipótesis falla puede quitar voz. No se activa por el nombre del archivo. |
| A−B | a_I=1−q_X(A−B), **solo bajo la hipótesis local** de que A−B informa sobre voz a conservar | Aprovecha una diferencia entre A y B, sin tratarla como verdad ni asumir que sea voz pura. Los errores compartidos, niveles y fases pueden invalidarla. |
| ΔR y A, B, D_R por separado | Indicadores o candidatas condicionadas | Pueden localizar desacuerdo y orientar selección o pesos; diferencias grandes no identifican la señal correcta y no deben sumarse automáticamente. |

El uso individual de A es deliberadamente condicionado: la orientación a_I=q_X(A) sería problemática si se interpretara como que restored siempre es instrumental. Se incluye como **candidata experimental** para regiones cuya hipótesis se evalúe frente a referencias conocidas, junto con la opción de usar A solo como información complementaria. Del mismo modo, D_R orienta una máscara vocal antes de invertirla para obtener la instrumental. No se aplica automáticamente ninguna de estas fórmulas al código actual.

Para estudiar signos sin corregir archivos, comparar Δ₊=A−D_R−B y Δ₋=A+D_R−B. La diferencia entre ellos es 2D_R. Un menor residual bajo uno de los signos no demuestra polaridad correcta ni pureza: puede haber errores comunes, niveles o cancelaciones. Una inversión global es distinta de diferencias de fase por frecuencia y tiempo. Decidir si una rama puede usar R con el signo almacenado requiere evidencia; en caso contrario abstenerse o evaluar el control B de forma explícita. Nunca invertir, desplazar o modificar automáticamente el audio.

## 6. Diseños alternativos y control de redundancia

| Línea de investigación | Candidatas | Ventaja | Condición o riesgo |
|---|---|---|---|
| Selección individual | C, D_K, E o K para SDI; B, R, voz D_R invertida o A condicionado para SDV | Permite que un componente gane localmente. | Debe existir criterio verificable; una guía parcial puede omitir voz o instrumental. Si no hay base para elegir, declarar incertidumbre o usar un control explícito. |
| Reconstrucción | K y R frente a E y B | Prueba qué aportan los componentes en conjunto. | Sus sumas y restas pueden cancelar o introducir contaminación; no asumir exactitud. |
| Fusión ponderada | Máscaras orientadas al mismo objetivo, válidas y con pesos no negativos normalizados por familia | Permite aprovechar candidatas compatibles sin aumentar automáticamente el peso exterior. | Combinar máscaras y combinar ondas son operaciones diferentes. Normalizar pesos no vuelve independientes a las guías ni evita un promedio peor. |
| Información complementaria | C/D_K identifican regiones; A/B/D_R y residuos describen discrepancias | Un componente puede influir localmente sin convertirse en máscara global. | Señal intensa o desacuerdo no equivale a calidad; umbrales y reglas requieren calibración y autorización. |
| Híbrida | Selección, fusión o abstención por región con grupos de fuentes relacionadas | Permite evaluar componentes y reconstrucciones bajo el mismo marco. | No se ha demostrado una política fiable; las decisiones bruscas pueden crear artefactos y el suavizado necesitaría aprobación específica. |

**Protocolo de no duplicación:** agrupar cada familia y modelo de origen; etiquetar C, D_K, E y K como relacionados, igual que A, B, D_R y R. Comparar cada candidata sola; después añadir una a la vez y medir su aportación respecto a un presupuesto total fijo de apoyo. Si se combinan máscaras equivalentes con pesos normalizados, el resultado debe ser idéntico a cada una. También probar duplicar una candidata que se equivoca: podría dominar la media y empeorarla, aun cuando los pesos sumen 1. No estimar independencia por denominación o número de archivos.

**Cómo decidir dónde y cuándo:** usar primero fixtures con fuentes verdaderas conocidas y métricas por región; definir un criterio antes de observar resultados y comparar con B/E y base sola. En canciones, como no se dispone aquí de verdad aislada verificada, los indicadores y correlaciones no bastan para identificar el mejor stem. La selección y la escucha deben conservar resultados por separado y registrar incertidumbre; validar en pasajes y canciones distintas antes de adoptar reglas. No se propone entrenar ni fijar umbrales en este encargo.

## 7. Fixtures sintéticos propuestos y oráculos

**Pruebas del motor y de las alternativas: NOT_EXECUTED.** Se usó Python 3.14.4 para calcular por separado los valores de q_X de esta sección; no aplicó STFT ni procesó audio. Los valores se reproducen evaluando la expresión de la sección 3 con potencia 1,8 y umbral 10⁻¹⁰ para cada par X y G indicados; los resultados de la tabla están redondeados a seis decimales. Los siguientes casos son artificiales y sus criterios se definen antes de ejecutarlos. No anticipan cuál método ganará con canciones.

### 7.1 Criterio de referencia

En los casos reales escalares de la tabla, X=1, voz verdadera V=0,5 e instrumental verdadero I=0,5. El coeficiente vocal e instrumental ideal para una máscara real en ese bin es 0,5. Para una candidata vocal, comparar q_X(G) con 0,5; para una instrumental, comparar q_X(G) con 0,5; si se usa D_R como voz para SDV, comparar 1−q_X(D_R) con 0,5. También medir |G−V| o |G−I| cuando G pretenda aproximar esa señal: eso es una métrica de guía distinta del error de máscara y no implica que ambas siempre ordenen igual.

Para X complejo no nulo y fuente verdadera S, el mejor coeficiente real acotado que minimiza |mX−S|² es m*=clip(Re(S·conj(X))/|X|²,0,1). Medir error de coeficiente y error complejo de salida por separado. Si X=0, el coeficiente de referencia es **no evaluable**; probar la abstención según el umbral actual. Este oráculo conoce S solo en el fixture, no está disponible al selector en uso real.

| Caso | Entradas y objetivo verdadero | Expectativa para la prueba |
|---|---|---|
| C útil sobre E | C=0,5; D_K=0; E=0,2; V=0,5 | q(C)=0,5 y q(E)=0,076186; C acierta localmente y E tiene error de máscara 0,423814. |
| D_K útil sobre E | C=0; D_K=0,5; E=0,2; V=0,5 | q(D_K)=0,5; q(E)=0,076186. No se generaliza al resto de la canción. |
| E mejor que componentes | C=0,1; D_K=0,2; E=0,5; V=0,5 | E acierta; K=0,3 da q(K)=0,178706; C y D_K tampoco alcanzan 0,5. |
| K mejor que componentes | C=0,25; D_K=0,25; E=0,2; V=0,5 | K=0,5 y q(K)=0,5; cada componente da q=0,121585, E da 0,076186. |
| A aporta información ausente de B | A=0,7; B=0,2; D_R=0,2; V=I=0,5 | A−B=0,5, y bajo la hipótesis vocal q(A−B)=0,5; q(B)=0,076186. También R=0,5. Esta construcción no demuestra que A−B sea voz real en otras entradas. |
| D_R aporta información ausente de B | A=0,7; B=0,2; D_R=0,5; V=I=0,5 | q(D_R)=0,5 y su complemento es 0,5; q(B)=q(R)=0,076186. Evaluar D_R como voz y no como instrumental. |
| B mejor que R | A=0,9; B=0,5; D_R=0,2; I=0,5 | q(B)=0,5; R=0,7 y q(R)=0,821294. |
| R mejor que B | A=0,8; B=0,2; D_R=0,3; I=0,5 | R=0,5 y q(R)=0,5; q(B)=0,076186. El candidato vocal D_R no acierta en este ejemplo. |
| A individual bajo hipótesis | A=0,5; B=0,2; D_R=0; V=I=0,5 | q(A)=0,5 y q(B)=0,076186. La utilidad es local y se da solo en un fixture donde A coincide con I. |
| Redundancia perjudicial | Una candidata correcta G=0,5 y otra incorrecta G=0,2, repetida tres veces | Media de dos máscaras distintas: 0,288093; media con tres copias de la mala: 0,182140. Errores frente a 0,5: 0,211907 y 0,317860. Ambas son peores que la correcta sola. |
| Igualdad y contradicción | C=0,2; D_K=0,3; E=0,5; luego E=−0,5 | Primero K=E y ΔK=0. Después K=0,5 y ΔK=−1; una diferencia informa de contradicción, no de cuál es verdadera sin referencia. |

Con fusión exterior real se debe probar también el efecto final, no solo la máscara auxiliar. Por ejemplo, con m_base=0,5 y w_K=1/3, q(E=0,2)=0,076186 produce una máscara vocal a retirar de aproximadamente 0,358729 y una máscara SDI de 0,641271; usar C=0,5 produce 0,5 y 0,5. Ambos valores se comparan con la verdad sintética, no con percepción real.

### 7.2 Fase, polaridad, complementariedad y límites

- **Fase compleja:** X=1, V=I=0,5. C=0,5 y E=0,5i tienen la misma magnitud, pero q(C)=0,5 y q(E)=0,190233. La guía imaginaria da una máscara peor frente al oráculo. Demuestra sensibilidad del cociente complejo X−G, no calidad acústica.
- **Polaridad:** con X=1, G=0,5 da q=0,5; G=−0,5 da q=0,121585. Para Reverb, A=0,8, B=0,5 y D_R=0,3 dan Δ₊=0 y Δ₋=0,6; con D_R=−0,3 los resultados se intercambian. El test solo compara hipótesis, sin invertir archivos de salida.
- **Fuentes con fases distintas:** X=1, V=0,5+0,25i, I=0,5−0,25i. El mejor coeficiente real para cada fuente es 0,5; aun así, cada salida 0,5X difiere de la fuente verdadera en 0,25 de magnitud. La máscara real no puede representar toda la fase de cada fuente; reconstrucción de X no prueba separación exacta.
- **Voz complementaria entre bins:** fixture de dos bins, X=(1,1), V=(0,5,0,5), I=(0,5,0,5), C=(0,5,0), D_K=(0,0,5) y E=(0,2,0,2). Cada componente es útil en un bin y omite voz en el otro; K=(0,5,0,5) acierta en ambos. Probar selección local y K, y una política con presupuestos que evite contar C, D_K y K como fuentes independientes.
- **Casi cancelación y baja energía:** X=1, G=1+10⁻¹²i produce q aproximadamente 1. X=0, G=10⁻⁶ produce denominador ≈3,17×10⁻¹¹, inválido; con G=10⁻⁵ el denominador es ≈2×10⁻⁹, válido. No confundir validez del cociente con una referencia de fuente evaluable cuando X=0.
- **Estéreo y tiempo:** duplicar fixtures con L/R diferentes y permutar bins o tramas; cambiar solo L o una trama no debe alterar R ni otra trama en el estimador auxiliar sin suavizado temporal. Si se propone suavizado o reglas con memoria, deben especificarse como cambio independiente y validarse sus límites.

Para cada opción, seleccionar de antemano: error de máscara y salida respecto a la fuente conocida, contribución por canal y bin, casos de abstención, y conservación del peso exterior. Una selección informada por la verdad sintética es un **oráculo de comparación**, no un selector desplegable: este no tiene acceso a V o I. Una estrategia sin una señal de confianza suficiente debe registrar UNKNOWN; no se le debe exigir adivinar. Pruebas adicionales: permutación de candidatas cuando la política sea simétrica, duplicación, entradas inválidas, cambios de fase, perfiles, STFT/OLA, hashes y ausencia de cambios de archivos o correcciones. Casos y tolerancias deben quedar documentados antes de ejecución: para estos cálculos acotados float64 se propone error absoluto 10⁻¹²; STFT/OLA y WAV float32 requieren tolerancias justificadas para sus fixtures específicos.

## 8. Plan de comparación posterior

1. Fijar los mismos archivos y hashes, cuatro pares, estimador elegido M0 o M1, DSP, bloques, perfiles, apoyos exteriores, residual y formato. Mantener base sola y B/E como controles.
2. Evaluar por separado cada candidata individual orientada; luego reconstrucciones y ablations que retiren o incorporen una fuente relacionada. Comparar selección, fusión e híbrido con presupuestos iguales y reglas declaradas antes de ejecutar.
3. Con fuentes verdaderas sintéticas o referencias aisladas verificadas, medir error por región, fugas, pérdidas y comportamiento estéreo. Con audio real sin verdad verificada, registrar diferencias y hallazgos como indicadores, no como exactitud.
4. Comparar por escucha los mismos pasajes, sin normalizar ni modificar archivos; anotar voz fantasma, coros, guturales, guitarras, ataques, colas y espacialidad. Revisar picos para evitar recorte en la cadena de escucha. No confundir cierre matemático de suma con separación correcta.

## 9. Decisiones pendientes y garantías

**UNKNOWN:** aporte individual y redundancia reales por canción; polaridad y fase de D_R; si la hipótesis local sobre A o A−B es válida; criterio de confianza, transición y abstención; límites de error perceptibles; efectos auditivos; coste en Android/Termux. Ni una relación aproximada, ni una media normalizada, ni las etiquetas de MVSEP resuelven estos puntos.

Requieren aprobación y auditoría antes de implementar:

1. Qué candidatas se ensayarán para cada rama, incluyendo el uso condicionado de A y la orientación vocal de D_R.
2. Qué criterio permite seleccionar o ponderar por región sin acceder a la fuente verdadera; cómo se manejarán empates, huecos, contradicciones y correlación entre señales.
3. Qué hacer con polaridad incierta; ningún signo se escogerá automáticamente como corrección sin aprobación.
4. Si se incorpora o no una política de continuidad temporal o frecuencial, sus parámetros y sus pruebas.
5. Cómo registrar decisiones, referencias, hashes, comparación B/E y UNKNOWN; cómo medir coste y validar reproducción.
6. La modificación separada del contrato de alineación y de la interfaz, tras auditoría; no se aplicó en esta revisión.

Este documento añade diseño y oráculos. No modifica motor, código, parámetros, audio ni informe anterior; no implementa M2 ni declara un ganador.
