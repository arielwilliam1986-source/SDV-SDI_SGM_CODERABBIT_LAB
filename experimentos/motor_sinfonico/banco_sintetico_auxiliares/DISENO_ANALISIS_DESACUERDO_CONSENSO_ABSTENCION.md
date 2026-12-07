<!-- coderabbit-ai-generated:v1 -->

# Diseño de análisis de desacuerdo, consenso y abstención

## 1. Objetivo, alcance y dictamen

Se propone un diagnóstico reproducible para describir diferencias entre máscaras auxiliares, localizar sus cambios y registrar dónde faltan datos. La propuesta sirve para auditoría y requiere revisión independiente de Cris y decisión final de Will. No establece una regla de selección, una estrategia híbrida ni una modificación de M0/M1. **Nuevas métricas y fixtures: NOT_EXECUTED.** La propuesta no se considera aprobada.

Referencia: commit [c8f796750b4fd3888e7d72bdfa739542ff7cbb56](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/tree/c8f796750b4fd3888e7d72bdfa739542ff7cbb56/experimentos/motor_sinfonico/banco_sintetico_auxiliares) de la rama coderabbit/use-preferred-name/68ba415c. Fuentes revisadas: DISENO_COMPARACION_ESTRATEGIAS_COMBINACION.md, INFORME_COMPARACION_ESTRATEGIAS.md, resultados_combinacion_sinteticos.json, estrategias_combinacion.py, fixtures_combinacion.py y test_estrategias_combinacion.py. También se consultó comparar_combinacion.py para entender la serialización y el alcance de las métricas. La suite de 20 pruebas nuevas y 26 históricas corresponde a la entrega anterior; no se volvió a ejecutar en esta tarea.

## 2. Fundamento y evidencia disponible

El desacuerdo describe cuánto difieren estimaciones; por sí solo no informa cuál es correcta ni si un error será audible. El acuerdo puede incluir un error común. Promediar señales discrepantes puede compensar errores o ocultarlos.

Observaciones ya guardadas en el JSON y en el informe anterior, para P y canal L, sobre sus coberturas:

| Caso | Datos publicados | Interpretación limitada |
|---|---|---|
| N02 | E y K: [0,2, 0,2, 0,8, 0,8]; error medio de cada una frente al oráculo sintético: 0,30. | Coinciden entre sí y comparten error en este fixture. |
| N03 | E: [0,2, 0,2, 0,8, 0,8]; K: [0,2, 0,8, 0,2, 0,8]; media E/K: [0,2, 0,5, 0,5, 0,8]. Error medio: 0,15. | En dos celdas la media compensa errores opuestos; la mejora no se generaliza. |
| N01 | C/E=0,35; C/E/E/E≈0,275 frente al oráculo 0,5. | Repetir una guía degradada altera el peso y empeora el resultado en este caso. |
| N06 | C/E estricta cubre 3/4; renormalizada 4/4 en cada canal. | Un resultado con un solo voto no aporta comparación entre dos candidatas. |
| N07 | K=0,8, B orientada≈0,2, media≈0,5; oráculo 0,5. | La compensación puede ser accidental; la discrepancia no dice cuál guía es correcta. |
| N08 | E proyectada=0 y K=0,5; con W E≈0,190233 y K=0,5. | La diferencia depende del método y la fase; no demuestra un efecto audible. |
| N09 | E y B orientadas coinciden; error medio W≈0,123814 y P=0 para estas dos celdas. | Coincidencia de candidatas no garantiza proximidad al oráculo incluso con guías de las fuentes sintéticas. |

Los valores de error usan una referencia sintética conocida y están disponibles **solo para evaluación**. El oráculo se llama ORACULO_NO_DESPLEGABLE: no participa en selección, pesos ni decisiones de abstención de señales. No se han medido las nuevas métricas de esta propuesta: las cifras anteriores son máscaras y errores ya registrados.

## 3. Notación y comparabilidad

Un índice u=(c,f,t) contiene canal L/R, bin de frecuencia y trama. X es la mezcla sintética compleja. Cada candidata j produce una máscara q_j(u) en [0,1] y una validez nativa s_j(u). Se usa una sola convención: **conservación vocal**, de modo que qX representa SDV y (1−q)X SDI en el banco sintético.

Para C, D_K, E, K=C+D_K, D_R y A−B se usa la máscara de orientación vocal; D_R y A−B son hipótesis. Para B, R+=A−D_R, R−=A+D_R y A bajo hipótesis instrumental, se usa el complemento 1−m. El signo real de D_R es **UNKNOWN**; complemento de máscara no es inversión de polaridad. Las orientaciones y umbrales se mantienen como en la base. C y D_K pueden representar partes distintas de la voz: compararlas con E o K describe diferencia de asignación, no prueba que sean estimaciones completas intercambiables.

Para comparar i y j, el conjunto nativo es T_ij={u: s_i(u) y s_j(u), valores finitos, misma rejilla y misma orientación}. Las máscaras se comparan **W con W o P con P**, nunca se mezclan. La intersección adicional con V/I y la proyección válida se llama T_ij^eval; se utiliza únicamente para evaluar error frente a verdad sintética. La validez nativa y la de evaluación se registran por separado. La proyección P ya acotada puede ocultar diferencias de sus valores sin acotar: registrar esos valores y conteos de limitación cuando estén disponibles.

Si difieren rejilla, duración, canal, convención, método o procedencia necesaria, registrar NO_COMPARABLE; no reindexar, interpolar, alinear ni asumir equivalencia. En el banco actual los índices son coordenadas de una rejilla sintética, no frecuencias en Hz o tiempos en segundos.

## 4. Métricas propuestas

Para cada par prefijado y cada celda u de T_ij:

- Diferencia firmada Δ_ij(u)=q_i(u)−q_j(u) y absoluta d_ij(u)=|Δ_ij(u)|. Ambas están entre −1 y 1 / 0 y 1 respectivamente. La absoluta no muestra qué estimación es mayor; guardar también signo.
- Para un conjunto explícito de celdas S en un canal: n=|S∩T_ij|, media Σd/n, máximo max(d), mínimo y distribución empírica. Si n=0, valores NO_EVALUABLE, no cero.
- Para cuantiles predefinidos p=0,50 y 0,90, ordenar los n valores de menor a mayor y tomar el de rango uno-basado ceil(p·n), sin interpolación. Publicar n, valores ordenados o histograma con límites prefijados y los criterios de bins; con n pequeño los cuantiles no describen una población. No se introducen cortes de calidad.
- Mapa local Δ y d por (f,t), con máscara de validez y motivos por celda. Perfil frecuencial: media sobre tramas comparables de cada frecuencia; perfil temporal: media sobre frecuencias comparables de cada trama. Registrar n por punto. Las regiones deben declararse por índices antes de examinar métricas y no se identifican automáticamente como eventos musicales.
- Resumen global por par y canal: media, máximo, cuantiles, n, cobertura y energía X en el mismo conjunto. Si hay varias parejas, dar cada pareja por separado; si se resume el conjunto, fijar lista de pares y calcular Σd/Σn sobre pares-celdas, explicando que celdas con más pares contribuyen más. Informar también cobertura por par. Un máximo puede depender de una sola celda; una media puede ocultar un pico localizado.
- La energía cubierta se obtiene sumando |X|² en las celdas comparables finitas; se reportan también energía excluida y cantidad. Como vista complementaria opcional, Σ(|X|²·d)/Σ|X|² solo cuando denominador finito >0. El denominador, cobertura y resultado NO_EVALUABLE cuando sea cero se registran; no se confunde con la media uniforme ni se introduce un umbral nuevo de selección. Esto no es una medida perceptual.

L y R se informan separados. Si se necesita un resumen combinado, sumar Σd y n de ambos canales antes de dividir, y para la vista energética sumar sus numeradores y denominadores; nunca promediar porcentajes sin ponderación ni mezclar sus señales. Conservar ambos mapas y estados. Una diferencia grande entre L y R no demuestra por sí sola deterioro estéreo.

## 5. Dentro de familias, entre familias y después de combinar

Antes de medir se documentan identidades, modelo, orientación, método, grupo y votos. En Karaoke se pueden inspeccionar E/K y también diferencias C/D_K/E/K, explicando su carácter parcial. En Reverb se pueden inspeccionar B/R+ y R− de forma separada, así como D_R y A−B bajo hipótesis. A se incluye solo bajo la hipótesis instrumental ya usada en el banco. No se afirma independencia entre candidatos ni entre familias.

**Dentro de una familia:** informar métricas por cada pareja definida y cobertura de esa pareja. K es una reconstrucción exacta de las guías C+D_K en el experimento; no se cuentan los tres como pruebas independientes. La coincidencia de K y E puede proceder de un cálculo compartido y no garantiza exactitud.

**Entre familias:** comparar máscaras individuales compatibles, por ejemplo E frente a B orientada, o resúmenes por familia calculados con la agrupación fija ya existente. Ejemplo: q_K=media(C,D_K,K,E), q_R=media(B,R+) con reglas de validez declaradas; medir |q_K−q_R| en su intersección. Guardar además las discrepancias internas y los pesos reales. Los promedios de familia pueden ocultar conflictos internos.

**Después de combinar:** medir diferencia entre la salida de la combinación y cada entrada sobre intersección, junto con los pesos y cobertura. Dos combinaciones pueden coincidir con entradas muy diferentes. Esto describe el efecto de una combinación ya definida, sin elegir otra ni modificarla.

Ejemplo conceptual de duplicación: en una celda, máscaras 0,2 y 0,8 tienen diferencia 0,6; con lista [0,2,0,8,0,8,0,8], la media de las seis diferencias entre pares es 0,3. El menor promedio se debe a copias, no a nueva evidencia. Reportar listas con y sin duplicación exacta cuando esté declarada y número de copias; no inferir independencia de guías parecidas.

## 6. Consenso, error compartido y significado

- **Consenso correcto:** aproximación al objetivo solo cuando una referencia independiente y válida lo respalda para esa celda; con la verdad sintética disponible se puede evaluar frente al oráculo limitado, sin usarlo para decidir.
- **Consenso incorrecto/error compartido:** N02 muestra igualdad de E/K y distancia 0,30 al oráculo P. Su acuerdo no valida una salida.
- **Compensación:** N03 y N07 muestran promedios cercanos al oráculo en algunos puntos por errores opuestos; puede ser coincidencia accidental. El mismo promedio puede surgir de valores correctos o de errores que se cancelan.
- **Discrepancia que oculta información:** un promedio local puede borrar una diferencia extrema o un detalle que una sola guía conserva. Las máscaras resultantes no permiten recuperar automáticamente la información descartada.

Desacuerdo bajo significa cercanía de estimaciones en cobertura común, sin garantizar exactitud. Un valor moderado o alto describe magnitud y requiere interpretación relativa al conjunto y la aplicación; ninguna de estas palabras tiene aquí umbral universal. Una concentración por frecuencia o trama localiza la diferencia pero no identifica una fuente o artefacto. Diferencias entre o dentro de familias indican dependencia de decisiones y posibles errores distintos; no señalan al responsable.

No se proponen umbrales de confianza ni una abstención por valor alto. Antes de cualquier umbral habría que definirlo en otro diseño, con datos de referencia independientes y representativos, calibración y validación separadas, cobertura, incertidumbre y escucha estéreo. Sin esa evidencia su utilidad permanece UNKNOWN.

## 7. Cobertura y abstención diagnóstica

Cada par/celda incluye identificadores, validaciones y estado:

| Estado propuesto | Condición | Interpretación |
|---|---|---|
| NO_EVIDENCIA | Ninguna candidata válida en la celda | Sin comparación ni máscara diagnóstica. |
| UNA_CANDIDATA | Solo una válida | Existe una máscara individual, pero desacuerdo entre candidatas NO_EVALUABLE. |
| COBERTURA_PARCIAL | Algunos votos previstos faltan y al menos dos son comparables | Calcular solo pares válidos y registrar identidades, número y energía; no tratar cobertura parcial como calidad. |
| NO_COMPARABLE | Datos presentes con método, rejilla, orientación o procedencia incompatible | Abstener diagnóstico y dejar motivo; no transformar automáticamente. |
| COMPARABLE | Al menos dos candidatas válidas y compatibles | Reportar diferencias sin juzgar corrección. |
| DESACUERDO_REGISTRADO | Existe una diferencia numérica en datos comparables | Registrar magnitud, localización y cobertura; no asignar una causa. |
| CONTRADICCION_DECLARADA | Una contradicción externa o de fixture es documentada | Registrar origen; una diferencia de máscaras por sí sola no demuestra contradicción semántica. |

Los últimos dos son etiquetas descriptivas adicionales, no sustituyen el estado de cobertura ni disparan selección. **ABSTENCIÓN_DIAGNÓSTICA** se usa si no hay dos estimaciones comparables; una combinación renormalizada puede aun así producir salida con un voto según la política existente. No convertir esa salida en evidencia de consenso. Si no hay votos, se conserva la abstención de la combinación. Si falta verdad en evaluación, ORACULO_NO_DESPLEGABLE=NO_EVALUABLE sin alterar disponibilidad de candidatas. No sustituir valores ausentes por 0, 0,5 o un promedio.

ESTRICTA y RENORMALIZADA mantienen su funcionamiento actual. En la primera falta de un voto invalida la combinación; en la segunda cambian los pesos efectivos al faltar votos y hay que registrar ese cambio dentro de cada familia y entre familias. Comparar ambas sobre intersección y publicar además cobertura nativa y energía excluida. Los estados UNKNOWN, NOT_EXECUTED y ABSTENCIÓN no son PASS.

## 8. W, P y estrategias actuales

W y P producen máscaras con fórmulas y guardas diferentes; medir desacuerdo dentro de cada método. En P documentar también proyecciones sin acotar y limitadas; un empate tras limitar puede ocultar valores diferentes. N08 muestra que comparar resultados de W y P como si fueran votos de una misma combinación sería engañoso.

Comparar controles individuales, media uniforme y agrupación por familias según el catálogo fijo del commit base, guardando pesos y cobertura. La media y los votos no se cambian en este diseño. El diagnóstico se propone como observación posterior independiente del cálculo de máscaras, no como decisión automática de qué candidata usar. Cualquier evaluación con V/I se hace en otra etapa; ninguna política recibe fuente verdadera ni etiqueta de fixture.

## 9. Fixtures adicionales propuestos — NOT_EXECUTED

Convención para D01–D10: P por canal, X=1, V=I=0,5 en todas las celdas salvo D10. Una guía vocal real g produce q=g; una instrumental B real produce q_B=1−B. Por defecto C=D_K=0,25, E=0,5, A=1, B=0,5, D_R=0,5. K=C+D_K y R+=A−D_R. L y R iguales salvo indicación. Las máscaras son expectativas analíticas, no resultados medidos; mantener simultáneamente las relaciones entre guías. Para cada caso registrar mapa, diferencias firmadas/absolutas, media, máximo, cuantiles, índices y cobertura por canal; cualquier evaluación con V/I es posterior.

| ID y objetivo | Entradas y comportamiento esperado | Métricas adicionales | Conclusión admisible / prohibida |
|---|---|---|---|
| D01: error común | E=0,2, C=D_K=0,1 → K=0,2. E/K d=0, oráculo sintético 0,5. | Error de máscara de cada una =0,3 en cobertura común. | Consenso con error compartido / consenso demuestra verdad. |
| D02: errores opuestos | E=0,2, C=D_K=0,4 → K=0,8. d=0,6; media fija=0,5. | Error individual 0,3; media 0. | Compensación de este caso / el promedio será siempre correcto. |
| D03: desacuerdo local | Cuatro celdas de una frecuencia × cuatro tramas; E=[0,5,0,5,0,5,0,2], K=[0,5,0,5,0,5,0,8], C=D_K=K/2. | Mapa d=[0,0,0,0,6], media 0,15, máximo 0,6; cobertura 4/4. | La media esconde un pico / deducir audibilidad o identidad de instrumento. |
| D04: familias opuestas con acuerdo interno | E=0,8; C=D_K=0,4 → K=0,8; B=0,8, A=1,3, D_R=0,5 → R+=0,8; q_B=q_R+=0,2. Grupos prefijados E/K y B/R+. | Diferencias E/K y B/R+ cero; diferencia entre medias de grupos 0,6. | Desacuerdo entre estos grupos / todas las familias están internamente de acuerdo: C y D_K son parciales y no se incluyen en ese resumen. |
| D05: diferencia interna | C=0,2, D_K=0, E=0,8 → K=0,2; d(C,E)=0,6. | Señalar roles parciales, cobertura y diferencias C/E y K/E. | Divergencia de asignación / concluir que C o E está equivocada por su nombre. |
| D06: duplicación | E=0,2; C=D_K=0,4 → K=0,8; listas [E,K] y [E,K,K,K]. | Media de distancias de pares 0,6 frente a 0,3; conteos de 1 y 6 pares. | La duplicación cambia un agregado / aumenta evidencia independiente. |
| D07: ausencia y desacuerdo | 1 frecuencia × 3 tramas por canal; C=[0,5,0,5,0,5], E=[0,5,0,8,NaN]. | d válido [0,0,3], media 0,15, máximo 0,3; 2/3 comparable, una celda UNA_CANDIDATA. | Localizar cobertura y discrepancia / interpretar la tercera como acuerdo cero. |
| D08: diferencia L/R | E_L=0,2, K_L=0,8; E_R=K_R=0,5; C=D_K=K/2. | d_L=0,6 y d_R=0; conjunto por cuentas=0,3. | Revela asimetría por canal / concluir daño perceptual estéreo. |
| D09: referencia equivocada | E=K=0,2; C=D_K=0,1; referencia externa hipotética q_ref=0,2; V=I=0,5. | d(E,K)=0, error frente a q_ref=0, error frente a oráculo sintético=0,3. | Un acuerdo con referencia errónea es engañoso / confirmar calidad sin verificar procedencia de referencia. |
| D10: abstención | V=1, I=−1 → X=0; guías finitas. | No candidatos válidos bajo guardas de mezcla del banco; cobertura 0, métricas NO_EVALUABLE. | Abstención diagnóstica / fabricar máscara 0,5 o reportar acuerdo perfecto. |

Para N06 y otros casos con NaN, los valores ausentes representan ausencia de guía sintética, no silencio musical. Extender futuras pruebas con permutación L/R, pares no comparables, P limitada e intersecciones vacías; sin implementar en este encargo.

## 10. Criterios para una futura evaluación

1. Fijar previamente pares, grupos, métodos, orientación, regiones y reglas de cobertura; conservar hashes y versiones.
2. Reproducir valores calculables D01–D10 por canal, índices y cobertura; identidad de conteos exacta, y tolerancia absoluta y relativa de 10⁻¹² para cálculos ordinarios float64, heredada del diseño previo. Para casos extremos justificar otras cotas numéricas sin confundirlas con calidad.
3. Comprobar invariancia al intercambiar el orden de pares para |Δ| y cambio de signo de Δ; permutar L/R debe permutar resultados sin contaminar el otro canal. Verificar que duplicados alteran el agregado de pares según su multiplicidad y que la lista única declarada se informe aparte.
4. Comprobar independencia del diagnóstico frente a V/I cambiando las fuentes manteniendo X y guías iguales; solo la evaluación con verdad puede cambiar. Sin referencias válidas, las métricas contra verdad son NO_EVALUABLE.
5. Registrar mapa, distribución, conteos, energía cubierta/excluida, motivos, valores limitados P y métricas de separación existentes en coberturas nativa y común. Un mismo promedio global no equivale a idéntico mapa local.
6. Mantener la estrategia, datos de entrada y política sin cambios: el diagnóstico no altera pesos ni salida. El cierre complementario es control algebraico, no indicador de separación.

## 11. Limitaciones, UNKNOWN y próximos pasos

El banco usa coeficientes complejos independientes que pueden no corresponder a una STFT consistente. Estos experimentos pueden estudiar algebra y controles sintéticos; **no demuestran separación acústica, calidad perceptual ni comportamiento con canciones reales**. Las diferencias de máscaras no prueban fase de fuente, independencia entre modelos, bleeding audible ni timbre. Los ejemplos son pequeños y deliberadamente construidos: ninguna conclusión estadística general está justificada.

**UNKNOWN:** fiabilidad de referencias reales, dependencia de guías en canciones, polaridad real de D_R, calibración de cualquier umbral y efecto audible del desacuerdo. **NOT_EXECUTED:** métricas y fixtures nuevos, procesamiento de audio real, escucha e integración. La investigación de alineación es una decisión separada; esta propuesta no la modifica.

Dictamen propio: el diseño cubre comparaciones, cobertura y abstención sin necesidad de seleccionar candidatas; sus métricas precisan auditoría y posterior validación antes de cualquier uso. Próximos pasos: revisión de Cris, decisión de Will y, solo con autorización independiente, una implementación y pruebas sintéticas. Cualquier prueba de audio también requiere autorización específica.
