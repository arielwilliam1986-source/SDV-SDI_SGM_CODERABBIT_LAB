<!-- coderabbit-ai-generated:v1 -->

# Motores propio dual y fusión dual v2

Estas variantes usan el separador probado en la fase 1 y añaden un paso para generar dos candidatos instrumentales desde un SDV_F elegido. Los ejecutables anteriores siguen disponibles como referencia.

## Fórmulas y uso

Sean `M` el Mix, `I` y `V` los stems de la corrida base del mismo motor, y `R = M − V − I` su residual. La opción `--vocal` es explícita por canción. No se elige por motor ni por tamaño del residual.

| Opción vocal | SDV_F | SDI_F con R original | SDI_F con dos stems |
|---|---|---|---|
| `menos-res` (prueba de Elis) | `M − I − R ≈ V` | `I` | `I + R` |
| `mas-res` (prueba de Epica) | `M − I + R ≈ V + 2R` | `I − 2R` | `I − R` |
| `sin-res` (control) | `M − I ≈ V + R` | `I − R` | `I` |

La columna con R original conserva la ecuación (1): `M ≈ SDV_F + SDI_F + R`. La última columna da `M ≈ SDV_F + SDI_F_dos_stems` para usar solo dos archivos. Las aproximaciones reflejan la precisión de los WAV. Para un SDV_F fijo, cada ecuación determina un único instrumental. Sumar RES a la voz según la fórmula de Epica cambia aproximadamente el doble del residual original respecto a la salida vocal base; compensar esa diferencia en el instrumental puede recuperar o quitar detalles y trasladar contaminación. El cierre por sí solo no decide cuál suena mejor.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:065cbcc83660b5de78baed96e084ef6f52d63bcf35762d1661cab52e436ee5cc -->

## Reutilizar una corrida anterior

Esta es la ruta más corta si conservas la carpeta original de un motor junto con su `procedencia.json`. Usa el mismo Mix que entró al motor. La v2 comprueba los hashes, geometría, formato y finitud de los WAV originales y verifica muestra por muestra que su RES corresponde al Mix y las dos salidas. Reutiliza el eje temporal común con el que el motor escribió esas salidas. Esta modalidad no vuelve a separar ni certifica las guías externas de la corrida anterior.

```sh
python motor_propio_dual_v2.py --corrida-base /ruta/elis/01_PROPIO_75_25 \
  --mix /ruta/elis/Mix.wav --vocal menos-res --out /ruta/elis/v2_propio

python motor_fusion_dual_v2.py --corrida-base /ruta/epica/02_FUSION_75_25 \
  --mix /ruta/epica/Mix.wav --vocal mas-res --out /ruta/epica/v2_fusion
```

En esta modalidad, conserva la carpeta indicada en `--corrida-base`: contiene los archivos de referencia, incluido el residual. El motor genera el SDV_F a partir de la fórmula y conserva su nivel; no importa un WAV vocal que ya haya sido editado a mano. Todos los comandos de esta guía suponen que las [dependencias](requirements.txt) ya están instaladas.

## Preparar las entradas para una nueva separación

<!-- /coderabbit-ai-generated:v1 -->

Usa el manifiesto de 17 archivos del motor anterior. Consulta el esquema de `manifiesto_ejemplo.json` y registra los modelos, versiones, modo EVF y origen en los nombres o en el informe de procedencia al que apuntará la evidencia. El perfil MVSep de esta v2 requiere WAV PCM/IEEE Float o FLAC estéreo, a 44.100 Hz y con exactamente las mismas muestras por canal. Comprueba contenedor y codificación leídos, no la extensión ni si un PCM provino de MP3. Si las entradas son de otra frecuencia, prepáralas en un paso separado: documenta la conversión y vuelve a verificar la alineación antes de entregar el manifiesto. El motor no remuestrea ni corrige retardos.

```sh
python -m pip install -r requirements.txt
python motor_propio_dual_v2.py --manifiesto /ruta/manifiesto.json --inventario > alineacion.json
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:bb8a5e76b7da6c1c33f98682115c294dfb827cd735d7fbde01ad804c120c0beb -->

El inventario ordena las guías según el manifiesto y emite un JSON con hashes y offsets `null`. La salida de error muestra, por canal, indicios de retardo para las ventanas analizadas. Adjunta la referencia a una medición de sincronía o al registro de una exportación con índice de muestra común que cubra las 16 guías exactas. En el JSON, indica el `metodo` y la `referencia` de esa evidencia, y cambia los offsets a `[0, 0]` solo donde la referencia lo demuestre. El orden y los hashes ligan el JSON al Mix y a las 16 guías; el motor comprueba ese vínculo, pero no autentica el informe externo. Sin evidencia exacta, la guía queda sin verificar y se detiene la separación.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9636c40132324f24896f5c6eac108c41e1b6f4b51ccdb7e32a98ecac050d719c -->

La correlación es un control adicional, por canal. Busca ±2048 muestras en hasta 23 ventanas distribuidas de 16.384 muestras, conservando inicio, centro y fin; solo registra picos con correlación absoluta ≥0,80 y una ventaja de al menos 0,015 respecto a picos alejados más de 32 muestras. Bloquea un retardo distinto de cero que se repita en dos ventanas del mismo canal. Una guía distinta del Mix, un silencio, una señal periódica, retardos fuera del rango o un desplazamiento variable pueden dejar el resultado ambiguo. Un pico en cero o la falta de un pico no certifican alineación. El motor conserva cada canal y no cambia automáticamente polaridad, ganancia o fase. El inventario indica los índices de inicio. Véase la [guía de canciones completas](../../canciones_completas/README.md).

<!-- /coderabbit-ai-generated:v1 -->

## Ejecutar y comparar

```sh
# Elis – Die Stadt
python motor_propio_dual_v2.py --manifiesto /ruta/elis/manifiesto.json   --alineacion /ruta/elis/alineacion.json --vocal menos-res --out /ruta/elis/v2_propio

# Epica – The Obsessive Devotion
python motor_fusion_dual_v2.py --manifiesto /ruta/epica/manifiesto.json   --alineacion /ruta/epica/alineacion.json --vocal mas-res --out /ruta/epica/v2_fusion
```

Usa `--peso-principal` si la corrida que escuchaste no era 75/25; con 1 usa solo la familia principal. La carpeta padre debe existir, y el destino debe ser nuevo.

- `SDV_F.wav`: la variante vocal solicitada.
- `SDI_F.wav`: su complemento para la ecuación (1), conservando `base/residual.wav`.
- `SDI_F_dos_stems.wav`: su complemento para sumar solo dos pistas.
- `base/`: las salidas y la procedencia de la corrida de referencia.
- `procedencia.json`: entradas, formato, codificación, hashes, evidencia, fórmulas, referencia a los parámetros de la corrida base, fecha y métricas por canal de ambas sumas. Un directorio sin este archivo final es una corrida incompleta.

Se reutilizan las máscaras por canal y la síntesis con FFT 4096, salto 1024, Hann periódica, exponente 1,8 y bloques de 32. La etapa base conserva sus WAV float32 para repetir el punto de partida de las pruebas anteriores. Las operaciones finales y su exportación usan float64, sin añadir truncamiento ni dither. Las sumas se comprueban sobre los archivos exportados. Se informan RMS, energía, pico, SNR, silencio, baja energía, nivel DC y muestras en o fuera de los límites nominales. Un WAV flotante puede guardar picos superiores a 0 dBFS sin recortarlos; considéralo al reproducir o convertir. Las marcas de nivel o de DC son diagnósticos y no aplican cambios al audio.

Los criterios de separación siguen siendo auditivos: escucha ambas instrumentales en los mismos pasajes junto con la salida base, especialmente las colas de voz, los guturales y los transitorios. Usa luego el SDI_F que prefieras como entrada de la fase 2. Las comprobaciones de cierre no prueban timbre, pureza ni la fase original de cada fuente aislada.

## Pruebas

```sh
python -B pruebas_duales.py
python -B pruebas_duales_v2.py
```

La suite v2 comprueba las dos recetas, las dos reconstrucciones de los WAV, un retardo sintético de una muestra en R, evidencia incompleta o desactualizada y formatos e integridad. Las canciones completas requieren sus archivos y evidencia de alineación para ejecutar esta versión.
