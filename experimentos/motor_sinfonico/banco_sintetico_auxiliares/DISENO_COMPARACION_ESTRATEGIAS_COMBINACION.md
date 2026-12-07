<!-- coderabbit-ai-generated:v1 -->

# Diseño experimental: combinación de candidatas auxiliares

## 1. Dictamen y procedencia

**Viable como diseño de investigación**, sujeto a revisión independiente de Cris y autorización de Will antes de implementar. Ninguna estrategia se declara ganadora. Base: [dbf5f62e6968c688d49bea38dd034379900bbdcb](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/tree/dbf5f62e6968c688d49bea38dd034379900bbdcb/experimentos/motor_sinfonico/banco_sintetico_auxiliares). Rama: coderabbit/use-preferred-name/68ba415c.

Se consultaron banco.py, fixtures.py, test_banco.py, README.md, INFORME_EJECUCION.md, resultados_sinteticos.json y el diseño anterior DISENO_BANCO_SINTETICO_AUXILIARES.md. Las 26 pruebas registradas en la base son antecedentes, no pruebas de este diseño. Implementación, experimentos nuevos, audio real y escucha: **NOT_EXECUTED**.

### Capacidades actuales

El banco genera coeficientes complejos sintéticos estéreo, calcula W y proyección acotada por separado, orienta máscaras y registra proyección sin acotar. Su fixed_fusion hace la media W de guías vocales válidas: C/E es 50/50 donde ambas son válidas, y si falta una renormaliza al voto restante. No es una fusión configurable general de familias ni de proyecciones. F9 marca contradicción con una etiqueta del fixture; no la detecta automáticamente. F11/F12 controlan duplicación. Se cuentan proyecciones individuales limitadas sobre cobertura evaluable con el oráculo.

## 2. Preguntas y límites de información

¿En qué condiciones una media o reconstrucción cambia el error? ¿Qué ocurre al repetir una candidata, compartir errores o usar un voto por familia? ¿Cómo influyen fase, cobertura, canal y pesos? ¿Cuándo falta información para comparar?

Cada estrategia recibe solo X, guías, orientación, validez matemática y pesos predeclarados. **Nunca consulta V, I, errores verdaderos, etiquetas de fixture ni oráculo** para escoger guías, pesos o resolver desacuerdos. El oráculo evalúa posteriormente. Cualquier referencia ideal que consulte verdad se identifica como **ORACULO_NO_DESPLEGABLE** y no se convierte en estrategia seleccionable.

## 3. Máscaras y orientación

Por celda de canal, frecuencia y trama, X=V+I. Para guía compleja G el banco utiliza:

- W(G)=|G|^1,8/(|G|^1,8+|X−G|^1,8), con denominador finito mayor que 10⁻¹⁰.
- P(G)=clip(Re(G·conj(X))/|X|², 0, 1), cuando |X|² supera max(10⁻²⁴, 10⁻¹²·máximo finito de |X|² del canal), con comprobaciones de finitud y desbordamiento. La P sin acotar se conserva.

No mezclar W con P: ejecutar cada estrategia una vez por método. Una guía cero puede ser válida; no equivale automáticamente a ausencia.

Sea m(G) la máscara orientada al objetivo supuesto de G y v(G) su conversión a conservación vocal:

| Candidata | Interpretación para el ensayo | v(G) |
|---|---|---|
| C, D_K, E y K=C+D_K | Vocal; C y D_K pueden representar solo una parte de la voz | m(G) |
| B, R+=A−D_R y R−=A+D_R | Instrumental; las reconstrucciones son hipótesis separadas | 1−m(G) |
| D_R y A−B | Vocal bajo hipótesis; signo y pureza no demostrados | m(G) |
| A | Instrumental únicamente como hipótesis de control | 1−m(G) |

Complementar una máscara no invierte la polaridad de su guía. La polaridad real de D_R sigue **UNKNOWN**; R+ y R− prueban hipótesis, no corrigen ni seleccionan signo. La orientación no prueba calidad o naturaleza de la señal.

Para una máscara vocal q, las salidas de prueba son qX y (1−q)X. Estas son particiones sintéticas complementarias, no una modificación de las dos ramas del motor.

## 4. Estrategias fijas

1. **Individuales:** estudiar C, D_K, E, B, D_R, A−B, R+, R− y K. B/E son controles históricos. K y R± se reconstruyen en complejo antes de calcular la máscara. Comparar K con C, D_K y E; R± con B y con el efecto de A o D_R tras orientar. No atribuir el mismo objetivo físico a A, D_R y B solo por compararlos.
2. **Pares:** 50/50 de máscaras vocales: q=(v(a)+v(b))/2. Ejemplos E/K, B/R+, E/B y K/R+; C/E es control histórico W. La media se hace después de las máscaras y generalmente difiere de calcular W o P sobre el promedio de señales. Pesos adicionales 25/75 y 75/25 se asignan a identidades y se publican antes de observar resultados.
3. **Voto individual:** media uniforme de una lista explícita de candidatas orientadas; repetir candidatas cuenta intencionalmente varios votos en el control de duplicación.
4. **Agrupación y un voto por familia:** como ejemplo fijado antes del análisis, q_K=(v(C)+v(D_K)+v(K)+v(E))/4, q_R=(v(B)+v(R+))/2, q=(q_K+q_R)/2. Los otros candidatos se pueden ensayar por separado o en grupos predeclarados bajo sus hipótesis. Registrar la lista y los pesos efectivos. Comparar con voto individual e interfamilia.
5. **Reconstrucciones:** estudiar E−K, R+−B y R−−B en complejo y también las máscaras finales. Una diferencia pequeña o cierre algebraico mejor no demuestra separación superior; las diferencias pueden contener errores cancelados.

C, D_K, K y E comparten información; A, B, D_R, R± y A−B también pueden hacerlo. La agrupación limita el peso de la multiplicidad, pero no garantiza independencia entre familias ni corrige un error común. No se introducen selectores, estrategias adaptativas o híbridas.

## 5. Cobertura, abstenciones y comparación

Calcular cobertura **nativa** por estrategia usando solo X, guías y sus reglas matemáticas. Para evaluar, intersectar con la validez de oráculo y fuentes; reportar ambas coberturas, índices, motivos, conteos y energía X cubierta por L/R. Canal con X completamente cero: **NO_EVALUABLE** para proyección y evaluación, sin inventar máscara ni puntuación.

Dos políticas futuras, siempre identificadas:

- **ESTRICTA:** abstenerse si falta cualquier candidata con peso positivo.
- **RENORMALIZADA:** q=Σ(w_j·v_j)/Σ(w_j) sobre candidatas válidas si su suma de pesos es positiva; de lo contrario abstenerse. Reportar votantes y pesos efectivos por celda. En agrupaciones, renormalizar primero dentro de familia y después entre familias disponibles, registrando ambas etapas.

La segunda política cambia pesos efectivos; no se oculta. La función actual fixed_fusion se asemeja a RENORMALIZADA para W vocal con pesos iguales, no a ESTRICTA. No se rellena falta de evidencia con 0, 0,5 u otro valor.

Para comparación emparejada, recalcular todas las métricas en la **intersección** de las coberturas evaluables de las estrategias comparadas, por canal y método. Informar también resultados nativos, celdas y energía excluidas; intersección vacía: NO_EVALUABLE. Para varios métodos, declarar antes si la intersección es global o por pares. Una mejora en cobertura nativa no prueba mejora en las celdas omitidas.

## 6. Matriz mínima de fixtures adicionales — NO EJECUTADOS

Convención reproducible: arreglos complejos [canal, frecuencia, trama]; salvo indicación, una celda por canal idéntica, V=I=0,5, X=1 y guías A=1, B=0,5, D_R=0,5, C=D_K=0,25, E=0,5. K y R± se calculan después de cada cambio. Definir a=W(0,2)≈0,076186224088; W(0,8)=1−a. P(0,2)=0,2 y P(0,8)=0,8. El oráculo de máscara vocal acotada es 0,5 donde V=I=0,5. Resultados siguientes son **expectativas analíticas**, no mediciones.

| ID | Fuentes, guías y error introducido | Estrategia y resultado esperado | Conclusión permitida / no permitida |
|---|---|---|---|
| N01 duplicación | Base; C=0,5, D_K=0, E=0,2; K=0,5; E degradada. | C/E frente a C/E/E/E: W (0,5+a)/2 frente a (0,5+3a)/4; P 0,35 frente a 0,275. La duplicación aleja de 0,5. | Efecto local de repetir un error / no prueba que duplicar siempre empeore. |
| N02 error compartido | Cuatro celdas por canal; E=K=[0,2;0,2;0,8;0,8]; C=D_K=K/2. | E/K 50/50 reproduce cada máscara, para W y P; acuerdo no corrige el error. | Error común puede sobrevivir / no demuestra independencia. |
| N03 errores cruzados | Cuatro celdas: E=[0,2;0,2;0,8;0,8], K=[0,2;0,8;0,2;0,8], C=D_K=K/2. | Media E/K es 0,5 en dos celdas opuestas; en concordantes igual al individual. Error cuadrático medio de máscara es la mitad del individual para W y P. | Hay compensación en estas cuatro celdas equilibradas / no acredita independencia de modelos reales. |
| N04 familia degradada | E=0,2; C=D_K=0,1; B=R+=0,5, con A=1 y D_R=0,5. | E/B y K/R+ dan P=0,35. Media individual C,D_K,K,E,B,R+ da P≈0,2667. Agrupación del §4 da P=0,325. W se calcula aparte con iguales pesos. | La multiplicidad altera la influencia / agrupación no garantiza calidad. |
| N05 calidad local | Dos frecuencias × dos tramas por canal, V=I=0,5; E=[[0,5;0,2],[0,2;0,5]], K=[[0,2;0,5],[0,5;0,2]], C=D_K=K/2. | Cada guía es mejor en distintas celdas; la media queda entre ambas. El límite ORACULO_NO_DESPLEGABLE elige 0,5 solo para análisis. | La utilidad cambia por celda / no autoriza un selector basado en verdad. |
| N06 cobertura estéreo | Dos frecuencias × dos tramas; V=I=0,5; E=0,5 salvo E[L,0,1]=NaN; C=0,5, D_K=0 salvo C[R,1,0]=NaN. | C/E estricta cubre 3/4 en L y R; renormalizada 4/4 con un voto único por canal. En intersección coinciden. | Cobertura y votos cambian / no atribuir superioridad a muestras distintas. |
| N07 contradicción | C=0,8, D_K=0, E=0,2, B=0,8. K=0,8; orientación vocal de B=0,2 con P. | K/B discrepan; media vocal 0,5 con W y P por simetría. Registrar desacuerdo sin usar etiqueta. | El conflicto puede compensarse / no identifica la guía correcta. |
| N08 fase | E=0,5i, C=0,5, D_K=0, V=I=0,5. | E: W≈0,190233430421 y P=0; K=0,5 en ambos. Media W≈0,3451167152105, P=0,25. | Fase afecta métodos de modo distinto / no implica un artefacto audible. |
| N09 dominancia | Dos celdas por canal: (V,I)=(0,8,0,2) y (0,2,0,8); E=V, C=D_K=V/2, B=I, A=1, D_R=V. | E y B orientadas coinciden en W y en P; P vocal coincide con 0,8 y 0,2, W no necesariamente. | Sensibilidad al método y dominancia / coincidencia no demuestra pureza general. |
| N10 pesos | C=0,5, D_K=0, E=0,2; comparar pesos C/E 25/75, 50/50, 75/25 fijados de antemano. | P=0,275; 0,35; 0,425. W: 0,25·0,5+0,75a; (0,5+a)/2; 0,75·0,5+0,25a. | Sensibilidad en este ejemplo / no optimizar pesos con el oráculo ni extrapolar. |
| N11 ausencia | Dos celdas por canal: C=[0,5;0,5], E=[0,2;NaN], D_K=0; V=I=0,5. | C/E estricta evalúa una celda; renormalizada ambas, con 100 % C en la segunda. Coinciden sobre la primera. | Cambio de peso y cobertura / no ocultar dicha modificación. |
| N12 signo | A=0,8, B=0,5; D_R=+0,3 o −0,3 en casos separados. | Positivo: R+=B y R−=1,1; negativo: R−=B y R+=1,1. Proyección instrumental de 1,1 se limita a 1; W se calcula aparte. | Signo influye en reconstrucción y límites / no prueba polaridad real. |

N03 tiene errores cruzados deterministas con correlación muestral cero en su cuadrícula equilibrada; eso no demuestra independencia estadística de modelos. Repetir cada caso permutando L/R verifica la simetría, sin mezclar canales. NaN representa guía no evaluable, no audio. Los fixtures actuales F1–F8 ya cubren ejemplos individuales de C, D_K, E, K, A−B, D_R, B y R+; los nuevos no los sustituyen.

## 7. Métricas y criterios predefinidos

Por método, estrategia, canal y cobertura nativa o común:

- **Máscara:** media y máximo de |q−clip(Re(V·conj(X))/|X|²,0,1)| en celdas válidas. Es distancia a un oráculo real acotado, no calidad percibida.
- **Fuentes:** Σ|qX−V|², Σ|(1−q)X−I|², RMS por celda y errores relativos a energía V/I. Informar numeradores, denominadores y cobertura.
- **Fuga y pérdida:** Σ|(1−q)V|² y Σ|qI|² frente a la energía correspondiente. Al usar máscaras complementarias son también las pérdidas de V e I definidas por el banco: no son evidencias independientes.
- **Fase:** ángulos de qX frente a V y de (1−q)X frente a I, con índices y cobertura, magnitudes finitas mayores que 10⁻¹² según la base. Guía contra fuente solo para guía individual; una media de máscaras no tiene guía compleja única, por tanto NO_APLICA. Tratar ángulos de forma circular.
- **Cierre:** Σ|X−(qX+(1−q)X)|². Aquí es una identidad algebraica salvo redondeo y no mide separación.
- **Proyecciones limitadas:** contar por candidata y canal valores sin acotar <0 o >1 entre celdas evaluables, tanto en cobertura nativa de evaluación como en la común. Abstenciones se informan aparte. No sumar conteos como si fueran celdas únicas ni atribuir una proyección sin acotar nueva a una media de máscaras ya limitadas.
- **Conjunto L/R:** sumar numeradores, energías y cuentas de canales evaluables antes de dividir, con el umbral y canales incluidos de combined_metrics. No promediar razones de canales ni mezclar señales. Denominador insuficiente o valor no finito: NO_EVALUABLE.

Mantener fixture y hashes, X, guías, método, umbrales, orientación y cobertura común; variar solo la estrategia o peso declarado. Comparar contra expectativas fijadas antes de ejecutar y registrar diferencias por métrica. Si las métricas discrepan, informar el compromiso sin puntuación global. Identidades y conteos requieren igualdad; en float64 ordinario usar tolerancia absoluta y relativa 10⁻¹² del diseño previo. Para escalas extremas justificar cotas por separado; no es un umbral perceptual.

## 8. Riesgos, UNKNOWN y aprobación

Los coeficientes complejos independientes por frecuencia y trama no garantizan una STFT consistente. Pueden demostrar propiedades algebraicas sintéticas; no demuestran separación acústica ni calidad perceptual y no sustituyen audio real autorizado y escucha estéreo. La suma exacta no demuestra ausencia de fuga. La agrupación tampoco elimina errores compartidos y una guía parcial puede omitir una parte vocal.

**UNKNOWN:** polaridad y contenido real de D_R; dependencia de familias reales; cobertura y utilidad audible en canciones; rendimiento y compatibilidad Termux. Las relaciones K≈E y R+≈B no se asumen exactas.

Antes de implementación, Will y Cris deben revisar la lista de pares y grupos, pesos fijos, políticas de cobertura, presentación de resultados y criterios de evaluación posterior con audio. La simplificación de alineación permanece como propuesta documental separada; no se modifica aquí.

## 9. Alcance de una eventual implementación

Solo con autorización independiente: ampliar el banco aislado con fixtures adicionales, estrategias fijas por método y orientación, coberturas estricta/renormalizada, trazas de pesos y evaluaciones emparejadas. Verificar que no reciben verdad ni etiquetas y conservar la trazabilidad de los controles actuales. Cualquier ejecución, integración en el motor y cambios a M0/M1/M2 o perfiles requieren autorización aparte. Esta entrega termina con el diseño; implementación futura **NOT_AUTHORIZED**, nuevos experimentos y audio **NOT_EXECUTED**.
