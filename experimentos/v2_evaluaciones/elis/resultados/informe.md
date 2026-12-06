<!-- coderabbit-ai-generated:v1 -->

# Elis – Die Stadt: prueba del motor propio dual v2

## Alcance y fuentes

Se procesaron los 17 WAV estéreo del [commit de audio d74f2123](https://github.com/arielwilliam1986-source/Elis---Die-Stadt/tree/d74f2123c455cb0cfe26e7575731fb9cc104dedf): Mix y 16 guías. El fragmento tiene 1.323.000 muestras por canal, a 44.100 Hz (30 segundos). La procedencia y los SHA-256 de entradas y salidas figuran en `procedencia.json`.

Se usó el **motor propio dual v2**, con FFT 4096, salto 1024, bloques de 32, exponente 1,8 y ponderación predeterminada **75 % principal / 25 % apoyos**. No está confirmado que ese porcentaje coincida con el utilizado por Will en su prueba preferida de Elis. No se normalizó, limitó, remuestreó ni corrigió automáticamente el tiempo, la ganancia o la polaridad.

## Alineación: evidencia y límites

Will comunicó que, en Termux, los 16 stems completos tuvieron máximo de correlación con el Mix en retardo cero, tanto para la canción entera como para cada mitad. Esa comprobación se hizo sobre una suma mono de los canales. Los archivos completos y sus hashes no fueron accesibles para volverla a ejecutar aquí.

En este fragmento comprobé por separado L y R: las 16 guías tuvieron el pico de correlación en cero para el fragmento completo y ambas mitades, buscando dentro de ±2.048 muestras. En un análisis anterior con ventanas cortas, tres guías mostraron algunos picos no nulos y otras ventanas con pico cero. Los picos no nulos no demuestran por sí solos un desplazamiento real. Las correlaciones tampoco garantizan ausencia de alteraciones locales o una fase exacta en cada muestra. No se corrigió la alineación.

La herramienta de recorte facilitada por Will utiliza los mismos índices en cada archivo. Sus pruebas sintéticas verificaron la conservación de muestras; no verifican lo que ocurrió previamente en MVSep.

## Fórmulas y resultados

El motor base produce `SDV_base`, `SDI_base` y `RES = Mix − SDV_base − SDI_base`, con residual exportado a float32. La condición vocal solicitada es:

```text
SDV_F = Mix − SDI_base − RES
SDI_F_dos_stems = Mix − SDV_F
SDI_F = Mix − SDV_F − RES
```

`SDI_F_dos_stems.wav` es el candidato para escuchar junto a `SDV_F.wav` cuando solo se desean dos stems. `SDI_F.wav` sirve para contrastar con el cierre que conserva el residual original; ese residual no es necesario para escuchar el candidato de dos stems.

Con esta condición, `SDV_F` es prácticamente la voz base: la diferencia máxima medida fue **4,66 × 10⁻¹⁰** por muestra. `SDI_F_dos_stems` difiere del SDI base al incorporar aproximadamente el residual; la diferencia RMS medida fue 0,001102 en L y 0,001108 en R. Estas cifras no determinan qué versión suena mejor.

## Verificaciones realizadas

El motor terminó sin error. Sus validaciones y una lectura independiente de los archivos exportados verificaron formato, longitud, valores finitos y fórmulas. El error máximo medido en ambos canales fue **0** para `Mix − SDV_F − SDI_F_dos_stems` y para el cierre que usa el residual. Esto valida la aritmética medida para esta corrida; no prueba ausencia de bleeding ni fidelidad perceptual.

El diagnóstico de correlación se probó con señales sintéticas de retardo 0 y ±1 muestra, inversiones de polaridad y silencio. No se ejecutó una evaluación perceptual automatizada ni se contrastó con fuentes originales aisladas.

## Reproducción y evaluación

Los WAV finales son float64. Sus picos de muestra superan 1,0 en algunas salidas: aproximadamente 1,065 para SDV y 1,252 para los candidatos SDI. Esto no demuestra clipping en un WAV flotante, pero una cadena de reproducción o conversión puede recortar: conviene disponer de margen y atenuación antes de cualquier etapa que pueda saturar. No se midió true peak.

La evaluación pendiente es la escucha estéreo por Will, comparando el **SDI de dos stems** con el **SDI base**, especialmente el bleeding vocal modular, timbre y ataques. Treinta segundos no permiten generalizar a toda la canción u otros temas.
