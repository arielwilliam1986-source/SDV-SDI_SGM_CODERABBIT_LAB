<!-- coderabbit-ai-generated:v1 -->

# Especificación final de las medias auxiliares SDV/SDI

**Estado:** especificación experimental para auditoría de Cris y decisión de Will; no es validación de calidad ni autorización de implementación. Base `6b1d6ecd26f84657ac94ea083c9eb2ed1836de99`, rama `coderabbit/use-preferred-name/68ba415c`. Esta etapa no ejecutó pruebas ni audio. Implementación y validación sintética **NOT_EXECUTED**; canción real, escucha y Termux **NOT_EXECUTED**.

## 1. Decisiones de diseño y pendientes

**Definidos para la propuesta:** dos ramas orientadas correctamente; 15 entradas; una media compleja por familia como variante principal de investigación; una variante comparativa que promedia máscaras; conservación de M0/M1, perfiles y DSP; política de cobertura descrita abajo. Se recomienda **renormalización de representaciones válidas para la primera validación sintética**, sin declararla superior ni autorizar su implementación. Ambas políticas deben compararse. La fórmula 50/50 es una hipótesis de trabajo, no un resultado auditivo.

**Pendientes de evidencia y de aprobación:** utilidad de las medias frente a B/E y entre sí, polaridad real de D_R, efectos de fase y cobertura, artefactos y calidad perceptual; memoria, compatibilidad y rendimiento de Termux. Will y Cris deberán revisar la especificación antes de una autorización separada de implementación y pruebas. Ni similitud de guías ni residual pequeño establece pureza o independencia.

## 2. Entradas y estado del código base

| Rol | Archivo y función |
|---|---|
| Mix | 1 archivo estéreo: señal de referencia y fuente de las dos salidas. |
| Cuatro parejas base | Vocal e instrumental de BS-Roformer, Mel-Band, PolarFormer y Sub-Roformer: 8 archivos, sirven solo al estimador base. |
| Reverb Removal | `A` restored, `B` instrumental, `D_R` voz no-reverb: 3 archivos. |
| Karaoke | `C` vocals-back, `D_K` vocals-lead, `E` vocals-full: 3 archivos. |

Total 15. D_R y D_K son pistas diferentes; cada terna mantiene su propia procedencia de modelo/proceso, sin mezclar modelos. Se conservan el inventario, formatos, frecuencia y geometría exigidos, los hashes y los originales. El [esquema 2](motor_sinfonico.py#L74-L124) los exige, pero el código base utiliza **B/E** como apoyos y trata A/D_R/C/D_K como referencias. Integrar las medias cambia el comportamiento auxiliar y posiblemente los resultados; no es un cambio ya realizado. El esquema 1 histórico tiene otro contrato de entradas y no se redefine aquí: su compatibilidad y las pruebas correspondientes deben preservarse en cualquier propuesta futura.

Los parámetros existentes son FFT 4096, salto 1024, Hann periódica, bloque 32, proceso de canales separado, síntesis OLA y salida estéreo WAV IEEE Float32 de longitud del Mix ([render](motor_sinfonico.py#L211-L238), [audio DSP](audio_dsp.py)). Las salidas se guardan en una ejecución nueva dentro de `Carpeta_Maestra/RESULTADOS_CODERABBIT_M0_M1/`, con procedencia. No se propone cambiar formatos, frecuencia, bloques ni archivos originales.

## 3. Definiciones por celda

Las siguientes operaciones actúan en el mismo canal `c`, frecuencia `f` y trama `t`, sobre espectros complejos de la misma STFT. `X` es la STFT del Mix. Las cuatro parejas `(V_j, I_j)` son los espectros vocal/instrumental de cada modelo simple. Su identidad y orden no cambian.

```text
R1 = B                  R2 = A − D_R
K1 = E                  K2 = C + D_K
IR = (R1 + R2) / 2      VK = (K1 + K2) / 2
ΔR = R2 − R1            ΔK = K2 − K1
```

IR estima lo instrumental que se quiere retirar para obtener SDV; VK estima la voz que se quiere retirar para obtener SDI. Su orientación es una hipótesis de uso, no una garantía sobre el contenido. Matemáticamente `IR = B + ΔR/2` y `VK = E + ΔK/2`: una diferencia modifica la media, sin indicar cuál representación es correcta. No se presupone `A−D_R=B` ni `C+D_K=E`. Las medias se forman en precisión de trabajo y no modifican ni normalizan los archivos fuente. No se aplican ganancia automática, EQ, limitación, dither, remuestreo ni downmix.

Definir `p=1,8` y `ε=10⁻¹⁰`, los valores actuales. Para cualquier pareja compleja `(T,O)`:

```text
d(T,O) = |T|^p + |O|^p
valida(T,O) = d(T,O) > ε
q(T,O) = |T|^p / d(T,O), solamente si valida(T,O)
q_X(G) = q(G, X−G), con v_X(G) = valida(G, X−G)
```

El umbral es sobre magnitudes elevadas a `p`, no sobre dBFS o energía física. El código actual devuelve provisionalmente 0,5 con bandera falsa cuando el denominador no supera ε; no es un voto válido ([`ratio` y `consensus`](mascaras.py#L4-L29)). Un archivo faltante, geometría incompatible o una entrada no finita no es ausencia local de evidencia: se conserva el rechazo de integridad existente. En futuras operaciones derivadas, rechazar resultados no finitos antes de utilizarlos; no convertir NaN/Inf o desbordamiento en abstención silenciosa ni alterar las reglas de M0/M1.

## 4. Base M0 y M1: identidad protegida

Sea `J={j: valida(V_j,I_j)}` por celda.

- **M0:** si `J` no está vacío, `b = media(q(V_j,I_j) para j en J)`; si está vacío, `b=0,5`. Son votos iguales válidos, sin suavizado adicional.
- **M1:** para `j∈J`, `ell_j = ln(|V_j|+10⁻¹⁰)−ln(|I_j|+10⁻¹⁰)`; la mediana de los valores válidos usa la media de los dos centrales si el número es par. `w_j=1/(1+|ell_j−mediana|)`, `g=Σ(w_j ell_j)/Σw_j`, `h=sigmoide(clip(1,8g,−40,40))`. Después aplica `[0,25; 0,50; 0,25]` únicamente por frecuencia, borde replicado, excluyendo vecinos inválidos y renormalizando sus coeficientes; un centro sin evidencia devuelve 0,5. No hay suavizado temporal ni mezcla L/R. Ver [implementación M1](mascara_m1.py#L10-L57).

En ambas opciones `b` es la máscara vocal base y `1−b` la instrumental. El apoyo se incorpora **después** de calcular `b`, sin modificar ni los pares ni los cálculos de los estimadores. M0 sigue predeterminado y M1 se selecciona explícitamente; M2 no se incorpora.

## 5. Política de cobertura y dos alternativas

Evaluar por separado cada grupo `G=(G1,G2)`: Reverb `(R1,R2)` o Karaoke `(K1,K2)`. Primero obtener `v1=v_X(G1)` y `v2=v_X(G2)`, por canal, frecuencia y trama. `n=v1+v2` es conteo entero, no suma de valores de máscara. Las reglas son deterministas y locales:

| `n` | Estricta | Renormalizada, recomendada para primera prueba sintética |
|---|---|---|
| 0 | Apoyo inválido; conserva base en esta rama. | Igual. |
| 1 | Apoyo inválido; conserva base. | Usar la representación válida con peso 1; no se utiliza la inválida. |
| 2 | Usar ambas representaciones con peso 1/2 cada una. | Igual. |

**Variante S, media de señales complejas:** si la política permite `n`, calcular `H = Σ(v_j G_j)/n`, con suma solo de valores válidos; cuando `n=2` es IR o VK. Después calcular `q_X(H)` y su propia validez. Si `v_X(H)` es falsa, el apoyo es inválido aunque ambas representaciones fueran válidas. En `n=1` de la política renormalizada, `H` es exactamente la única guía válida; no se reduce ni se amplifica su archivo.

**Variante M, media de máscaras:** si la política permite `n`, calcular `Q = Σ(v_j q_X(G_j))/n`, solo con valores válidos. `Q` es el apoyo válido; si `n=0` o la política estricta rechaza `n=1`, el apoyo es inválido. Las dos formas no son equivalentes por la no linealidad de `q` y por la fase anterior a la media. Se mantienen el control histórico `q_X(B)/q_X(E)` y el control base sola como comparaciones separadas.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:fb1fb14abe14ab623837d063309dbbc0cdc7a2dfc2e55ca7a484910147ecccc9 -->

**Aclaración frente al diseño de etapa 2:** allí se propuso evaluar `v_X(IR)`/`v_X(VK)` después de promediar, incluso si alguna representación individual carecía de evidencia. Esta especificación adicionalmente evalúa `v1/v2` **antes** de la media para poder aplicar las dos políticas; por tanto puede divergir de aquel borrador con cobertura parcial. En cobertura completa sigue usando IR/VK y luego comprueba su propia validez. No cambia el umbral ni oculta esa diferencia. Cuando se comparen políticas, registrar cobertura individual, cobertura de la media, cobertura del apoyo resultante y la intersección común por canal.

**Cobertura:** para cada grupo auxiliar, canal y tensor STFT, el universo es el dominio común de frecuencia y trama: `N = F × T` celdas (`F` frecuencias y `T` tramas). Para cada cobertura se registra su conteo absoluto y el porcentaje `100 × número de celdas válidas / N`, con el mismo `N` para todos los conteos del grupo y canal:

- **Individual:** contar por separado las celdas con `v1` verdadera y las celdas con `v2` verdadera.
- **Intersección común de las representaciones:** contar las celdas donde `v1` y `v2` son verdaderas simultáneamente.
- **Media compleja S:** contar las celdas donde la política permite formar `H` y `v_X(H)` es verdadera. Donde la política no permite formarla, la celda no cuenta como válida. Este conteo es también el del apoyo resultante de S.
- **Apoyo resultante M:** contar las celdas donde `Q` es válido conforme a la política aplicada. El denominador sigue siendo `N`, no el número de celdas en que se formó `Q`.

Registrar L y R por separado, sin mezclarlos ni realizar downmix. Una cobertura de cero celdas puede registrarse como tal; una métrica sin datos evaluables se registra como `NOT_EVALUABLE`, sin sustituirla por cero o PASS.

<!-- /coderabbit-ai-generated:v1 -->

**Justificación y riesgos:** la renormalizada permite aprovechar una representación informativa y se parece al consenso actual, que ignora votos inválidos; no demuestra que sea correcta. La estricta evita tratar una sola representación como una media de ambas, pero abandona el apoyo si falla una. Al cruzar ε, un bin vecino o trama contigua puede pasar de media a guía única o a base, según la política; la máscara puede saltar en frecuencia o tiempo y producir cambios audibles. No se incorpora interpolación, histéresis ni suavizado auxiliar nuevos. Se medirá el salto como diagnóstico, no se declarará un umbral perceptual sin evidencia.

Ejemplo manual por celda: `X=0`, `G1=0`, `G2=1`; `v1=falso`, `v2=verdadero`, `q_X(G2)=0,5`. Con `b=0,2`, `w_R=0,25`, la estricta conserva máscara SDV `1−(1−b)=0,2`; la renormalizada obtiene `retirar_R=0,75×0,8+0,25×0,5=0,725`, máscara SDV `0,275`. Como X=0 ambas muestras espectrales de salida son cero: el ejemplo demuestra una diferencia de máscara, no un artefacto audible. Con `X=0`, `G1=1`, `G2=−1`, ambas guías son válidas y sus máscaras valen 0,5; en S la media es cero y su razón es inválida, por lo que se conserva la base; en M la media de máscaras es válida y vale 0,5.

## 6. Integración y salida

Para un estimador fijo, `q_R` y `q_K` son los apoyos válidos de la variante elegida; `r` y `k` son los pesos externos del perfil en las celdas con apoyo válido, y 0 en las demás. Los pesos existentes para `(r,k)` son base-sola `(0,0)`, denso-duro `(0,25,0,25)` y voces-múltiples `(0,25,1/3)`. Las opciones manuales existentes se mantienen como tales y no se ajustan automáticamente ([perfiles](mascaras.py#L4-L9)).

```text
retirar_R = (1−b) + r × (q_R − (1−b))
retirar_K = b     + k × (q_K − b)
SDV_STFT  = X × (1−retirar_R)
SDI_STFT  = X × (1−retirar_K)
```

Si el apoyo no es válido, **no se evalúa ni se multiplica un valor inexistente**: usar directamente `retirar_R=1−b` o `retirar_K=b`, respectivamente. Igual si el peso externo es cero. Así se conserva la secuencia operacional del [`blend` actual](mascaras.py#L32-L38), incluida la doble resta `1−(1−b)` para SDV; no reemplazarla por `b` en la prueba de identidad bit a bit. Una máscara indica la fracción que se retira en ese bin; se aplica al Mix su complemento para obtener cada stem. No se resta una máscara directamente a un archivo.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:86bfb20e8b8b2e5295e63324cea111023f1f394fa6c825f17e3955ff247e5e6c -->

**Criterio de peso cero — NOT_EXECUTED:** verificar por separado M0 y M1. Para cada estimador, comparar SDV y SDI con su rama correspondiente del motor base en `(0,0)`; en `(0,k)` con `k>0`, comprobar SDV mientras SDI tiene apoyo activo; en `(r,0)` con `r>0`, comprobar SDI mientras SDV tiene apoyo activo. Usar entradas, DSP, entorno y orden de operaciones idénticos. Se requiere igualdad bit a bit de las muestras Float32 y coincidencia de sus SHA-256. Una tolerancia numérica, la semejanza perceptual o la identidad del WAV completo no sustituyen la comparación de muestras. No calcular la máscara auxiliar de la rama cuyo peso es cero; se mantienen el inventario de 15 entradas y sus validaciones. La comprobación sigue `NOT_EXECUTED` hasta que se autorice y se ejecute realmente.

<!-- /coderabbit-ai-generated:v1 -->

La salida permanece por canal y se sintetiza con la OLA existente. Medir `R=Mix−SDV−SDI` al leer los WAV escritos; el motor actual registra métricas y no exporta un WAV residual. En espectros previos a OLA, `R_STFT=(retirar_R+retirar_K−1)×X`. No forzar R a cero ni distribuirlo automáticamente. Verificar `Mix≈SDV+SDI+R` controlando precisión y muestras; como R se define con esa misma resta, el cierre por sí solo es una identidad, no una prueba de separación ni de calidad acústica. Los errores de escritura/OLA y diferencias por Float32 se miden aparte.

## 7. Diagramas de procesamiento propuesto

```mermaid
flowchart TD
 M[Mix estéreo] --> X[STFT X por L y R]
 P[Cuatro pares vocal / instrumental] --> BASE[M0 o M1: máscara vocal b]
 B[B instrumental] --> R1[R1 = B]
 A[A restored] --> R2[R2 = A - D_R]
 DR[D_R no-reverb] --> R2
 R1 --> VAL[Validar q_X de R1 y R2]
 R2 --> VAL
 X --> VAL
 VAL --> POL[Política estricta o renormalizada]
 POL --> ALT[Modo S: media compleja y q_X; modo M: media q_X]
 ALT --> FALL[Si inválido: base instrumental]
 BASE --> FALL
 FALL --> RET[Retirada Reverb con peso fijo]
 X --> RET
 RET --> SDV[Complemento por X; ISTFT / OLA; SDV Float32]
```

```mermaid
flowchart TD
 M[Mix estéreo] --> X[STFT X por L y R]
 P[Cuatro pares vocal / instrumental] --> BASE[M0 o M1: máscara vocal b]
 E[E vocals-full] --> K1[K1 = E]
 C[C vocals-back] --> K2[K2 = C + D_K]
 DK[D_K vocals-lead] --> K2
 K1 --> VAL[Validar q_X de K1 y K2]
 K2 --> VAL
 X --> VAL
 VAL --> POL[Política estricta o renormalizada]
 POL --> ALT[Modo S: media compleja y q_X; modo M: media q_X]
 ALT --> FALL[Si inválido: base vocal]
 BASE --> FALL
 FALL --> RET[Retirada Karaoke con peso fijo]
 X --> RET
 RET --> SDI[Complemento por X; ISTFT / OLA; SDI Float32]
```

En ambos diagramas el cálculo auxiliar se omite cuando el peso de su rama es cero. La comprobación de residual ocurre después de escribir SDV y SDI, a partir de esas salidas y el Mix, sin conciliación automática.

## 8. Fase, polaridad y diferencias temporales

Una inversión de polaridad global multiplica una señal por −1; para coeficientes distintos de cero equivale a una diferencia de fase espectral de π. Una diferencia de fase general puede variar por frecuencia y trama y no equivale necesariamente a invertir una pista completa. Un retraso temporal puede producir cambios de fase dependientes de frecuencia, pero fase distinta también puede resultar de contenido o estimación distinta. No es posible identificar su causa solo con estas relaciones.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3a7117aa3f58b910499aaea78845aca0c54283a46917915bae1655d7d3486a83 -->

<!-- coderabbit-ai-generated-section:v1:cdfbd0e16069a4488af677a208e619898b46e54fc4a7e6f7c678a51421e3879a -->

<!-- /coderabbit-ai-generated:v1 -->

Las restas y sumas se realizan complejamente: A−D_R o C+D_K pueden cancelar/reforzar según fase y amplitud. Para estudiar las representaciones auxiliares, se propone opcionalmente registrar por canal y región ΔR y ΔK, pico/RMS/energía de las diferencias y razones relativas cuando el denominador tiene energía; y la diferencia de fase `arg(G2 × conj(G1))` solo con coeficientes finitos y magnitudes de ambos no nulas. Este análisis no verifica alineación ni es condición para ejecutar el motor. Celdas sin fase definida: `NOT_EVALUABLE`. Fase cerca de silencio puede ser inestable, aun siendo matemáticamente definida. También puede reportarse la diferencia de ambas hipótesis `A−D_R−B` y `A+D_R−B`; un menor residuo en cualquiera **no demuestra** la polaridad correcta. No se asignan nuevos umbrales de decisión ni se corrige el signo automáticamente.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:662fd7694b408b413d9b319983c12b05eb9647f119cf6f13bacdf485a7ad963a -->

**Política decidida por Will:** la alineación no es un requisito que el motor deba demostrar, verificar externamente o utilizar para bloquear una ejecución. Will comunica que ya comprobó la alineación de sus archivos con ayuda de Gémini; esta etapa no repite esa comprobación ni verifica sus resultados. No se exige un manifiesto, archivo de evidencia, inspección o certificación adicional de alineación y no se sustituyen por un procedimiento equivalente. Las diferencias de desplazamiento, correlación o polaridad no condicionan la ejecución. Se conservan los controles de integridad de formato y codificación, frecuencia de muestreo, dos canales estéreo independientes, longitud compatible con el Mix, finitud, integridad de los archivos y SHA-256, sin convertirlos en comprobaciones de alineación. El motor no aplicará desplazamientos, inversiones de polaridad, correcciones de fase, ajustes de ganancia, normalización ni remuestreo automáticos.

Esta decisión cambia la garantía anterior de la Base Universal §3, que exigía verificar la alineación, según el [estudio anterior](ESTUDIO_SENALES_AUXILIARES_M0_M1.md#L133-L143). El [código actual](motor_sinfonico.py#L147-L208) todavía exige evidencia externa y puede bloquear por correlación o polaridad; esta corrección es solo documental y no ha modificado ese comportamiento. Su adaptación requiere una autorización posterior de Will.

<!-- /coderabbit-ai-generated:v1 -->

## 9. Plan de validación sintética — NOT_EXECUTED

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a613372320d397c5a09fb952a2c1b92e9c37b05906329abc9e9adcf1565cbbe0 -->

Fijar antes de ejecutar el generador, entradas, hashes, versiones y valores esperados; ensayar por separado M0/M1, S/M y ambas políticas, con perfiles fijos. El oráculo sintético se consulta solo después de obtener los resultados; no selecciona guías, políticas ni pesos. En las pruebas de razón distinguir validez exacta, cobertura nativa e intersección; no rellenar celdas sin evidencia para puntuar. Comparar MAE, MSE y error máximo por canal contra el oráculo y entre variantes sobre la **misma** intersección. Medir residuos, picos, RMS, cobertura y saltos entre bins/tramas por separado. Ninguna métrica aislada decide naturalidad.

Aplicar los conteos de §5 a cada grupo auxiliar, tensor STFT y canal L/R por separado: validez de cada representación, coincidencia simultánea de las dos validaciones individuales, validez de `v_X(H)` para S donde exista `H`, y validez de `Q` para M según la política. Registrar para cada uno el conteo absoluto y el porcentaje `100 × conteo / N` sobre el mismo dominio común `N = F × T`. La intersección de cobertura entre salidas de variantes, cuando se use para comparar errores, cuenta las celdas donde ambas salidas auxiliares son válidas y se reporta también sobre `N`; es distinta de la intersección de las representaciones individuales. Si una métrica no tiene datos evaluables, registrar `NOT_EVALUABLE`, sin asignarle cero ni PASS.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c917b220b65744677779fc17db1bf719e58a531603a864ddf20010bef6168d56 -->

| Prueba | Datos y resultado esperado predefinido |
|---|---|
| Igualdad exacta y mezcla con cola | Coeficientes ideales L: voz seca 0,2, cola 0,1, instrumento 0,7; R: 0,1, 0,1, 0,8. `X=seca+cola+instrumento`, `B=instrumento`, `D_R=seca`, `A=B+D_R`, `C=cola`, `D_K=seca`, `E=C+D_K`. Deben cumplirse R2=B, K2=E e IR=B y VK=E; sobre cobertura válida S y M coinciden con el control B/E, dentro de tolerancia. Este fixture describe una construcción sintética, no la semántica garantizada de MVSep. |
| Diferencias de amplitud | Con `X=1`, `R1=0`, `R2=0,5`: q(R1)=0, q(R2)=0,5; M=0,25 mientras S=`1/(1+3^1,8)`. Cambiar R2 por un delta complejo conocido y comprobar `IR−R1=delta/2`; repetir para K. |
| Polaridad y fase | Con `A=0,5`, `D_R=0,25`, R2=0,25; con D_R=−0,25, R2=0,75. Con `C=0,25`, `D_K=0,25i`, K2=0,25+0,25i; con D_K=−0,25i, K2=0,25−0,25i. Verificar módulo/fase de diferencias sin corregir polaridad. |
| Cancelación de media | `X=0`, `G1=1`, `G2=−1`: ambas q son 0,5 y válidas; S carece de evidencia tras la media y conserva base, M es 0,5 válida. |
| Cobertura nula/parcial/completa | `X=0`, `G1=G2=0`: ninguna válida, ambas políticas conservan base. Con `G1=0,G2=1`, valen los valores del ejemplo §5; con `G1=G2=1`, las dos políticas calculan q=0,5. En denominador igual a ε se abstiene; medir casos representables por encima/debajo, conservando comparación estricta `>ε`. |
| Frecuencia y tiempo localizados | Cambiar solo una celda compleja de un tensor estéreo de al menos 3 frecuencias y 3 tramas; verificar cambios auxiliares únicamente en esa celda, junto con las diferencias de máscara por cobertura. M1 puede suavizar su **base** en frecuencia, pero los cambios auxiliares no alteran esa base ni suavizan el tiempo. |
| Independencia de canales | Alterar solo L y verificar R igual bit a bit; permutar L/R en todas las entradas y esperar la permutación correspondiente de salidas, máscaras y métricas. |
| M0/M1 y peso cero — NOT_EXECUTED | Para cada estimador (M0 y M1) y cada perfil, comparar SDV y SDI por separado en `(0,0)`, SDV en `(0,k)` con `k>0` y SDI en `(r,0)` con `r>0`. Usar fixtures válidos, las mismas entradas, DSP, entorno y orden de operaciones que en el motor base. Exigir igualdad bit a bit de las muestras Float32 y coincidencia de sus SHA-256 por rama; no usar tolerancia, semejanza perceptual ni identidad del WAV completo como sustitutos. Verificar que no se calcula la máscara auxiliar con peso cero. Sigue `NOT_EXECUTED` hasta que se autorice y ejecute. Para peso no cero, usar los oráculos de arriba y conservar el control B/E. No exigir que M0 y M1 sean iguales. |
| Residual | Para `X=1`, `b=0,5`, `r=k=0,25`, `q_R=q_K=0,8`, se esperan `retirar_R=retirar_K=0,575`, SDV=SDI=0,425 y residual 0,15 antes de OLA. Con q_R=1−b y q_K=b, residual espectral cero. No forzar cero en general. |
| STFT/OLA y archivos | Señales sintéticas temporales acotadas, silencio, impulsos en inicio/final y límite de bloque, longitudes corta y superior a un bloque. Conservar FFT/hop/Hann/bloques productivos, comprobar formas, formato Float32, canales y hashes originales; comprobar cierre tras escritura y registrar residual real. |

<!-- /coderabbit-ai-generated:v1 -->

**Criterios predefinidos:** para los casos acotados Float64/Complex128, error absoluto máximo `1e-12`, tolerancia relativa cero, coherente con las pruebas previas de M1. Para cierre OLA y escritura Float32 de fixtures acotados con salidas representables, `1e-6` de error absoluto máximo como criterio sintético ya usado en el proyecto; registrar magnitud y dtype. Son tolerancias de precisión, no umbrales perceptuales. Si un caso está fuera de ese dominio o requiere otra tolerancia, definirla y justificarla **antes** de ejecutarlo.

- **PASS:** se ejecutó el caso, existen datos evaluables y todas sus aserciones, incluyendo cobertura, tolerancia e invariantes aplicables, se cumplen.
- **FAIL:** se ejecutó y al menos una aserción o condición requerida falla, incluido un valor inesperadamente no finito o una cobertura distinta de la esperada.
- **NOT_EVALUABLE:** el caso fue ejecutado pero una métrica no dispone de cobertura o denominador válido; registrar motivo y conteo, sin inventar cero ni convertirlo en PASS. Una abstención esperada puede tener una aserción PASS sobre su estado, mientras la métrica sin datos continúa NOT_EVALUABLE.
- **NOT_EXECUTED:** la prueba no se ejecutó, como todas las de esta etapa.

Las pruebas de coeficientes complejos independientes no garantizan consistencia de una STFT real; las pruebas temporales OLA son distintas. Ninguna valida canciones ni escucha. La evaluación perceptual, si se autoriza más adelante, requiere comparación estéreo de pasajes fijos, bleeding, voz, transitorios, colas e imagen espacial; no se elige un ganador aquí.

## 10. Cambios futuros concretos y gobernanza

Solo tras autorización específica:

1. `motor_sinfonico.py`: adaptar `processing_entries` y `render` para leer A/D_R/C/D_K en bloques cuando el peso lo requiera, formar R/K, aplicar S/M y política explícita por celda; mantener orden y funciones base, atajo de peso cero y compatibilidad de esquema 1. Actualizar `run` y procedencia para modo, política, cobertura, roles y versiones sin cambiar la estructura de 15 archivos del esquema 2.
2. `mascaras.py`: si se necesita, añadir funciones auxiliares aisladas de razón/cobertura; mantener intactos `ratio`, `consensus`, `blend`, constantes y perfiles. `mascara_m1.py` no necesita cambios. No introducir M2.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:833400e77d11e571b9240b928c3ccef30f2d3b9b752e412f42cb716232573e7f -->

3. Política de alineación: cuando se autorice implementar, adaptar `run`, `main`, `output_directory`, `assert_unchanged` y el uso de `diagnostics`/`verify_alignment` para retirar la evidencia, los archivos auxiliares de acreditación y los bloqueos o verificaciones de alineación como condición de ejecución, sin sustituirlos por otro procedimiento equivalente. Conservar los controles de integridad de §8 y revisar los consumidores de `procedencia.json` y la compatibilidad histórica. No introducir correcciones automáticas de las señales.

<!-- /coderabbit-ai-generated:v1 -->
4. Ampliar `test_motor_sinfonico.py` y añadir pruebas unitarias independientes para cobertura, medias, umbrales, cero por rama, L/R, fase, residual y referencias de §9; contrastar M0/M1 existentes con el commit base. Mantener pruebas históricas y sus contratos salvo la adaptación expresamente autorizada del requisito de alineación.
5. Actualizar guía y contratos de procedencia para reflejar el comportamiento efectivamente implementado; mantener sin sobrescritura las carpetas de corrida. No cambiar manifiestos ni parámetros en esta etapa.

Termux/Android: disponibilidad de versiones y bibliotecas, compatibilidad, memoria pico y tiempo de las nuevas lecturas y matrices son **UNKNOWN**. El tamaño de bloque limita el tamaño de arreglos respecto a la duración, pero no demuestra un presupuesto de memoria o rendimiento en el dispositivo. Futuras mediciones necesitan autorización, equipo y condiciones identificados. La arquitectura no incorpora dependencias nuevas en este documento.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:cb3b32e3afe0459d87ce8cb073b590594c65e02ed54f521db69835fe3870c732 -->

<!-- coderabbit-ai-generated-section:v1:765797b57345c9177d6507e8a58ae83a0de6fcf6e30f15fbb6f62fe2f9c991d8 -->

<!-- /coderabbit-ai-generated:v1 -->

**Riesgos residuales:** errores compartidos; cancelación por fase o polaridad; discontinuidad al cambiar cobertura; pérdida de voz, reverberación, ataques o instrumentos; voz fantasma en SDI; diferencias entre canales; falta de referencias aisladas; acumulación y redondeo. Las salidas podrían reconstruir bien el Mix y contener errores de separación. Polaridad de D_R, utilidad de las medias y calidad musical permanecen **UNKNOWN**.

<!-- /coderabbit-ai-generated:v1 -->

**Fuentes internas:** [diseño de segunda etapa](DISENO_TECNICO_MEDIAS_AUXILIARES_M0_M1.md), [investigación de 15 entradas](INVESTIGACION_MEDIAS_AUXILIARES_15_ENTRADAS.md), [M0/M1](DISENO_COMPARATIVO_MASCARAS_M0_M1_M2.md), [estudio de auxiliares](ESTUDIO_SENALES_AUXILIARES_M0_M1.md), [máscaras](mascaras.py), [M1](mascara_m1.py), [motor](motor_sinfonico.py), [audio DSP](audio_dsp.py). Todas se examinan en el commit base. No se realizaron pruebas, se mantiene **NOT_EXECUTED**.
