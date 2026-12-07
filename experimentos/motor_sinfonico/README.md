<!-- coderabbit-ai-generated:v1 -->

# Motor SDV/SDI para metal sinfónico

Motor experimental 0.1.0. El Mix estéreo original es la fuente de las dos salidas. Las pistas de MVSep son guías ya exportadas: este motor se ejecuta localmente y no llama al servicio.

| Perfil | SDV: base / Reverb Removal | SDI: base / Karaoke |
| --- | --- | --- |
| `denso-duro` | 75 / 25 | 75 / 25 |
| `voces-multiples` | 75 / 25 | 66,7 / 33,3 (dos tercios y un tercio) |
| `base-sola` (referencia) | 100 / 0 | 100 / 0 |

Son pesos de las máscaras, no de los WAV. Los nombres de perfiles sugieren por dónde empezar; cualquier canción puede probarse con los tres. Para ajustar ramas por separado, `ejecutar` acepta `--peso-reverb` y `--peso-karaoke` (0 a 1, con punto decimal). Los motores propio y fusión anteriores siguen disponibles como alternativas.

## Preparar la carpeta maestra

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:641e090801acc611811c3fa0a8553c32135c5462a52ae6117b2a1846aa93531c -->

1. Para la estructura de 15 archivos, copia [manifiesto.sdv-sdi-sgm.ejemplo.json](manifiesto.sdv-sdi-sgm.ejemplo.json) como `manifiesto.json`. Edita las rutas relativas a tu carpeta maestra. Conserva los nombres originales, usa `null` si desconoces la versión o la preparación previa y `[]` si sabes que no hubo preparación.
2. El esquema 2 exige el Mix, los cuatro pares vocal/instrumental (BS Roformer, Mel-Band, PolarFormer, Sub Roformer) y dos grupos EVF completos: Reverb Removal A/restored, B/instrumental, D/no-reverb; Karaoke C/backs, E/full, D/lead. B y E alimentan las mismas máscaras auxiliares de siempre. Los otros cuatro figuran en el inventario como referencias: se leen para validar formato, geometría y finitud, se registran sus hashes y metadatos, y no generan máscaras. No se añade un requisito de alineación para esas referencias. El [esquema 1 anterior](manifiesto.ejemplo.json) sigue admitido, incluidas sus listas de hasta dos apoyos por grupo o grupos omitidos en base sola.
3. Todas las entradas deben ser estéreo, WAV PCM/IEEE Float o FLAC, a 44.100 Hz, del mismo Mix y con el mismo número de muestras. Se acepta la duración completa, sin tope de 30 segundos. Si una guía ya fue preparada, registra la transformación; coincidir en duración no demuestra alineación.

El motor valida las entradas al recibirlas. La preparación con remuestreo controlado que solicita la sección 4 de la Base Universal para fuentes de otra frecuencia debe hacerse **antes**, con un proceso separado, conservando archivos originales y documentando la relación entre muestras y la alineación. Esta versión rechaza entradas distintas de 44,1 kHz; no realiza esa preparación ni aplica correcciones de latencia, polaridad o ganancia.

## Ejecutar

Requiere Python, NumPy y SoundFile. `requirements.txt` contiene las versiones usadas en el laboratorio. Si Termux ya tiene NumPy y SoundFile funcionales, usa ese Python. Ejemplo (ajusta tus dos rutas):

```bash
motor="$HOME/motor_sinfonico/motor_sinfonico.py"
maestra="/storage/emulated/0/Download/Mi proyecto de audio"

python "$motor" --carpeta "$maestra" --manifiesto "$maestra/manifiesto.json" \
  diagnosticar > "$maestra/diagnostico.json"

python "$motor" --carpeta "$maestra" --manifiesto "$maestra/manifiesto.json" \
  ejecutar --perfil denso-duro --evidencia "$maestra/evidencia.json" \
  --estimador-base M1 --salida RESULTADOS_CODERABBIT_M0_M1
```

Entre ambos comandos, copia el objeto **plantilla_evidencia_externa** a un JSON independiente `evidencia.json`. Completa método, referencia y desfases L/R a partir de una verificación externa que corresponda a ese mismo Mix y a cada guía incluida en la plantilla. Conserva los hashes originales de la plantilla. Pon `[0, 0]` solo si esa evidencia respalda retardo cero en ambos canales. El diagnóstico por correlación es orientativo y mantiene el estado `UNKNOWN`. Un indicio fuerte de retardo o polaridad opuesta bloquea la corrida; el motor no corrige las pistas.

El motor imprime la ruta de la corrida. M0 sigue siendo el estimador predeterminado. Cada corrida crea una subcarpeta nueva con nombre `<M0 o M1>_<perfil>_<identificador>` bajo `Carpeta_Maestra/RESULTADOS_CODERABBIT_M0_M1/`. Con `--salida` puedes indicar ese directorio o un descendiente, como ruta absoluta o relativa a `--carpeta`.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:91699b3d664d42129a61df924573521082b3eee285675b2d4d77d8919873f03e -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:54245105edb1b80b0908b3fd6bade8cfaf989fe5cee503fcfdc581129548a8aa -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9e3c57932a3c6fceb42b0b3472d0b008344c4e7311d6aa57e5abc17d0dd72743 -->

Los nombres de salida toman el nombre del archivo Mix indicado en el manifiesto, sin su extensión. Por ejemplo, `Elis - Die Stadt.flac` genera **Elis - Die Stadt (SDV).wav** y **Elis - Die Stadt (SDI).wav**, junto con **procedencia.json**. Los WAV se graban en **IEEE Float de 32 bits**, con dos canales y tantas muestras como el Mix. El informe registra los nombres reales, codificación, parámetros, evidencia, picos, error de reconstrucción por canal y dos hashes por salida: el del WAV completo para verificar el archivo y el de las muestras Float32 para comparar el audio entre corridas. La cabecera WAV puede incluir una marca de tiempo. Si hay picos por encima de 0 dBFS, se registran y se conservan en el WAV flotante. Comprueba cómo los reproduce tu editor.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

## Diseño y comparación

- Por cada uno de los cuatro modelos base se construye una máscara vocal comparando la magnitud de su guía vocal con la de su guía instrumental (exponente 1,8). Se promedian las máscaras donde hay señal suficiente; la máscara instrumental es su complemento. Si los cuatro modelos carecen de evidencia local, el reparto base es 50/50.
- El motor usa la guía de apoyo y su complemento calculado desde el Mix para estimar qué retirar. Promedia los apoyos de cada familia si hay dos. Si ningún apoyo aporta señal en un punto, deja actuar a la base. Si el mismo audio aparece en archivos con hashes idénticos, lo indica en el informe; no presume que dos guías sean independientes.
- Retira del Mix lo indicado por la máscara instrumental para crear SDV y lo indicado por la máscara vocal para crear SDI. Mantiene un cálculo distinto para L y R. Usa ventanas Hann periódicas, FFT 4096, salto 1024, bloques de 32 tramas y suma ponderada de ventanas al reconstruir. La precisión de cálculo es Float64; solo los resultados se convierten a Float32 al escribir.
- Con base sola, SDV y SDI se complementan, salvo redondeo. Con apoyos, el residual se mide y se registra; no se redistribuye. Una suma cercana al Mix no revela cuánta voz quedó en el SDI.
- Compara ambos perfiles en los mismos pasajes de cada canción. En Elis y Theatre of Tragedy, escucha el cuerpo y el ataque de guitarras y batería. En Epica y Tristania, revisa voz fantasma, coros, guturales y si pierden definición las guitarras, el violín o los sintetizadores. Los perfiles son hipótesis de trabajo.

## Pruebas

```bash
OPENBLAS_NUM_THREADS=1 python -B test_motor_sinfonico.py
```

La suite genera sus propios archivos y no necesita canciones ni acceder a MVSep. La evaluación auditiva, Wave Editor Pro y Termux requieren una prueba aparte. No se debe tomar la prueba sintética como evidencia de calidad musical.

Base documental: `Base_universal_sdv-sdi.md`, SHA-256 `72703b2d595cfe9fea51b2f7e96f0bad454c427abcc97ff96b968839cab16556`, especialmente §§2–8 y 10–16. El código de ventanas y diagnóstico se adaptó del laboratorio, revisión `10eeb65280699b232ff7f924229e58ef26ce2dcf`.