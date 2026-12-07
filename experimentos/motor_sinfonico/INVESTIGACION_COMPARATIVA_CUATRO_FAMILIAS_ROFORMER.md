<!-- coderabbit-ai-generated:v1 -->

# Investigación comparativa: cuatro familias RoFormer para SDV/SDI

## 1. Resumen ejecutivo

Las cuatro familias representan **variantes emparentadas**, no cuatro observadores independientes. Mel-Band conserva el esquema de atención de BS-RoFormer y cambia cómo agrupa las frecuencias. MVSep describe BS PolarFormer como un derivado de BS-RoFormer que cambia la codificación de posición. SubRoFormer cambia de forma más profunda la representación de entrada y la reconstrucción, pero reutiliza el diseño de atención por tiempo y banda de BS-RoFormer. Esto justifica **probar** un consenso; no demuestra que los cuatro votos mejoren el resultado. La pregunta decisiva es si cada familia corrige errores de las demás sin perder detalle ni aumentar el sangrado.

El motor sinfónico ya usa una media de máscaras reconstruidas. Su comparación futura debe incluir los modelos individuales, la media y variantes que excluyan un modelo. Así podremos detectar redundancia o valor añadido antes de introducir pesos más complejos. **No hay ganador documental.**

## 2. Alcance, procedencia y metodología

- Laboratorio: `SDV-SDI_SGM_CODERABBIT_LAB`. Rama asignada: `coderabbit/use-preferred-name/68ba415c`. Al iniciar, HEAD y el remoto apuntaban a `3a4a1ea3f93e9375082e6df650096892c70b9ffd`. La comparación de `experimentos/motor_sinfonico` con ese commit no mostró diferencias. Se dejaron intactos los archivos locales ajenos al encargo.
- Se contrastaron artículos originales, código público, el catálogo de MVSep y el manifiesto y las funciones del motor en el commit base. Un artículo explica una arquitectura, una configuración fija una implementación y un checkpoint contiene sus pesos. El selector del servicio identifica una variante ofrecida; por sí solo no identifica un archivo de pesos reproducible.
- Etiquetas: **DOCUMENTED_FACT** = verificado en fuente; **EXPERIMENTAL_RESULT** = prueba ejecutada en el laboratorio (no hay resultados de este tipo en este informe); **TECHNICAL_INFERENCE** = deducción o hipótesis; **UNKNOWN** = no acreditado. Las tablas de trabajos y del proveedor son **DOCUMENTED_FACT sobre lo que publican**, no mediciones propias. Separaciones, pruebas con canciones y escucha: **NOT_EXECUTED**.

## 3. Identificación de variantes y checkpoints

**DOCUMENTED_FACT:** el [manifiesto de ejemplo del motor][manifest] pide cuatro pares estéreo, deja las versiones en `null` y no fija pesos. Los manifiestos v2 de [Elis][elis] y [Epica][epica] identifican por nombre tres variantes como guías parciales con funciones distintas de las de este nuevo motor. Esos nombres respaldan la identidad declarada de las guías v2; no acreditan los pesos internos ni permiten afirmar que se usaron los cuatro pares en el motor sinfónico.

| Familia y variante de trabajo | Autoría y origen rastreables | Salidas y opciones de inferencia documentadas | Lo que queda UNKNOWN |
| --- | --- | --- | --- |
| BS-RoFormer **2025.07**, MVSep tipo 40 opción 81, `mt_81` en v2 | Lu et al. (ByteDance) en el artículo; [MVSep][bs-site] declara implementación modificada por lucidrains y linaje de pesos viperx con ajuste posterior en sus versiones recientes. [Código público de referencia][bs-code]. | Vocal e instrumental estándar; catálogo con 50 % por defecto, 87,5 % como opción y conjunto con fullness como variante. El BS original del artículo usa 44,1 kHz y bloques de 8 s, salto de 4 s. | Pesos/hash, grafo, FFT, número efectivo de bandas y cabezas, frecuencia interna, longitud de bloque y opciones efectivas del trabajo v2. No se equipara a la edición pública viperx ni al BS de 124 bandas. |
| Mel-Band RoFormer **2024.10**, tipo 48 opción 4, `mt_4` en v2 | Wang et al. (ByteDance) proponen Mel-Band; [MVSep][mel-site] acredita primeros pesos públicos de Kimberley Jensen y describe modificaciones y entrenamiento adicional del equipo. [Implementación pública de referencia][mel-code]. | Vocal e instrumental; catálogo con 50 % por defecto y 87,5 % como opción. El experimento original emplea MUSDB18-HQ y 50 % de solapamiento. | Pesos/hash, número de bandas, configuración de red, frecuencia y bloques internos de 2024.10 y opciones efectivas de v2. No sustituir por edición Jensen, modelos fullness ni Multichannel MelBand XL. |
| BS PolarFormer **124 bandas**, tipo 123 opción 163, `mt_163` en v2 | Variante publicada por [MVSep][pol-site] como modificación de BS-RoFormer que referencia PoPE. Alternativa distinta: 62 bandas, opción 158. | Vocal e instrumental estándar; la tabla distingue resultados fullness. El [anuncio][news] dice que 124 bandas usa overlap=2 (50 %) y no ofrece overlap=8; la [tabla API general][api] enumera ambos valores para la familia. Registrar el valor efectivo por versión. | Repositorio y hash de los pesos del servicio, parámetros de red, frecuencia interna, FFT, segmentación efectiva, aplicación exacta de PoPE y estrategia para obtener el instrumental. |
| Sub Roformer **estándar**, candidato tipo 146 opción 189 | Wu, Ding, Smaragdis y Kong publican la arquitectura y su [repositorio][sub-repo]. [MVSep][sub-site] vincula el servicio al artículo; la opción 190 es *high fullness by becruily*. | La API ofrece vocal e instrumental. El artículo describe modelos de un stem y de cuatro stems, a 48 kHz internos; inferencia publicada en trozos de 2 s, 75 % de solapamiento, OLA con Hamming, BF16. El [YAML vocal público][sub-yaml] fija 48 kHz, 2 canales, 96.000 muestras por trozo, un stem, dimensión 576 y 12 capas; `subband_n_bands: 118` es parámetro de ese YAML, no un conteo verificado para el trabajo de MVSep. | Variante efectivamente usada por el motor sinfónico, pesos/hash, configuración, frecuencia interna, segmentación y si el par del servicio viene de dos estimaciones o de un complemento. No se vincula 189 al YAML por nombre. |

Los valores de selector son de la [API de MVSep][api]. Los **44.100 Hz estéreo que exige el motor** son una condición sobre los archivos entregados a sus entradas, no sobre el procesamiento interno de los cuatro proveedores. Para reproducir una separación histórica faltan el identificador del trabajo y parámetros efectivos; para reproducir el consenso con las guías ya exportadas, registrar además sus hashes.

## 4. Arquitecturas individuales

### BS-RoFormer

**DOCUMENTED_FACT — [artículo original][bs-paper], §§2–4.** Una STFT del Mix da valores complejos. El *band split* agrupa bins contiguos de ancho desigual, sin solapamiento. RMSNorm y una proyección lineal codifican cada banda. Los bloques alternan atención temporal dentro de cada banda y atención entre bandas en cada instante; RoPE usa la posición relativa de consultas y claves, con codificadores para los dos ejes. Los cabezales MLP por banda estiman máscaras complejas, que se concatenan y multiplican por la STFT antes de la iSTFT. Una máscara compleja puede cambiar magnitud y fase; no obliga al instrumental a ser el complemento de la voz.

El sistema grande del artículo usa 62 bandas, Hann de 2048, salto de 10 ms, 12 bloques, dimensión 384 y 8 cabezas. Describe ajuste con MAE de onda más MAE espectral compleja multirresolución, AdamW y EMA, mezclas de stems con ganancia aleatoria y material adicional a MUSDB18-HQ. En su configuración de competición estimó voz, bajo y batería con tres modelos y calculó *other* por resta. Esos valores y ese esquema de entrenamiento no caracterizan necesariamente la versión 2025.07. El coste de entrenamiento y el compromiso entre contexto y segmentación se documentan en el artículo.

### Mel-Band RoFormer

**DOCUMENTED_FACT — [artículo original][mel-paper], §§2–3, y [código público][mel-code].** Deriva de BS-RoFormer: STFT compleja global, proyección por banda, atención axial con RoPE y cabezales de máscara. La asignación de bins a bandas sigue una escala mel y permite solapamiento. El artículo obtiene la pertenencia mediante la versión binaria de un banco triangular: cada banda recibe bins complejos, sin reducirlos a una sola magnitud mel. Los cabezales proyectan al espacio original y se promedian las contribuciones de un bin compartido antes de aplicar la máscara compleja. El código público usa acumulación por índice y división por el número de bandas por bin, luego iSTFT.

El paper compara 60 bandas mel y profundidades 6/9 con la base BS, deja iguales los demás ajustes de su receta (incluido su objetivo de referencia) y entrena con MUSDB18-HQ sin datos adicionales. Reporta ventajas vocales en esa comparación y dificultades de entrenamiento/resultados para bajo. No es evidencia de que 2024.10 preserve mejor los graves, transitorios o coros en este proyecto. Tampoco convierte las variantes fullness en el mismo estimador con otro nombre.

### BS PolarFormer

**DOCUMENTED_FACT — [descripción][pol-site], [anuncio de MVSep][news] y [paper PoPE][pope-paper].** MVSep dice que parte de BS-RoFormer modificado y usa embeddings de posición polares para trabajar con tramos más largos. PoPE, en el artículo que enlaza MVSep, separa contenido y posición en las consultas/claves: transforma el contenido en magnitudes no negativas y hace depender el ángulo de la posición, con ajustes de fase en la formulación. Es fase de la **codificación de atención**, no una representación polar demostrada de la señal de audio ni una garantía de preservar fase acústica. La comparación de tamaños de bloque del proveedor se limita a sus condiciones.

**TECHNICAL_INFERENCE:** la derivación y las variantes de 62/124 bandas apuntan a un parentesco de diseño sustancial con BS; el cambio acreditado es la codificación posicional y el contexto de inferencia descrito. **UNKNOWN:** si la variante 163 conserva exactamente la STFT, la partición, ambos ejes, las cabezas complejas y la reconstrucción de BS, dónde aplica PoPE, y qué cambia en datos u objetivos de entrenamiento. No hallé código o configuración del checkpoint servido que permita confirmarlo. El [repositorio PoPE][pope-code] explica el mecanismo general, no el separador de MVSep.

### SubRoFormer

**DOCUMENTED_FACT — [artículo][sub-paper], §§III–V y [código de los autores][sub-repo].** A diferencia de dividir después de una STFT global, aplica filtros FIR fijos a la onda y desplaza cada subbanda a banda base compleja antes de diezmarla. El banco triangular de referencia combina espaciado mel en graves con intervalos lineales en agudos. La STFT local de cada subbanda conserva partes real e imaginaria; el modelo comprime el tiempo por parches, conserva el eje de bandas y procesa con RoPE axial heredado de BS-RoFormer. Incluye mezcla temporal de estilo ConvNeXt V2, conexiones de salto para recuperar resolución temporal, SwiGLU y cabezales de máscara compleja. Tras la iSTFT local, interpola, remodula y suma contribuciones reales. Los filtros finitos pueden introducir alias residual y efectos de borde; el artículo caracteriza esos errores fuera de la separación.

En el experimento publicado, el banco de referencia tiene 128 subbandas realizadas, diezmado 60, 800 Hz de tasa en banda base, FFT local 32, salto 8 y parches temporales de factor 4. Entrena con recortes estéreo de 2 s, error L1 de onda y error complejo de STFT en cinco escalas, AdamW y EMA; los experimentos principales documentan MUSDB18-HQ y otras condiciones por separado. Distingue estimadores de un stem y de cuatro con tronco común. Ni la STFT local ni la tasa interna del artículo definen el formato de exportación de MVSep.

## 5. Matriz comparativa

La tabla compara **diseños publicados**, salvo PolarFormer, cuya descripción detallada disponible es la del proveedor.

| Componente | BS-RoFormer | Mel-Band | BS PolarFormer | SubRoFormer |
| --- | --- | --- | --- | --- |
| Entrada a la red | STFT global compleja | STFT global compleja | Derivado de BS con bandas; transformación exacta UNKNOWN | Filtros en onda, demodulación, diezmado y STFT compleja local |
| Bandas | Ancho desigual, sin solapamiento | Bins mel compartidos entre bandas | 62 y 124 documentadas; límites/solapamiento UNKNOWN | Banco triangular híbrido mel/lineal, solapado |
| Atención y posición | Ejes tiempo/banda, RoPE | Hereda ejes y RoPE | Posición polar (referencia PoPE); detalles y ejes efectivos UNKNOWN | Ejes tiempo/subbanda y RoPE; tiempo comprimido por parches |
| Máscara y reconstrucción | Máscaras complejas concatenadas, iSTFT | Máscaras complejas promediadas por bin compartido, iSTFT | Cabezal, fase acústica y reconstrucción UNKNOWN | Máscaras complejas locales, iSTFT por banda y banco de síntesis |
| Entrenamiento publicado | MAE de onda + espectro complejo en múltiples escalas | Comparación controlada que cambia la proyección de bandas | Datos, objetivos y configuración de entrenamiento UNKNOWN | L1 de onda + error STFT complejo a cinco resoluciones; variantes de un stem y cuatro |
| Límite útil para comparar | Depende de bloque y datos | Solapar bandas no asegura más detalle; dificultad de bajo reportada | Mayor contexto puede cambiar coherencia entre tramos; impacto en este material UNKNOWN | Análisis/síntesis adicional con bordes y alias; efecto perceptual UNKNOWN |

## 6. Equivalencia, correlación y complementariedad

1. **Similitud arquitectónica:** alta por linaje entre BS y Mel-Band; entre BS y Polar está documentada la derivación pero su extensión exacta es UNKNOWN. Mel-Band y SubRoFormer comparten atención axial y mayor resolución relativa en graves; uno redistribuye bins de una STFT existente, el otro filtra y reduce la tasa antes de STFT locales. Los autores de SubRoFormer incluso controlan capacidad del tronco BS en una comparación de distribución de parámetros; distinguen esa comparación de la de calidad de separación. [SubRoFormer, §V][sub-paper].
2. **Similitud funcional:** los cuatro servicios ofrecen un par vocal/instrumental. Esto permite usar la misma interfaz de entrada del motor; no acredita que el significado de vocal (coros, colas, dobles) ni el instrumental como estimación o resta sea idéntico.
3. **Correlación de errores:** parecido entre salidas refleja también la música correcta compartida. Para saber si dos modelos se equivocan juntos, comparar sus errores contra una misma referencia. Si dos entregan stems casi idénticos, revisar duplicación, linaje y parámetros antes de darles dos votos. Los sesgos comunes pueden venir de datos, objetivos, posprocesado o de las propias dificultades de la mezcla.
4. **Complementariedad:** medir si quitar o añadir un modelo cambia el resultado en canciones reservadas. Una diferencia grande entre salidas puede ser innovación útil o error. El consenso añade valor solo si mejora al menos un criterio relevante sin una pérdida inaceptable en los demás.

**DOCUMENTED_FACT —** MVSep publica estadísticas de Multisong para filas estándar:

| Variante | SDR vocal / instrumental | Bleedless vocal / instrumental |
| --- | --- | --- |
| [BS 2025.07][bs-site] | 11,89 / 18,20 | 38,24 / 49,12 |
| [Mel-Band 2024.10][mel-site] | 11,28 / 17,59 | 37,78 / 47,29 |
| [BS Polar 124][pol-site] | 12,02 / 18,33 | 39,26 / 49,06 |
| [Sub estándar][sub-site] | 12,23 / 18,54 | 35,98 / 47,61 |

Estos agregados del proveedor permiten elegir candidatos y muestran que las métricas pueden ordenar de forma diferente. No encontré una comparación pareada de las cuatro variantes con errores por canción, un análisis de coincidencia entre sus errores o una prueba controlada en las mezclas de Will. Las pruebas de los papers con MUSDB18-HQ tienen recetas y a veces objetivos distintos y no llenan ese vacío.

**TECHNICAL_INFERENCE:** voces con reverberación pueden quedar cortas en varias guías al mismo tiempo; una guitarra distorsionada puede aparecer como voz en varias estimaciones; un golpe breve puede quedar mal repartido si las guías atenúan ataques o si sus límites de bloque difieren. Un contexto distinto podría ayudar a sostener coros, y la resolución local de Sub podría repartir de otro modo los graves y transitorios; no está acreditado el signo del efecto. Buscar tanto instrumental dentro del SDV como voz en el SDI y modulación del acompañamiento aun sin una palabra audible. En pasajes densos, donde voz e instrumentos ocupan los mismos bins, la máscara real del motor no puede separar por fase el contenido que coincide en un bin.

## 7. Tres consensos

**Precondiciones.** Las máscaras deben referirse al mismo Mix, mismo origen de muestra, objetivo, canal y rejilla física tiempo/frecuencia: frecuencia de muestreo, FFT, ventana, salto, centrado, relleno y orden de bins iguales. Igualar solo la forma de una matriz no basta. Las máscaras nativas de redes diferentes actúan en dominios distintos; no se promedian directamente. Un audio exportado puede mezclar estimaciones de ventanas, y sus muestras no identifican la máscara interna.

En [mascaras.py][masks] y [render()][render], el laboratorio recalcula STFT de guías y Mix con FFT 4096, salto 1024, Hann periódica y bloques de 32 tramas. Por canal, para cada par i estima la máscara vocal real `|V_i|^1,8 / (|V_i|^1,8 + |I_i|^1,8)`. La máscara instrumental base es su complemento. Un par no vota si su denominador no supera el umbral del código; si ninguno vota, se usa 0,5. El cálculo usa magnitudes de las guías, con lo que descarta su fase explícita. Aplicar la máscara al espectro del Mix no equivale a promediar los WAV de los modelos; lo primero escala por bin el Mix y lo segundo suma ondas estimadas con sus propias fases. El promedio de máscaras sí conmuta con la síntesis lineal **de sus aplicaciones al mismo Mix** con los mismos pesos por bin y la misma síntesis; no con el promedio de las guías originales.

| Alternativa | Validez | Qué ofrece y qué debe vigilarse |
| --- | --- | --- |
| B1: media aritmética `(M1 + M2 + M3 + M4)/4` | Cuatro votos válidos; renormalizar si faltan. | Control reproducible y ya disponible. Una voz que solo detecta una guía puede verse diluida; dos modelos casi repetidos reciben juntos media base. |
| B2: media ponderada `suma(w_i M_i)` | Pesos finitos, no negativos, suma 1 sobre votos válidos. | Permite reducir redundancia o priorizar una guía con mejores errores medidos. Fijar pesos en desarrollo y congelarlos para prueba; no usar SDR global como único criterio ni elegir ganador por canción evaluada. |
| B3: media adaptativa `suma(w_i(t,f) M_i(t,f))` | Las mismas restricciones en cada punto y canal. Definir fallback, zonas con poca energía y estabilidad temporal/espectral. | Permite elegir evidencia local, pero puede introducir cambios abruptos, voz fantasma, pérdida de transitorios o imagen estéreo inestable. Evaluar regularización hacia B1 y suavidad de pesos como hipótesis futuras; medir retardo y degradación de ataques antes de adoptar. |

Para máscaras reales en [0,1], la combinación convexa queda acotada. Con errores de varianza igual, sin sesgo y correlación común `rho`, la varianza de la media de cuatro es `sigma²(1+3rho)/4`: si `rho=1`, no hay reducción; un sesgo compartido no desaparece. Es un ejemplo matemático, no un modelo estimado de estos separadores. Con referencia y pesos fijos, el término de varianza general es `w^T Cov(e) w`; la contrapartida es sesgo, y la covarianza estimada en pocos temas puede ser inestable. Candidatos de confianza: errores por clase de pasaje y banda en un conjunto reservado para ajuste, sesgo de nivel, reconstrucción de par como diagnóstico y redundancia entre errores. El acuerdo sin referencia puede reforzar un fallo común. Para B3, calibrar cualquier predictor de confianza fuera del test y comparar contra base de pesos fijos. Registrar también cobertura, casos de abstención y sensibilidad a desplazar un poco los pesos.

## 8. Pesos internos y perfiles de fusión

Los pesos internos reparten votos **dentro de la base**. Los externos mezclan la máscara de retirada obtenida con la base y la máscara de apoyo. Para SDV se retira instrumental y para SDI se retira voz; la operación actúa siempre sobre el Mix. [Código de perfiles y mezcla][masks].

| Perfil de la versión de referencia | SDV: base / Reverb Removal | SDI: base / Karaoke |
| --- | --- | --- |
| `base-sola` | 100 / 0 | 100 / 0 |
| `denso-duro` | 75 / 25 | 75 / 25 |
| `voces-multiples` | 75 / 25 | 2/3 y 1/3 |

El 66,7/33,3 es una forma redondeada de expresar el reparto **del SDI** en el tercer renglón. Cuando no hay apoyo válido en un bin, el motor deja actuar a la base. Los perfiles y parámetros se preservan; para estudiar el consenso conviene usar primero base sola e introducir los apoyos después, con los pesos ya establecidos. El residual al activar ramas independientes sirve para documentar la suma, no para elegir la voz o el instrumental más limpio.

## 9. Protocolo futuro reproducible — NOT_EXECUTED

1. **Congelar entradas y variantes.** Usar las mismas mezclas completas para todos los modelos y fijar versiones, trabajos de MVSep, fechas, selección estándar, exportación y solapamientos efectivos. Registrar hashes de Mix, guías y referencias, tasa, muestras, canales, formato y preparación previa. Mantener estéreo; exigir evidencia de alineación por canal (correlación sola no basta) y rechazar incompatibilidades. Si una preparación fuera necesaria, documentarla y acordarla conforme a la Base Universal, fuera del motor. No alterar los originales. Empezar con los cuatro temas de Will (*Die Stadt*, *Highlights*, *The Obsessive Devotion*, *Lethean River*) y sumar mezclas con stems aislados, tiempo y niveles verificables. Evitar ajustar y evaluar sobre la misma canción.
2. **Comparar uno a uno.** Para cada modelo comparar pistas exportadas, su suma frente al Mix, y salidas reconstruidas desde el Mix con su máscara individual en la misma rejilla y potencia. Declarar si el par es complementario por construcción. Guardar diferencias L/R por pasaje y banda, similitud de máscaras ponderada por energía del Mix y magnitud de desacuerdos. Comparar también zonas de poco material para evitar que el silencio domine la similitud.
3. **Separar calidad de coherencia.** Con referencias verificadas medir SDR sensible a escala, SI-SDR por canal y error de nivel; SI-SDR no penaliza escala global. Medir fuga vocal en SDI e instrumental en SDV con intervalos de fuente ausente/presente debidamente anotados y, en mezclas construidas, proyección sobre referencias y error restante. Las fuentes correlacionadas debilitan la atribución por proyección. Usar ataque y energía en ventanas alrededor de transitorios anotados, colas de voz, RMS por bandas y balance L/R, imagen lateral/central y correlación entre canales. Separar error de reconstrucción `Mix − SDV − SDI` de esos diagnósticos. Sin referencia no etiquetar automáticamente el residual como voz o instrumento. [SI-SDR: definición y límites][sisdr].
4. **Medir aporte marginal.** Formar matrices pareadas de similitud de máscaras y correlación de errores por fuente, banda y pasaje. Comparar los cuatro modelos solos, B1 con cuatro y cada B1 excluyendo uno, y volver a comparar con B2 y B3 si hay suficientes canciones para ajustar pesos fuera del test. Mantener mismos parámetros y condiciones de síntesis y registrar la diferencia de cada omisión frente a B1; resumir por canción con diferencias pareadas y dispersión o intervalos por canción, no tratando miles de bins como observaciones independientes. Reportar degradaciones y dependencia entre modelos. Probar finalmente cada perfil de apoyos por separado con el consenso elegido para medir interacción sin cambiar sus porcentajes.
5. **Escucha estéreo controlada.** Aleatorizar nombres y orden de variantes, conmutar en el mismo punto de reproducción y mantener un nivel de monitorización fijo con margen. No normalizar WAV. Anotar por separado sangrado, BVFM, timbre, transitorios, reverberación e imagen estéreo. Incluir pasajes con voces múltiples, guturales con colas, guitarras distorsionadas y ataques de batería; también un tramo tranquilo. Repetir elecciones y guardar los desacuerdos entre escucha y métricas. Acordar criterios de mejora y pérdida tolerable antes de revelar variantes. Evaluar en más de un tema antes de declarar aportación repetible.

## 10. Límites y decisión

**UNKNOWN:** pesos efectivos y recetas privadas de los trabajos históricos; configuración completa de BS PolarFormer; correspondencia de Sub estándar con una variante pública; correlación de errores en nuestras mezclas; utilidad de pesos adaptativos. Los resultados sintéticos anteriores del motor verificaron infraestructura y no resuelven estas preguntas. **NOT_EXECUTED:** inferencia, procesamiento, evaluación de canciones y escucha.

La base de cuatro familias es defendible como **hipótesis y control experimental**. Mantener B1 como referencia, comprobar los cuatro modelos solos y las omisiones empezará a mostrar cuánto vale cada voto. Considerar B2 o B3 solo si las referencias y la escucha muestran complementariedad repetible. Este informe no cambia código, manifiestos, parámetros ni datos.

## 11. Referencias primarias

- [Lu et al. — Band-Split RoPE Transformer][bs-paper]; [Wang et al. — Mel-Band RoFormer][mel-paper].
- [Implementación BS de lucidrains][bs-code] y [Mel-Band de lucidrains][mel-code], fijadas a la misma revisión. No se usan como prueba del código de producción del proveedor.
- [Decoupling the What and Where with Polar Coordinate Positional Embedding][pope-paper] y [código PoPE][pope-code]; [descripción BS PolarFormer de MVSep][pol-site].
- [Wu et al. — SubRoFormer][sub-paper], [repositorio de los autores][sub-repo] y [YAML vocal público][sub-yaml].
- [API MVSep][api]; [BS][bs-site], [Mel-Band][mel-site], [Polar][pol-site], [Sub][sub-site]; [anuncios del proveedor][news].
- [Le Roux et al. — SDR, half-baked or well done?][sisdr].

[bs-paper]: https://arxiv.org/html/2309.02612
[mel-paper]: https://arxiv.org/html/2310.01809
[pope-paper]: https://arxiv.org/html/2509.10534v3
[pope-code]: https://github.com/agopal42/pope
[sub-paper]: https://arxiv.org/html/2611.08130v1
[sub-repo]: https://github.com/ArchiMickey/SubRoformer
[sub-yaml]: https://github.com/ArchiMickey/SubRoformer/blob/bf4e35aff7905c8cd43b8d7365ffd1bcc7d1df02/subroformer/configs/sbroformer_base_vocals.yaml
[bs-code]: https://github.com/lucidrains/BS-RoFormer/blob/0f3717ff7b0528b6f866f16cc751985b0d926b08/bs_roformer/bs_roformer.py
[mel-code]: https://github.com/lucidrains/BS-RoFormer/blob/0f3717ff7b0528b6f866f16cc751985b0d926b08/bs_roformer/mel_band_roformer.py
[api]: https://mvsep.com/full_api#separation
[bs-site]: https://mvsep.com/algorithms/34
[mel-site]: https://mvsep.com/algorithms/49
[pol-site]: https://mvsep.com/algorithms/128
[sub-site]: https://mvsep.com/algorithms/160
[news]: https://mvsep.com/en/news
[sisdr]: https://arxiv.org/abs/1811.02508
[manifest]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/manifiesto.ejemplo.json
[masks]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/mascaras.py#L4-L37
[render]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/motor_sinfonico/motor_sinfonico.py#L170-L197
[elis]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/v2_evaluaciones/elis/motor/manifiesto_ejemplo.json
[epica]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/3a4a1ea3f93e9375082e6df650096892c70b9ffd/experimentos/v2_evaluaciones/epica/motor/manifiesto_ejemplo.json
