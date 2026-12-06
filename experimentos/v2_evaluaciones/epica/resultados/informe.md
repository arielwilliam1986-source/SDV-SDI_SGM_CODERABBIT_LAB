<!-- coderabbit-ai-generated:v1 -->

# Epica – The Obsessive Devotion: prueba del motor fusión dual v2

## Entradas y condiciones

Se procesaron el Mix y 16 guías WAV estéreo del [commit 3b4e0354](https://github.com/arielwilliam1986-source/Epica---The-Obsessive-Devotion/tree/3b4e03545a030ed2004de210895a63771ca1f573). Cada archivo tiene 1.323.000 muestras por canal, a 44.100 Hz: 30 segundos. El Mix recibido es PCM de 24 bits y las guías son PCM de 16 bits; se desconoce cómo se generaron esos archivos antes de recibirlos. Los SHA-256 de entradas y salidas se encuentran en `procedencia.json`.

Se utilizó **fusión dual v2**, FFT 4096, salto 1024, bloques de 32 tramas, exponente 1,8 y peso predeterminado **75 % principal / 25 % apoyo**. No se ha confirmado si Will usó ese mismo peso en su prueba anterior. La prueba no normalizó, limitó, remuestreó ni corrigió automáticamente ganancia, polaridad o desplazamiento temporal.

## Alineación

Will indicó que los archivos completos estaban alineados con el Mix. No se dispuso de esos archivos completos ni de su registro en este entorno. La herramienta de recorte que compartió utiliza los mismos índices para todos los archivos; preserva cualquier desplazamiento preexistente.

Para el fragmento, el máximo de correlación entre cada guía y el Mix se encontró en retardo cero por canal para el fragmento completo y sus dos mitades, dentro de una búsqueda de ±2048 muestras. En una mitad de **NoReverb de Sucial**, la menor correlación absoluta fue aproximadamente **0,019**, un indicio débil. Estos resultados no garantizan alineación exacta de cada muestra o ausencia de diferencias locales de fase. No se aplicó ninguna corrección temporal.

## Fórmulas

Con `SDV_base`, `SDI_base` y `RES` de la misma corrida, se siguió la condición vocal que eligió Will:

```text
SDV_F = Mix − SDI_base + RES
SDI_F_dos_stems = Mix − SDV_F
SDI_F = Mix − SDV_F − RES
```

`SDI_F_dos_stems.wav` está calculado para escuchar y mezclar con `SDV_F.wav` usando dos stems. `SDI_F.wav` es un candidato alternativo que conserva el residual original en la ecuación de cierre. No hace falta usar el residual para escuchar los dos stems.

Con `RES ≈ Mix − SDV_base − SDI_base`, estas fórmulas equivalen aproximadamente a `SDV_F ≈ SDV_base + 2 × RES` y `SDI_F_dos_stems ≈ SDI_base − RES`; el residual se guardó en float32, por lo que puede haber pequeñas diferencias por redondeo. La diferencia máxima medida entre SDV_F y SDV_base fue 0,011872. La diferencia RMS entre SDI_F_dos_stems y SDI_base fue 0,000724 en L y 0,000730 en R. Esas cifras no establecen calidad perceptual.

## Comprobaciones y resultados

- Pasaron **7 pruebas sintéticas del motor base y 5 de v2**, ejecutadas en esta sesión.
- Pasaron controles sintéticos del estimador de correlación con retardos 0 y ±1 muestras, inversión de polaridad y silencio. No demuestran por sí solos alineación de audio real.
- La comprobación de v2 y una lectura independiente verificaron las fórmulas, formatos, número de muestras, valores finitos y hashes de los WAV finales. El error máximo medido fue **0 por canal** tanto para `Mix − SDV_F − SDI_F_dos_stems` como para el cierre con el residual original.
- Se midieron picos de muestra máximos inferiores a 1,0 en los tres WAV finales: aproximadamente 0,328 en SDV y 0,626 en SDI de dos stems. No se midió true peak.

La reconstrucción numérica no prueba ausencia de bleeding, naturalidad vocal, preservación instrumental ni calidad estéreo. No se dispone de fuentes aisladas verificadas para medir separación.

## Escucha pendiente

Will puede comparar en estéreo `SDV_F.wav` y `SDI_F_dos_stems.wav` con las salidas base `base/SDV.wav` y `base/SDI.wav`, prestando atención al bleeding vocal modular, voces guturales y femeninas, timbre e integridad instrumental. Una comparación sobre 30 segundos no permite extrapolar el resultado a la canción completa. Los WAV finales son float64; la procedencia y las mediciones acompañan la entrega.
