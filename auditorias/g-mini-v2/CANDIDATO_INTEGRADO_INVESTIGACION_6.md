<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — Consensos híbridos (exploratoria)

**Proyecto:** SDV-SDI_SGM  
**Plan de referencia:** Plan maestro de investigación — Nuevas arquitecturas de consenso para SDV-SDI (v1.0)  
**Línea:** Investigación 6 — Consensos híbridos (exploratoria)  
**Predecesoras cerradas (`aprobado documentalmente`):**  
- Investigación 1 — Promedios y ponderaciones  
- Investigación 2 — Consensos robustos  
- Investigación 3 — Consensos adaptativos y selección  
- Investigación 4 — Consensos estadísticos y probabilísticos  
- Investigación 5 — Fusiones específicas para audio  
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f2a2fc100a64c8a0dfd63031d4d97b2ba8b1a2ef2e7f0d54f271afdcd64548bb -->

**Estado:** **`en investigación`** *(investigación documental y exploratoria inicial; correcciones **H6-01 a H6-08** aplicadas, **no aprobada documentalmente**, pendiente de auditoría técnica independiente; **no ejecutado**, **no evaluado** auditivamente, **no implementado**)*

<!-- /coderabbit-ai-generated:v1 -->
**Fecha:** 9 de diciembre de 2026  

---

## 0. Alcance, principio de parsimonia y reglas invariables

De acuerdo con la **Estrategia Opción C** (Sección 3), el **Principio arquitectónico invariable** (Sección 2), la definición específica de **Investigación 6** (Sección 4) y los **Límites y controles** (Sección 10) del Plan maestro:

1. **Carácter exploratorio y no obligatorio de la hibridación (Sección 4 del Plan Maestro):**
   - La Investigación 6 **no asume** que combinar dos o más familias de consenso sea necesariamente superior a emplear un método individual de las Investigaciones 1 a 5.
   - No se considera una obligación ni una familia cerrada preexistente: **todo diseño híbrido propuesto debe justificar explícitamente qué aporta cada etapa, qué riesgos o complejidad introduce y por qué —o bajo qué condiciones concretas— superaría o no a una solución más simple**.
   - Si en futura evaluación experimental controlada una variante simple iguala o supera perceptualmente a un diseño híbrido, el principio de parsimonia exige conservar la solución simple.
2. **Reglas acústicas invariables del proyecto SDV-SDI:**
   - **Derivación directa desde el Mix Original:**
     $$SDV_c = Mix_c - \widehat{S}_{inst,c}, \qquad SDI_c = Mix_c - \widehat{S}_{voc,c}, \qquad c \in \{L, R\}$$
   - **Independencia entre ramas:** `branch_sdv` (consenso instrumental) y `branch_sdi` (consenso vocal) permanecen completamente desacopladas; pueden usar familias, hibridaciones o soluciones simples distintas, así como distintos conjuntos y cardinalidades de modelos ($K_{inst}, K_{voc}$).
   - **No complementariedad forzada:** prohibido acoplar denominadores entre ramas o exigir $M_{inst} + M_{voc} = 1$ o $SDV + SDI = Mix$.
   - **Procesamiento estéreo independiente L/R:** todo análisis de descriptores, matrices, pesos y síntesis se realiza por separado para $c \in \{L, R\}$ (prohibido el *downmix* mono o el intercambio destructivo entre canales).
   - **Protección prioritaria de detalles musicales minoritarios legítimos:** ninguna composición híbrida debe encadenar etapas que castiguen reiteradamente consonantes, respiraciones, transitorios o colas de reverberación presentes en una minoría de modelos.
3. **Límites estrictos respetados:**
   - Trabajo **exclusivamente documental y exploratorio**: **no** se implementan motores, **no** se modifican los motores archivados (`motor_sinfonico.py`, Motor Propio Dual v2, Motor Fusión Dual v2), **no** se ejecutan separaciones ni pruebas sobre audio real, **no** se fijan valores empíricos arbitrarios como calibrados y **no** se declara ganador ningún método o arquitectura híbrida.

---

## 1. Etapa 1 — Investigación documental, paradoja de la complejidad y análisis crítico de hibridaciones

### 1.1 Revisión crítica de la bibliografía verificada sobre combinación multi-etapa y parsimonia

La literatura científica en combinación de estimadores, aprendizaje automático y separación de fuentes aporta resultados clave que obligan a analizar la hibridación con extremo escepticismo técnico:

1. **Paradoja de la complejidad frente a combinaciones simples (*Forecast Combination Puzzle*):**
   - **Clemen, R. T. (1989).** *Combining forecasts: A review and annotated bibliography.* International Journal of Forecasting, 5(4), 559–583. DOI: [10.1016/0169-2070(89)90012-5](https://doi.org/10.1016/0169-2070(89)90012-5); y **Timmermann, A. (2006).** *Forecast Combinations.* En *Handbook of Economic Forecasting*, Vol. 1, pp. 135–196.
     - *Alcance estadístico:* Si los pesos se fijan de antemano, su error de estimación es nulo; esto no implica varianza nula o mínima de la salida. Para errores con covarianza $\Sigma_e$, la varianza de la combinación lineal con pesos fijos $w$ es $w^T\Sigma_e w$. Estimar pesos y covarianzas con muestras finitas puede añadir incertidumbre y empeorar el rendimiento fuera de muestra; la magnitud depende del método y de los datos (Clemen, 1989; Timmermann, 2006).
     - *Implicación crítica para Investigación 6:* Apilar etapas con parámetros estimados introduce fuentes de error de estimación y puede aumentar la fragilidad de calibración. Una baja variación de pesos no demuestra por sí sola estabilidad perceptual, generalización ni superioridad; también deben examinarse las salidas y la escucha.

2. **Apilamiento jerárquico (*Stacked Generalization*) vs. riesgo de fuga y sobreajuste:**
   - **Wolpert, D. H. (1992).** *Stacked Generalization.* Neural Networks, 5(2), 241–259. DOI: [10.1016/S0893-6080(05)80023-1](https://doi.org/10.1016/S0893-6080(05)80023-1); y **Yao, Y., Vehtari, A., Simpson, D., & Gelman, A. (2018).** *Using Stacking to Average Bayesian Predictive Distributions.* Bayesian Analysis, 13(3), 917–1007.
     - *Alcance de Stacking:* Una combinación puede mejorar por complementariedad o cancelación de errores sin entrenamiento fuera de muestra. Cuando el meta-combinador se calibra con datos, usar predicciones fuera de muestra para su ajuste y una evaluación independiente sin fuga permite estimar su generalización; no garantiza superioridad de ningún método. Yao et al. estudian específicamente combinaciones de distribuciones predictivas.
     - *Limitación crítica para SDV-SDI:* En inferencia ciega sobre canciones nuevas no existe verdad conocida ($S_c$) para ajustar meta-pesos por canción; por tanto, cualquier segunda etapa en modo ciego no puede aprender fiabilidad absoluta y debe restringirse a regularización determinista, análisis del Mix Original o descuento estructural de redundancia.

3. **Híbridos secuenciales documentados en separación de fuentes (*Blending + Wiener* y *Multi-Domain + Gating*):**
   - **Uhlich, S., Porcu, M., Giron, F., Enenkl, M., Kemp, T., Takahashi, N., & Mitsufuji, Y. (2017).** *Improving Music Source Separation Based on Deep Neural Networks Through Data Augmentation and Network Blending.* IEEE ICASSP 2017, pp. 261–265; y **Nugraha, A. A., Liutkus, A., & Vincent, E. (2016).** *Multichannel Audio Source Separation with Deep Neural Networks.* IEEE/ACM TASLP, 24(10), 1652–1664.
     - *Demostrado en las fuentes:* Uhlich et al. (2017) implementan en DSD100 un híbrido de dos etapas: (i) combinación lineal ponderada (Inv. 1) de salidas espectrales de redes diversas (FFNN + LSTM), seguida de (ii) filtrado de Wiener multicanal (Inv. 4 / LGM), observando mejora en SDR respecto a las redes individuales y a la mezcla sin posfiltrado dentro de su protocolo supervisado.
     - *Limitación crítica para SDV-SDI:* Los modelos MVSEP externos no entregan PSDs calibradas de todas las fuentes competidoras sino stems WAV individuales; trasladar esa segunda etapa a una atenuación de Wiener basada en varianza inter-modelo arriesga apagar colas de reverberación vocal en SDV, además de que acoplar PSDs de voz e instrumento violaría la Regla Invariable 4 (no complementariedad forzada).
   - **Jaureguiberry, X., Vincent, E., & Richard, G. (2016).** *Fusion Methods for Speech Enhancement and Audio Source Separation.* IEEE/ACM TASLP, 24(7), 1266–1279; **Yu, C.-Y., & Cheuk, K.-W. (2021).** *Danna-Sep: Unite to separate them all.* ISMIR MDX 2021; **Défossez, A. (2021).** *Hybrid Spectrogram and Waveform Source Separation.* ISMIR MDX 2021; y **Rouard, S., Massa, F., & Défossez, A. (2023).** *Hybrid Transformers for Music Source Separation.* IEEE ICASSP 2023.
     - *Demostrado en las fuentes:* Confirman la complementariedad física entre representaciones temporales (transitorios/graves) y espectrales (armónicos/medios-agudos) y el valor de pesos variantes en el tiempo cuando las arquitecturas se especializan por región.
     - *Limitación crítica para SDV-SDI:* Los ensambles publicados miden SDR en separación directa de stems, no sustracción dual independiente $Mix - \widehat{S}$ con preservación de reverberación estéreo L/R.
   - **Ko, A. H.-R., Sabourin, R., & Britto Jr., A. S. (2008).** *From dynamic classifier selection to dynamic ensemble selection.* Pattern Recognition, 41(5), 1718–1731; **Britto Jr., A. S., Sabourin, R., & Oliveira, L. E. S. (2014).** *Dynamic selection of classifiers — A comprehensive review.* Pattern Recognition, 47(11), 3665–3680; **Huber, P. J. (1964)**; **Ledoit, O., & Wolf, M. (2004)**; **Le Roux, J., et al. (2008, 2010)**; **Ephraim, Y., & Malah, D. (1984)**; **Cappé, O. (1994)**; **FitzGerald, D. (2010)**; **Driedger, J., et al. (2014)**; **Torcoli, M., Kastner, T., & Herre, J. (2021).**
     - *Demostrado y límite conjunto:* *Dynamic Ensemble Selection* (DES) combina una etapa de selección dinámica de subconjunto (Inv. 3) con una etapa de agregación interna (Inv. 1/Inv. 2), pero en audio ciego carece de etiquetas locales de competencia y está restringido por consistencia STFT, suavidad temporal contra *musical noise* y brecha entre métricas objetivas y percepción humana.

### 1.2 Síntesis estructural de las Familias 1 a 5: qué aporta cada una y qué problema deja abierto

Para evaluar si alguna hibridación está técnicamente justificada, primero se contrastan las capacidades y puntos ciegos exactos establecidos en las Investigaciones 1 a 5:

| Familia cerrada | Eje funcional que resuelve | Fortaleza principal documentada | Limitación estructural que deja abierta sin otra familia |
| :--- | :--- | :--- | :--- |
| **Inv. 1 — Promedios y ponderaciones** | **Agregación lineal estática / por banda** | Cero sobreajuste dinámico; preserva detalles minoritarios en proporción a $w_k$; referencia justa y estable | Punto de ruptura $0$ ante fallo severo aislado; si hay $K-1$ clones redundantes, sobre-vota la familia repetida; pesos ciegos al régimen temporal |
| **Inv. 2 — Consensos robustos** | **Resistencia marginal a atípicos** | Limpia errores extremos aislados (p. ej. ráfagas de *bleed* de $1$ modelo) en mediana/Huber | Confunde desacuerdo estadístico con error acústico (riesgo alto sobre reverberación o consonantes minoritarias); ciego a clones mayoritarios; requiere $K \ge 3$ |
| **Inv. 3 — Adaptativos y selección** | **Enrutamiento contextual por régimen del Mix** | Adapta pesos según transitorios/armónicos/actividad vocal del Mix sin votar por mayoría; admite $K \ge 2$ | No descuenta automáticamente modelos clones redundantes en su *prior* $\pi_k(b)$; sensible a falsos positivos/negativos de $a_{\text{voc}}$ o HPSS y a cambios bruscos |
| **Inv. 4 — Estadísticos y probabilísticos** | **Estructura de covarianza, redundancia y regularización** | Puede ajustar pesos según la estructura observable de discrepancias ($\widehat{\mathbf{R}}_{\text{reg},c}$ en 1B), sin identificar clones arquitectónicos; encoge con seguridad hacia $\boldsymbol{\pi}(b)$ (2B) | Modo común $\parallel \mathbf{1}$ inobservable en inferencia ciega; no decide por sí mismo cuándo priorizar transitorios vs. armónicos del Mix; Wiener/L2 arriesga apagar colas |
| **Inv. 5 — Fusiones específicas para audio** | **Física de la representación y dominio de fusión** | Controla fase, consistencia STFT ($\delta_{\text{STFT}}$), cancelación ($\rho_{\text{cancel}}$), compuertas $|X_c|\to 0$ y separación multi-resolución onda/STFT | Define **sobre qué objeto matemático se opera** (`waveform`, `complex_stft`, `soft_mask_proj`, `log_ratio`, `multi_res_subband`), pero **no** determina los pesos $w_k$ ni corrige redundancia o *outliers* |

### 1.3 Diagnóstico de combinaciones híbridas: ejes ortogonales legítimos vs. anti-patrones

Del cruce de la tabla anterior se deduce una distinción fundamental: **la mayoría de las combinaciones ingenuas entre Inv. 1–5 son redundantes o destructivas, pero tres arquitecturas híbridas intra-rama por ejes ortogonales poseen justificación técnica verificable (sujeta a validación auditiva futura), junto con un patrón de especialización asimétrica entre ramas a nivel de sistema**:

#### A. Tres arquitecturas híbridas intra-rama con justificación técnica ortogonal (explorables por ablación)
1. **Eje Ortogonal H1 — Selección de Dominio/Subbanda (Inv. 5) $\times$ Regla de Ponderación (Inv. 1 o Inv. 3):**
   - *Por qué existe necesidad real:* Inv. 5 demostró que modelos temporales (*waveform*) y modelos espectrales (*RoFormer/SCNet*) tienen fortalezas físicas en rangos distintos y que una STFT única obliga a equilibrar el compromiso tiempo-frecuencia entre **resolución temporal** ($\Delta t$) y **resolución frecuencial** ($\Delta f$). Sin embargo, Inv. 5 por sí sola no asigna qué modelos pesan más en cada subbanda o régimen temporal.
   - *Qué aporta cada etapa:* Inv. 5 define la descomposición por subbandas/multi-resolución compatible (asignando ventanas STFT largas de $\Delta f$ fino a bajas frecuencias y armónicos densos, y ventanas STFT más cortas de $\Delta t$ fino o ramas en dominio temporal alineadas a frecuencias altas y eventos transitorios); Inv. 1 aporta pesos estáticos por banda ($\pi_k(b)$), sin garantía de varianza mínima de la salida, o Inv. 3 modula esos pesos según transitoriedad $p_{\text{perc},c}(t,b)$ dentro de cada banda.
   - *Nota metodológica:* Toda arquitectura de Inv. 1–4 ya opera necesariamente sobre una representación de Inv. 5; lo que hace híbrida a **H1** es combinar **bancos complementarios de distinta resolución tiempo-frecuencia o dominio** (Inv. 5 `multi_res_subband`) con un esquema de ponderación adaptado por banda o régimen (Inv. 1/Inv. 3).

2. **Eje Ortogonal H2 — Descuento Estructural de Redundancia por Macro-Ventana (Inv. 4 Mod. 1B) $\rightarrow$ Enrutamiento Contextual Suave (Inv. 3):**
   - *Por qué existe necesidad real:* En Inv. 3, el punto de anclaje $\pi_k(b)$ entra multiplicativamente en el *softmax*: si el usuario aporta $K=4$ modelos donde $3$ son variantes muy correlacionadas de una misma familia y $1$ es un modelo diverso (p. ej. un modelo *waveform*), Inv. 3 por sí solo parte de un *prior* uniforme $\pi_k=1/4$ que otorga $75\%$ del voto base al bloque redundante. Inversamente, Inv. 4 Mod. 1B ajusta pesos a la estructura observable de discrepancias por ventana larga $(m,b)$; no identifica clones por sí solo, pero es ciego a si en el instante $t$ hay un golpe de batería o una sílaba vocal sostenida.
   - *Qué aporta cada etapa:*
     - **Etapa 1 (Inv. 4 Mod. 1B, lenta / macro-ventana):** Calcula $\widehat{\mathbf{R}}_{\text{reg},c}(m,b)$ sobre diferencias centradas y genera pesos estructurales anti-redundancia $\boldsymbol{\pi}_c^{\text{eff}}(m,b) \in \Delta_{K,w_{\min}}$ regulados por $\alpha_{\text{red},c}(m,b) \in [0,1]$ con el objetivo de investigar si redistribuyen el peso en conjuntos correlacionados; la protección del disidente es una hipótesis pendiente.
     - **Etapa 2 (Inv. 3 Mod. 1, rápida / contextual):** Toma $\boldsymbol{\pi}_c^{\text{eff}}(m,b)$ como *prior* estructural actualizado por macro-ventana en el *softmax* mix-driven ($\log \pi_{k,c}^{\text{eff}} + \beta \tilde{S}_{k,c}$) con suavizado $\lambda_t$.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c3ae7dca72c8e6d1b12ff7b184e02207aa843474dd106a52c7c6192db09ce0f4 -->

     - **Etapa 3 (Inv. 5):** Aplica los pesos finales $w_{k,c}(t,f)$ en una única representación coherente (`soft_mask_proj` o `complex_stft`; §2.2).

<!-- /coderabbit-ai-generated:v1 -->
   - *Desactivación local:* En una configuración H2 admisible, $\alpha_{\text{red},c}=0$ restituye el prior instantáneo en la macroventana y banda afectadas. La salida conserva la memoria temporal y las contribuciones de bandas vecinas conforme a §3.2.

3. **Eje Ortogonal H3 — Filtrado Contextual de Competencia (Inv. 3 DES) $\rightarrow$ Agregación Convexa o Huber Suave (Inv. 1 / Inv. 2):**
   - *Por qué existe necesidad real:* Inv. 2 (Huber/mediana) aplicado a todos los modelos puede atenuar o descartar un detalle minoritario si la mayoría falla, mientras Inv. 3 DES seleccionado sobre $M_{\text{top}}$ modelos puede aún contener un pico de artefacto puntual dentro de los modelos preseleccionados cuando $|\mathcal{C}_c(t,b)| \ge 3$.
   - *Qué aporta cada etapa:*
     - **Etapa 1 (Inv. 3 DES):** Selecciona por el puntaje total y el margen de §3.2, sin que la exclusión demuestre incompatibilidad física con el Mix (véase §4, riesgo 1).
     - **Etapa 2 (Inv. 1 o Inv. 2 Huber suave):** Si $|\mathcal A_c| \le 2$, promedia linealmente (Inv. 1) —porque Inv. 2 es inválido con $K=2$—; si $|\mathcal A_c| \ge 3$, puede evaluarse si una variante **Huber IRLS suave** acotada sobre el soporte efectivo $\mathcal A_c$ (§3.2) (con escala protegida $\hat{\sigma}_c \ge \sigma_{\min,c}$ y **sin** pesos redescendentes nulos) atenúa un fallo aislado residual mejor que la media lineal dentro del subconjunto competente.

#### B. Especialización asimétrica entre ramas (`branch_sdv` $\neq$ `branch_sdi`, nivel de sistema SDV-SDI)
- **Clasificación arquitectónica correcta (Regla Invariable 2):** A diferencia de H1, H2 y H3 (que combinan etapas dentro de una misma rama), la especialización asimétrica entre `branch_sdv` y `branch_sdi` **no constituye una cuarta arquitectura híbrida secuencial (`H4`)**, sino una propiedad de composición a nivel del sistema dual SDV-SDI. Cada rama selecciona su propia topología de forma autónoma (una familia simple de Inv. 1–5 o una de las arquitecturas H1–H3) según su objetivo acústico: por ejemplo, una ruta conservadora preservadora de fase/aire en `branch_sdv` (p. ej. Inv. 1/Inv. 3 sobre `soft_mask_proj` o `multi_res_subband`) frente a una ruta con mayor control de residuos en `branch_sdi` (p. ej. Inv. 3 con compuerta $a_{\text{voc}}$ conservadora o exploración acotada de `log_ratio_geom` con piso alto). Al permanecer completamente desacopladas, el riesgo de propagación de errores entre SDV y SDI es **cero**.

#### C. Anti-patrones híbridos explícitamente desaconsejados o prohibidos
| Anti-patrón híbrido | Por qué es erróneo, redundante o destructivo | Consecuencia esperada en SDV-SDI |
| :--- | :--- | :--- |
| **AP-1: Doble o triple supresión en cascada** (`Mediana/Tukey Inv. 2` $\to$ `Wiener Inv. 4` $\to$ `Log-ratio sin piso Inv. 5`) | Tres mecanismos independientes castigan cualquier celda donde un modelo diverja o tenga baja amplitud | Borrado severo e irreversible de respiraciones, sibilancias, aire y colas de reverberación en SDV |
| **AP-2: Reutilización circular / doble conteo** (`Acuerdo Inv. 2/4` $\to$ `Prior Bayesiano conjugado Inv. 4 Mod. 2A`) | Confunde desacuerdo empírico inter-modelo con independencia estadística o *prior* externo independiente | Falsa sobreconfianza ($\sigma_{\text{post}}^2 \to 0$) y amplificación de sesgos mayoritarios |
| **AP-3: Uso indiscriminado de Inv. 2 robusto con $K=2$ o con $K=3$ de calidad heterogénea** | Con $K=2$, Inv. 2 degenera en media o no identifica atípicos. Con $K=3$ heterogéneo ($2$ inferiores que mutilan un detalle + $1$ superior que lo preserva), los estimadores no actúan igual: **`median`** descarta el extremo minoritario (para $K=3$, tolera una sustitución, $1/3$, y alcanza la ruptura con dos, $2/3$, según la definición finita de Inv. 2; para $K$ general la mediana real con promedio de los centrales en $K$ par tolera $\lfloor(K-1)/2\rfloor$ sustituciones y su punto de ruptura es $\lfloor(K+1)/2\rfloor/K$ bajo contaminación por reemplazo no acotada); **`tukey_biweight`** es redescendente y puede asignarle **peso nulo** ($w_k^{(T)}=0$, especialmente si $\text{MAD}=0$ fuerza $\hat{\sigma}=\sigma_{\min}$); en cambio, **`huber_irls`** es no redescendente ($w_k^{(H)} > 0$ siempre) y **no expulsa sistemáticamente** al disidente, aunque lo atenúa según $\delta/|u|$. | Riesgo **condicionado** de pérdida o atenuación de detalles legítimos (consonantes, transitorios, reverberación) cuando solo $1$ de $3$ modelos los conserva; no ocurre cuando el error aislado está en un modelo inferior y el superior coincide con la mayoría central |
| **AP-4: Encadenar múltiples suavizados o pesos dinámicos rápidos de Inv. 3 + Inv. 4 en `"waveform"` muestra-a-muestra** | A pesos dados, $\sum_k w_{k,c}(n)\hat{s}_{k,c}(n)$ define un operador **lineal variante en el tiempo (LTV)** (y no lineal globalmente cuando los pesos dependen de la señal); por tanto, **no viola necesariamente la linealidad puntual**, sino la **invarianza temporal (LTI)** y la suavidad de la envolvente, y carece de selectividad frecuencial | **Modulación de amplitud** generadora de bandas laterales y aspereza tímbrica, **discontinuidades y clics** si hay saltos por bloque sin *crossfade*, y **pérdida de coherencia de fase / filtrado peine (*comb filtering*)** ante micro-desfases dependientes de la frecuencia |
| **AP-5: Cualquier acoplamiento SDV $\leftrightarrow$ SDI** (usar $\widehat{S}_{voc}$ para normalizar $\widehat{S}_{inst}$ o viceversa) | Viola las Reglas Invariables 1, 2, 4 y 5 del Plan Maestro | Impone complementariedad forzada $M_{inst}+M_{voc}=1$ y propaga errores entre ramas |

---

## 2. Etapa 2 — Análisis de compatibilidad y matriz de decisión "Híbrido vs. Solución Simple"

### 2.1 Compatibilidad por cardinalidad de entradas ($K_{inst}, K_{voc}$)

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4a63e569875bbf292648a74fe9af878d20b60b8ce6b701e34b02531a850349bf -->

| Cardinalidad acreditada por rama | ¿Qué híbridos intra-rama son viables? | Qué está prohibido o bloqueado | Alternativa simple preferida por defecto |
| :--- | :--- | :--- | :--- |
| **$K = 1$** | Ninguno (*passthrough*) | Toda combinación de consenso | Modelo único directo |
| **$K = 2$** | Únicamente **H1** (`multi_res_subband`: **H1a** con pesos de Inv. 1 y bancos STFT, con posible rama interna `waveform` si hay complementariedad declarada onda/espectro y se cumplen las condiciones de síntesis; **H1b** con pesos de Inv. 3 y solo bancos STFT (véase §2.2)) | Inv. 2 (degenera en media), Inv. 4 en modo ciego (subdeterminado), **H2** y **H3** | **Inv. 1** (Media aritmética o ponderada estática/por banda en `soft_mask_proj`, `complex_stft` o `waveform`) |
| **$K = 3$** | **H1** plenamente viable; **H3** solo con media lineal (Inv. 1) o Huber suave no redescendente con $\sigma_{\min}>0$ si $|\mathcal A_c|=3$ (§3.2) | **H2** (sin redundancia de $K \ge 4$); en Inv. 2, evitar `tukey_biweight` y $\text{MAD}=0$ sin piso; precaución en `median` con calidad heterogénea | **Inv. 1** o **Inv. 3** simple (enrutamiento por banda/régimen sin capa estadística extra) |
| **$K \ge 4$** | **H1, H2, H3** técnicamente compatibles (con tope $\le 2$ etapas algorítmicas + $1$ dominio) | Prohibidos los anti-patrones **AP-1 a AP-5** | Mantener **Inv. 1 / Inv. 3 / Inv. 4** individual salvo ganancia demostrada por ablación |

<!-- /coderabbit-ai-generated:v1 -->

*(Nota de sistema: la especialización asimétrica entre ramas `branch_sdv` $\neq$ `branch_sdi` es compatible con cualquier combinación de cardinalidades $K_{inst}, K_{voc} \ge 1$ al configurarse ambas ramas de forma independiente, sin constituir una cuarta topología híbrida intra-rama).*

### 2.2 Compatibilidad entre representaciones de audio (Inv. 5) y etapas algorítmicas híbridas

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1e5f40135da162041272c33cb6a66f95fd3516f263eec0f5605b2a4c53589cdc -->

La tabla es la única matriz normativa de compatibilidad de H1–H3. El **dominio exterior** es la representación declarada en `stage_domain`; el **dominio interno** es el de los bancos o subbandas donde se calculan pesos o se agregan estimaciones. En H2 y H3, las bandas de una sola STFT no constituyen un banco exterior `multi_res_subband`.

| Topología y etapa | Dominio exterior | Dominio interno permitido | Condicionado o prohibido |
| --- | --- | --- | --- |
| H1a/H1b: análisis y síntesis de bancos, Inv. 5 | `multi_res_subband` | Bancos STFT con `soft_mask_proj` o `complex_stft` | `waveform` solo como rama interna de H1a, junto con bancos STFT, según §3.2. Toda configuración debe cumplir las condiciones internas de síntesis de H1. |
| H1a: ponderación estática por banda, Inv. 1 | `multi_res_subband` | `soft_mask_proj`, `complex_stft` | `waveform` interno condicionado a la rama temporal alineada con los demás bancos según §3.2; no es un dominio exterior. |
| H1b: ponderación contextual y agregación por banco, Inv. 3 | `multi_res_subband` | `soft_mask_proj`, `complex_stft` | `waveform` interno queda excluido hasta especificar cómo se definen y aplican los pesos por trama en esa rama. |
| H2: prior estructural (Inv. 4), pesos contextuales (Inv. 3) y agregación (Inv. 5) | `soft_mask_proj` o `complex_stft` | La misma representación exterior, por macroventana y banda en el prior y por trama/banda y bin en las etapas siguientes | `waveform`, `multi_res_subband`, `soft_mask_mag` y `log_ratio_geom` quedan excluidos de H2 hasta disponer de una formulación compatible. |
| H3: DES, seguido de agregación lineal o Huber | `soft_mask_proj`, `soft_mask_mag` o `complex_stft` | La misma representación exterior: selección por trama y banda, agregación por bin | Huber solo si se cumplen las condiciones de soporte y modo de §3.2; en caso contrario, ruta lineal. `log_ratio_geom` está prohibido tras DES, incluso en ruta lineal. `waveform` y `multi_res_subband` quedan excluidos hasta disponer de formulación suficiente. |

Para los híbridos, cualquier combinación no indicada como permitida o condicionada queda excluida. Esto incluye `soft_mask_mag` y `log_ratio_geom` dentro de H1: no se incorporan por aparecer en la antigua tabla exploratoria. Las rutas simples (`none_single_family`) se rigen por su propia investigación y por §6.1; la especialización asimétrica selecciona una ruta por rama y no añade dominios. La tabla define el alcance documental; no acredita implementación, ejecución ni validación.

<!-- /coderabbit-ai-generated:v1 -->

### 2.3 Criterios explícitos para preferir una solución simple sobre un híbrido

Una arquitectura **simple** (una única familia de Inv. 1 a Inv. 5) **debe preferirse** automáticamente frente a cualquier diseño híbrido cuando se cumpla cualquiera de estas condiciones:
1. **Dimensión efectiva del desacuerdo:** Un $\text{ESS}_{\text{diff}}$ cercano a $K-1$ describe una dimensión efectiva alta del desacuerdo observado; no prueba diversidad arquitectónica ni ausencia de errores comunes. Con el umbral de H2, el descuento se desactiva según la regla establecida. Si conviene prescindir de una etapa se evalúa mediante comparación controlada, sin atribuirle una mejora o perjuicio inevitable.
2. **Ausencia de especialización por régimen o metadatos de perfil ($\Phi_k = 0$):** Si los modelos tienen comportamiento estacionario homogéneo a lo largo del tema y carecen de perfiles diferenciados por subbanda/transitorio, la capa adaptativa de Inv. 3 no aporta enrutamiento informado y conviene quedarse en **Inv. 1** (pesos estáticos/por banda) o **Inv. 4 Mod. 1B** simple.
3. **Ausencia de anomalías aisladas confirmadas:** Si las estimaciones individuales no presentan picos erráticos localizados ni fallos de seguimiento intermitentes, añadir IRLS robusto (Inv. 2) dentro de **H3** incrementa coste y riesgo sobre detalles finos frente a la agregación lineal de Inv. 1.
4. **Falta de $\mathcal{D}_{\text{cal}}$ representativo para meta-combinación:** Ningún híbrido que dependa de pesos calibrados *offline* (p. ej. *Stacking* + Wiener) debe usarse en inferencia ciega sobre géneros o mezclas fuera de distribución; en modo ciego sin calibración verificada prevalecen formulaciones conservadoras con menor cantidad de hiperparámetros libres.
5. **Regla de ablación negativa:** Si en pruebas auditivas controladas el híbrido no produce una mejora clara, repetible y libre de nuevos artefactos respecto al mejor componente individual de Inv. 1–5, se rechaza el híbrido.

---

## 3. Etapa 3 — Diseño conceptual de arquitecturas híbridas acotadas

### 3.1 Flujo conceptual desacoplado por rama y canal (Reglas Invariables 1–6)

    MIX ORIGINAL x_L(n), x_R(n)  ──► Descriptores de solo lectura (por canal L y R aparte)
           │
           ├───────────────────────────────────────────────────────────┐
           ▼                                                           ▼
    ┌──────────────────────────────────────────┐   ┌──────────────────────────────────────────┐
    │ RAMA INSTRUMENTAL (branch_sdv)           │   │ RAMA VOCAL (branch_sdi)                  │
    │ Canales L y R estrictamente autónomos    │   │ Canales L y R estrictamente autónomos    │
    │ Entradas: S_inst_1 .. K_inst (acredit.)  │   │ Entradas: S_voc_1 .. K_voc (acreditadas) │
    │                                          │   │                                          │
    │ Selector de topología independiente:     │   │ Selector de topología independiente:     │
    │  • Ruta Simple (Inv. 1 / 2 / 3 / 4 / 5)  │   │  • Ruta Simple (Inv. 1 / 2 / 3 / 4 / 5)  │
    │  • ó Híbrido Acotado (H1, H2 o H3)       │   │  • ó Híbrido Acotado (H1, H2 o H3)       │
    │    [máx. 2 etapas algorítmicas + dom.]   │   │    [máx. 2 etapas algorítmicas + dom.]   │
    └──────────────────┬───────────────────────┘   └──────────────────┬───────────────────────┘
                       │ S_inst_hat_c                                 │ S_voc_hat_c
                       ▼                                              ▼
            SDV_c = Mix_c - S_inst_hat_c                   SDI_c = Mix_c - S_voc_hat_c
          (c in {L, R}, sin acoplar a SDI)               (c in {L, R}, sin acoplar a SDV)

*(La especialización asimétrica a nivel de sistema surge de elegir de manera independiente la topología simple o híbrida `H1`/`H2`/`H3` de `branch_sdv` y de `branch_sdi`, sin constituir una cuarta topología intra-rama).*

### 3.2 Formulación matemática precisa de las tres arquitecturas híbridas candidatas

En todas ellas, cada canal $c \in \{L, R\}$ se calcula de forma autónoma, las representaciones físicas respetan la compuerta $E_{\text{floor}}$ de Inv. 5 y las salidas finales se obtienen estrictamente por resta al Mix Original:

#### Arquitectura H1 — Fusión Multi-Resolución por Subbandas con Ponderación por Banda/Régimen (`h1_domain_subband_adaptive`)
- **Combinación de familias:** Inv. 5 (`multi_res_subband`) + Inv. 1 (pesos por banda $\boldsymbol{\pi}(b)$) o Inv. 3 (pesos suaves dependientes del régimen $w_{k,c}(t,b)$).
- **Principio físico tiempo-frecuencia (diferenciación $\Delta f$ vs. $\Delta t$):**
  Para una STFT con $N_w$ muestras de ventana y FFT de $N_{\text{fft}}\ge N_w$, el espaciado entre bins es $f_s/N_{\text{fft}}$. La resolución frecuencial efectiva depende de la duración $N_w/f_s$ y de la forma de la ventana, entre otras condiciones; no es igual por definición al espaciado de bins. El relleno con ceros puede densificar la rejilla sin mejorar por sí solo la capacidad de separar componentes cercanos. El límite de Gabor $\Delta t\,\Delta f\ge 1/(4\pi)$ usa dispersiones de la ventana bajo las convenciones correspondientes, no el paso entre bins. En consecuencia:
  - **Ventana larga (mayor duración $N_w/f_s$):** suele favorecer la discriminación de frecuencias cercanas a costa de menor precisión temporal, para formas de ventana comparables. Puede ser útil en bajas frecuencias y armónicos densos; la separación efectiva depende de ventana y señales, no está garantizada.
  - **Ventana corta (menor duración $N_w/f_s$) o rama en dominio temporal (`waveform`):** una ventana corta suele localizar mejor eventos temporales a costa de menor discriminación frecuencial, para formas comparables. Puede ser útil para ataques breves; el comportamiento perceptual y los artefactos deben evaluarse. La rama temporal no tiene cuantización STFT fija por sí misma.
- **Bancos complementarios y condiciones de síntesis (sin fijar parámetros empíricos arbitrarios):**
  Cada entrada acreditada $\hat{s}_{k,c}(n)$ y el Mix $x_c(n)$ se descomponen en $R \ge 2$ bancos complementarios definidos mediante un banco de filtros de análisis-síntesis $H_r(\omega)$ con suma exacta en reconstrucción lineal o compensación de fase lineal (y longitudes de ventana / frecuencias de cruce tratadas como hiperparámetros **pendientes de calibración en E1**, sin prefijar valores empíricos):
  1. *Descomposición multi-resolución STFT por rango frecuencial:* banco $r=1$ con ventana STFT larga ($\Delta f$ fino) sobre subbandas bajas y armónicas fundamentales; bancos $r \ge 2$ con ventanas STFT progresivamente más cortas ($\Delta t$ fino) sobre subbandas medias-altas y altas.
  2. *Alternativa híbrida tiempo-espectro (opcional en E1):* separar una banda o componente transitoria en dominio temporal (`waveform` sin cuantización STFT fija) mediante filtro de fase lineal / retardo compensado, combinada con bancos STFT en las subbandas restantes.
  - **Condiciones obligatorias de síntesis:** (i) en cada banco STFT, cumplimiento estricto de la condición **NOLA** con cobertura completa de tramas y `istft_unmodified_roundtrip_check == true` sobre la señal sin modificar; (ii) ausencia o compensación exacta de retardo diferencial de grupo entre bancos de distinta resolución; (iii) suma unitaria continua en las zonas de cruce ($\sum_{r=1}^R H_r(\omega) = 1$ en fase lineal, o pareja de potencia $|H_1(\omega)|^2+\dots+|H_R(\omega)|^2=1$ con filtros de síntesis conjugados/alineados), verificando $\sum_{r=1}^R x_c^{(r)}(n) = x_c(n)$ antes de ponderar; y (iv) registro de $\delta_{\text{STFT}}$ tras modificar pesos.
- **Ponderación dentro de cada banco $r$ y subbanda $b \in \mathcal{B}_r$:**
  - En modo base (**H1a**, Inv. 5 + Inv. 1): se aplican pesos estáticos por subbanda $\pi_k(b) \in \Delta_K$ sobre la representación asignada al banco (`soft_mask_proj`, `complex_stft` o `waveform` en rama temporal alineada).
  - En modo adaptativo (**H1b**, Inv. 5 + Inv. 3): se modulan los pesos mediante el *softmax* consistente con *prior* de Inv. 3:
    $$\tilde{w}_{k,c}^{(r)}(t,b) = \frac{\pi_k(b)\exp\big(\beta^{(r)} \tilde{S}_{k,c}^{(r)}(t,b)\big)}{\sum_{j=1}^K \pi_j(b)\exp\big(\beta^{(r)} \tilde{S}_{j,c}^{(r)}(t,b)\big)}$$
    suavizado temporalmente ($\lambda_t^{(r)}$) en $(t,b)$ dentro del propio banco $r$, y reconstruyendo $\widehat{S}_c = \sum_{r=1}^R \widehat{S}_c^{(r)}$ tras la síntesis individual de cada banco.
- **Qué aporta cada etapa y por qué podría justificar complejidad frente a Inv. 1/3/5 aislados:** Inv. 5 separa el compromiso $\Delta f / \Delta t$ entre graves/armónicos y agudos/transitorios que una STFT única no puede resolver simultáneamente; Inv. 1/Inv. 3 decide qué familia arquitectónica pesa más en cada región sin forzar pesos iguales $1/K$.

#### Arquitectura H2 — Prior Estructural Anti-Redundancia + Enrutamiento Contextual Suave (`h2_antiredundancy_prior_gating`)
- **Combinación de familias:** Inv. 4 Método 1B (descuento estructural de redundancia por macro-ventana) $\rightarrow$ Inv. 3 Variante 1 (*Prior-Consistent Softmax Gating* + suavizado) $\rightarrow$ Inv. 5 (representación única `soft_mask_proj` o `complex_stft`).
- **Admisión estática:** H2 exige $K\ge4$ entradas acreditadas por rama. Si no se cumple, se rechaza esa configuración antes de procesar; elegir otra topología es una decisión explícita. Los fallos estadísticos de una ventana en una configuración admitida son locales.
- **Formulación paso a paso sin circularidad:**
  1. **Etapa 1 — Estimación estructural de redundancia en macro-ventana $(m,b)$ (Inv. 4 Mod. 1B) y definición operacional de $\alpha_{\text{red},c}(m,b)$:**
     - **Orden de las guardas locales:** por rama, canal, ventana y banda se registra el primer motivo aplicable. Primero se comprueba la finitud de los datos requeridos y de la energía; si falla, se aplica `statistics_not_evaluable`. Si la energía finita no supera $E_{\text{floor}}$, se aplica `low_mix_energy`. Antes de dividir por el número de observaciones se comprueba que no sea cero y se aplica la condición de suficiencia del apartado «Evaluabilidad y degeneraciones»; si falla, no se calcula la matriz. Una vez calculada $\widehat{\Omega}_c$, se comprueba su finitud y se aplican los diagnósticos de ese apartado, en el orden indicado y antes de normalizar.
     - **Evaluabilidad y degeneraciones:** en cada ventana activa $(m,b,c)$, antes de normalizar, se comprueba la finitud de los datos y de $\widehat{\Omega}_c$, definida a partir de diferencias respecto al promedio entre modelos por celda. Si no hay observaciones válidas suficientes para estimar de forma fiable las estadísticas requeridas en esa ventana o si los datos o la matriz no son finitos, se registra `statistics_not_evaluable`, $\text{ESS}_{\text{diff}}=\texttt{null}$ y `stat_fallback=true`. La Investigación 4 (§§3.2 y 6.2–6.3) define el número de puntos de la ventana, pero no un criterio operativo de suficiencia de observaciones válidas para este cálculo. Ese criterio queda pendiente de especificación; no se fija un mínimo ni se presupone un umbral validado. Si todas las discrepancias observadas son exactamente cero se registra `zero_discrepancy_consensus`; $\text{ESS}_{\text{diff}}=0$ es solo una convención heredada, no una medida de dimensión. Si no son exactamente cero pero $\max_k\widehat{\Omega}_{kk,c}\le\sigma_{\text{deg}}^2$, se registra `near_zero_discrepancy`, $\text{ESS}_{\text{diff}}=\texttt{null}$ y `stat_fallback=true`: es cercanía dentro de tolerancia, no identidad. En otro caso, si $\min_k\widehat{\Omega}_{kk,c}\le\sigma_{\text{deg}}^2$, se registra `degenerate_marginal_variance`, $\text{ESS}_{\text{diff}}=\texttt{null}$ y `stat_fallback=true`; una diagonal degenerada no demuestra consenso global. La comparación usa el umbral heredado para el segundo momento de cada discrepancia, en sus mismas unidades, sin fijar un valor universal; su escala, precisión y calibración siguen pendientes. En todos estos estados se fuerza $\alpha_{\text{red},c}=0$. Si ninguna de estas guardas detiene la etapa estructural, se sigue el apartado «Matrices y QP».
     - **Matrices y QP:** tras superar esas guardas, se regulariza $\widehat{\Omega}_c$ según Inv. 4 §3.2 y se verifica que $\widehat{\Omega}_{\text{reg},c}$ sea finita y tenga diagonales estrictamente positivas antes de normalizar. Con las diagonales válidas se forman $R_{\text{diff},c}$ desde la matriz sin regularizar para ESS y $R_{\text{reg},c}$ desde la regularizada para el QP (usar productos de raíces para los denominadores; exigir que sean finitos y positivos). Si una regularización o normalización resulta inválida, registrar `invalid_correlation_input`. Inv. 4 §§6.2–6.4 documenta `max_cov_cond` como límite de condición y reporta $\kappa(\widehat{\Omega}_{\text{reg},c})$; su Mod. 1B formula el QP con $R_{\text{reg},c}$, sin indicar un segundo límite para esa matriz. H2 conserva el nombre `max_cov_cond` como **especialización operativa**: el umbral de H2 se aplica exclusivamente a $\kappa_2(R_{\text{reg},c})$ antes de resolver el QP; exigir matriz finita, simétrica y definida positiva, y registrar `r_reg_condition_failed` si falla esta guarda. El umbral de H2 debe calibrarse para $R_{\text{reg},c}$, independientemente de cualquier calibración para $\widehat{\Omega}_{\text{reg},c}$ en Inv. 4. La calibración de H2 sigue pendiente; compartir la clave no transfiere un valor ni su validación. No se impone un segundo límite a $\kappa_2(\widehat{\Omega}_{\text{reg},c})$: las escalas marginales pueden descondicionarla sin degradar la matriz normalizada del QP. Se conserva el objetivo del QP de Inv. 4 Mod. 1B cuando se usa la misma matriz y los mismos parámetros, pero no se garantiza el mismo conjunto de ventanas admitidas ni el mismo fallback: el límite actúa sobre matrices distintas. Si no se obtiene un ESS finito y válido, registrar `invalid_ess`. Si el ESS alcanza el umbral alto se omite el QP; en otro caso, resolverlo y exigir convergencia, pesos finitos y cumplimiento del simplex acotado, o registrar `qp_failed`. El objetivo del QP, cuando se resuelve, es:
     $$\mathbf{w}_c^{\text{struct}}(m,b) = \arg\min_{\mathbf{w}\in\Delta_{K,w_{\min}}} \Big[\mathbf{w}^T \widehat{\mathbf{R}}_{\text{reg},c}(m,b)\,\mathbf{w} + \gamma_{\text{prior}}\|\mathbf{w} - \boldsymbol{\pi}(b)\|_2^2\Big]$$
     - **Definición operacional explícita de $\alpha_{\text{red},c}(m,b)$:**
       - *Entradas utilizadas:* estado de las guardas locales y del QP, indicador `zero_discrepancy_consensus`, $\text{ESS}_{\text{diff},c}(m,b)$ y dos umbrales calibrables $1\le\tau_{\text{ess}}^{\text{low}}<\tau_{\text{ess}}^{\text{high}}\le K-1$ (**pendientes de calibración experimental**). El QP omitido por ESS alto, una vez satisfechas las guardas previas, se registra como omitido y no se considera fallido. Solo se habilita el cálculo del coeficiente si pasaron las guardas locales, el ESS es finito y válido y está por debajo del umbral alto, y el QP convergió con pesos finitos y admisibles.
       - *Dominio, límites y regla de cálculo:* $\alpha_{\text{red},c}(m,b) \in [0, 1]$ (adimensional):
         $$\alpha_{\text{red},c}(m,b) = \begin{cases} \operatorname{clip}\!\left(\dfrac{\tau_{\text{ess}}^{\text{high}} - \text{ESS}_{\text{diff},c}(m,b)}{\tau_{\text{ess}}^{\text{high}} - \tau_{\text{ess}}^{\text{low}}},\ 0,\ 1\right), & \text{si se habilita el cálculo según la regla anterior} \\ 0, & \text{en cualquier otro caso} \end{cases}$$
       - *Comportamiento ante dimensión efectiva alta:* Cuando $\text{ESS}_{\text{diff},c}(m,b)\ge\tau_{\text{ess}}^{\text{high}}$, la regla fija $\alpha_{\text{red},c}(m,b)=0$. El valor describe el espectro del desacuerdo observado; no prueba ausencia de clones, independencia de errores ni calidad. La utilidad del descuento requiere evaluación independiente.
       - *Diagnósticos degenerados:* En `zero_discrepancy_consensus` la coincidencia es exacta solo en las celdas evaluables, sin certificar verdad. En `near_zero_discrepancy` las discrepancias son pequeñas según el umbral, sin declarar igualdad. En `degenerate_marginal_variance` al menos una diagonal es insuficiente mientras la matriz no es globalmente cercana a cero. En `statistics_not_evaluable` no se asigna una conclusión de consenso. En todos ellos $\alpha_{\text{red},c}=0$ como fallback conservador; registrar cada causa por separado.
       - *Registro y fallback local:* `low_mix_energy`, `invalid_correlation_input`, `r_reg_condition_failed` e `invalid_ess` son fallos estadísticos; `qp_failed` es fallo de optimización (fallo del solucionador, no convergencia o pesos inválidos). Cada uno activa `stat_fallback=true` y `stat_fallback_to_prior`. Mantener aparte el consenso de discrepancia nula (`zero_discrepancy_consensus`) y los demás diagnósticos y convenciones de H6-08. Registrar `ess_at_or_above_high` como desactivación por alta diversidad efectiva sin fallo y con QP omitido. Si una guarda previa falla, conservar ese motivo aunque el QP no llegue a ejecutarse. En cada ventana y banda, todo camino no habilitado fija $\alpha_{\text{red},c}=0$ y asigna directamente $\boldsymbol{\pi}_c^{\text{eff}}=\boldsymbol{\pi}$; no evaluar el cociente con ESS ausente o inválido, ni reutilizar un descuento o vector estructural anterior o inválido. Esto afecta al prior local antes del suavizado, cuyo estado sigue la regla de CR6-01. En los fallos, conservar un ESS solo si ya se obtuvo válidamente; en caso contrario registrar `null`.
     - El *prior* estructural efectivo se define como mezcla convexa acotada:
       $$\boldsymbol{\pi}_c^{\text{eff}}(m,b) = \big(1 - \alpha_{\text{red},c}(m,b)\big)\,\boldsymbol{\pi}(b) + \alpha_{\text{red},c}(m,b)\,\mathbf{w}_c^{\text{struct}}(m,b) \in \Delta_{K,w_{\min}}$$
       *(Garantía del prior:* el simplex con piso positivo requiere $K w_{\min}\le 1$ porque los pesos suman uno. Si el prior base y el vector estructural válido pertenecen a ese simplex, su mezcla convexa preserva el piso; el retorno directo al prior también lo preserva. La garantía corresponde a esos vectores, no a los pesos después del softmax; no se añade un suavizador del prior entre macroventanas).*
  2. **Etapa 2 — Modulación contextual por régimen del Mix (Inv. 3 Var. 1):**
     Para cada frame $t \in m$ y subbanda $b$, el *prior* $\pi_k(b)$ de Inv. 3 es sustituido únicamente por $\pi_{k,c}^{\text{eff}}(m,b)$ (que proviene exclusivamente de la geometría de correlación entre modelos en la macro-ventana, **nunca** de un puntaje circular de acuerdo con la mediana ni de una atribución Bayesiana):
     $$\tilde{w}_{k,c}(t,b) = \frac{\pi_{k,c}^{\text{eff}}(m,b) \cdot \exp\big(\beta\,\tilde{S}_{k,c}(t,b)\big)}{\sum_{j=1}^K \pi_{j,c}^{\text{eff}}(m,b) \cdot \exp\big(\beta\,\tilde{S}_{j,c}(t,b)\big)}$$
     aplicando después el suavizado espacio-temporal $(h_f, \lambda_t)$ de Inv. 3 Sec. 3.3 y la interpolación convexa a bins $f$. Para pesos y puntajes válidos y finitos, el softmax de H2 con prior positivo da pesos estrictamente positivos en aritmética exacta, pero puede bajar de $w_{\min}$: si un modelo parte justo del piso y su exponencial es menor que el de los demás, el denominador ponderado supera su exponencial y su peso disminuye. El suavizado y la interpolación convexos preservan el simplex y una cota común ya satisfecha por sus entradas y estados; no reimponen el piso del prior. La normalización a suma uno tampoco lo impone. No se añade una proyección ni otro piso de salida.
  3. **Etapa 3 — Operador físico de audio (Inv. 5):**
     Se evalúa $\widehat{S}_c$ en `soft_mask_proj` (con compuerta $E_{\text{floor}}$) o `complex_stft`, preservando fase/marco común de referencia respecto a $X_c$.
- **Reducciones instantáneas y equivalencia de salida:**
  - **Inv. 3 (Variante 1):** $\alpha_{\text{red},c}(m,b)=0$ recupera el peso instantáneo de referencia con los mismos descriptores y parámetros contextuales. El operador común de Inv. 3 §3.3 (filtro de bandas, EMA según modo configurado e interpolación) se aplica una sola vez y no se reinicia al entrar o salir de un fallback. La EMA causal conserva el estado anterior; la bidireccional también depende del soporte futuro de la pasada inversa. El suavizado es el del operador contextual configurado, sin una etapa adicional entre macroventanas.
  - **Inv. 4 Mod. 1B:** con $\beta=0$ y $\alpha_{\text{red},c}=1$, el peso instantáneo es el estructural. Para $0<\alpha_{\text{red},c}<1$ y $\beta=0$, el peso instantáneo es la mezcla convexa de ambos priors; no se identifica automáticamente con Inv. 4.
  - **Inv. 1:** con $\alpha_{\text{red},c}=0$ y $\beta=0$, el peso instantáneo es $\boldsymbol{\pi}(b)$. Frente a una referencia sin suavizado, una condición suficiente es filtro de bandas identidad y un estado temporal igual a ese prior en cada banda (o EMA identidad, $\lambda_t=0$), además de la misma proyección a bins.
  - **Criterio común de igualdad:** comparar el mismo dominio, entradas, operador de mezcla, compuertas y síntesis. Para demostrar igualdad mediante reducción de los pesos, exigir la misma secuencia instantánea en todo el soporte efectivo de filtro e interpolación (incluidas bandas vecinas) y del suavizador temporal, y los mismos estados iniciales y condiciones de borde para cada pasada, filtros, orden, normalización e interpolación. Para comparar con una referencia que no aplica alguno de estos operadores, demostrar que ese operador deja invariantes los pesos correspondientes. En un tramo local deben coincidir también los estados que llegan desde fuera del tramo. Una sola macroventana con el prior restaurado no demuestra igualdad de salida.

#### Arquitectura H3 — Selección de Subconjunto Competente + Agregación Suave (`h3_des_bounded_aggregation`)
- **Combinación de familias:** Inv. 3 Variante 2 (DES por afinidad y consistencia respecto al Mix) $\rightarrow$ Inv. 1 (media ponderada) o variante acotada de Inv. 2 (Huber IRLS suave sobre $\mathcal{C}_c$).
- **Requisitos mínimos y salvaguarda anti-doble-supresión:**
  - Prohibido usar Tukey *biweight*, mediana dura o `log_ratio_geom` en Etapa 2 tras DES (regla anti-AP-1).
  - La selección $\mathcal{C}_c(t,b)$ en Etapa 1 se apoya en $S_{k,c}^{\text{tot}}(t,b)$ (descriptores del Mix + $e^{\text{proj}}, e^{\text{quad}}$ + $e^{\text{sil}}/e^{\text{decay}}$), **nunca** en distancia al promedio ni a la mediana.
- **Formulación matemática y especificación precisa de Huber en H3:**
  1. **Etapa 1 (Inv. 3 DES):** Se determina el subconjunto competente $\mathcal{C}_c(t,b) = \{k : S_{k,c}^{\text{tot}}(t,b) \ge S_{\max,c}(t,b) - \Delta_{\text{comp}}\}$ con cardinalidad $M_c(t,b) = |\mathcal{C}_c(t,b)| \ge 1$ y pesos contextuales normalizados de DES $\tilde{w}_{k,c}^{\text{des}}(t,b) > 0$ ($\sum_{k\in\mathcal{C}_c} \tilde{w}_{k,c}^{\text{des}}(t,b) = 1$, y $\tilde{w}_{k,c}^{\text{des}} = 0$ fuera de $\mathcal{C}_c$).
     - **Transición y soporte final:** sobre el vector instantáneo completo (ceros fuera del conjunto) se aplica el operador de Inv. 3 §3.3, Variante 1: filtro de bandas, EMA configurada continua entre tramas e interpolación convexa a bins. Sea $v_{k,c}(t,f)$ el resultado y $b(f)$ la banda del bin en la partición configurada (intervalos cerrados a izquierda y abiertos a derecha, con extremo final incluido). Proyectar sobre el conjunto actual $\mathcal C_c(t,b(f))$: poner a cero los pesos externos y dividir los internos por su suma si es positiva. Si la masa interna es cero, usar el vector DES instantáneo de $b(f)$. Denotar por $p_{k,c}(t,f)$ este vector normalizado y por $\mathcal A_c(t,f)=\{k:p_{k,c}>0\}$ su soporte efectivo. No realimentar la proyección al suavizador. Salir del conjunto implica peso de salida cero inmediatamente; al entrar o volver, el modelo usa el valor suavizado que le corresponda y participa solo si su peso final es positivo. La máscara de elegibilidad puede producir un salto aun con suavizado; no se aplica una segunda histéresis.
  2. **Etapa 2 condicionada por la cardinalidad efectiva $|\mathcal A_c(t,f)|$ (usar el mismo soporte y pesos en ambas rutas):**
     - **Caso A ($|\mathcal A_c|\le2$ o modo `"linear_within_des"`):** devolver $\sum_{k\in\mathcal A_c}p_{k,c}(t,f)y_{k,c}(t,f)$. La restricción posterior al suavizado es específica de H3 y puede diferir de Inv. 3 Var. 2.
     - **Caso B ($|\mathcal A_c(t,f)| \ge 3$ y modo `"huber_within_des"`, solo en `soft_mask_proj`, `soft_mask_mag` o `complex_stft`):**
       - **Inicialización:** `des_weighted_mean` usa exactamente la media de Caso A, con idéntico orden de suma. La alternativa `subset_median_inv2` usa la mediana de $\mathcal A_c$ (geométrica en complejo), solo para la ablación E3. En ambos modos se mantienen fijos durante IRLS los pesos base $p_{k,c}$, el soporte efectivo y la escala de ese bin.
       - *Función objetivo ponderada de Huber:* Para $y_{k,c}(t,f) \in [0,1]$ (Vía B) o $\in \mathbb{C}$ (`complex_stft`), se minimiza:
         $$J_H^{\text{des}}(\theta) = \sum_{k \in \mathcal A_c(t,f)} p_{k,c}(t,f)\,\rho_H\!\left(\frac{\|y_{k,c}(t,f) - \theta\|}{\hat{\sigma}_c(t,f)}\right), \qquad \rho_H(u) = \begin{cases} \tfrac{1}{2}u^2, & |u| \le \delta \\ \delta\big(|u| - \tfrac{1}{2}\delta\big), & |u| > \delta \end{cases}$$
         con umbral $\delta > 0$, norma $|\cdot|$ en Vía B o euclídea compleja $\|\cdot\|_2$ en `complex_stft`, y pesos IRLS estrictamente positivos (no redescendentes):
         $$u_{k,c}^{(r)} = \frac{\|y_{k,c} - \theta_c^{(r)}\|}{\hat{\sigma}_c}, \qquad w_{k,c}^{(H)}(u_{k,c}^{(r)}) = \min\!\left(1,\ \frac{\delta}{\max(u_{k,c}^{(r)},\ \text{den\_eps})}\right), \qquad \theta_c^{(r+1)} = \frac{\sum_{k\in\mathcal A_c}p_{k,c}(t,f) w_{k,c}^{(H)}(u_{k,c}^{(r)})\,y_{k,c}}{\sum_{k\in\mathcal A_c}p_{k,c}(t,f) w_{k,c}^{(H)}(u_{k,c}^{(r)})}$$
       - *Escala robusta y protección ante degeneración (heredadas de Inv. 2 Sec. 6.3A–B):* Para impedir que un único pico atípico dentro de $\mathcal A_c$ infle la escala o que $\text{MAD}=0$ colapse el denominador (frecuente con $|\mathcal A_c|=3$), la escala local se calcula mediante MAD respecto a la mediana de $\mathcal A_c$ ($\theta_c^{\text{med},\mathcal{A}}$; mediana geométrica en `complex_stft`) y se protege con piso estricto $\sigma_{\min,c} > 0$:
         $$\hat{\sigma}_{0,c} = 1.4826 \cdot \operatorname{median}_{k \in \mathcal A_c(t,f)} \big\|y_{k,c}(t,f) - \theta_c^{\text{med},\mathcal{A}}\big\|, \qquad \hat{\sigma}_c(t,f) = \max\big(\hat{\sigma}_{0,c},\ \sigma_{\min,c}\big)$$
         donde en `complex_stft` se usa el piso relativo de Inv. 2 $\sigma_{\min,c} = \alpha_{\min}\cdot\max(\operatorname{median}_{k\in\mathcal A_c}\|Z_{k,c}\|_2,\ \varepsilon_{\text{amp}})$. En cada iteración se comprueba además que el denominador $W_{\text{sum},c}^{(r)} = \sum_{k\in\mathcal A_c}p_{k,c}(t,f) w_{k,c}^{(H)} > \text{den\_eps}$ y la finitud de $\theta_c^{(r+1)}$.
       - *Criterio de comparación con la inicialización y fallback determinista:*
         1. Antes de dividir, exigir denominador finito y mayor que `den_eps`. Ante fallo, iterado no finito u objetivo no finito, abortar y retener $\theta_c^{(0)}$; registrar `irls_invalid_candidate` y `h3_huber_fallback_to_init`, más `irls_fallback_zero_weight` si el denominador finito no supera `den_eps`. Si el fallo ocurre al agotar `max_iters`, registrar también `irls_non_converged`.
         2. Un paso válido con $\|\theta_c^{(r)}-\theta_c^{(r-1)}\|<\texttt{conv_tol}$ termina por convergencia del iterado; si el último paso válido no cumple la tolerancia al agotar `max_iters`, registrar `irls_non_converged`. En ambos casos comparar el candidato final (acotado a $[0,1]$ en Vía B) con la inicialización mediante el mismo objetivo finito y la escala fija. Aceptar el candidato solo si $J_H^{\text{des}}(\tilde\theta_c)<J_H^{\text{des}}(\theta_c^{(0)})$. En igualdad exacta de los objetivos calculados, retener la inicialización y registrar `irls_objective_tie`; si el objetivo aumenta, retenerla y registrar `irls_objective_worse`. Ambos incrementan `h3_huber_fallback_to_init`. Un empate no demuestra igualdad de estimaciones, existencia de una meseta ni convergencia; una meseta puede contener puntos distintos con el mismo mínimo. Una mejora tras agotar las iteraciones tampoco certifica convergencia. Con `des_weighted_mean` el retorno a la inicialización reproduce Caso A en ese bin; con la mediana alternativa no hay tal identidad.
  - *Ventaja teórica exploratoria frente a Inv. 2 puro:* evitar que modelos incompetentes para la región entren a la votación robusta; *riesgo pendiente:* doble filtro si DES excluye erróneamente un modelo minoritario y Huber atenúa otro.

---

## 4. Etapa 4 — Análisis de riesgos específicos de los consensos híbridos

1. **Riesgo de doble o triple castigo a detalles musicales minoritarios (riesgo crítico en SDV-SDI):**
   - *Mecanismo:* Un detalle frágil (respiración, consonante suave, cola larga de reverberación) que aparece en $1$ de $K$ modelos puede ser primero sub-ponderado por un indicador imperfecto en Etapa 1 (p. ej. falso negativo de $a_{\text{voc}}$ en Inv. 3) y nuevamente atenuado en Etapa 2 por Huber (Inv. 2) o por un operador multiplicativo de Inv. 5.
   - *Mitigación conceptual:* Limitar las etapas algorítmicas a **como máximo 2** más 1 dominio de representación; prohibir las combinaciones acumulativas listadas en el Anti-patrón AP-1; aplicar cada piso únicamente al vector para el que se define (en H2, véase §3.2) y evaluar obligatoriamente pasajes minoritarios en escucha A/B contra Inv. 1. En DES, la elegibilidad por puntaje y el soporte final no garantizan un piso para todos los modelos: fuera del subconjunto instantáneo se asigna peso cero antes del suavizado. Tras el suavizado temporal y la renormalización de Inv. 3 Var. 2, un modelo excluido puede conservar temporalmente peso del estado anterior. En H3, la proyección posterior sobre el subconjunto actual ya definida en §3.2 pone ese peso final a cero. Un prior menor puede dejar un modelo fuera del margen incluso con descriptores iguales, sin demostrar incompatibilidad física con el Mix. Ni elegibilidad ni peso positivo garantizan conservar el detalle musical.
2. **Propagación de errores y desajuste entre escalas temporales de etapas:**
   - *Mecanismo:* En H2, $\mathbf{w}_c^{\text{struct}}(m,b)$ cambia a escala de macro-ventanas mientras $\tilde{S}_{k,c}(t,b)$ varía por trama; si hay un cambio brusco de $\boldsymbol{\pi}_c^{\text{eff}}$ en la frontera de $m$, modula la salida de Inv. 3. En H3, variar bruscamente $|\mathcal A_c(t,f)|$ de $2$ a $3$ podría activar o desactivar IRLS generando cambios súbitos de textura espectral.
   - *Mitigación conceptual:* H2 conserva el suavizado contextual configurado al cruzar macroventanas, sin etapa adicional de suavizado del prior. H3 suaviza el vector DES antes de restringirlo al conjunto actual; conserva el riesgo de saltos de soporte y de modo de agregación.
3. **Explosión paramétrica y sobreajuste (*Forecast Combination Puzzle* compuesto):**
   - *Mecanismo:* Mientras Inv. 1 tiene $0$ o $K-1$ parámetros estáticos, una composición H2 o H3 combina parámetros de covarianza ($\delta_{\text{lw}}, \gamma_{\text{prior}}, w_{\min}, T_{\text{win\_sec}}$), parámetros contextuales ($\beta, \lambda_t, \tau_{\text{proj}}, \tau_{\text{flux}}, E_{\text{floor}}$) y parámetros físicos de STFT/cruces. Calibrarlos sin disciplina puede ajustar el híbrido a canciones de prueba perdiendo generalización (Clemen, 1989; Timmermann, 2006).
   - *Mitigación conceptual:* Protocolo estricto de ablación (Sección 5.3) donde cada parámetro extra debe justificar su contribución audible frente a la versión sin esa etapa.
4. **Inconsistencia STFT acumulada y coloración en frecuencias de cruce (H1):**
   - *Mecanismo:* Combinar dos o más bancos STFT (o una rama temporal con bancos STFT) junto con pesos adaptativos locales puede acumular error de proyección $\delta_{\text{STFT}}(c)$ y generar irregularidades de fase, retardo diferencial o ganancia en las zonas de transición entre bancos de distinta resolución tiempo-frecuencia.
   - *Mitigación conceptual:* Verificación obligatoria de suma unitaria/reconstrucción exacta de los filtros de cruce en señal sin modificar (`istft_unmodified_roundtrip_check == true` y retardo diferencial nulo entre bancos) y medición diagnóstica de $\delta_{\text{STFT}}(c)$ por banco y total.
5. **Pérdida de interpretabilidad diagnóstica ("efecto caja negra"):**
   - *Mecanismo:* Al encadenar decisiones estadísticas, contextuales y multi-resolución resulta difícil identificar qué etapa provocó un *bleed* residual o una pérdida de *fullness*.
   - *Mitigación conceptual:* Registro trazable por etapa en `report.json` (pesos intermedios $\mathbf{w}^{\text{struct}}$, conjunto $\mathcal{C}_c$, pesos finales $\mathbf{w}^{\text{hyb}}$ y contadores de activación/fallback individuales).
6. **Complejidad computacional y memoria:**
   - Asintóticamente, H1 multiplica el coste STFT por el número de bancos $R$; H2 suma el cálculo de $\widehat{\mathbf{\Omega}}_c$ ($O(K^2\cdot|m|\cdot|b|)$) más QP ($O(K^3)$) por macro-ventana y el suavizado 2D por trama; H3 suma DES más IRLS iterativo. El impacto real en tiempo de ejecución depende de implementación futura y no debe afirmarse sin mediciones.

---

## 5. Etapa 5 — Criterios de evaluación y protocolo obligatorio de ablación

### 5.1 Principio de comparación: ablación obligatoria frente a familias simples
En **Investigación 6**, comparar un híbrido únicamente contra modelos individuales resulta **metodológicamente insuficiente** porque no permite distinguir si el resultado procede de la hibridación o de una sola de sus etapas. Todo experimento futuro debe incluir:
1. Los **modelos individuales** acreditados.
2. Las **líneas base simples cerradas** correspondientes a cada componente aislado (Inv. 1 media aritmética/banda, Inv. 2 Huber, Inv. 3 puro, Inv. 4 Mod. 1B puro, Inv. 5 dominio simple).
3. El **diseño híbrido completo**.

### 5.2 Métricas objetivas específicas de hibridación (diagnósticas, no concluyentes)
Además de heredar $\delta_{\text{STFT}}(c)$ (`float | null`, `below_norm_floor`), $\bar{\rho}_{\text{cancel}}$ (`float | null`, `silent_bin` / `all_bins_silent`), $\text{ESS}_{\text{diff}}$ y análisis de residuo $R_c = Mix_c - (SDV_c + SDI_c)$ de Inv. 4 e Inv. 5:
- **Contribución diferencial entre etapas ($\Delta w_{\text{stage}}$):**
  - Distancia media $L_2$ entre el *prior* base $\boldsymbol{\pi}(b)$ y la salida de Etapa 1 ($\|\mathbf{w}^{(1)} - \boldsymbol{\pi}\|_2$), y entre Etapa 1 y los pesos finales híbridos ($\|\mathbf{w}^{\text{hyb}} - \mathbf{w}^{(1)}\|_2$). Este indicador describe pesos y no mide el efecto sobre la salida. Para una combinación lineal sobre los mismos componentes $Y_k$, $\Delta Y=\sum_k \Delta w_k Y_k$; con ambos vectores normalizados puede escribirse $\Delta Y=\sum_k \Delta w_k(Y_k-Y_0)$ para cualquier referencia común $Y_0$. Su magnitud depende del contraste, energía y fase de los componentes. Una media global pequeña también puede ocultar un cambio concentrado en pocos bins o tramas. En rutas con transformaciones adicionales debe compararse la salida tras aplicarlas.
- **Evidencia de efecto de etapa:** comparar el sistema completo con la misma ruta sin esa etapa, manteniendo entradas, dominio, soporte de evaluación, parámetros restantes, estados iniciales, tratamiento de bordes y síntesis; conservar los cambios de estado que sean consecuencia de la propia ablación. Usar contrastes pareados por rama y canal, diferencia de la señal final y su energía global y por región, y examinar pasajes minoritarios, ataques y colas. Para sostener una afirmación perceptual hace falta escucha controlada; para afirmar identidad exacta, una demostración bajo condiciones explícitas o igualdad comprobada para las entradas evaluadas. Para afirmar un efecto despreciable, definir previamente alcance y criterios pertinentes; no se fija aquí ningún umbral. Una distancia pequeña entre pesos por sí sola no justifica suprimir la etapa.
- **Tasa de desacuerdo y atenuación diferencial sobre minorías:** Porcentaje de tramas/bandas en colas de decaimiento y transitorios donde el híbrido diverge respecto a Inv. 1 más que sus etapas individuales (alerta temprana de doble supresión).
- **Tasa de activación de fallbacks por etapa:** Frecuencia de desactivación local o retorno de una etapa, sin inferir igualdad de salida (p. ej. $\alpha_{\text{red}} = 0$ por alta diversidad, `zero_discrepancy_consensus`, `near_zero_discrepancy`, `degenerate_marginal_variance` o `statistics_not_evaluable` / `stat_fallback` en H2, o $|\mathcal A_c| \le 2$ / fallback a $\theta^{(0)}$ en H3).

### 5.3 Criterios de evaluación auditiva y experimentos por ablación (E1–E3)
La evaluación auditiva sigue siendo **prioritaria y eliminatoria** (naturalidad vocal, reverberación y aire en SDV; limpieza vocal sin *hollowing* en SDI; integridad de transitorios; coherencia estéreo L/R sin *stereo jitter* ni coloración en frecuencias de cruce):

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6918b40d6de7e43267fa079be879cf77e7ff1ff89fafd0dace6b4aadd8099c0d -->

1. **Experimento E1 (Ablación de H1 — Multi-resolución $\times$ Ponderación):** Respetar §2.2: la variante interna `waveform` corresponde solo a H1a; H1b usa bancos STFT.

   <!-- /coderabbit-ai-generated:v1 -->
   <!-- coderabbit-ai-generated:v1 -->

   <!-- coderabbit-ai-generated-section:v1:ec0dddbd9ec3ab72310ffaaa310017c6ef1028efe79cc6a977bac3b9a117f26d -->

   Comparar sobre un conjunto mixto ($K \ge 2$: p. ej. HTDemucs + BS/Mel-Band RoFormer) en escucha ciega: Inv. 1 en STFT única vs. Inv. 3 en STFT única vs. Inv. 5 `multi_res_subband` con pesos uniformes vs. **H1a** (`multi_res_subband` con bancos STFT: ventana larga para bajas/armónicos y ventana corta para altas/transitorios; solo en H1a puede usarse una rama temporal interna `waveform` para altas/transitorios, bajo las condiciones de síntesis de §3.2; pesos estáticos por banda) vs. **H1b** (`multi_res_subband` solo con bancos STFT, con ventana larga para bajas/armónicos y ventana corta para altas/transitorios; pesos adaptativos por régimen, sin rama `waveform`). Verificar si la separación tiempo-frecuencia aporta mejora audible real en graves armónicos y ataques sin generar coloración en las zonas de cruce.

   <!-- /coderabbit-ai-generated:v1 -->
2. **Experimento E2 (Ablación de H2 — Anti-Redundancia + Enrutamiento Contextual):**
   Evaluar dos regímenes de entradas con $K=4$: (a) **conjunto desbalanceado** ($3$ variantes espectrales altamente correlacionadas + $1$ modelo diverso) y (b) **conjunto equilibrado** ($4$ familias distintas). Comparar Inv. 1 vs. Inv. 3 solo vs. Inv. 4 Mod. 1B solo vs. **H2**. Permite verificar si H2 supera a Inv. 3 en el escenario (a) y si iguala o empeora respecto a Inv. 3/Inv. 1 en el escenario (b) por error de estimación.
3. **Experimento E3 (Ablación de H3 y comprobación de riesgo de anti-patrón):**
   Comparar Inv. 1 vs. Inv. 2 (Huber) vs. Inv. 3 DES vs. **H3** (`des_bounded_aggregation`), incluyendo un control negativo de anti-patrón tipo AP-1, evaluando explícitamente consonantes suaves, respiraciones y colas de reverberación vocal en SDV.

---

## 6. Etapa 6 — Especificación técnica conceptual (Sin implementación)

### 6.1 Contrato heredado y precondiciones
**Entrada de archivos.** Se conservan los controles de integridad, formato y codificación de los archivos, la frecuencia de muestreo idéntica a la del Mix, el estéreo real de dos canales independientes L/R, la longitud exacta $N$ exigida por el contrato, la finitud de las muestras (sin `NaN` ni `Inf`), la trazabilidad mediante `source_mix_sha256` y la homogeneidad de `target_scope` por rama. Las referencias de este documento a entradas o modelos acreditados aluden al cumplimiento de este contrato de entrada (§6.1).

No se exige certificación externa de alineación temporal o polaridad, ni manifiestos o archivos de evidencia adicionales para acreditarlas. La NCC, los desplazamientos declarados y la polaridad no son condiciones de bloqueo. `declared_offset_samples`, `declared_trim_samples` y `known_residual_lag_samples` no son requisitos de certificación; su ausencia o valor no bloquea la ejecución. La NCC, si se reporta, es un indicio auxiliar y no prueba alineación, desalineación ni polaridad. La admisión de los archivos no garantiza la corrección del resultado: las diferencias temporales y de polaridad pueden afectar la combinación. No se introducen mecanismos obligatorios de detección ni se aplican desplazamientos de archivos, inversiones de polaridad, correcciones de fase, ajustes de ganancia, normalización ni remuestreo automáticos.

**Integridad interna de H1.** Se mantienen las condiciones de síntesis de §3.2: NOLA con cobertura completa, comprobación de ida y vuelta (*roundtrip*) con la señal sin modificar y ausencia o compensación exacta del retardo diferencial de grupo entre bancos del análisis y la síntesis. Estas comprobaciones se refieren a los bancos internos y no certifican ni corrigen la alineación de los archivos de entrada.

### 6.2 Esquema declarativo configurable y reglas de seguridad deterministas (por rama independiente)
*(Nota de fase documental: ningún parámetro numérico debe fijarse como valor calibrado definitivo hasta la ejecución del laboratorio E1–E3).*

- `hybrid_topology` (declarada independientemente para `branch_sdv` y para `branch_sdi`): `"none_single_family"` (desactivado por defecto hasta justificación) | `"h1_domain_subband_adaptive"` | `"h2_antiredundancy_prior_gating"` | `"h3_des_bounded_aggregation"`. *(La especialización asimétrica a nivel de sistema `branch_sdv` $\neq$ `branch_sdi` resulta de elegir topologías o familias distintas en cada rama, sin añadir un quinto valor al enumerado).*
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ff299468de133e68b75c73bd31ee1c4f7559f64fe770550a6b6f634bd8307ed8 -->

- `stage_domain` declara el dominio exterior por rama. Para H1–H3 sus valores admisibles y los dominios internos se determinan exclusivamente por §2.2. Una rama temporal de H1a se declara dentro del banco; no se selecciona como `stage_domain`. Para `none_single_family` aplica el contrato de la ruta simple correspondiente.

<!-- /coderabbit-ai-generated:v1 -->
- `stage_structural` (Inv. 4 Mod. 1B, solo en H2): parámetros heredados de Inv. 4 (`shrinkage_mode`, `min_variance_floor`, `min_model_weight`, `prior_shrinkage_gamma`, `deg_variance_tol`, `analysis_window`). H2 reutiliza únicamente la clave `max_cov_cond` para su propio umbral de condición de $R_{\text{reg},c}$; no hereda el valor ni la calibración de Inv. 4. La calibración de H2 es independiente y sigue pendiente según §3.2. Se añaden `redundancy_ess_low` ($\tau_{\text{ess}}^{\text{low}}$) y `redundancy_ess_high` ($\tau_{\text{ess}}^{\text{high}}$, ambos **pendientes de calibración experimental**).
- `stage_contextual` (Inv. 3, en H1b/H2/H3): parámetros heredados de Inv. 3 (`band_scheme`, `beta`, `lambda_t`, `smoothing_mode`, perfiles $\theta_{k,d}(b)$, pesos de penalización $\omega_m$, `mix_energy_floor`, `margin_comp` $\Delta_{\text{comp}}$).
- `stage_aggregator` (en H3): `"linear_within_des"` | `"huber_within_des"` (con `huber_delta`, `min_scale_floor`, `rel_scale_alpha_min` para `complex_stft`, `max_iters`, `conv_tol`, `den_eps`, `h3_huber_init_mode`: `"des_weighted_mean"` [por defecto] | `"subset_median_inv2"` [comparativo en E3]; prohibiendo explícitamente Tukey *biweight* y Wiener posterior).
- `complexity_and_compatibility_guards`:
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ac1d40f9f9efeb727ac6080c7270f941bc230418ea3b797cbf8814039a223318 -->

  1. Validación estática de topología, etapa y dominios según §2.2, antes de procesar (rechazar combinaciones prohibidas como AP-1 `tukey + wiener`, H2 con $K < 4$, o `waveform` con conmutación abrupta o variación rápida muestra-a-muestra).

<!-- /coderabbit-ai-generated:v1 -->
  2. **Degradación determinista en cascada hacia la alternativa simple:**
     - En H2 aplicar el orden y los motivos de §3.2. Con $\alpha_{\text{red},c}=0$, volver al prior antes del suavizado y conservar el estado del operador contextual. No conmutar localmente a otro motor.
     - En H3 usar la cardinalidad de $\mathcal A_c(t,f)$ y la regla única de aceptación de §3.2: mejora estricta de objetivo para todo candidato final válido, con retorno a la inicialización en cualquier otro caso.
     - En todo cociente respecto a $X_c$ con $|X_c(t,f)|^2 \le E_{\text{floor}}$, aplicar `low_energy_fallback_mode` (`"zero_output"` o `"direct_complex_blend"`), nunca *passthrough* del Mix.
- `stereo_mode`: `"strict_independent_lr"` (invariable).

### 6.3 Trazabilidad obligatoria por etapa (`report.json`)
Por rama (`branch_sdv`, `branch_sdi`) y canal (`L`, `R`):
- `hybrid_topology` efectiva y lista de etapas activas vs. desactivadas/degradadas a ruta simple.
- Verificación de reconstrucción NOLA / *roundtrip* de $X_c$ y retardo diferencial nulo (por cada banco en H1).
- Diagnósticos por etapa: $\text{ESS}_{\text{diff}}$, $\alpha_{\text{red}}$, tasas independientes de `zero_discrepancy_consensus`, `near_zero_discrepancy`, `degenerate_marginal_variance`, `statistics_not_evaluable` y `stat_fallback_to_prior`; ESS numérico `0` solo como convención para coincidencia exacta y `null` cuando no se obtuvo un ESS válido, según §3.2 (Etapa estructural H2); tasas de activación de DES y modos de suavizado (Etapa contextual); iteraciones y contadores `irls_non_converged`, `irls_fallback_zero_weight`, `h3_huber_fallback_to_init` (H3); métricas de audio con estados `null` ($\delta_{\text{STFT}}$, $\bar{\rho}_{\text{cancel}}$, `silent_bin_count`, `low_energy_fallback_bins`).
- Desglosar los motivos locales de H2 de §3.2 por rama, canal, ventana y banda (incluida la desactivación por ESS alto, separada de los fallos). Para H3, conservar la distinción entre conjunto DES, soporte efectivo y pesos base de agregación, y desglosar la terminación por tolerancia, el agotamiento, el candidato inválido y la decisión de objetivo con los motivos de §3.2.
- Índice diferencial $\Delta w_{\text{stage}}$ respecto a la alternativa simple $\boldsymbol{\pi}(b)$ y diagnóstico de residuo $R_c = Mix_c - (SDV_c + SDI_c)$.

---

## 7. Etapa 7 — Síntesis de evidencia vs. hipótesis y auditoría de consistencia

### 7.1 Separación estricta: Publicado vs. Deducción vs. Hipótesis vs. No Determinable aún

| Aspecto técnico | Evidencia publicada en literatura externa | Deducción matemática / arquitectónica directa | Hipótesis exploratoria para SDV-SDI (no probada aún) | Aspecto no determinable sin audio real |
| :--- | :--- | :--- | :--- | :--- |
| **Complejidad híbrida vs. promedio simple** | La literatura reporta casos donde combinaciones simples compiten con métodos calibrados; la evaluación sin fuga es necesaria para estimar su generalización, no para que exista una mejora matemática. | Pesos fijos no tienen error de estimación de pesos, pero la varianza de salida depende de $w^T\Sigma_e w$; añadir etapas estimadas puede aumentar la incertidumbre, sin garantía universal. | H2/H3 podrían aportar ventajas bajo condiciones a comprobar. | Su calidad perceptual y generalización en canciones no evaluadas. |
| **Multi-resolución $\times$ Ponderación (H1)** | Se han estudiado combinaciones de representaciones temporales y espectrales. | El paso de bins es $f_s/N_{\text{fft}}$; la resolución efectiva depende de la ventana. Bancos distintos ofrecen compromisos temporales y frecuenciales diferentes, sin eliminar el límite tiempo-frecuencia. | H1 podría aportar detalle en ciertos regímenes, sujeto a validación. | Coloración o discontinuidades en cruces y ventaja perceptual. |
| **Anti-redundancia $\times$ Gating (H2)** | La regularización puede mejorar el condicionamiento de matrices estimadas. | $\text{ESS}_{\text{diff}}$ describe la dimensionalidad efectiva observable de discrepancias, no identifica clones ni independencia de errores. | H2 podría redistribuir pesos de modo útil en ciertas mezclas y proteger detalles minoritarios; requiere experimentos y escucha. | Presencia de redundancia problemática y utilidad real frente a métodos simples. |
| **DES $\times$ Agregación y riesgo de doble castigo (H3 y AP-1)** | *DES* selecciona subconjuntos competentes en clasificación (Ko et al., 2008; Britto et al., 2014); Huber (1964) acota influencia; Uhlich et al. (2017) combinan *blending* + Wiener en MSS | Encadenar rechazo duro (Tukey/mediana), Wiener por dispersión y log-ratio multiplica atenuaciones locales sobre minorías y no garantiza consistencia STFT | **H3** con Huber suave solo se justifica si hay fallos extremos dentro de $\mathcal{C}_c$; AP-1 destruirá reverberación y consonantes en SDV | Equilibrio real entre rechazo de *bleed* residual en SDI y pérdida de naturalidad/aire en SDV |

### 7.2 Verificación de conformidad con el Plan Maestro

| Regla / Control del Plan Maestro | Cumplimiento en Investigación 6 | Estado |
| :--- | :--- | :--- |
| SDV y SDI derivados del Mix Original (Regla 1) | Cumplido: $SDV_c = Mix_c - \widehat{S}_{inst,c}$ y $SDI_c = Mix_c - \widehat{S}_{voc,c}$ | Conforme |
| Independencia entre consenso vocal e instrumental (Regla 2) | Cumplido: topologías, etapas y parámetros desacoplados por rama (incluyendo especialización asimétrica a nivel de sistema) | Conforme |
| Cardinalidad variable de modelos y stems (Regla 3) | Cumplido: compatibilidad explícita para $K=1$, $K=2$, $K=3$ y $K \ge 4$ | Conforme |
| Sin complementariedad ni suma exacta forzada (Reglas 4–5) | Cumplido: prohibido AP-5; $R_c$ solo como diagnóstico | Conforme |
| Procesamiento estéreo L/R independiente (Regla 6) | Cumplido: `strict_independent_lr` obligatorio en todas las etapas | Conforme |
| Carácter exploratorio sin asumir superioridad (Sec. 4) | Cumplido: criterios de no-hibridación, anti-patrones y protocolo de ablación E1–E3 | Conforme |
| Límites de Sección 10 (documental, sin código, audio ni ganador) | Cumplido: sin código, sin audio, sin tocar motores archivados ni declarar ganador | Conforme |

---

## 8. Etapa 8 — Estado preliminar, limitaciones, cuestiones abiertas y bibliografía

### 8.1 Estado administrativo y experimental actual
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:219e76800e3cc29a81877aace5a33479c396bcf5e34545429c4b420d433b420b -->

- **Estado documental:** **`en investigación`** *(investigación documental y exploratoria de Investigación 6; correcciones **H6-01 a H6-08** aplicadas, **no aprobada documentalmente**, pendiente de auditoría técnica independiente y eventual aprobación del usuario conforme a la Opción C)*.

<!-- /coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e6617ff595e68824f7e7dc1b2593c4c959ccdb8190c6821507d24138b2c65b2a -->

- **Estado experimental y de código:** **`no ejecutado`** / **`no evaluado`** auditivamente / **`no implementado`**. C7: `NOT_EXECUTED`.

<!-- /coderabbit-ai-generated:v1 -->

### 8.2 Limitaciones y cuestiones abiertas
1. **Justificación empírica pendiente mediante ablación:** Ninguna de las tres arquitecturas híbridas exploradas (**H1, H2, H3**) ni su composición asimétrica entre ramas cuenta aún con evidencia auditiva sobre música real que demuestre superioridad frente a las variantes individuales de Inv. 1–5. La adopción o descarte de cada una queda estrictamente sujeta a los Experimentos E1–E3.
2. **Parámetros sin calibrar:** Permanecen abiertos todos los parámetros heredados de Inv. 2–5, los umbrales de activación de redundancia ($\tau_{\text{ess}}^{\text{low}}, \tau_{\text{ess}}^{\text{high}}$), los parámetros de los bancos complementarios en H1 (tamaños de ventana $N_{\text{fft}}^{(r)}$, frecuencias de cruce y alternativa de rama temporal) y la comparación en H3 entre inicialización `des_weighted_mean` frente a `subset_median_inv2`.
3. **Decisión de integración aplazada (Sección 3 del Plan Maestro):** La definición sobre consolidar el sistema futuro en uno, dos o tres motores configurables queda aplazada hasta completar el cierre documental de Investigación 6 y la fase experimental autorizada.

### 8.3 Bibliografía y fuentes consultadas

1. **Bates, J. M., & Granger, C. W. J. (1969).** *The Combination of Forecasts.* Operational Research Quarterly, 20(4), 451–468.
2. **Britto Jr., A. S., Sabourin, R., & Oliveira, L. E. S. (2014).** *Dynamic selection of classifiers — A comprehensive review.* Pattern Recognition, 47(11), 3665–3680.
3. **Cappé, O. (1994).** *Elimination of the musical noise phenomenon with the Ephraim and Malah noise suppressor.* IEEE Transactions on Speech and Audio Processing, 2(2), 345–349.
4. **Clemen, R. T. (1989).** *Combining forecasts: A review and annotated bibliography.* International Journal of Forecasting, 5(4), 559–583. DOI: [10.1016/0169-2070(89)90012-5](https://doi.org/10.1016/0169-2070(89)90012-5).
5. **Défossez, A. (2021).** *Hybrid Spectrogram and Waveform Source Separation.* ISMIR Workshop on Music Demixing (MDX 2021). DOI: [10.48550/arXiv.2111.03600](https://doi.org/10.48550/arXiv.2111.03600).
6. **Driedger, J., Müller, M., & Disch, S. (2014).** *Extending Harmonic-Percussive Separation of Audio Signals.* Proceedings of the 15th International Society for Music Information Retrieval Conference (ISMIR), pp. 611–616.
7. **Ephraim, Y., & Malah, D. (1984).** *Speech enhancement using a minimum mean-square error short-time spectral amplitude estimator.* IEEE Transactions on Acoustics, Speech, and Signal Processing, 32(6), 1109–1121.
8. **FitzGerald, D. (2010).** *Harmonic/Percussive Separation using Median Filtering.* Proceedings of the 13th International Conference on Digital Audio Effects (DAFx-10).
9. **Grais, E. M., Roma, G., Simpson, A. J. R., & Plumbley, M. D. (2016).** *Combining Mask Estimates for Single Channel Audio Source Separation Using Deep Neural Networks.* Interspeech 2016. DOI: [10.21437/Interspeech.2016-216](https://doi.org/10.21437/Interspeech.2016-216).
10. **Huber, P. J. (1964).** *Robust Estimation of a Location Parameter.* The Annals of Mathematical Statistics, 35(1), 73–101.
11. **Jaureguiberry, X., Vincent, E., & Richard, G. (2016).** *Fusion Methods for Speech Enhancement and Audio Source Separation.* IEEE/ACM Transactions on Audio, Speech, and Language Processing, 24(7), 1266–1279. DOI: [10.1109/TASLP.2016.2553441](https://doi.org/10.1109/TASLP.2016.2553441).
12. **Ko, A. H.-R., Sabourin, R., & Britto Jr., A. S. (2008).** *From dynamic classifier selection to dynamic ensemble selection.* Pattern Recognition, 41(5), 1718–1731.
13. **Le Roux, J., Ono, N., & Sagayama, S. (2008).** *Explicit consistency constraints for STFT spectrograms and their application to phase reconstruction.* Proceedings of SAPA@INTERSPEECH 2008.
14. **Le Roux, J., Kameoka, H., Ono, N., & Sagayama, S. (2010).** *Fast signal reconstruction from magnitude STFT spectrogram based on spectrogram consistency.* Proceedings of the 13th International Conference on Digital Audio Effects (DAFx-10).
15. **Ledoit, O., & Wolf, M. (2004).** *A well-conditioned estimator for large-dimensional covariance matrices.* Journal of Multivariate Analysis, 88(2), 365–411.
16. **Luo, Y., & Yu, J. (2023).** *Music Source Separation with Band-Split RNN.* IEEE/ACM Transactions on Audio, Speech, and Language Processing (arXiv:2209.15174).
17. **Nugraha, A. A., Liutkus, A., & Vincent, E. (2016).** *Multichannel Audio Source Separation with Deep Neural Networks.* IEEE/ACM Transactions on Audio, Speech, and Language Processing, 24(10), 1652–1664.
18. **Rouard, S., Massa, F., & Défossez, A. (2023).** *Hybrid Transformers for Music Source Separation.* IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2023). DOI: [10.1109/ICASSP49357.2023.10096956](https://doi.org/10.1109/ICASSP49357.2023.10096956).
19. **Solovyev, R. A., Stempkovskiy, A., & Habruseva, T. (2023).** *Benchmarks and Leaderboards for Sound Demixing Tasks.* DOI: [10.48550/arXiv.2305.07489](https://doi.org/10.48550/arXiv.2305.07489).
20. **Timmermann, A. (2006).** *Forecast Combinations.* En G. Elliott, C. W. J. Granger, & A. Timmermann (Eds.), *Handbook of Economic Forecasting*, Vol. 1, pp. 135–196. Elsevier.
21. **Torcoli, M., Kastner, T., & Herre, J. (2021).** *Objective Measures of Perceptual Audio Quality Reviewed: An Evaluation of Their Application Domain Dependence.* IEEE/ACM Transactions on Audio, Speech, and Language Processing, 29, 1530–1541.
22. **Uhlich, S., Porcu, M., Giron, F., Enenkl, M., Kemp, T., Takahashi, N., & Mitsufuji, Y. (2017).** *Improving Music Source Separation Based on Deep Neural Networks Through Data Augmentation and Network Blending.* IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2017), pp. 261–265.
23. **Wolpert, D. H. (1992).** *Stacked Generalization.* Neural Networks, 5(2), 241–259. DOI: [10.1016/S0893-6080(05)80023-1](https://doi.org/10.1016/S0893-6080(05)80023-1).
24. **Yao, Y., Vehtari, A., Simpson, D., & Gelman, A. (2018).** *Using Stacking to Average Bayesian Predictive Distributions.* Bayesian Analysis, 13(3), 917–1007.
25. **Yu, C.-Y., & Cheuk, K.-W. (2021).** *Danna-Sep: Unite to separate them all.* ISMIR Workshop on Music Demixing (MDX 2021). URL: [https://arxiv.org/abs/2112.03752](https://arxiv.org/abs/2112.03752).

---
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:12b9d86762eeef612f52cc5a1852b8472654fac8411b975e41cc8e6e6f7febb3 -->

*Documento exploratorio de Investigación 6 actualizado tras auditoría técnica (`en investigación`, correcciones H6-01 a H6-08 aplicadas; no aprobada documentalmente, no ejecutado, no evaluado auditivamente, no implementado) conforme al Plan Maestro SDV-SDI.*

<!-- /coderabbit-ai-generated:v1 -->
