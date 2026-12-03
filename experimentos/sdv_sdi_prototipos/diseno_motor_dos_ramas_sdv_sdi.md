<!-- coderabbit-ai-generated:v1 -->

# Propuesta de diseño — motor SDV/SDI de dos ramas

**Estado: diseño para revisión de Will y Cris.** El motor propuesto no se ha implementado ni ejecutado.

La hipótesis de partida es que distintas guías pueden favorecer SDV y SDI. Las valoraciones **9/10** y **8,5/10** son las comunicadas por Will; todavía no disponemos de evidencia suficiente para atribuir la diferencia a un componente concreto.

## 1. Arquitectura propuesta

```mermaid
flowchart TD
    M["Mix estéreo original"] --> T["STFT estéreo compartida"]
    R["Anvuew y Sucial: A, B, C, D, E"] --> V["Rama SDV: alternativas V1 y V2 por modelo"]
    S["Cuatro pares de stems simples"] --> I["Rama SDI: consenso de cuatro pares"]
    V --> MV["Máscara vocal independiente"]
    I --> MI["Máscara instrumental independiente"]
    T --> MV
    T --> MI
    MV --> OV["SDV candidata"]
    MI --> OI["SDI candidata"]
    OV --> R0["Residual R = Mix − SDV − SDI"]
    OI --> R0
    R0 --> COMP["Comparación de tres alternativas"]
    COMP --> AUD["Métricas, procedencia y escucha"]
```

Cada canal se procesa por separado. Las dos ramas reciben el mismo Mix, pero calculan sus máscaras a partir de fuentes distintas.

## 2. Base heredada y alcance

La referencia es el [motor propio 0.1.0](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L58-L69): log-razones de magnitud, mediana, pesos por distancia y suavizado frecuencial.

**Propuesta:** conservar inicialmente sus parámetros: FFT 4096, salto 1024, Hann periódica, exponente 1,8 y bloques de 32 tramas. Cualquier cambio posterior necesita justificación y autorización.

**Límite heredado:** con dos guías, sus pesos por distancia son iguales; el consenso no identifica cuál de las dos es atípica. La coincidencia entre guías tampoco demuestra que sean correctas.

## 3. Rama SDV: dos alternativas por modelo

Para cada modelo $r$, **sin cruzar componentes entre Anvuew y Sucial**:

$$
V_{r,1}=M-B_r
\qquad
V_{r,2}=M-A_r+D_r
$$

### Interpretación

| Alternativa | Qué utiliza | Qué debe investigarse |
|---|---|---|
| $V_1$ | Mix menos Instrument | Voz conservada, bleeding y error que exista entre $M$ y $B+E$. |
| $V_2$ | Mix menos Restored más NoReverb | Diferencias introducidas por la relación entre $A$, $B$ y $D$; posibles cambios en colas y detalle. |

Una diferencia entre alternativas **no identifica por sí sola** cuál contiene más voz o menos artefactos.

### Propuesta para construir la máscara vocal

El motor propio necesita un par de guías vocal/instrumental. Para cada alternativa se podrían definir, **solo dentro de la rama SDV**:

$$
(V_{r,1},J_{r,1})=(M-B_r,\ B_r)
$$

$$
(V_{r,2},J_{r,2})=(M-A_r+D_r,\ A_r-D_r)
$$

$J_{r,k}$ es el complemento algebraico utilizado para construir la máscara; **no se declara instrumental aislado verdadero** ni alimenta automáticamente la rama SDI.

Primero compararía las alternativas por separado: Anvuew $V_1/V_2$ y Sucial $V_1/V_2$. No trataría las dos alternativas de un mismo modelo como si fueran modelos independientes. La forma de combinarlas queda pendiente de evidencia.

## 4. Rama SDI: cuatro pares simples

Entradas exclusivas:

1. Multichannel MelBand Roformer XL mt3.
2. Bs-Roformer mt81.
3. Mel-Band mt4.
4. BS-PolarFormer mt163.

La propuesta es aplicar el consenso heredado del motor propio a esos cuatro pares y obtener una máscara instrumental $m_i$. Las reconstrucciones de Reverb Removal se mantienen **fuera del cálculo principal de esta rama**.

La mediana puede reducir la influencia de una guía distante con cuatro pares, pero no demuestra independencia ni detecta necesariamente errores comunes. La procedencia y disponibilidad concreta de los cuatro pares para cada Mix deberán verificarse antes de probar.

## 5. Comparación matemática de las reconstrucciones

Para cada modelo, definamos:

$$
\rho_r=M-B_r-E_r
$$

$$
\eta_r=A_r-B_r-D_r
\qquad
\delta_r=E_r-(C_r+D_r)
$$

Estas cantidades son diferencias **a medir**, no identidades asumidas.

### SDV

$$
V_{r,1}-V_{r,2}=\eta_r
$$

Por tanto, si $A_r$ difiere de $B_r+D_r$, también difieren las dos alternativas vocales. Además:

$$
V_{r,1}=E_r+\rho_r
\qquad
V_{r,2}=E_r+\rho_r-\eta_r
$$

### Referencias SDI de Reverb Removal

$$
I_{r,1}=M-E_r
\qquad
I_{r,2}=M-C_r-D_r
$$

$$
I_{r,2}-I_{r,1}=\delta_r
$$

Estas dos señales son **referencias comparativas**; no sustituyen automáticamente la rama de cuatro pares simples.

### E frente a C+D: evidencia previa

En el análisis anterior de **Highlights**, sin repetirlo en esta misión, se registró:

| Modelo | RMS de $E-C-D$ |
|---|---:|
| Anvuew mt3 | −89,35 dBFS |
| Sucial mt4 | −49,32 dBFS |

Son niveles RMS absolutos para ese fragmento, no una medida de calidad ni una conclusión sobre otras canciones. En Sucial, `Other` tampoco debe interpretarse automáticamente como reverberación pura. El análisis anterior incluyó otras comparaciones; para esta misión solo reutilizo estos resultados registrados.

Las comparaciones proceden de los archivos `vocals − noreverb − reverb/other` de la [carpeta de referencia Highlights](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_AUDIO_REFERENCE/tree/main/ChatGpt_pruebas%2FTheatre%20Of%20Tragedy%20-%20Highlights_30s_extracted). La consulta original fue sobre `main`, sin identificar commit; los árboles registrados fueron `0efc55a1c797723dc6f320b8023cdd6ea969dc29` para Anvuew y `9b3b9063cf314c22028566dd6f1fceee08b32b79` para Sucial. El detalle numérico se conservó en el informe anterior de esta conversación, pero no se publicó en GitHub durante esta misión.

La siguiente prueba debe examinar $\delta_r$ por canal, tiempo y frecuencia, además de su relación de nivel con $E_r$. Su audibilidad y contenido siguen **desconocidos**.

## 6. Complementariedad y residual

Sean $X=\operatorname{STFT}(M)$, $m_v$ la máscara de la rama vocal y $m_i$ la de la instrumental:

$$
Z_v=m_vX,\qquad Z_i=m_iX
$$

Tras sintetizar ambas señales:

$$
R=M-(SDV+SDI)
$$

En el dominio de máscaras, la diferencia antes de síntesis es:

$$
Z_R=(1-m_v-m_i)X
$$

Si $m_v+m_i>1$, parte del Mix se asigna a ambas ramas y puede quedar duplicada al sumarlas. Si es menor que 1, parte queda sin asignar. Esto describe **asignación de mezcla**, no identifica automáticamente contenido vocal o instrumental real.

El residual calculado sobre los **WAV sintetizados** debe medirse por separado: el proceso OLA y la precisión numérica también influyen. El diseño heredado comprueba cobertura de ventana; la condición de solapamiento no nulo es necesaria para invertir la STFT. [Implementación OLA](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L94-L141), [SciPy: NOLA](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.check_NOLA.html).

## 7. Tres alternativas de arquitectura

| Alternativa | Funcionamiento | Ventaja | Limitación |
|---|---|---|---|
| **1. Independientes** | Conservar $m_v$ y $m_i$; medir $R$. | Preserva las decisiones de cada rama. | La suma puede duplicar u omitir partes del Mix. |
| **2. Reconciliación controlada** | Ajustar las dos máscaras hacia una partición complementaria. | Puede lograr coherencia de suma. | Cambia al menos una rama; puede empeorar la separación percibida. |
| **3. Dos ramas + residual explícito** | Conservar SDV, SDI y $R$ como tercer resultado diagnóstico. | Muestra la discrepancia sin repartirla automáticamente. | No entrega por sí sola dos archivos cuya suma sea exactamente el Mix. |

### Una posible reconciliación matemática

Si se decide explorar la alternativa 2, podría minimizarse la diferencia respecto a ambas máscaras, con pesos positivos $w_v,w_i$:

$$
m'_v=\frac{w_vm_v+w_i(1-m_i)}{w_v+w_i},
\qquad
m'_i=1-m'_v
$$

Esto es una **propuesta de asignación de máscaras**, no una corrección de ganancia del archivo de audio. Los pesos y su aplicación por canal o región no están calibrados. No propongo activarla automáticamente ni elegir un valor por defecto antes de la revisión.

### Recomendación de diseño

Comenzar la evaluación con **1 y 3**, conservando las candidatas independientes y su residual. Estudiar la alternativa 2 como comparación adicional. Si finalmente se exigen solo dos salidas complementarias, Will y Cris deberán decidir qué modificación de las ramas resulta aceptable.

## 8. Riesgos que deben comprobarse

- **Fase y cancelaciones:** las restas pueden eliminar o reforzar contenido cuando las componentes no coinciden en fase.
- **Bleeding:** una guía instrumental con voz puede quitar voz de $M-B$; una guía vocal con instrumentos puede afectar $M-E$.
- **Reverberación:** $C$, $D$ y $E$ pueden contener información compartida; no se conoce su reparto perceptual por el nombre.
- **Estéreo:** diferencias entre máscaras de canales pueden alterar anchura o posición.
- **Doble conteo:** $V_1$ y $V_2$ del mismo modelo comparten fuentes; tratarlas como guías independientes puede sobrerrepresentar ese modelo.
- **Ausencia de evidencia:** igualdad de frecuencia y frames es necesaria, pero no demuestra alineación temporal. Sin evidencia de alineación, el resultado debe quedar **UNKNOWN**, sin corrección automática.

## 9. Plan de pruebas para una etapa futura

### A. Sintéticas

1. Verificar por canal las identidades de $\rho$, $\eta$ y $\delta$, con casos donde sean cero y donde no lo sean.
2. Probar máscaras independientes con suma menor, igual y mayor que 1; comprobar el residual esperado.
3. Probar reconciliación con distintos pesos acordados y medir cuánto cambia cada rama.
4. Cubrir silencio, valores próximos a cero, impulsos en bordes, bloques distintos y asimetría estéreo.
5. Crear casos sintéticos con desalineación y polaridad diferente para comprobar que se **detectan o se declaran desconocidos**, sin corregirlos automáticamente.
6. Probar uno, dos y cuatro pares, incluidos pares repetidos y guías atípicas.

### B. Archivos reales, con autorización posterior

1. Inventariar rutas, versiones y SHA-256 de Mix, componentes y cuatro pares; excluir los archivos SDV/SDI parciales preexistentes.
2. Comprobar duración, frecuencia, canales y evidencia de alineación. Si la evidencia es insuficiente, detener o marcar UNKNOWN.
3. Medir por modelo $E-(C+D)$, $A-(B+D)$, $M-(B+E)$, las diferencias entre alternativas y el residual de cada combinación.
4. Comparar las tres arquitecturas con parámetros documentados y sin cambiar los archivos originales.
5. Realizar escucha estéreo por Will y revisión de Cris. Las pruebas sintéticas no adjudican calidad perceptual.

### Métricas propuestas

- **Residual:** pico, RMS y energía por canal; energía relativa al Mix solo cuando este tenga energía suficiente. Para denominadores nulos, registrar el caso como no evaluable.
- **Tiempo y frecuencia:** mapas o ventanas de energía y fase por canal, usando parámetros documentados.
- **Separación:** SNR sensible a escala y SI-SDR por canal **solo con referencias aisladas verificadas**. SI-SDR no debe ser la única métrica porque es insensible a escala. [Le Roux y colaboradores](https://arxiv.org/abs/1811.02508).
- **Escucha:** voz residual, contaminación instrumental, transitorios, timbre, colas de reverberación y estabilidad estéreo.

## 10. Criterios de aceptación propuestos

| Criterio | Condición objetiva |
|---|---|
| Entradas | Dos canales, frecuencia y frames compatibles; hashes registrados. La alineación requiere evidencia adicional. |
| Preservación | SHA-256 de entradas igual antes y después; salida en directorio nuevo. Esto no garantiza inmunidad frente a procesos concurrentes. |
| Geometría | Cada salida tiene la frecuencia, canales y número de frames del Mix. |
| Residual explícito | En fixtures acotados, $\|M-(SDV+SDI+R)\|_\infty \le 10^{-6}$, considerando la precisión de salida. |
| Reconciliación | En fixtures acotados, comprobar por separado $\|M-(SDV'+SDI')\|_\infty \le 10^{-6}$ y registrar cuánto cambió cada rama. |
| Separación | No se fija un umbral sin referencias válidas y acuerdo previo. |
| Percepción | Requiere escucha de Will; ninguna SNR de reconstrucción sustituye esa decisión. |

## 11. Estructura propuesta para una implementación futura

```text
experimentos/sdv_sdi_dual/
  README.md
  motor_dual.py
  ramas/
    sdv_reverb.py
    sdi_pares_simples.py
  analisis_residual.py
  procedencia.py
  pruebas/
    test_reconstrucciones.py
    test_ramas_y_residual.py
    test_estereo_y_bordes.py
```

Los nombres son orientativos. Los resultados de audio y evidencias deberían guardarse en una ubicación acordada, identificada por corrida y separada de los originales.

## Decisiones pendientes

1. Cómo combinar $V_1$ y $V_2$ por modelo sin contar dos veces evidencia relacionada.
2. Qué referencias aisladas válidas estarán disponibles para medir separación.
3. Si se autoriza explorar reconciliación y con qué pesos y criterios.
4. Qué evidencia de alineación será suficiente para cada conjunto.
5. Qué resultados perceptuales considera Will indispensables para SDV y SDI.

**Cierre del diseño:** propuesta lista para revisión de Will y Cris. Durante la misión de diseño no se procesó audio, escribió código ni modificaron archivos o ramas. A petición posterior de Will se publica este informe para revisión; esa publicación no implica aprobar el diseño ni iniciar implementación.
