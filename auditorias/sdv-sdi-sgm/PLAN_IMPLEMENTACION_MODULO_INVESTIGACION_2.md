<!-- coderabbit-ai-generated:v1 -->

# Plan de implementación — Investigación 2: consensos robustos

**Para Cris y Will.** Base normativa: [Investigación 2 en `f7f2f2a`][norma]. El [índice del mismo commit][indice] registra la aprobación documental tras H9–H14; §8 conserva la nota previa al cierre. La aprobación no acredita implementación, ejecución ni calidad acústica. Base de reutilización: [`consenso_inv1.py` en `184d5b3`][inv1].

## 1. Arquitectura y despacho

El archivo futuro `experimentos/v2_evaluaciones/elis/motor/consenso_inv2.py` tendrá cuatro responsabilidades: **admitir** Mix y observaciones trazables, **despachar** un método por rama, **sintetizar o restar** según el dominio y **exportar** dos WAV con procedencia. No se añade una CLI ni se llama a la finalización histórica v2. La dependencia es unidireccional: Inv. 2 hacia los auxiliares reutilizables de Inv. 1 y DSP base; nunca al revés.

| Método | Dominios habilitables | Cardinalidad y particularidades |
|---|---|---|
| `median` | `mask_stft` y `waveform` | `K≥3`. En onda es la mediana por muestra y canal. |
| `geometric_median` | `complex_stft` | `K≥3`. Weiszfeld regularizado sobre fasores completos. |
| `trimmed_mean` | `mask_stft` | Dos colas enteras no negativas; quedan al menos dos votos. `K≥4` para recorte bilateral simétrico no degenerado. |
| `winsorized_mean` | `mask_stft` | Mismas condiciones de colas y núcleo; la media conserva el denominador `K`. |
| `huber_irls` | `mask_stft` | `K≥3`, MAD con piso positivo y uno de los dos modos estéreo. |
| `tukey_biweight_irls` | `mask_stft` | §6.1 exige `K≥3`; §1.3 recomienda `K≥4`. Con tres votos no presentar la configuración como recomendada. |
| `huber_complex` | `complex_stft` | `K≥3`, distancias euclídeas complejas, piso de escala y modo estéreo explícitos. |

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:51c6bffbcb07680e311f1b605424bc6804985be80093d1a4bae98e2fa9d1f66d -->

La lista operativa de [§§6.1–6.2][contrato] y [§6.3.C][salidas] manda: la mención conceptual de Tukey complejo en §3.3 no lo habilita. Rechazar cruces no listados.

**K=3 en recorte y winsorización.** Con el mínimo robusto de tres observaciones y la regla formal de §6.1 (`K−p_low−p_high≥2`), las únicas parejas admisibles para `K=3` son `(0,0)`, `(1,0)` y `(0,1)`. `(0,0)` se reduce a la media ordinaria y no se presenta como evaluación robusta. Las otras dos son **matemáticamente admisibles, pero unilaterales**: protegen solo la cola que se trata. Con una cola sin recorte, la tolerancia global a contaminación arbitraria es cero y el punto de ruptura global indicado por §3.2 es `1/K=1/3`. `(1,1)` es inadmisible porque deja un solo voto en el núcleo. Para una evaluación robusta no degenerada, mantener el criterio conservador de **K≥4 de §8.2** y comprobar que la configuración elegida ofrece protección en ambas colas cuando se quiera estudiar robustez bilateral. K=3 no se equipara a K≥4 ni cambia la regla formal.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7dc0886e1d4d6ae6d19318d1da5123dc117ee9ef379373d2742e83d0567fda5b -->

**Entradas y ramas.** Mantener `mix_original`, `inst_estimates`, `voc_estimates` y configuración independiente en `branch_sdv` y `branch_sdi`. Exigir `target_scope` homogéneo y compatible en cada lista: no mezclar voz completa con solo voz principal o seca en una misma votación. Validar geometría, formato, finitud, longitud exacta, hashes, procedencia, contención y cardinalidad efectiva. Rechazar duplicados y linajes derivados/no verificables sin recuento alternativo ni reponderación silenciosa.

**Evidencia para las vías directas.** En ambas, exigir `VERIFIED` documental ligado al Mix y a cada estimación exactos, con hashes, referencias resolubles y declaración del índice de muestras común. Cotejar L/R, frecuencia y longitud exactas y ausencia de transformaciones que invaliden la correspondencia. Estos controles demuestran coherencia documental; `same_sample_index` y los hashes por sí solos **no demuestran alineación acústica**.

| Vía | Evidencia adicional para admitir |
|---|---|
| `waveform` | Evidencia verificable por canal de correspondencia a nivel de muestras y de polaridad/fase coherentes respecto al Mix, incluidas las latencias del flujo de origen. Es necesaria porque la mediana cambia de observación muestra a muestra. |
| `complex_stft` | Misma evidencia de correspondencia temporal y polaridad; comprobar además una rejilla STFT común con ventanas, salto, centrado y escala idénticos. La evidencia de origen o un diagnóstico por canal debe respaldar una referencia de fase coherente para combinar los fasores. Una rejilla idéntica no documenta por sí sola el desfase de una estimación; tampoco se exige igualdad de todos los ángulos. |

La evidencia puede venir de registros de producción que acrediten esas propiedades o de comprobaciones pertinentes respaldadas y trazables, sin imponer una herramienta nueva. Si solo hay hashes, referencias y `same_sample_index`, o falta evidencia de fase/polaridad o de correspondencia para la vía seleccionada, rechazar esa vía y registrar el motivo. No corregir fase, invertir polaridad, desplazar ni modificar la longitud; tampoco sustituir la vía por otra en silencio.

<!-- /coderabbit-ai-generated:v1 -->

## 2. Operadores y salvaguardas

**Orden estadístico.** Sobre los votos ordenados `y_(1)…y_(K)` por celda/canal, tomar `y_((K+1)/2)` para impar y el promedio de `y_(K/2)` y `y_(K/2+1)` para par. Con `lo=p_low+1` y `hi=K−p_high`, recorte = suma de `y_(lo)…y_(hi)` dividida por el tamaño del núcleo; winsorización = esa misma suma más `p_low·y_(lo)+p_high·y_(hi)`, dividida por `K`. Validar cada cola por separado. Una cola sin recorte deja de proteger contra extremos de ese lado; no declarar preservación de detalles a partir de la tasa de recorte.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5a202125791cf957942533a5736972035ee3fcefc23a7abb66c9648fdf31cc22 -->

**Mediana geométrica.** En cada bin y canal operar en ℂ, sin medianas separadas de Re/Im. Inicializar de forma determinista con la media compleja de las observaciones en el orden del manifiesto. Para el objetivo no ponderado usar `pi_k=1/K`. Con `epsilon_w>0` fijo, mantener la iteración de Weiszfeld regularizada: `d_k=sqrt(norm(Z_k−theta)^2+epsilon_w²)` y nuevo centro `Σ[(pi_k/d_k)·Z_k]/Σ(pi_k/d_k)`.

- **Parámetros del módulo:** `max_iters` entero ≥1 y `tol` finita y estrictamente positiva, en unidades de magnitud espectral de la STFT configurada. Propuesta inicial para futuras pruebas: `max_iters=50` y `tol=1e-5`. Son valores de estudio pendientes de calibración, no validados ni transferibles a otra escala. Registrar esos valores, `epsilon_w` y `den_eps` por corrida.
- **Convergencia:** hacer como máximo `max_iters` actualizaciones; aceptar un centro finito cuando `norm(theta_nueva−theta_anterior)<tol`. Registrar por separado las celdas que convergen.
- **Único fallback documentado:** si el denominador finito es `≤den_eps`, devolver la media compleja `Σ pi_k Z_k` de §6.3.A.4, siempre que sea finita, y registrar `weiszfeld_fallback_denominator`. Este caso no acredita convergencia.
- **Sin salida válida:** si se agota el presupuesto sin converger, registrar `weiszfeld_non_converged`. Si hay centro, distancia o denominador no finitos, registrar `weiszfeld_invalid_iterate`. En ambos casos rechazar la salida de la rama y conservar el diagnóstico; no usar el último iterado, la media ni la mediana inicial como fallback alternativo. Tampoco entregar el par como válido. La comparación de objetivos y los fallbacks IRLS no se trasladan a Weiszfeld.

<!-- /coderabbit-ai-generated:v1 -->

**IRLS común.** Fijar `theta0` por mediana en máscara o por la inicialización compleja admitida en §6.3.A (propuesta: mediana geométrica, que debe ser evaluable para usarla como referencia). Por canal, congelar `sigma_hat=max(1.4826·mediana(norm(y_k−theta0)),sigma_min)` durante iteraciones y comparación final. Para máscaras, la norma es valor absoluto y `sigma_min>0` en escala de máscara. En complejo usar la norma euclídea del fasor y el piso relativo de H13: `alpha_min·max(mediana(norm(Z_k)),epsilon_amp)`, ambos factores estrictamente positivos en sus escalas. `MAD=0` conduce al piso, nunca a dividir por cero. Los priors `pi_k` positivos suman 1 (uniformes por defecto); documentar tolerancias y valores efectivos.

- Con distancia normalizada `d≥0`, Huber usa `w=1` si `d≤delta`, y `w=delta/d` si la supera. Tukey usa `w=(1−(d/c_T)²)²` si `d<c_T` y cero en el umbral y después. `huber_complex` obtiene **un peso real por fasor** con la norma euclídea; ese peso se aplica tanto a Re como a Im.
- Calcular `W=Σ pi_k·w_k` antes de dividir. Si `W≤den_eps`, incluido Tukey con todos los pesos nulos, retornar `theta0` e incrementar una vez `irls_fallback_zero_weight`. Con `W` válido, actualizar `Σ pi_k·w_k·y_k/W`. Tratar intermedios no finitos como iterados inválidos, con diagnóstico separado de cero de peso.
- Convergencia: desplazamiento estrictamente menor que `tol`. Si se agotan las iteraciones sin converger o el último iterado es inválido, incrementar `irls_non_converged`. Si el candidato es inválido, volver a `theta0`. Si es finito, acotarlo a [0,1] solo en máscaras y comparar `J=Σ pi_k·rho(d_k)` contra `theta0` con la **misma escala**. Aceptar únicamente una mejora estricta y finita; empate, objetivo no finito o empeoramiento conservan `theta0`. Un descenso sin convergencia no se registra como convergencia.
- Para la comparación, `rho_H(d)=d²/2` hasta `delta` y `delta·(d−delta/2)` después. Para Tukey usar la pérdida biweight correspondiente a sus pesos: `(c_T²/6)·[1−(1−(d/c_T)²)³]` para `d<c_T`, constante `c_T²/6` a partir del umbral. No comparar pérdidas de métodos distintos ni elegir candidatos por error de reconstrucción.

### Estéreo en IRLS

- **`independent_lr`:** init, MAD, residuos, denominador, convergencia y objetivo separados por canal. En complejo, el peso de un canal sigue siendo común a su parte real e imaginaria.
- **`joint_lr_distance`:** normalizar residuos por la escala propia de cada canal. Sea `E_c=abs(X_c)²`. Aplicar la guarda H13: si el otro canal está activo y `E_c<silent_channel_ratio·max(E_L,E_R)`, excluir al canal casi mudo solo de la distancia (gamma cero); si ambos están activos o ambos bajo el piso absoluto, ambos gamma son uno. Calcular la RMS `sqrt((gamma_L·abs(u_L)²+gamma_R·abs(u_R)²)/(gamma_L+gamma_R))`. Los votos reciben un peso estadístico y un denominador compartidos; actualizar cada centro con las señales de su propio canal. Aplicar fallbacks al par: denominador nulo devuelve ambos centros iniciales; un candidato inválido en un canal invalida el par; la comparación es contra el **objetivo acoplado** con las mismas escalas y gamma. Proponer parada cuando ambos desplazamientos estén por debajo de `tol`. No downmix, intercambio de máscaras, síntesis conjunta ni voto de una rama en la otra.

Ver [fórmulas de §3.2][mat] y [salvaguardas H9–H14 y H13][guardas]. Los valores de estudio de umbral de Huber/Tukey no son calibración. Confirmar antes de habilitar los modos pertinentes: pisos `sigma_min`, `alpha_min` y `epsilon_amp`, piso absoluto de silencio de H13, tolerancias, `den_eps`, presupuestos e inicialización compleja. No importar valores de Inv. 1 como si fueran pertinentes a esas escalas.

## 3. Reconstrucción, reutilización y límites

| Dominio | Cálculo y salida | Reutilización y límite de Inv. 1 |
|---|---|---|
| `mask_stft` | Derivar un voto por observación mediante `projected_real` o `magnitude_ratio` de la especificación, acotar a [0,1], aplicar agregador y sintetizar `iSTFT(X_c·(1−M_c))`. | Reutilizar `projected_real` y STFT/OLA base. Razón de magnitud requiere función propia con `abs(S)/(abs(X)+epsilon)` acotado, no `own_mask`. No llamar a `mean_removal_masks`. |
| `waveform` | Mediana de estimaciones por muestra; restar del Mix en ese canal. | Reutilizar lectura acotada; no pasar por OLA ni suponer que la lectura acredita polaridad. |
| `complex_stft` | Agregar coeficientes complejos; sintetizar el stem estimado y calcular `Mix_c−iSTFT(estimado_c)`. | Reusar rejilla, OLA y verificación de identidad cuando sean compatibles. Un escritor/adaptador de resta con cursor exacto por canal es necesario; no exportar primero la estimación a Float32 ni reusar el render aritmético. |

En los tres dominios SDV retira la estimación instrumental y SDI la vocal, siempre desde el mismo Mix. No imponer complementariedad. En rutas STFT heredar condiciones COLA/NOLA y padding simétrico, conservar estado entre bloques y comparar la síntesis sin modificación con la entrada por canal. Distinguir esa comprobación de un espectro enmascarado y del juicio musical.

**Infraestructura de admisión.** [`load_manifest`, `_local_file`, `_record`, `_inspect_input`, `_roots` y `_check_alignment`][inv1input] ofrecen piezas para JSON, rutas, cabeceras, SHA-256, linaje y `VERIFIED`. Reutilizar esas primitivas y el registro compartido de IDs, hashes y raíces; el adaptador de Inv. 2 orquesta la admisión con su propio esquema y mínimos. **No llamar a `validate_inputs` ni a `admit_estimates` tal como están:** fuerzan configuración/pesos aritméticos, `K` del piloto y el flujo Inv. 1. Tampoco fingir entradas aritméticas para evitar ese filtro. Reutilizar directamente las primitivas privadas es una dependencia explícita a la revisión auditada: si sus firmas o formatos divergen, detener esa integración y acordar una interfaz, sin editar Inv. 1 en este encargo.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7689e846ddd6406d01fb659bd746d8cf9436be7eeaa56ad280976cbcd115e67f -->

**Perfiles de formatos y frecuencia.** Mantener `SDV.wav`, `SDI.wav` y `report.json`. Distinguir tres niveles:

| Nivel | Contrato o capacidad |
|---|---|
| Investigación 1, contrato heredado | Mix WAV estéreo Float32, PCM24 o PCM16; estimaciones de dos canales L/R, con SR y longitud exactas del Mix y demás validaciones de §6.1. Exportar con el formato y SR del Mix. El contrato no fija 44,1 kHz como frecuencia universal. |
| `consenso_inv1.py`, capacidad real del piloto | Mix WAV IEEE Float32; estimaciones WAV Float32, PCM24 o PCM16; ambos a 44.100 Hz, dos canales, longitud idéntica. Exporta solo WAV IEEE Float32 a 44.100 Hz. |
| Módulo 2, primer perfil de ejecución | Inicialmente reutilizar ese subconjunto: Mix WAV IEEE Float32 estéreo a 44.100 Hz, estimaciones WAV estéreo Float32/PCM24/PCM16 a la frecuencia y con el número de muestras del Mix, y salidas WAV IEEE Float32 de igual geometría. La admisión del dominio sigue siendo independiente de la del formato. Rechazar explícitamente otros contenedores, subtipos o frecuencias de este piloto antes de procesar. |

Reutilizar [`verify_export`, `write_report` y sus diagnósticos][inv1out] solo en el perfil compatible. Para cubrir el contrato heredado fuera del piloto, el módulo 2 necesitará admisión y exportación acordes al SR del Mix y soporte de salida PCM16/24 con política de representación explícita. Esas capacidades todavía no están habilitadas. No remuestrear, convertir silenciosamente el subtipo ni modificar `consenso_inv1.py`. Registrar el perfil y el formato real en procedencia.

<!-- /coderabbit-ai-generated:v1 -->

Por rama, método, modo estéreo y canal registrar dominio, parámetros y escalas usados, IDs/raíces y hashes de entradas, decisiones de admisión, número de celdas evaluables, MAD/IQR, tasa de votos atenuados/anulados/recortados por banda y ataque/decaimiento cuando aplique. Registrar `irls_fallback_zero_weight` e `irls_non_converged`, eventos Weiszfeld separados, motivos y resultado de la comparación con el inicial. En modo conjunto registrar una decisión por par y distinguir su efecto en cada canal, sin contarla dos veces en el agregado. Registrar residual, flujo espectral diferencial e ILD/correlación L/R según [§§5.1 y 6.4][metricas], con referencias aritméticas de Inv. 1 en máscara y onda cuando se autoricen comparaciones. Métricas indefinidas: informar motivo y valor nulo. No almacenar mapas masivos. **Desacuerdo estadístico no es error acústico**: una minoría puede conservar transitorios, reverberación o voz legítima.

## 4. Secuencia propuesta y decisiones

1. Cerrar configuraciones por dominio y bloqueos de admisión, derivación de formato y cardinalidad. Congelar fixtures futuros de validación de linaje, rutas y matrices de métodos; no ejecutarlos ahora.
2. Diseñar operadores escalares y comprobar en fase autorizada medianas par/impar y colas asimétricas. Después diseñar Weiszfeld/IRLS: coincidencia con fasor, MAD nula, pesos Tukey todos nulos, denominador mínimo, iterado no finito, agotamiento, objetivo mejor/igual/peor, y escala/transición con un canal silencioso.
3. Conectar los operadores al DSP por dominio, verificar bordes, longitud, identidad, no acoplamiento de ramas y canales, y después procedencia y recuentos. Postergar comparación experimental y escucha. Quedan por decidir los pendientes matemáticos señalados y los formatos posteriores al piloto. Ningún método se declara ganador.

**Alcance:** solo se añadió este plan. No se creó código, no se alteró Inv. 1 ni ningún motor o investigación, y no se ejecutaron módulos, pruebas, separaciones ni audio. **C7: `NOT_EXECUTED`.**

[norma]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md
[indice]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/README.md#L15
[contrato]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L233-L256
[salidas]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L288-L306
[mat]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L116-L153
[guardas]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L258-L286
[metricas]: https://github.com/arielwilliam1986-source/G-mini_v2/blob/f7f2f2aac2505a461f7e48e8906dc14cd1c681f3/public/investigaciones/Investigacion_2_Consensos_Robustos.md#L200-L208
[inv1]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/184d5b33ec886a99844e7235d30a42f432b2d1f3/experimentos/v2_evaluaciones/elis/motor/consenso_inv1.py
[inv1input]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/184d5b33ec886a99844e7235d30a42f432b2d1f3/experimentos/v2_evaluaciones/elis/motor/consenso_inv1.py#L106-L317
[inv1out]: https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/184d5b33ec886a99844e7235d30a42f432b2d1f3/experimentos/v2_evaluaciones/elis/motor/consenso_inv1.py#L491-L535
