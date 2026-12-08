<!-- coderabbit-ai-generated:v1 -->

# Diseño técnico: medias auxiliares para M0 y M1

**Para Will y Cris. Estado: diseño para revisión, sin fórmula ganadora.** Implementación, pruebas nuevas y audio: **NOT_EXECUTED**; una etapa posterior requiere autorización expresa. Base inspeccionada: `59387205a37869d690cbbf16eccda8d904e13a4b`, rama `coderabbit/use-preferred-name/68ba415c`. Las expresiones y pruebas de este informe son propuestas, no resultados de una ejecución.

## 1. Alcance y estado actual

Se mantienen las **15 entradas**: Mix estéreo; cuatro pares vocal/instrumental BS-Roformer, Mel-Band, PolarFormer y Sub-Roformer; Reverb `A`, `B`, `D_R`; Karaoke `C`, `D_K`, `E`. `D_R` y `D_K` son señales distintas. Cada terna debe corresponder a su propio modelo y proceso, sin cruzar componentes. No se proponen nuevos roles en el manifiesto. En el esquema actual B y E alimentan los apoyos; A, D_R, C y D_K se validan y registran como referencias, pero no se usan para construir las máscaras ([selección de roles](motor_sinfonico.py#L29), [entradas](motor_sinfonico.py#L74-L124)). Activarlas cambiaría el cálculo auxiliar y podría cambiar las salidas, aunque M0 y M1 se mantengan.

M0 y M1 producen una **máscara vocal base** a partir de los cuatro pares. M0 promedia las razones válidas; M1 usa log-razones, mediana, pesos por distancia y suavizado frecuencial con sus reglas de cobertura. La máscara instrumental base es su complemento. No se cambia M0, M1 ni su tratamiento de falta de evidencia ([M0 y apoyos](mascaras.py#L4-L38), [M1](mascara_m1.py#L10-L38)). Los pesos externos actuales `(Reverb, Karaoke)` son: base-sola `(0, 0)`, denso-duro `(0,25, 0,25)` y voces-múltiples `(0,25, 1/3)`; existen opciones manuales de peso, pero aquí se fijan los del perfil. Los cálculos son independientes por canal, frecuencia y trama. FFT 4096, salto 1024, Hann periódica, bloques de 32 tramas y OLA se mantienen; el motor escribe WAV Float32 con la longitud del Mix ([DSP](audio_dsp.py), [render y medición](motor_sinfonico.py#L211-L267)).

## 2. Señales auxiliares y sus diferencias

Para un mismo canal y celda de la STFT, con operaciones **complejas**, se definen:

```text
Reverb: R1 = B; R2 = A − D_R; ΔR = R2 − R1
        IR = (R1 + R2) / 2 = B + ΔR / 2
Karaoke: K1 = E; K2 = C + D_K; ΔK = K2 − K1
         VK = (K1 + K2) / 2 = E + ΔK / 2
```

IR es una **guía instrumental estimada** para la rama SDV; VK es una **guía vocal estimada** para SDI. No se supone que R1=R2 ni K1=K2. Una diferencia se incorpora a la media con la mitad de su valor complejo; la diferencia no revela por sí sola cuál guía es correcta. La observación de Will de que C+D_K se aproxima a E y la hipótesis de A−D_R≈B no son pruebas de equivalencia general. La polaridad real de D_R permanece **UNKNOWN**; usar aquí el signo propuesto es una hipótesis, no una detección ni corrección automática.

La división entre dos define estas medias hipotéticas; no modifica la ganancia de los archivos de entrada. La media puede atenuar errores opuestos, mantener errores comunes o cancelar contenido útil. C/D_K pueden contener información localizada útil que se atenúe al combinarlos. A y D_R tienen funciones distintas de B y no son, por su nombre, estimaciones instrumentales independientes. Las dos representaciones de cada familia están relacionadas y no equivalen a dos modelos independientes.

## 3. Operaciones propuestas y diagramas

Sea `X` la STFT compleja del Mix y `b` la máscara vocal base M0 o M1. Para una guía de lo que se quiere retirar `G`, la razón actual calcula:

```text
q(G) = |G|^1,8 / (|G|^1,8 + |X − G|^1,8)
```

Es válida donde el denominador es **mayor que 10⁻¹⁰**; en ausencia de evidencia el valor provisional de `ratio` es 0,5 y el indicador de validez es falso. No se incorpora ese 0,5 como voto válido. `G` y `X−G` son guías para la máscara: ninguna se supone una fuente aislada verdadera. Las operaciones se proponen en el dominio complejo de la misma STFT, sin modificar señales originales.

### SDV: retirar lo señalado como instrumental

```mermaid
flowchart LR
 X[Mix X] --> Q
 P[Cuatro pares vocal e instrumental] --> B[Consenso M0 o M1: b vocal]
 B --> IB[Instrumental base: 1 - b]
 B0[B instrumental] --> R1[R1 = B]
 A[A restored] --> R2[R2 = A - D_R]
 DR[D_R no-reverb] --> R2
 R1 --> S[IR = media compleja R1 y R2]
 R2 --> S
 S --> Q[q_R = razón de IR frente a X - IR]
 IB --> BR[Combinar máscaras con peso Reverb fijo]
 Q --> BR
 BR --> V[Complemento × X; ISTFT/OLA]
 V --> SDV[SDV Float32]
```

### SDI: retirar lo señalado como vocal

```mermaid
flowchart LR
 X[Mix X] --> Q
 P[Cuatro pares vocal e instrumental] --> B[Consenso M0 o M1: b vocal]
 E[E vocals-full] --> K1[K1 = E]
 C[C backs] --> K2[K2 = C + D_K]
 DK[D_K lead] --> K2
 K1 --> S[VK = media compleja K1 y K2]
 K2 --> S
 S --> Q[q_K = razón de VK frente a X - VK]
 B --> BR[Combinar máscaras con peso Karaoke fijo]
 Q --> BR
 BR --> I[Complemento × X; ISTFT/OLA]
 I --> SDI[SDI Float32]
```

Los diagramas muestran la **alternativa de media de señales**. Para base sola se omite el apoyo; para media de máscaras se calcula q sobre cada representación por separado y se promedian las máscaras válidas según una política explícita. No se añade directamente una máscara al audio.

## 4. Tres alternativas por cada estimador

Se proponen seis configuraciones: aplicar las tres alternativas a M0 y repetirlas con M1. Se mantiene idéntico el Mix, los hashes y las cuatro parejas; al comparar alternativas dentro de M0 o de M1 solo cambia el cálculo del apoyo. Al comparar M0 frente a M1 con la misma alternativa solo cambia el estimador base. Se conserva el perfil, pesos, STFT, bloques, cobertura y síntesis establecidos para la comparación, y se registra cualquier diferencia de cobertura.

1. **Base sola:** `q_R` y `q_K` no se aplican. Es un control, no una afirmación de superioridad. Aunque el perfil seleccionado tenga apoyos, esta comparación equivale a fijar ambos pesos en cero; registrar este cambio explícitamente. La comparación limpia entre alternativas 2 y 3 usa el mismo perfil y pesos.
2. **Media de señales:** `q_R=q(IR)` y `q_K=q(VK)`.
3. **Media de máscaras:** `q_R=(q(R1)+q(R2))/2`, `q_K=(q(K1)+q(K2))/2` cuando ambas máscaras de cada par son válidas. La política ante cobertura parcial requiere aprobación, abajo.

Como controles adicionales, conservar la configuración histórica **q(B), q(E)** con iguales entradas y pesos exteriores. Ayuda a aislar el efecto de añadir las reconstrucciones; no equivale al control base sola. No se ajustan automáticamente pesos ni se seleccionan candidatas según el resultado.

Con `w_R`, `w_K` fijos del perfil y apoyos válidos, las máscaras de **retirada** y los espectros conservados son:

```text
retirar_R = (1 − w_R) × (1 − b) + w_R × q_R
retirar_K = (1 − w_K) × b       + w_K × q_K
SDV_STFT  = (1 − retirar_R) × X
SDI_STFT  = (1 − retirar_K) × X
```

Para base sola se toman `w_R=w_K=0`: SDV conserva `b` y SDI `1−b`. Si un apoyo es inválido, el `blend` actual conserva la máscara base de esa rama en la celda. Si la base no tiene evidencia, se conservan exactamente las reglas actuales de M0/M1, incluido su 0,5; el apoyo válido puede seguir contribuyendo según el peso exterior. No se propone sustituir la base con el apoyo.

**Cobertura parcial propuesta para debate:** con media de máscaras, si una de las dos razones es inválida, la política *estricta* declara inválido el apoyo y conserva la base; la política *renormalizada* usa la única máscara válida, como el consenso actual de votos válidos. Si ninguna es válida, ambas conservan la base. La media 50/50 corresponde solamente a dos máscaras válidas. No se escoge silenciosamente una política. En media de señales se evalúa el denominador de `q(IR)` o `q(VK)` después de construir la media: la validez puede diferir de la de sus componentes. Los 15 archivos siguen siendo obligatorios; la abstención por bin no autoriza un archivo faltante. Registrar coberturas nativas y su intersección para comparar. El tratamiento de valores no finitos debe ser explícito y no cambiar los contratos existentes de M0/M1.

### Por qué las medias no son equivalentes

Un ejemplo algebraico de un bin, con `X=1`, `R1=0` y `R2=0,5`: las dos razones son válidas, `q(R1)=0`, `q(R2)=0,5`; media de máscaras = `0,25`. En cambio `IR=0,25` y `q(IR)=1/(1+3^1,8)`, distinto de `0,25`. Se aplica la misma lógica a Karaoke. La razón es no lineal y la media de señales también depende de las fases antes de tomar magnitudes. Es una derivación manual; la diferencia auditiva y su dirección son **UNKNOWN**.

## 5. Residual y riesgos DSP

El residual medido en tiempo es `R = Mix − SDV − SDI`, por muestra y por canal, usando las salidas escritas. La identidad `Mix = SDV + SDI + R` se cumple por definición dentro de la precisión numérica; comprobarla sirve para integridad, pero no demuestra ausencia de bleeding. En espectros antes de síntesis, `R_STFT = (retirar_R + retirar_K − 1) × X`. La OLA y Float32 añaden redondeo y una nueva STFT de las salidas puede diferir del espectro intermedio. El código actual **mide** el residual y registra métricas, no lo entrega como un WAV; no se propone cambiar ese contrato ni forzar residual cero.

- Fase y polaridad afectan las restas y sumas complejas: D_R invertida puede reforzar contenido en A−D_R; ninguna prueba de similitud con B demuestra por sí sola la polaridad correcta.
- Diferencias de amplitud, voces compartidas y errores comunes pueden reforzar o cancelar detalles. E y C+D_K pueden compartir errores; una media no garantiza independencia ni calidad.
- Una voz o cola contenida en una guía instrumental puede perderse en SDV; voz omitida por la guía vocal puede permanecer en SDI. Instrumentos en la guía vocal pueden perderse del SDI. No es posible deducir el impacto acústico solo del nombre de una pista.
- Una máscara real acotada escala el coeficiente del Mix: ante solapamiento o cancelación no puede representar todas las posibles fuentes complejas. Suavizado y cambios entre bins pueden alterar transitorios, reverberación, timbre y espacialidad.
- No se mezclan canales: se comparan L/R por separado, incluyendo diferencias de fase y energía. Independencia de procesamiento no garantiza una imagen estéreo perceptualmente intacta.

## 6. Plan sintético y criterios previos — NOT_EXECUTED

Las siguientes pruebas son **propuestas**, no ejecutadas. Se fijarán semilla, entradas, versiones, perfiles y hashes antes de ejecutarlas. Los oráculos de fuentes conocidas se usarán únicamente después de producir las candidatas, para medir error, no para elegirlas ni ajustar pesos. Comparar MAE/MSE y error máximo por canal sobre cobertura nativa y común; registrar como `NO_EVALUABLE` los denominadores sin evidencia, no como error cero. Medir por separado picos, RMS y energía de diferencias y residual. Las métricas no deciden por sí solas calidad perceptual.

| Caso y criterio definido antes de ejecutar | Resultado esperado |
|---|---|
| Igualdad y fuentes conocidas | Construir L: V seca 0,2, cola 0,1, I 0,7; R: V seca 0,1, cola 0,1, I 0,8; `X=V+I`; `C=cola`, `D_K=V seca`, `E=C+D_K`, `B=I`, `D_R=V seca`, `A=B+D_R`. Verificar `R2=B`, `K2=E` y que las dos medias de señales devuelven B/E por canal; además, las dos medias de máscaras coinciden con el control B/E donde sean válidas. Es un fixture ideal, no una identidad atribuida a MVSep. |
| Discrepancias controladas | Alterar R2 o K2 con un delta complejo conocido y verificar `IR−B=ΔR/2` y `VK−E=ΔK/2`; comprobar individualmente L y R y que no se cambia el canal opuesto. |
| Razones no lineales | Para X=1, R1=0, R2=0,5, verificar los dos valores calculados en §4 con exponente 1,8; repetir la construcción equivalente con Karaoke. |
| Polaridad y fase | Con X=1, A=0,5 y D_R=+0,25, R2=0,25; con D_R=−0,25, R2=0,75. Probar R1=0,4 y R2=−0,4: la media compleja es cero. Añadir desfase no trivial con números complejos y verificar suma/resta a mano; no seleccionar signo automáticamente. |
| Magnitud, contaminación y colas | Modificar únicamente uno de los componentes conocidos y mantener otro correcto; registrar error vocal e instrumental frente a las fuentes, incluyendo casos de error común. Una discrepancia o coincidencia no basta para decidir calidad. |
| Umbral y cobertura | Probar denominador cero, igual y a ambos lados de 10⁻¹⁰, sin cambiar el umbral. Con dos, una y ninguna razón válida verificar por separado políticas estricta y renormalizada, fallback base, y cobertura común; ausencias no cuentan como estimaciones. |
| M0/M1 y perfiles | Conservar entradas y parámetros fijos; comparar cada modo entre M0/M1 y con la versión base sin modificar. Verificar con apoyo inválido y con peso cero la salida base correspondiente, sin exigir igualdad entre M0 y M1. M0 y M1 mantienen sus propias reglas, incluida la cobertura parcial y suavizado de M1. |
| Independencia L/R | Cambiar solo los datos de L y comprobar que R no cambia; permutar L/R en todas las entradas y comprobar que las salidas se permutan. No se hace downmix. |
| Residual de máscara | Para una celda X=1, `b=0,5`, `w_R=w_K=0,25`, `q_R=q_K=0,8`, esperar `retirar_R=retirar_K=0,575`, SDV=SDI=0,425 y residual espectral 0,15. Con `q_R=1−b`, `q_K=b`, esperar residual espectral cero. Esto verifica álgebra; no exige residual cero general. |
| STFT/OLA y salidas | Sobre señales sintéticas acotadas, cubrir silencio, impulsos al inicio/final y frontera de bloque, duraciones cortas y largas, canales distintos. Verificar longitud, canales, Float32 y cierre medido con residual, además de hash de los archivos fuente antes/después. Mantener parámetros productivos; contrastar bloques alternativos solo como prueba técnica. |

Para cálculos acotados de coeficientes Float64 se propone tolerancia absoluta `1e-12` y relativa cero, coherente con la comparación sintética anterior de M1; no se aplica a señales arbitrariamente grandes o cerca de desbordamiento. Para fixtures temporales acotados con resultados representables en Float32, se propone error absoluto máximo `1e-6` para comprobaciones OLA/cierre: incorpora redondeo de salida y coincide con el criterio sintético de reconstrucción ya documentado en el proyecto. Se deben registrar magnitudes y dtype y revisar justificadamente esta tolerancia **antes** de ejecutar si cambia el dominio; no convertirla en umbral de calidad. La prueba de residual debe medir también `Mix−SDV−SDI`, pues incluir un residual definido por esa misma resta es una identidad y no evalúa separación.

Los coeficientes complejos construidos por bin permiten estudiar álgebra y fase, pero no garantizan consistencia de STFT de una señal real. Los fixtures temporales y OLA son una categoría diferente. Tampoco una prueba sintética demuestra separación acústica ni reemplaza la escucha posterior autorizada de Will.

## 7. Cambios futuros necesarios y decisiones

Una futura implementación, solo con nueva autorización, necesitaría leer A/D_R/C/D_K como entradas activas por bloques; formar representaciones complejas y q por alternativa, manteniendo M0/M1 y sus interfaces; exponer o fijar de manera trazable el modo comparativo y la política de cobertura; registrar hashes, versión, perfil, pesos, cobertura y modo; añadir pruebas y actualizar la documentación sin cambiar los 15 roles ni las rutas de salida. El tamaño de bloque y OLA quedarían intactos. El consumo adicional dependerá de temporales y lecturas, **UNKNOWN** sin medición.

El código de referencia todavía exige evidencia externa de alineación y puede bloquear una ejecución mediante sus comprobaciones ([código](motor_sinfonico.py#L147-L208), [llamada](motor_sinfonico.py#L273-L286)). Will pidió simplificar ese flujo: ello cambiaría la garantía anterior de la Base Universal y queda pendiente de diseño e implementación expresamente autorizados. Este informe no agrega requisitos de alineación, no propone offsets ni correcciones automáticas y no asegura alineación de canciones no verificadas.

Antes de implementar hay que decidir qué alternativas comparar, política de cobertura parcial, controles y métricas, alcance de la simplificación de alineación y condiciones de evaluación auditiva. La fórmula de media de señales es una hipótesis; no se fija como definitiva. No se propone ajustar pesos ni sustituir los perfiles actuales.

## 8. Termux y conclusión

El entorno Termux comunicado anteriormente no se ha verificado en esta etapa. Compatibilidad real, memoria, tiempo de ejecución y operación con WAV Float32 en el dispositivo son **UNKNOWN**; no se instalaron dependencias ni se hicieron benchmarks. El procesamiento por bloques existente orienta el diseño, pero no prueba el costo de leer cuatro guías adicionales.

La arquitectura permite investigar las dos medias preservando las fórmulas base y comparándolas con una media de máscaras y los controles. Las ventajas perceptuales, polaridad de D_R y resultados sobre canciones siguen **UNKNOWN**. Implementación, pruebas nuevas, audio real, escucha y Termux: **NOT_EXECUTED**. La auditoría de Cris y decisión de Will preceden cualquier etapa posterior.

Antecedentes: [investigación de 15 entradas y medias](INVESTIGACION_MEDIAS_AUXILIARES_15_ENTRADAS.md), [revisión de candidatas](REVISION_CANDIDATAS_AUXILIARES_M0_M1.md), [diseño M0/M1](DISENO_COMPARATIVO_MASCARAS_M0_M1_M2.md), [informe de banco sintético](banco_sintetico_auxiliares/INFORME_ANALISIS_DESACUERDO.md).
