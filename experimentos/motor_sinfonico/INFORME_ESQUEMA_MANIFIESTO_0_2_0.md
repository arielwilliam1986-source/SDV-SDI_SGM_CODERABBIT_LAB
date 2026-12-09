<!-- coderabbit-ai-generated:v1 -->

# Manifiesto de entrada del motor SDV-SDI 0.2.0

**Para Will y Cris. Investigación estática** del commit `facf13de1bf95f100cd23e061d5df039bf4a6c85`, rama `coderabbit/use-preferred-name/68ba415c`. El esquema adecuado para las 15 entradas se identifica en el código con el entero **`"esquema": 2`**; no tiene otro nombre formal en la implementación. El entero 1 también está admitido como estructura histórica distinta, pero no es el formato de las 15 entradas de este informe.

Este documento prepara la elaboración posterior de los manifiestos de Elis y Tristania. Las rutas y nombres del ejemplo son ilustrativos; no corresponden a una inspección de sus archivos reales. **Ejemplo: inspección estática; ejecución dinámica NOT_EXECUTED.** En esta tarea no se ejecutaron pruebas ni se procesaron canciones, stems o señales.

## 1. Fuentes inspeccionadas

| Archivo de la base | Qué aporta |
|---|---|
| [motor_sinfonico.py](motor_sinfonico.py#L24-L122) | Versión, inventario, validación de roles, datos y rutas. [CLI y ejecución](motor_sinfonico.py#L244-L356). |
| [auxiliares.py](auxiliares.py) | Identificación de B/A/D y E/C/D y nombres de variantes y políticas. |
| [mascaras.py](mascaras.py) y [mascara_m1.py](mascara_m1.py) | Nombres de modelos, perfiles, pesos y estimadores. |
| [audio_dsp.py](audio_dsp.py) | Frecuencia, tipos PCM admitidos, lectura y comprobación de finitud. |
| [README.md](README.md) | Uso y estructura documentados. |
| [manifiesto.sdv-sdi-sgm.ejemplo.json](manifiesto.sdv-sdi-sgm.ejemplo.json) y [manifiesto.ejemplo.json](manifiesto.ejemplo.json) | Plantillas versionadas de esquemas 2 y 1. |
| [test_motor_sinfonico.py](test_motor_sinfonico.py) y [test_auxiliares.py](test_auxiliares.py) | Casos escritos para entradas, roles y variantes; se leyeron, no se ejecutaron en esta tarea. |
| [Especificación aprobada](ESPECIFICACION_FINAL_MEDIAS_AUXILIARES_SDV_SDI.md) | Alcance de las 15 señales y diseño matemático. |

## 2. Forma del JSON para esquema 2

La raíz debe ser un objeto JSON. El motor obtiene los campos indicados a continuación; los objetos marcados «exactos» no pueden contener claves de roles adicionales ni omitir las requeridas.

| Ruta | Obligación y tipo |
|---|---|
| `esquema` | Obligatoria. **Entero JSON 2**, no texto `"2"`, decimal ni booleano. |
| `mix` | Obligatorio. Objeto de entrada del Mix; campos en la tabla de §3. |
| `base` | Obligatorio. Objeto con exactamente las claves `bs-roformer`, `mel-band`, `polarformer`, `sub-roformer`. |
| `base.<modelo>` | Obligatorio por cada clave anterior. Objeto con exactamente `vocal` e `instrumental`, cada uno un objeto de entrada. |
| `reverb` | Obligatorio. Objeto con exactamente `A`, `B`, `D`, cada uno un objeto de apoyo. |
| `karaoke` | Obligatorio. Objeto con exactamente `C`, `E`, `D`, cada uno un objeto de apoyo. |

Las claves son sensibles a mayúsculas y guiones. No hay un quinto modelo `multichannel` en `base`. Un rol ausente, una pareja incompleta, una clave de modelo adicional o una letra incorrecta se rechazan. El esquema contiene **1 + 8 + 3 + 3 = 15 objetos de archivo**.

## 3. Campos de cada objeto de archivo

| Campo | Mix | Cada guía base | Cada apoyo Reverb/Karaoke |
|---|---|---|---|
| `archivo` | Obligatorio: texto no vacío. | Obligatorio: texto no vacío. | Obligatorio: texto no vacío. |
| `modelo` | Opcional; el motor no exige ni valida su tipo para Mix. Para evitar ambigüedad se puede omitir. | Obligatorio: texto con al menos un carácter distinto de espacio. | Obligatorio: texto con al menos un carácter distinto de espacio. |
| `servicio` | Opcional; el motor no exige ni valida su tipo para Mix. Se puede omitir. | Obligatorio: texto con al menos un carácter distinto de espacio. | Obligatorio: texto con al menos un carácter distinto de espacio. |
| `version` | Opcional: texto o `null`. | Opcional: texto o `null`. | Opcional: texto o `null`; además aplica la coincidencia por terna de §5. |
| `transformaciones_previas` | Opcional: lista de textos o `null`. | Opcional: lista de textos o `null`. | Opcional: lista de textos o `null`. |
| `modo` | No requerido ni utilizado para Mix. | No requerido ni utilizado para guías base. | Obligatorio: texto exacto `"extract-vocals-first"`. |

Los opcionales omitidos se tratan como `null` en los metadatos; `[]` es una lista vacía válida para `transformaciones_previas`. El motor registra esas descripciones, pero **no comprueba que las transformaciones o versiones declaradas describan la procedencia real**. Los valores de `modelo` y `servicio` no se restringen a un catálogo de MVSep; para cada terna sí se exige coincidencia como indica §5. Se recomienda escribir datos reales, no los rótulos ilustrativos del ejemplo.

**Campos ajenos a esta tabla:** el código lee claves concretas con `get` y no rechaza claves adicionales en la raíz ni en cada objeto de archivo, pero no les asigna una función. Por ejemplo, un `sha256` declarado en el JSON **no es una comprobación contra un hash esperado**: el código calcula el SHA-256 real y verifica que la entrada y el manifiesto no cambien durante la corrida. Mismo criterio para campos inventados como `perfil`, `variante` o `estimador` en el JSON: no configuran la ejecución. En cambio, sí se comparan exactamente las claves de `base`, de cada pareja y de las ternas.

## 4. Rutas y características de archivos

- `archivo` es una ruta **relativa a la carpeta indicada por `--carpeta`**, no relativa a la ubicación del manifiesto. Puede incluir subcarpetas y espacios. La ruta resuelta debe existir, ser un archivo y permanecer dentro de la carpeta maestra; se rechazan rutas absolutas y referencias o enlaces que escapen de ella.
- Cada rol debe resolver a una **ruta distinta**: la misma ruta resuelta no puede ocupar dos roles. El código registra grupos con hashes idénticos; archivos distintos con contenido idéntico no se rechazan por ese único motivo. Una coincidencia de hash tampoco prueba independencia.
- Los 15 archivos deben tener **44.100 Hz**, dos canales, al menos una muestra y el mismo número de muestras que el Mix. El análisis es estéreo por canal y no tiene límite de 30 segundos.
- Se admiten `WAV`, `WAVEX` y `RF64` con subtipos `PCM_U8`, `PCM_16`, `PCM_24`, `PCM_32`, `FLOAT` o `DOUBLE`; para `FLAC`, `PCM_S8`, `PCM_16` o `PCM_24`. La aceptación depende del formato y subtipo que SoundFile identifique en el archivo, no solo de la extensión.
- Se leen y verifican las muestras: el procesamiento rechaza NaN, infinitos, lectura incompleta y muestras cuyo valor absoluto supera el máximo representable en Float32. El motor calcula hashes de entradas y manifiesto y comprueba que permanezcan iguales durante la corrida.
- No se exige archivo o prueba de alineación ni se usan diagnósticos de correlación como condición de ejecución. No hay correcciones automáticas de tiempo, fase, polaridad, ganancia, normalización o remuestreo.

Fuentes: [validación de archivo e inventario](motor_sinfonico.py#L40-L116), [formatos](motor_sinfonico.py#L31-L33), [DSP y lectura](audio_dsp.py#L10-L38), [comprobación de hashes](motor_sinfonico.py#L152-L157).

## 5. Roles de las dos ternas

| JSON | Componente | Papel en las variantes S/M |
|---|---|---|
| `reverb.A` | restored | Con `reverb.D`, forma `A − D_R`. |
| `reverb.B` | instrumental | Primera representación instrumental `B`. |
| `reverb.D` | no-reverb vocal | Es **D_R**, usado en `A − D_R`. |
| `karaoke.C` | vocals-back | Con `karaoke.D`, forma `C + D_K`. |
| `karaoke.E` | vocals-full | Primera representación vocal `E`. |
| `karaoke.D` | vocals-lead | Es **D_K**, usado en `C + D_K`. |

Las dos letras `D` pertenecen a objetos distintos; no se intercambian. El motor comprueba dentro de cada grupo que los valores declarados de `modelo` y `servicio` coincidan exactamente. Para `version`, ignora los `null` o campos omitidos al comparar; los valores de texto no nulos deben coincidir entre sí. No demuestra que los archivos realmente procedan del modelo declarado. No impone la misma identidad entre Reverb y Karaoke ni verifica automáticamente la procedencia real de las parejas base. Ver [comprobación](motor_sinfonico.py#L91-L104) y [cálculo de representaciones](auxiliares.py#L10-L14).

## 6. Estimadores, variantes, políticas y pesos: se eligen en la CLI

Estas opciones **no se ponen en el manifiesto** para configurar el motor. Se pasan después de la acción `ejecutar`:

| Opción | Valores admitidos | Si se omite |
|---|---|---|
| `--perfil` | `base-sola`, `denso-duro`, `voces-multiples` | **Obligatorio**. |
| `--estimador-base` | `M0`, `M1` | `M0`. |
| `--variante-auxiliar` | `S`, `M`, `historico` | `S` en esquema 2; `historico` en esquema 1. |
| `--politica-cobertura` | `estricta`, `renormalizada` | `renormalizada` para S/M; sin política para `historico`. |
| `--peso-reverb` | Número decimal de 0 a 1 inclusive. | Valor Reverb del perfil. |
| `--peso-karaoke` | Número decimal de 0 a 1 inclusive. | Valor Karaoke del perfil. |
| `--salida` | Ruta a `RESULTADOS_CODERABBIT_M0_M1` o a un descendiente, absoluta o relativa a `--carpeta`. | La carpeta reservada `RESULTADOS_CODERABBIT_M0_M1` dentro de la carpeta maestra. |

S/M exigen esquema 2. El modo `historico` acepta esquema 2 como control B/E y el esquema 1; **no acepta `--politica-cobertura`**. Los nombres S/M y M0/M1 son sensibles a mayúsculas; `historico` se escribe sin tilde.

| Perfil | Peso Reverb para SDV | Peso Karaoke para SDI |
|---|---:|---:|
| `base-sola` | 0 | 0 |
| `denso-duro` | 0,25 | 0,25 |
| `voces-multiples` | 0,25 | 1/3 |

Los pesos son de máscaras, no ajustes de ganancia de los WAV. Si se proporcionan las opciones `--peso-*`, reemplazan los valores respectivos del perfil. Con peso cero no se calcula el apoyo de esa rama. Los resultados se escriben en una subcarpeta nueva con procedencia; las entradas y el manifiesto no pueden estar dentro del directorio reservado de resultados. Ver [CLI](motor_sinfonico.py#L314-L356), [perfiles](mascaras.py#L4-L9) y [resolución de salida](motor_sinfonico.py#L132-L142).

## 7. Ejemplo completo de esquema 2

El siguiente JSON es **un único ejemplo ilustrativo**, no los manifiestos de Elis ni Tristania. Su estructura y tipos se cotejaron con el código y la plantilla versionada. Los nombres de archivo y modelos son marcadores de ejemplo: deben sustituirse por los datos reales antes de un uso autorizado. La aceptación real también depende de que existan los 15 archivos y cumplan las comprobaciones de §4; eso no se ha verificado.

```json
{
  "esquema": 2,
  "mix": {
    "archivo": "Mix original.wav",
    "transformaciones_previas": null
  },
  "base": {
    "bs-roformer": {
      "vocal": {
        "archivo": "Stems Masks Simples/bs-roformer_vocal.wav",
        "modelo": "Ejemplo bs-roformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      },
      "instrumental": {
        "archivo": "Stems Masks Simples/bs-roformer_instrumental.wav",
        "modelo": "Ejemplo bs-roformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      }
    },
    "mel-band": {
      "vocal": {
        "archivo": "Stems Masks Simples/mel-band_vocal.wav",
        "modelo": "Ejemplo mel-band",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      },
      "instrumental": {
        "archivo": "Stems Masks Simples/mel-band_instrumental.wav",
        "modelo": "Ejemplo mel-band",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      }
    },
    "polarformer": {
      "vocal": {
        "archivo": "Stems Masks Simples/polarformer_vocal.wav",
        "modelo": "Ejemplo polarformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      },
      "instrumental": {
        "archivo": "Stems Masks Simples/polarformer_instrumental.wav",
        "modelo": "Ejemplo polarformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      }
    },
    "sub-roformer": {
      "vocal": {
        "archivo": "Stems Masks Simples/sub-roformer_vocal.wav",
        "modelo": "Ejemplo sub-roformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      },
      "instrumental": {
        "archivo": "Stems Masks Simples/sub-roformer_instrumental.wav",
        "modelo": "Ejemplo sub-roformer",
        "servicio": "MVSep",
        "version": null,
        "transformaciones_previas": null
      }
    }
  },
  "reverb": {
    "A": {
      "archivo": "Stems Masks Reverb Removal/restored [A].wav",
      "modelo": "Ejemplo Reverb",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    },
    "B": {
      "archivo": "Stems Masks Reverb Removal/instrumental [B].wav",
      "modelo": "Ejemplo Reverb",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    },
    "D": {
      "archivo": "Stems Masks Reverb Removal/no-reverb [D].wav",
      "modelo": "Ejemplo Reverb",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    }
  },
  "karaoke": {
    "C": {
      "archivo": "Stems Masks MVSep Karaoke/backs [C].wav",
      "modelo": "Ejemplo Karaoke",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    },
    "E": {
      "archivo": "Stems Masks MVSep Karaoke/full [E].wav",
      "modelo": "Ejemplo Karaoke",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    },
    "D": {
      "archivo": "Stems Masks MVSep Karaoke/lead [D].wav",
      "modelo": "Ejemplo Karaoke",
      "servicio": "MVSep",
      "version": null,
      "modo": "extract-vocals-first",
      "transformaciones_previas": null
    }
  }
}
```

## 8. Comando de ejemplo para una ejecución futura

Ejemplo de sintaxis exacta para esquema 2, con perfil y opciones explícitos. Las rutas son ilustrativas. **No se ejecutó en esta tarea**; procesar una canción requiere autorización posterior.

```bash
motor="$HOME/motor_sinfonico/motor_sinfonico.py"
maestra="/ruta/a/la/carpeta-maestra"
python "$motor" --carpeta "$maestra" --manifiesto "$maestra/manifiesto.json" \
  ejecutar --perfil denso-duro --estimador-base M1 \
  --variante-auxiliar S --politica-cobertura renormalizada \
  --salida RESULTADOS_CODERABBIT_M0_M1
```

`--carpeta` y `--manifiesto` son argumentos globales: deben ir antes de `ejecutar`. `--perfil` y las demás opciones de la acción van después. El código usa la carpeta maestra como base de las rutas de audio, mientras `--manifiesto` es la ruta al propio JSON. El intérprete debe disponer de NumPy y SoundFile; las versiones del laboratorio figuran en [requirements.txt](requirements.txt).

## 9. Campos o comportamientos no implementados y límites

- **NO IMPLEMENTADO:** configurar mediante claves JSON el estimador, variante, política, perfil, pesos, DSP o ubicación de salida. Se usan opciones CLI o valores internos.
- **NO IMPLEMENTADO:** validar un SHA-256 esperado escrito en el manifiesto, detectar con certeza el modelo real o inferir que una pista desempeña su rol por su contenido. El motor calcula y registra hashes; la exactitud de los metadatos sigue dependiendo de la procedencia aportada.
- **NO IMPLEMENTADO:** especificar por manifiesto una versión de esquema distinta de 1 o 2; `0.2.0` es la versión del motor, no el valor del campo `esquema`.
- **NO IMPLEMENTADO:** `--evidencia` en la CLI actual. No se requiere un archivo adicional de ese tipo.
- **AMBIGUO / UNKNOWN:** rutas concretas, versión real, procedencia, formato y contenido de los archivos futuros de Elis y Tristania. Los nombres del ejemplo no los verifican.
- El JSON de esquema 1 acepta listas de hasta dos apoyos por grupo y es una interfaz histórica diferente; el ejemplo de este informe es solo para el esquema 2. No inferir las 15 entradas a partir de una lista de esquema 1.

Los resultados sintéticos anteriores constan en [su informe](RESULTADOS_SINTETICOS_F617045.md). No se volvieron a ejecutar para esta investigación ni validan dinámicamente el ejemplo aquí presentado. Las pruebas, el motor y el procesamiento musical de esta etapa permanecen **NOT_EXECUTED**.
