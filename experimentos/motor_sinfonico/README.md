<!-- coderabbit-ai-generated:v1 -->

# Motor SDV/SDI para metal sinfónico

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:6b0e036bc2b0b800457ece1af9d7e154c8dcf53e2f801cd28e937eedac7df11a -->

Motor experimental 0.2.0. El Mix estéreo original es la fuente de las dos salidas. Las pistas de MVSep son guías ya exportadas: este motor se ejecuta localmente y no llama al servicio.

<!-- /coderabbit-ai-generated:v1 -->

| Perfil | SDV: base / Reverb Removal | SDI: base / Karaoke |
| --- | --- | --- |
| `denso-duro` | 75 / 25 | 75 / 25 |
| `voces-multiples` | 75 / 25 | 66,7 / 33,3 (dos tercios y un tercio) |
| `base-sola` (referencia) | 100 / 0 | 100 / 0 |

Son pesos de las máscaras, no de los WAV. Los nombres de perfiles sugieren por dónde empezar; cualquier canción puede probarse con los tres. Para ajustar ramas por separado, `ejecutar` acepta `--peso-reverb` y `--peso-karaoke` (0 a 1, con punto decimal). Los motores propio y fusión anteriores siguen disponibles como alternativas.

## Preparar la carpeta maestra

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:641e090801acc611811c3fa0a8553c32135c5462a52ae6117b2a1846aa93531c -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a905e18f59adf95ab7f13ab675f3dbebeaa0c9b2c25538c8af85f28edfb9cb15 -->

1. Para la estructura de 15 archivos, copia [manifiesto.sdv-sdi-sgm.ejemplo.json](manifiesto.sdv-sdi-sgm.ejemplo.json) como `manifiesto.json` y adapta las rutas relativas a la carpeta maestra. Conserva los nombres originales y usa `null` para versiones o preparación que desconozcas.
2. El esquema 2 exige un Mix, los cuatro pares vocal/instrumental BS Roformer, Mel-Band, PolarFormer y Sub Roformer, y dos ternas EVF: Reverb A/restored, B/instrumental, D/no-reverb; Karaoke C/backs, E/full, D/lead. Cada terna conserva sus propios modelo, servicio y versión declarados; los dos roles D son distintos. El [esquema 1](manifiesto.ejemplo.json) sigue admitiendo hasta dos apoyos por grupo y su cálculo histórico.
3. Las entradas deben ser WAV PCM/IEEE Float o FLAC sin pérdida, estéreo a 44.100 Hz, con igual número de muestras que el Mix, finitas e identificadas por SHA-256. Se admite la duración completa.

## Ejecutar

Requiere Python, NumPy y SoundFile. Esta integración permanece **NOT_EXECUTED** hasta que Will autorice ejecutar pruebas y procesar audio. Ejemplo de uso futuro:

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4ebcd65042320d3ccf75c55dad12367fff4ea31cf1ce496ac5237a45542f02de -->

```bash
motor="$HOME/motor_sinfonico/motor_sinfonico.py" # Ajusta a la ruta del script.
maestra="/ruta/a/tu/carpeta-maestra" # Ajusta a la carpeta de tus archivos.

python "$motor" --carpeta "$maestra" --manifiesto "$maestra/manifiesto.json" \
  ejecutar --perfil denso-duro --estimador-base M1 \
  --variante-auxiliar M --politica-cobertura estricta
```

<!-- /coderabbit-ai-generated:v1 -->

El esquema 2 usa S y cobertura renormalizada si se omiten las opciones. También admite M, cobertura estricta y el control `historico` B/E. En el esquema 1 se conserva `historico`; las opciones S/M necesitan las 15 entradas del esquema 2 y la política de cobertura solo se aplica a S/M. M0 sigue predeterminado.

Ya no se acepta ni se exige `--evidencia`. La alineación no se verifica ni bloquea la ejecución: `diagnosticar` es opcional y solo devuelve inventario de integridad. El motor no aplica correcciones automáticas a las señales. Las corridas históricas y sus archivos de evidencia permanecen intactos; los consumidores de `procedencia.json` no deben exigir los antiguos campos de evidencia o alineación.

<!-- /coderabbit-ai-generated:v1 -->

El motor imprime la ruta de la corrida. M0 sigue siendo el estimador predeterminado. Cada corrida crea una subcarpeta nueva con nombre `<M0 o M1>_<perfil>_<identificador>` bajo `Carpeta_Maestra/RESULTADOS_CODERABBIT_M0_M1/`. Con `--salida` puedes indicar ese directorio o un descendiente, como ruta absoluta o relativa a `--carpeta`.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:91699b3d664d42129a61df924573521082b3eee285675b2d4d77d8919873f03e -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:54245105edb1b80b0908b3fd6bade8cfaf989fe5cee503fcfdc581129548a8aa -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9e3c57932a3c6fceb42b0b3472d0b008344c4e7311d6aa57e5abc17d0dd72743 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b6afdccc8b8ce96335d12ff7d81df393f080417cfba3b5be1b44e238ca3c42cf -->

Los nombres de salida toman el nombre del archivo Mix indicado en el manifiesto, sin su extensión. Por ejemplo, `Elis - Die Stadt.flac` genera **Elis - Die Stadt (SDV).wav** y **Elis - Die Stadt (SDI).wav**, junto con **procedencia.json**. Los WAV se graban en **IEEE Float de 32 bits**, con dos canales y tantas muestras como el Mix. El informe registra los nombres reales, codificación, parámetros, variante auxiliar, política, cobertura de S/M por canal, picos, error de reconstrucción por canal y dos hashes por salida: el del WAV completo para verificar el archivo y el de las muestras Float32 para comparar el audio entre corridas. La cabecera WAV puede incluir una marca de tiempo. Si hay picos por encima de 0 dBFS, se registran y se conservan en el WAV flotante. Comprueba cómo los reproduce tu editor.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

## Diseño y comparación

- Por cada uno de los cuatro modelos base se construye una máscara vocal comparando la magnitud de su guía vocal con la de su guía instrumental (exponente 1,8). Se promedian las máscaras donde hay señal suficiente; la máscara instrumental es su complemento. Si los cuatro modelos carecen de evidencia local, el reparto base es 50/50.
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f4d27b3806b9f85eb6fcf288ff0f058203b8d75544fe2743bf428ba128d93f16 -->

- En S se promedian los espectros auxiliares válidos y se calcula la razón frente al complemento del promedio en el Mix. En M se promedian las razones válidas. La política estricta requiere dos representaciones válidas; la renormalizada admite una. Si falta apoyo válido, se conserva la base. Con peso cero la rama no calcula el apoyo. Consulte la [especificación](ESPECIFICACION_FINAL_MEDIAS_AUXILIARES_SDV_SDI.md) para las fórmulas y el conteo sobre el dominio común.

<!-- /coderabbit-ai-generated:v1 -->
- Retira del Mix lo indicado por la máscara instrumental para crear SDV y lo indicado por la máscara vocal para crear SDI. Mantiene un cálculo distinto para L y R. Usa ventanas Hann periódicas, FFT 4096, salto 1024, bloques de 32 tramas y suma ponderada de ventanas al reconstruir. La precisión de cálculo es Float64; solo los resultados se convierten a Float32 al escribir.
- Con base sola, SDV y SDI se complementan, salvo redondeo. Con apoyos, el residual se mide y se registra; no se redistribuye. Una suma cercana al Mix no revela cuánta voz quedó en el SDI.
- Compara ambos perfiles en los mismos pasajes de cada canción. En Elis y Theatre of Tragedy, escucha el cuerpo y el ataque de guitarras y batería. En Epica y Tristania, revisa voz fantasma, coros, guturales y si pierden definición las guitarras, el violín o los sintetizadores. Los perfiles son hipótesis de trabajo.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f66a2f1d1e1c907ea69dc88e358aa7a3f0ca66731a8c8cf4975550d139821beb -->

## Pruebas

Suites unitarias e integración: **NOT_EXECUTED**. Tras autorización, desde esta carpeta:

```bash
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_auxiliares test_mascara_m1 test_motor_sinfonico
```

La suite de integración genera sus propios fixtures en carpetas temporales y, para el oráculo de peso cero, necesita un checkout Git con el commit documental aprobado. No requiere canciones ni acceder a MVSep. Audio real, escucha y Termux: **NOT_EXECUTED**.

Base documental: [especificación de medias auxiliares](ESPECIFICACION_FINAL_MEDIAS_AUXILIARES_SDV_SDI.md), aprobada en `d163d135f3f5fb364b2570e1262419ca9124a0ac`.

<!-- /coderabbit-ai-generated:v1 -->