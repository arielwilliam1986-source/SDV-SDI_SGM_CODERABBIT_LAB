<!-- coderabbit-ai-generated:v1 -->

# Fundamentos de los prototipos SDV/SDI

**Respuesta para Will y Cris.** Consulta explicativa sobre los prototipos publicados en el commit [6648360](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/tree/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos). Se distinguen código observado, decisiones de diseño, hipótesis y aspectos no probados. No se modificaron los motores ni se ejecutaron pruebas nuevas para esta explicación.

## 1. Origen de las ideas

**1. Problema buscado.** Quise producir dos propuestas que repartieran el Mix entre SDV y SDI usando varios pares de guías. Fusión reúne técnicas inspiradas en los motores existentes; el motor propio explora otro consenso.

**2. Influencias.** Influyeron la reconstrucción desde el Mix, las máscaras complementarias de MQR y Hardened, el consenso entre guías y la razón compleja de v3. También influyeron el estéreo, la trazabilidad y la exclusión de parciales. La fusión **no ejecuta los motores originales ni reproduce todas sus funciones**. [Código de las máscaras](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L30-L69).

**3. Alternativas consideradas.** Consideré sintetizar directamente a partir de consensos complejos, usar máscaras reales sobre el Mix, combinar magnitudes antes de la máscara o combinar máscaras después, y usar STFT completa o por bloques. Elegí máscaras reales y bloques por el objetivo de trabajar desde el Mix y limitar memoria. **No hice una comparación experimental que demostrara que esas elecciones eran superiores.**

**4. Fuentes.** Durante el diseño consulté el documento del proyecto y sus implementaciones. **No consulté publicaciones externas para formular estos prototipos.** Para esta respuesta consulté después la documentación de [SciPy sobre NOLA](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.check_NOLA.html) y el artículo original sobre [SI-SDR](https://arxiv.org/abs/1811.02508); no fueron fuentes utilizadas al elegir las fórmulas.

## 2. Motor propio

**5–6. Etapas.** Para cada modelo, canal, frecuencia y trama, el código calcula:

```text
l_k = log(|V_k| + 1e-10) - log(|I_k| + 1e-10)
m = mediana(l_k)
w_k = 1 / (1 + |l_k - m|)
centro = sum(w_k * l_k) / sum(w_k)
mascara = sigmoid(clip(power * centro, -40, 40))
```

Después suaviza entre tres frecuencias vecinas con pesos 0,25 / 0,50 / 0,25. [Implementación](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L58-L69).

La intención era representar el predominio relativo vocal/instrumental, reducir la influencia de guías alejadas del conjunto, obtener una máscara entre 0 y 1 y evitar variaciones bruscas entre frecuencias. El valor `1e-10`, la función de peso y el suavizado son **heurísticas**; no demostré que mejoren la percepción. El suavizado puede también difuminar detalles.

**7. Supuestos.** El programa acepta de uno a ocho pares y presupone que sus componentes corresponden al mismo Mix y están alineados. Comprueba frecuencia, canales y longitud; **no comprueba independencia, calidad, alineación ni polaridad**. Guías similares o con errores comunes pueden reforzar esos errores.

**8. Dos guías.** Sí: con dos logits finitos, la mediana es su punto medio y ambas distancias son iguales. Sus pesos son iguales, por lo que el centro es esencialmente la **media de los logits**, salvo redondeo. Con **tres** guías puede empezar a reducir el peso de una que se aparte de las otras dos; eso no identifica con certeza cuál guía es correcta.

## 3. Motor de fusión

**9–11. Componentes y porcentajes.** Combina:

- 50 %: máscara tipo Wiener calculada desde la media de magnitudes.
- 35 %: consenso de las máscaras individuales ponderado por acuerdo.
- 15 %: módulo acotado de una razón compleja calculada desde los promedios complejos.

Esperaba reunir información de magnitudes, concordancia y fase relativa de las guías. **50/35/15 fueron pesos heurísticos que elegí; no proceden de una publicación, una derivación teórica ni un ajuste experimental.** Tampoco he demostrado que la combinación mejore respecto a sus componentes por separado. [Implementación](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L37-L55).

**12. Dos guías.** Sí. El acuerdo de cada una frente a la otra es igual y el componente del 35 % se convierte en la **media simple de las dos máscaras**. Conserva la contribución de ambas, pero con dos guías no reduce selectivamente el peso de una atípica.

## 4. Fundamento DSP

**13–14. STFT y parámetros.** Elegí STFT para construir máscaras por tiempo y frecuencia; Hann periódica y salto de un cuarto facilitan el solapamiento. Cambié el valor inicial de FFT 2048 a **4096** para acercarme a la referencia habitual del proyecto. Los **32 fotogramas por bloque** fueron una elección práctica de memoria, sin benchmark que la optimizara.

A 44.100 Hz, 4096 muestras abarcan unos **92,9 ms**, el salto unos **23,2 ms** y el espaciado de bins es unos **10,77 Hz**. Una ventana más larga mejora la discriminación frecuencial nominal y puede perder precisión temporal; una más corta plantea el compromiso inverso. El tamaño de bloque afecta memoria y latencia de procesamiento, y no cambia por sí mismo la resolución de la FFT.

**15. Bordes.** El código rellena fuera del archivo con ceros, conserva el solapamiento entre bloques y divide por la suma de ventanas al cuadrado; aborta si el peso es demasiado pequeño. También comprueba el número de muestras emitidas. [Lectura y OLA](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L72-L141).

Las pruebas anteriores cubrieron impulsos, archivos cortos y dos tamaños de bloque, principalmente con FFT 1024. La corrida real usó FFT 4096. **No garantizan todos los casos ni todas las configuraciones.** La condición de solapamiento no nulo es necesaria para la reconstrucción por OLA. [SciPy: NOLA](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.check_NOLA.html).

**16. Desalineación y fase.** No se detectan ni corrigen retardos o polaridad. Una desalineación puede desplazar la evidencia temporal de las máscaras. El motor propio usa magnitudes: invertir completamente la polaridad de una guía mantiene idealmente esas magnitudes. Fusión también usa promedios complejos en su componente del 15 %, por lo que la polaridad y fase relativas pueden cambiarlo o provocar cancelaciones. Reverberación y contaminación de guías pueden trasladarse a las máscaras; no se han medido esos efectos.

**17. Estéreo.** Cada canal se procesa con su propia máscara; no hay downmix. Eso conserva información por canal, pero también puede generar diferencias entre máscaras izquierda y derecha y afectar la imagen estéreo. Debe medirse y escucharse.

## 5. Interpretación de los resultados

**18. SNR de ~152 dB.** Mide el error entre el Mix y la suma de los dos WAV escritos. Demuestra una reconstrucción muy cercana **para esa ejecución y esa métrica**. No mide cuánto vocal quedó en SDI, cuánto instrumental quedó en SDV, timbre ni artefactos. [Cálculo](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/motor_comun.py#L156-L178).

**19. Picos mayores que 1.** Los WAV flotantes conservaron esas muestras: SDI alcanzó aproximadamente **+0,90 dBFS** en fusión y **+0,82 dBFS** en propio. Eso no demuestra que el archivo flotante esté recortado, pero una cadena de reproducción o conversión a entero puede saturar. Son **picos de muestra**, no true peak medido.

**20. Independencia mt3/mt4.** No hice una prueba formal de independencia estadística. Sí medí la diferencia entre archivos en un análisis anterior: tanto las vocales como los instrumentales mt3 frente a mt4 dieron un residuo RMS cercano a **−86,35 dBFS**. Son muy parecidos bajo esa comparación; su acuerdo no debe interpretarse como dos confirmaciones independientes.

La medición anterior comparó los archivos desde su primer índice de muestra, sin alinear ni ajustar ganancia, mediante FFmpeg 8.0.1. Los nombres y SHA-256 de los pares utilizados constan en el [informe de ejecución de los prototipos](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/informe_prototipos_sdv_sdi.md#L20-L30). Ese informe identifica las entradas y observa su similitud, pero no incluye el resultado detallado de −86,35 dBFS; ese valor proviene del análisis de audio previo y no se reejecutó para esta respuesta.

**21–22. Riesgos principales.**

- Los pesos, exponentes y umbrales no están calibrados perceptualmente.
- Dos guías no activan la discriminación robusta que sus nombres podrían sugerir.
- Guías contaminadas, silenciosas en una región, desalineadas o con errores comunes pueden producir máscaras engañosas.
- La razón compleja puede ser sensible a cancelaciones; el suavizado puede borrar detalle o extender contaminación.
- Una máscara real entre 0 y 1 limita las posibles estimaciones por bin. Aplicarla al STFT del Mix no garantiza que una nueva STFT de la salida conserve exactamente la misma fase tras la síntesis.
- No hay validación en Android/Termux, frente a fallos concurrentes ni para producción.

**Corrección importante sobre las pruebas:** las ocho pruebas sintéticas registradas usan **un solo par de guías**. La ejecución real usó dos pares, pero no midió calidad frente a fuentes aisladas verificadas. [Pruebas](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/6648360a919e6208f04a7c208c75ee6a59db9969/experimentos/sdv_sdi_prototipos/pruebas_sinteticas.py#L15-L63).

## 6. Plan experimental mínimo

**23. Preparación.** Con autorización para una misión posterior, fijar versiones y hashes; conservar los originales; usar directorios nuevos; excluir los parciales indicados. Seleccionar entradas estéreo ya compatibles y alineadas. No aplicar normalización, limitación, EQ, resampling, downmix ni correcciones automáticas de alineación, ganancia o polaridad.

**24. Tres grupos separados:**

1. **Reconstrucción:** señales sintéticas y reales autorizadas; comprobar longitud, canales, bordes, bloques y residuo `Mix − SDV − SDI`.
2. **Separación:** usar fuentes aisladas cuya procedencia y correspondencia con el Mix estén verificadas. Cubrir una, dos y al menos tres guías; guías repetidas, atípicas y contaminadas.
3. **Escucha estéreo:** comparación ciega y repetida de SDV y SDI por Will, revisando voz residual, instrumentos residuales, timbre, transitorios, reverberación e imagen estéreo. Verificar que la cadena de escucha no recorte los picos.

**25. Métricas.** Usaría error de reconstrucción para integridad; SNR sensible a escala y SI-SDR **por canal** cuando existan referencias válidas; diferencias de nivel, transitorios y medidas estéreo como diagnósticos. SI-SDR por sí sola puede ocultar cambios de escala, y una métrica frente a guías contaminadas puede premiar sus errores. El artículo de [Le Roux y colaboradores](https://arxiv.org/abs/1811.02508) documenta riesgos de interpretación de SDR y propone SI-SDR.

**26. Antes de recomendar un motor:** probar explícitamente las ponderaciones con 1/2/3+ guías, sensibilidad a errores y fase, bordes para las FFT admitidas, diferencias entre bloques, picos/true peak, seguridad de entradas y salidas, rendimiento y ejecución en el entorno previsto. Después comparar contra fuentes verificadas y completar la escucha. **No tengo evidencia suficiente para recomendar un ganador.**

## Publicación y alcance

La respuesta se redactó inicialmente sin crear archivos ni commits, respetando la restricción de la consulta. Will autorizó posteriormente publicarla en el laboratorio. Esta publicación añade el informe a la rama asignada; no modifica los prototipos ni declara nuevas pruebas.
