<!-- coderabbit-ai-generated:v1 -->

# Estudio de integración de las seis señales auxiliares en M0/M1

Dirigido a Will y a Cris para auditoría independiente. Estado: **diseño documental**. Implementación y pruebas de las alternativas: **NOT_EXECUTED**. Procesamiento de audio real, escucha y comprobación en Android/Termux: **NOT_EXECUTED**. No se establece un método ganador.

## 1. Dictamen

Las seis señales pueden aportar información, pero sus nombres y relaciones aproximadas no permiten saber de antemano cuál conserva mejor la voz o el instrumental de una canción. Es posible comparar dos candidatas completas por familia —B frente a A−D de Reverb y E frente a C+D de Karaoke— y estudiar por separado sus componentes y diferencias. Esa comparación podría alimentar una futura estrategia adaptable; no demuestra que sea mejor que la guía actual.

**Recomendación para investigar, no para implementar:** conservar B y E como control histórico, generar las reconstrucciones solo dentro de cada familia, medir sus diferencias y comparar selección, fusión y un esquema híbrido. El híbrido es el diseño más completo para investigar porque admite las otras opciones, pero sus criterios de decisión, confianza y abstención aún son **UNKNOWN**. Ninguna fuente debe ganar permanentemente por diseño ni por su nombre. Una señal individual puede ayudar como indicio local aunque no sea una guía completa de lo que se pretende retirar.

La simplificación de alineación solicitada por Will cambia el contrato de la Base Universal, sección 3, que exige verificar la alineación exacta antes de combinar señales. El nuevo flujo propuesto permite ejecutar sin evidencia externa ni bloqueos por correlación; el resultado debe declarar la alineación **UNKNOWN**. Tener la misma frecuencia, canales y número de muestras no demuestra alineación. Esta es una decisión autorizada por el director para el diseño, y no se ha aplicado al código.

## 2. Base, alcance y fuentes

- Repositorio: SDV-SDI_SGM_CODERABBIT_LAB. Rama inspeccionada: coderabbit/use-preferred-name/68ba415c. Commit de referencia: **d892861ecaa52ad1a5f11a4b41ea01c148dc0e43**. Este estudio añade un documento; no cambia el motor ni sus informes previos.
- [Inventario y roles actuales](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/motor_sinfonico.py#L74-L124): esquema 2 registra las seis señales, pero únicamente B y E están marcadas como máscara auxiliar; A, D de Reverb, C y D de Karaoke se registran como referencias.
- [Máscaras y perfiles actuales](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/mascaras.py) y [cálculo y síntesis](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/motor_sinfonico.py#L211-L238).
- [M1 actual](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/mascara_m1.py) y [adaptación anterior y sus límites](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/ADAPTACION_ESTRUCTURA_M0_M1.md).
- Referencia histórica: [Dual v2 y sus reconstrucciones auxiliares](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/9b8e7909042b79000efd336e6c888cb77c1ebf3c/experimentos/v2_evaluaciones/elis/motor/motor_dual.py). Su forma de combinar guías no prueba que las alternativas propuestas sean superiores.
- Base_universal_sdv-sdi.md, documento previamente aportado por Will, sección 3: contrato de alineación y verificación. No se ha modificado ni publicado en este encargo.

La [ejecución actual](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/d892861ecaa52ad1a5f11a4b41ea01c148dc0e43/experimentos/motor_sinfonico/motor_sinfonico.py#L273-L307) exige evidencia externa, examina correlaciones y puede detenerse. Los cuatro pares simples forman el estimador principal: M0 sigue siendo predeterminado y M1 se selecciona explícitamente. Este informe no autoriza M2 ni cambia sus fórmulas.

## 3. Qué hace actualmente el apoyo

Para cada canal, frecuencia y trama, el motor transforma el Mix y sus guías a la misma rejilla. Para una guía auxiliar G y el espectro X del Mix calcula la máscara R(G) con el cociente de magnitudes elevadas a 1,8:

R(G) = |G|^1,8 / (|G|^1,8 + |X−G|^1,8).

El par es válido si la suma del denominador supera 10⁻¹⁰. Si es inválido, el apoyo no interviene en ese punto. En SDV la guía actual es B y representa una estimación de instrumental que se pretende retirar; en SDI la guía actual es E y representa una estimación de voz que se pretende retirar. El motor mezcla esa máscara con la máscara base según el peso externo del perfil y aplica el complemento al Mix. Conserva la síntesis existente y las salidas WAV float32.

La máscara tiene valores adimensionales. No es la onda de audio: su aplicación y la síntesis producen las salidas. La razón utiliza el complemento complejo X−G, por lo que diferencias de fase y polaridad de G pueden cambiar el resultado incluso si |G| no cambia. Las guías y sus complementos son estimaciones, no referencias aisladas perfectas.

## 4. Análisis de las seis señales

Se usan nombres distintos para las dos señales D: **D_K** es lead de Karaoke y **D_R** es voz seca de Reverb Removal. No se cruzan componentes entre familias ni entre versiones de modelo.

| Señal | Función declarada | Posible información y límite |
|---|---|---|
| C, vocals-back | Voces de acompañamiento | Puede resaltar coros en regiones donde una guía completa los atenúe; también puede contener errores o instrumentos. Su utilidad adicional respecto a E es UNKNOWN. |
| D_K, vocals-lead | Voz principal | Puede ayudar a identificar pasajes de voz principal que E no destaque de igual forma; también puede omitir coros o colas. Utilidad adicional real: UNKNOWN. |
| E, vocals-full | Estimación de voces completas | Puede conservar información que no esté bien repartida entre C y D_K, o presentar otros errores. Una diferencia con su suma no identifica por sí sola una mejora. |
| A, restored | Señal restaurada de Reverb | Compararla con B y D_R permite examinar la reconstrucción A−D_R y su discrepancia; A por sí sola no se declara instrumental aislado. |
| B, instrumental | Estimación instrumental | Guía actual para retirar instrumental de SDV; puede conservar voz o perder instrumentos. Puede ser preferible a la reconstrucción en algunas regiones, sin garantía. |
| D_R, dry/no-reverb vocal | Estimación de voz seca | Ayuda a analizar qué cambia entre A y A−D_R. Es información vocal, no una estimación instrumental independiente; su fase y contenido influyen en la resta. |

C y D_K por separado pueden revelar qué componente cambia, pero una máscara calculada solo con uno puede retirar únicamente una parte de las voces. Del mismo modo, A y D_R por separado no deben interpretarse automáticamente como instrumentales alternativos. Su valor para decidir un tratamiento local necesita pruebas con señales conocidas y escucha; ninguna de las seis señales constituye una verdad de referencia por sí misma.

## 5. Relaciones, residuos y polaridad

### Karaoke

Por canal y muestra o mediante operaciones complejas en la misma STFT:

- Reconstrucción K = C + D_K.
- Diferencia ΔK = E − K.

Will observó que C+D_K se aproxima considerablemente a E. **No se ha medido en este encargo**, ni se presume igualdad en toda canción o región. ΔK permite localizar discrepancias, no determinar si E o K es más fiel. K combina componentes relacionados; tratar C, D_K, K y E como cuatro votos independientes sobre la voz completa sobrerrepresentaría la familia.

### Reverb Removal

- Hipótesis con polaridad almacenada de D_R: R₊ = A − D_R; diferencia ΔR₊ = A − D_R − B.
- Comparación diagnóstica con signo opuesto: R₋ = A + D_R; diferencia ΔR₋ = A + D_R − B.
- ΔR₋ − ΔR₊ = 2D_R.

La primera relación es la hipótesis de Will **A−D_R≈B**, pendiente de confirmación. La segunda permite estudiar qué ocurriría si el signo de D_R fuese contrario. Estas operaciones son comparaciones propuestas: no deben invertir ni sobrescribir ningún archivo. Que una diferencia sea menor no prueba por sí sola la polaridad correcta, ni el aislamiento correcto: señales contaminadas o ajustes de nivel también pueden reducirla. Una inversión global de polaridad y diferencias de fase que varían con frecuencia o tiempo son cuestiones distintas; probar dos signos globales no resuelve toda la fase.

Para ambas familias proponemos medir pico y RMS de la diferencia por canal, ventanas temporales distribuidas y bandas, además de su energía relativa cuando el denominador no sea cercano a cero. Para silencio o denominadores sin energía suficiente registrar **no evaluable**, no cero ni PASS. Establecer ventanas, tolerancias y referencias antes de cualquier comparación; no hay umbral universal validado aquí. Una reconstrucción aproximada puede diferir en detalles perceptibles aunque su RMS global sea pequeño; la igualdad matemática requeriría error cero dentro de una tolerancia numérica justificada.

## 6. Alternativas de integración

En todas, mantener fijo el Mix, las cuatro parejas, M0/M1, la STFT, el tamaño de bloque, perfiles, pesos exteriores, síntesis y formato. El cambio experimental, si se aprueba, está limitado a cómo se estima cada **máscara auxiliar**. En cada rama se comparan candidatas que intentan representar el mismo objetivo: B y A−D_R para instrumental; E y C+D_K para voz completa. El signo contrario de D_R se analiza por separado hasta que se tome una decisión informada.

| Alternativa | Propuesta | Ventajas | Riesgos y límite |
|---|---|---|---|
| A. Selección adaptativa | Elegir por región una candidata completa, o abstenerse, según criterios medibles definidos antes de la prueba. Los componentes pueden aportar indicadores. | Evita sumar estimaciones duplicadas; permite decisiones locales. | Un selector puede confundirse ante errores comunes, discontinuidades o guías muy parecidas. No existen aquí criterios de fiabilidad validados. |
| B. Fusión ponderada | Calcular R(G) de cada candidata y combinar máscaras válidas con pesos no negativos cuya suma sea 1 dentro de la familia. Probar 1/2 y 1/2 como control, no como peso óptimo. | Permite mezclas continuas y no aumenta el peso exterior por añadir una variante. | Candidatas correlacionadas pueden compartir errores; un peso normalizado no garantiza independencia ni calidad. |
| C. Reconstrucción y comparación | Medir ΔK y ΔR, sus componentes y su variación por región; comparar cada candidata con el control actual. | Expone información diferente y facilita auditoría. | La magnitud de una diferencia no identifica cuál candidata es correcta; por sí sola no genera una decisión fiable. |
| D. Híbrida | Combinar la reconstrucción y sus diagnósticos con selección o ponderación y abstención cuando falte criterio. | Permite explorar condiciones distintas sin fijar un ganador ni una fuente permanente. | Mayor complejidad y riesgo de parámetros arbitrarios; requiere definir indicadores, calibración, continuidad y comportamiento de abstención. |

En una futura prueba de fusión, si las dos candidatas son idénticas, su media debe ser idéntica a la máscara de una sola; se aplica una única vez el peso exterior. No sumar R(C), R(D_K), R(C+D_K) y R(E) como votos equivalentes. Para evidencias no válidas, proponer que se use solo la candidata válida; si ninguna lo es, conservar la base como hace hoy el motor. El tratamiento ante falta de confianza, a diferencia de invalidez numérica, requiere aprobación. Distinguir pérdida de energía de falta de confianza estadística.

**Límite de identificabilidad:** con Mix=1, C=0,5, D_K=0 y E=0,3, una escena sintética puede tener voz verdadera 0,5 e instrumental 0,5; otra puede tener voz 0,3 e instrumental 0,7. Las entradas observables son idénticas, pero el criterio que acierta cambia. Las relaciones internas no identifican por sí mismas la fuente verdadera. Hace falta referencia fiable, hipótesis explícita o escucha para evaluar cuál decisión sirve.

## 7. Arquitectura de investigación propuesta

~~~mermaid
flowchart TD
    Mix[Mix original] --> STFT[STFT actual por canal]
    Base[Cuatro parejas simples] --> M[M0 o M1 intacto]
    Rev[A, B, D de Reverb] --> RC[B y A menos D; diferencias y polaridad]
    Kar[C, D, E de Karaoke] --> KC[E y C más D; diferencias]
    RC --> RI[Máscaras auxiliares instrumentales candidatas]
    KC --> KV[Máscaras auxiliares vocales candidatas]
    RI --> SEL[Selección, fusión o híbrido experimental]
    KV --> SEL
    M --> Blend[Perfiles y pesos externos actuales]
    SEL --> Blend
    STFT --> Blend
    Blend --> OLA[Síntesis OLA actual]
    OLA --> Out[SDV, SDI y procedencia]
~~~

La figura representa una propuesta, no un flujo implementado. La evaluación podría procesar por bloques, por canal y con ventanas existentes; una eventual memoria adicional depende del diseño y es **UNKNOWN** hasta medirla en Termux. Las diferencias deben tratarse como información diagnóstica y no sumarse automáticamente al audio. Los perfiles exteriores seguirían iguales, pero cambiar una máscara auxiliar puede cambiar SDV, SDI y los valores del residual, aun conservando intacta su fórmula.

## 8. Plan de pruebas sintéticas propuesto — NOT_EXECUTED

Los valores siguientes son **oráculos de diseño**, no resultados observados. Cada ejemplo usa una sola muestra real, Mix=1, voz verdadera V=0,5 e instrumental verdadero I=0,5. Las entradas son deliberadamente artificiales; los errores absolutos indicados se calculan frente a la fuente verdadera del fixture. No prueban comportamiento acústico real.

| Caso | Entradas sintéticas | Resultado esperado que debe permitir comprobar |
|---|---|---|
| C más informativa que E | C=0,5; D_K=0; E=0,2 | C y C+D_K coinciden con V; E se desvía 0,3. No demuestra que C sea una voz completa en otras escenas. |
| D_K más informativa que E | C=0; D_K=0,5; E=0,2 | D_K y su suma coinciden con V; E se desvía 0,3. |
| E más informativa | C=0,1; D_K=0,2; E=0,5 | E coincide con V; C+D_K se desvía 0,2. ΔK=0,2. |
| A aporta a la reconstrucción | A=0,5; D_R=0; B=0,2 | A−D_R coincide con I; B se desvía 0,3. No identifica A como instrumental en general. |
| D_R aporta a la reconstrucción | A=0,8; D_R=0,3; B=0,2 | A−D_R=0,5 coincide con I; B se desvía 0,3. D_R sigue siendo vocal, no instrumental. |
| B más informativa | A=0,9; D_R=0,2; B=0,5 | B coincide con I; A−D_R=0,7 se desvía 0,2. |
| Reconstrucciones iguales | C=0,2; D_K=0,3; E=0,5; A=0,8; D_R=0,3; B=0,5 | Ambas diferencias son cero. La media de máscaras idénticas no duplica su peso exterior. |
| Discrepancia | C=0,3; D_K=0,3; E=0,5 | ΔK=−0,1; se detecta diferencia sin afirmar cuál es correcta. |
| Polaridad | A=0,8; B=0,5; D_R=+0,3 y luego −0,3 | Para +0,3: ΔR₊=0 y ΔR₋=0,6; para −0,3 se intercambian. Ningún archivo se corrige. |
| Evidencia contradictoria | C=0,4; D_K=0,1; E=−0,5 | C+D_K=0,5 y ΔK=−1; magnitudes iguales de E y la suma no garantizan igualdad de fase. |

**Criterio por alternativa:** con verdad sintética accesible al evaluador, medir error frente a ella. El selector solo puede elegir el candidato correcto si recibe un criterio que lo permita; si no, debe declarar la insuficiencia de evidencia. Verificar que la fusión de máscaras válidas con pesos no negativos permanece en [0,1], que dos candidatos idénticos dan la misma máscara y que el peso exterior no cambia. La comparación debe producir los residuos de la tabla. El híbrido debe poder reproducir los casos de selección, fusión y abstención según una política previamente definida; las tablas no presuponen una política ya aprobada.

Añadir casos complejos con fase variable y casi cancelación, silencio, energía cerca del umbral actual 10⁻¹⁰, señales inválidas, empates y L/R distintos; verificar permutación de candidatas cuando las reglas sean simétricas, continuidad temporal cuando corresponda y ausencia de mezcla entre canales. Probar la ruta con y sin apoyos y comparar M0/M1 con la versión anterior cuando las máscaras auxiliares sean las mismas. Comprobar que ninguna estrategia altera entradas ni corrige desplazamientos automáticamente. Reproducir la síntesis y el residual con las fórmulas actuales, medir su error de reconstrucción aparte de la separación.

Para los oráculos escalares anteriores, una tolerancia absoluta de 10⁻¹² en operaciones float64 ordinarias es apropiada como criterio de esas pruebas concretas; los flags y selecciones esperados se comprueban exactamente. En STFT/OLA y WAV float32 la tolerancia debe derivarse de la precisión, tamaño y escala del fixture y registrarse antes de ejecutar: no se fija aquí un límite general sin evidencia. Añadir fixtures con valores cercanos al umbral y comparar de forma específica el criterio estricto > 10⁻¹⁰ del motor.

**Escucha futura, independiente de las pruebas sintéticas:** comparar a ciegas los mismos pasajes y niveles de salida, sin normalizar ni cambiar los archivos; anotar voz fantasma en SDI, pérdida de guitarras o ataques, coros, guturales, colas y espacialidad en SDV. Escuchar los mismos pasajes de varios temas y documentar la cadena de reproducción y posibles picos superiores a 1. La reconstrucción de la mezcla no certifica la separación ni la calidad percibida.

## 9. Simplificación de alineación: propuesta, no cambio aplicado

Hoy el comando exige evidencia externa; la coteja por hashes y desplazamientos y puede bloquear por indicios de retardo o polaridad. El diagnóstico de correlación es indicativo, no demostración completa de fase o alineación. Para satisfacer la decisión de Will en una fase futura:

1. Hacer que ejecutar no requiera archivo de evidencia ni crear una plantilla. Desvincular de la ejecución obligatoria la verificación externa y los bloqueos por correlación, incluido el de polaridad.
2. Mantener las comprobaciones existentes de manifiesto, roles, archivos, SHA-256, formato, finitud, frecuencia, canales, número de muestras y cambios durante la corrida. La geometría compatible no demuestra alineación.
3. Registrar alineación y polaridad como UNKNOWN salvo evidencia fiable aportada por una evaluación independiente; no convertir correlaciones en PASS. Si se conserva el diagnóstico como comando opcional, sus observaciones no bloquean la ejecución y no son un requisito previo.
4. No agregar desplazamientos, resampling ni correcciones automáticas. No cambiar el tratamiento de las muestras. Documentar que errores previos de tiempo o polaridad pueden deteriorar máscaras y resultados, aunque los archivos pasen las verificaciones básicas.
5. Ajustar los consumidores de procedencia al nuevo estado, sin afirmar que se cotejó evidencia cuando no exista. La compatibilidad con archivos de procedencia previos debe decidirse y probarse.

Esto cambia la garantía de la Base Universal y permite continuar con incertidumbre; la ausencia de bloqueo no significa que los archivos estén alineados. No se ha cambiado ninguna comprobación en este encargo.

## 10. Cambios posibles para una fase posterior

Sujetos a aprobación expresa de Will y auditoría de Cris:

- En el inventario y selección de lectores del motor, permitir que A, D_R, C y D_K participen como entradas de una estrategia auxiliar sin alterar sus archivos ni roles. Seguir identificando las 15 rutas y sus hashes.
- Crear cálculos por bloques de las candidatas complejas, diferencias e indicadores; decidir si se conservan diagnósticos y cómo evitar sobrecargar memoria. Respetar canales, STFT/OLA y parámetros actuales.
- Añadir una interfaz experimental de estrategia auxiliar con un control que reproduzca B/E, y las reglas de validez, ponderación o abstención aprobadas; no introducir un estimador de base adicional. Mantener M0 por defecto y M1 explícito.
- Mantener los pesos exteriores y perfiles; registrar en procedencia la variante elegida, parámetros, hashes, decisiones y estadísticas sin exponer datos innecesarios. El cambio de auxiliar afecta las salidas, no la fórmula del residual.
- Modificar por separado la interfaz, verificación y metadatos de alineación descritos en la sección 9; adaptar pruebas y documentación, con comprobaciones de compatibilidad de lectura de procedencia histórica.
- Agregar y ejecutar las pruebas sintéticas de la sección 8, más regresiones de salida con la estrategia B/E actual. Medir uso de memoria y tiempo en Android/Termux antes de declarar compatibilidad allí.

## 11. Limitaciones, incógnitas y decisiones

**UNKNOWN:** contenido adicional real de cada señal; grado de redundancia de cada par y canción; polaridad de D_R; método de confianza y selección; umbrales útiles; comportamiento perceptual de las diferencias; coste en Android/Termux; precisión de alineación sin evidencia externa. La experiencia de escucha de Will es valiosa y no equivale a una medida de aislamiento con fuentes verdaderas verificadas.

Antes de implementar deben decidirse y aprobarse:

1. Cuáles candidatas, componentes e indicadores se quieren evaluar y con qué criterio se seleccionan, ponderan o dejan de utilizar localmente.
2. Qué hacer cuando las candidatas discrepan o no hay evidencia suficiente; pesos iniciales, empates y suavizado de decisiones si procede.
3. Cómo investigar la polaridad de D_R sin corregir señales ni interpretar un residual menor como prueba concluyente.
4. Si se mantiene el diagnóstico de correlación como herramienta opcional informativa y cómo registrar UNKNOWN en procedencia.
5. Cómo se compararán los resultados con B/E actuales y con referencias aisladas verificadas, y quién escuchará las variantes.

Este estudio no procesa audio, no añade dependencias y no altera M0, M1, perfiles, auxiliares, entradas, salidas ni código. La auditoría técnica y la aprobación de cualquier propuesta corresponden a Cris y Will.
