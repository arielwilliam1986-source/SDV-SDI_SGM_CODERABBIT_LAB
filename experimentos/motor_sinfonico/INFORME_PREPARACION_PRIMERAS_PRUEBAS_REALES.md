<!-- coderabbit-ai-generated:v1 -->

# Auditoría estática y preparación de las primeras pruebas reales

**Repositorio:** SDV-SDI_SGM_CODERABBIT_LAB. **Rama:** `coderabbit/use-preferred-name/68ba415c`. **Base:** `afd180f2f0ac030eb8189a0fce1b8e1f4594fb45`. La rama local y remota coincidían con esa base al comenzar. Orden solicitado: 1) Elis — Die Stadt; 2) Tristania — Lethean River.

**Dictamen:** ninguna canción está preparada para procesamiento real: faltan inventario físico, manifiestos completados y las demás comprobaciones que exige el motor actual. La estructura comunicada contiene materiales que los esquemas no representan íntegramente. Las plantillas son documentos JSON deliberadamente incompletos. **Audio real, lectura de sus archivos y escucha: NOT_EXECUTED.** Las coincidencias de familia o formato de las canciones son **PENDIENTE_DE_INVENTARIO**, no hechos observados.

## Fuentes y estados

Se revisaron estáticamente [motor_sinfonico.py](motor_sinfonico.py), [audio_dsp.py](audio_dsp.py), [mascaras.py](mascaras.py), [mascara_m1.py](mascara_m1.py), [esquema 2 de ejemplo](manifiesto.sdv-sdi-sgm.ejemplo.json), [esquema 1 de ejemplo](manifiesto.ejemplo.json), [test_motor_sinfonico.py](test_motor_sinfonico.py), [README](README.md), [informe técnico original](INFORME_TECNICO.md), [validación M1](VALIDACION_SINTETICA_M1.md) y [adaptación de estructura](ADAPTACION_ESTRUCTURA_M0_M1.md). `CONFIRMADO` identifica código o registros presentes y la estructura comunicada por el usuario; `UNKNOWN` significa que falta evidencia; `PENDIENTE_DE_INVENTARIO` requiere verificar los archivos reales; `NOT_EXECUTED` significa que no se ejecutó la operación.

## Contrato exacto de entradas

### Ambos esquemas

**CONFIRMADO en código:** el documento raíz debe ser objeto JSON con `esquema` entero 1 o 2, `mix` y un objeto `base` cuyas claves sean exactamente `bs-roformer`, `mel-band`, `polarformer` y `sub-roformer`. Cada clave requiere las entradas `vocal` e `instrumental`, de archivos distintos. En esquema 2 el par debe tener exactamente esas dos claves; esquema 1 permite claves adicionales en el par, que el código no utiliza. Los campos `modelo` y `servicio` deben ser cadenas no vacías en cada guía; son metadatos declarados, no una verificación de la identidad o versión real. El código no limita esos textos a una lista de modelos. `version` puede faltar, ser `null` o texto; `transformaciones_previas` puede faltar, ser `null` o lista de cadenas. `mix` no exige modelo ni servicio.

Cada `archivo` debe ser cadena no vacía, ruta relativa a `--carpeta`, resolver a un archivo existente dentro de la carpeta maestra y no coincidir con otra ruta resuelta. El lector admite WAV, WAVEX y RF64 con PCM_U8, PCM_16/24/32, FLOAT o DOUBLE; FLAC con PCM_S8, PCM_16 o PCM_24, siempre que libsndfile pueda abrirlos. Exige **44 100 Hz, 2 canales, al menos una muestra y el mismo número de muestras por canal que el Mix**. Analiza cada entrada por bloques y rechaza lectura truncada, muestras adicionales, NaN, Inf y valores fuera del rango Float32. Registra picos, RMS, DC, silencio, baja energía y muestras en los límites nominales; esas estadísticas no son una certificación de calidad ni de ausencia de recorte. Registra SHA-256 y geometría calculados desde los archivos, no exige hashes como campos del manifiesto.

### Esquema 1

`reverb` y `karaoke` son opcionales, por defecto listas vacías, de hasta dos entradas cada una. Cada entrada requiere `archivo`, `modelo`, `servicio` y `modo: extract-vocals-first`, con los campos opcionales descritos arriba. El motor no valida semánticamente que la guía sea instrumental o vocal: por contrato de uso, reverb corresponde a instrumental y karaoke a vocal completa. Una ponderación de apoyo positiva exige al menos una guía de esa familia; `base-sola` tiene ambas ponderaciones cero. Las guías incluidas se inventarían y diagnostican incluso en base sola.

### Esquema 2

Exige un único objeto `reverb` con **exactamente A, B y D** y un único objeto `karaoke` con **exactamente C, E y D**. Cada uno de los seis requiere ruta, modelo, servicio y modo EVF. Con el Mix y los ocho stems base son **15 archivos obligatorios**, incluso con perfil base sola. B instrumental alimenta el apoyo para SDV y E vocal completa el apoyo para SDI. A y D de reverb y C y D de karaoke se inventarían, pero no alimentan las máscaras ni la síntesis. `D` significa señales diferentes en cada familia. El código exige las claves pero no valida que A/B/D de un grupo tengan el mismo modelo, ni autentica el contenido asignado; esa correspondencia debe verificarse con el inventario.

## Validaciones y salida

**CONFIRMADO en código:** `diagnosticar` inventaría todas las entradas, calcula hashes, geometría y estadísticas, y calcula correlaciones por canal para las señales de procesamiento. Emite `estado_alineacion: UNKNOWN` y una plantilla de evidencia con hashes, Hz y muestras. La evidencia de alineación queda fuera del manifiesto.

Para `ejecutar`, el motor actual exige archivo `--evidencia` con `mix_sha256`, `muestras`, `hz`, `metodo` y `referencia` no vacíos y un mapa `guias` exactamente coincidente con las señales de procesamiento, cada una con su SHA-256 y `desplazamiento_L_R` de dos enteros cero. El esquema 2 excluye de esa evidencia las cuatro referencias A/D/C/D, pero incluye los ocho stems base y B/E; se verifica evidencia incluso en base sola. Un indicio suficientemente fuerte de retardo distinto de cero o correlación negativa detiene la ejecución. Correlaciones insuficientes pueden quedar UNKNOWN. Los hashes se comprueban de nuevo durante la corrida. La decisión del usuario presume alineación entre stems del mismo proceso salvo anomalía; **el bloqueo y la evidencia externa siguen en el código actual**. Su eliminación solo está estudiada, no implementada. No se debe completar un campo con una cifra sin respaldo.

Hay perfiles `base-sola`, `denso-duro`, `voces-multiples`, M0 predeterminado y M1 opcional. Se conservan FFT 4096, salto 1024, Hann periódica y 32 tramas por bloque. Las salidas son WAV FLOAT32 estéreo con título del Mix, en una corrida nueva bajo `Carpeta_Maestra/RESULTADOS_CODERABBIT_M0_M1/`, con `procedencia.json`. El residual se mide en el informe; no se exporta como tercer WAV. No hay tope de duración de 30 segundos; no corrige desplazamiento ni polaridad.

## Estructura comunicada y correspondencias

El usuario declara para ambas canciones: Mix; Anvuew v2 mt3 y Sucial mt4 con A/B/D; Karaoke BS-Roformer 124 bandas y viperx/aufr33 con C/D/E; apoyo SDV BS-Roformer y Mel-Band instrumentales; apoyo SDI BS-PolarFormer y MVSep Multichannel MelBand Roformer XL vocales. Son **17 materiales descritos** si cada rol corresponde a un archivo distinto (1 + 6 + 6 + 4); sus rutas y contenidos están **PENDIENTE_DE_INVENTARIO**.

| Material descrito | Relación con esquema 2 | Estado y límite |
|---|---|---|
| Mix | `mix` | Correspondencia directa de función; archivo físico pendiente. |
| Reverb A/B/D, Anvuew o Sucial | `reverb.A/B/D` | Un grupo representa solo uno de los dos juegos completos; escoger cuál más adelante. B es la guía, A/D referencias. |
| Karaoke C/E/D, uno de los dos modelos | `karaoke.C/E/D` | Un grupo representa solo un juego completo; E es la guía, C/D referencias. |
| BS-Roformer y Mel-Band instrumentales | `base.bs-roformer.instrumental`, `base.mel-band.instrumental` | Posibles correspondencias solo tras confirmar familia, procedencia y compañero vocal del mismo modelo. No son apoyos separados en este motor. |
| BS-PolarFormer vocal | `base.polarformer.vocal` | Posible correspondencia, pendiente su instrumental compañero y procedencia. |
| Multichannel MelBand Roformer XL vocal | Ninguna clave propia | No es automáticamente PolarFormer, Sub-Roformer ni un quinto par; no asignarlo a otra familia. |
| Parejas base restantes | Cuatro pares completos obligatorios | La lista comunicada no identifica los compañeros vocales de BS/Mel-Band, instrumental de PolarFormer ni el par completo de Sub-Roformer. Su disponibilidad es UNKNOWN. |

Esquema 2 no representa simultáneamente los dos juegos de cada auxiliar y Multichannel como quinto modelo; esquema 1 permite hasta dos guías por familia, pero no seis componentes estructurados por modelo ni elimina la obligación de los cuatro pares. **Alternativa mínima documental:** una corrida separada por combinación de un grupo Reverb y un grupo Karaoke usando esquema 2, si se obtienen las cuatro parejas base correctas. El material Multichannel queda fuera de esa configuración; incorporarlo o combinar los seis componentes requeriría otro diseño y autorización, y no se ha implementado. Si alguna guía es idéntica a otra ruta, el motor solo señala hashes idénticos; no demuestra independencia.

## Plantillas y datos pendientes

[Elis](manifiestos_primeras_pruebas/manifiesto_elis_die_stadt.json) y [Tristania](manifiestos_primeras_pruebas/manifiesto_tristania_lethean_river.json) son documentos independientes de esquema 2, con la misma estructura, sin rutas ni modelos inventados. `archivo: null` y `modelo: null` significan **PENDIENTE_DE_INVENTARIO** y serán rechazados por el motor hasta sustituirlos; no se deben ejecutar así. El campo `servicio: MVSep` y el modo EVF reflejan las indicaciones del usuario para estas guías y deben confirmarse para cada archivo. `version: null` y `transformaciones_previas: null` significan desconocido; la versión admite null en el motor. `_provenance` marca la generación de la plantilla; el código actual ignora esa clave raíz adicional. No contiene hashes, Hz, duración o desfases inventados.

Para cada canción, desde Termux quedan pendientes: identificar Carpeta_Maestra y las rutas relativas reales de cada archivo; confirmar el modelo exacto, versión cuando se conozca, servicio, modo y si los componentes pertenecen al mismo proceso; inventariar las cuatro parejas base completas y elegir un juego auxiliar por familia; comprobar formato, codificación, 44 100 Hz, dos canales, muestras y finitud; registrar hashes calculados del Mix y guías. La evidencia externa y su posible conflicto con el flujo acordado siguen siendo una condición real de ejecución del código, no un dato a inventar. No se solicita asumir desplazamientos, corregirlos o remuestrear.

## Discrepancia de pruebas

**CONFIRMADO:** el archivo actual contiene 10 métodos `test_*`; el commit original `3a4a1ea3f93e9375082e6df650096892c70b9ffd` contenía seis. El [informe técnico original](INFORME_TECNICO.md) registra 6/6 para aquella versión: es histórico y está desactualizado respecto al tamaño de la suite actual, no contradice por sí mismo la ejecución posterior.

La [adaptación](ADAPTACION_ESTRUCTURA_M0_M1.md) registra salida 0 para **17 pruebas** en Ubuntu: 7 de `test_mascara_m1` y 10 de `test_motor_sinfonico`, en la suite ejecutada en la adaptación. El archivo actual de pruebas del motor es idéntico al de `39308d0325877d1b7a165c86ee437995fdb596e1`, según comparación Git. Los 10 métodos presentes son:

- `test_full_song_cli_profiles_and_float32`
- `test_m1_cli_with_supports_and_unchanged_sources`
- `test_complete_layout_matches_legacy_for_both_estimators`
- `test_complete_layout_rejects_missing_and_incorrect_roles`
- `test_output_rejects_input_folders_and_escape`
- `test_fresh_folders_for_same_profile`
- `test_stale_or_contradicted_alignment`
- `test_reject_bad_geometry_and_nonfinite`
- `test_bounded_render_and_block_edges`
- `test_missing_evidence_in_single_bin`

El informe y el registro de validación disponibles proporcionan conteo agregado, comando y resultado, pero no se localizó un registro persistente con los nombres y resultados individuales de esos diez métodos. La lista anterior es inventario estático; no se presenta cada método como comprobación individual observada en esta auditoría. No se reejecutaron pruebas en esta etapa.

## Termux y bloqueos

El usuario indica Android 16, Termux aarch64, Python 3.14.6, NumPy 2.5.4 y SoundFile 0.14.0; son datos comunicados, **no inspeccionados**. El repositorio fija como versiones de laboratorio NumPy 2.5.5 y SoundFile 0.14.0. Python, NumPy, SoundFile y libsndfile deben poder importarse y leer los formatos admitidos; no hay evidencia aquí de que la combinación indicada funcione en ese dispositivo. Compatibilidad efectiva, instalación y recursos en Termux: **UNKNOWN / NOT_EXECUTED**. No se instalaron dependencias.

**Bloqueos confirmados de la representación:** faltan roles obligatorios en las plantillas y el esquema 2 no representa simultáneamente dos modelos por familia ni Multichannel como quinto modelo. **Bloqueo operativo del código actual:** exige la evidencia externa y aplica la comprobación descrita, aunque el usuario presume alineación; el cambio de ese requisito está pendiente de decisión e implementación. **PENDIENTE_DE_INVENTARIO:** existencia y geometría de ambas canciones y correspondencia real por rol. No se procesó audio ni se declara ninguna canción lista para una prueba real.
