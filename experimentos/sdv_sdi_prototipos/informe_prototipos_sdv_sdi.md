<!-- coderabbit-ai-generated:v1 -->

# Informe de prototipos SDV/SDI

**Para Will y Cris — 3 de diciembre de 2026**

## Resultado y alcance

Se construyeron dos prototipos experimentales y se ejecutaron sobre datos sintéticos y el fragmento autorizado de Theatre Of Tragedy — Highlights. Se entregan el código, las pruebas, la procedencia y cuatro WAV para escucha. La aceptación de calidad corresponde a Will y la revisión técnica a Cris; los resultados aún no están validados como producto final.

No se modificó el repositorio principal ni los motores originales. El motor de fusión es una implementación nueva que combina técnicas inspiradas en esos motores; **no ejecuta todos los motores originales y no reproduce todas sus funciones**.

## Los dos diseños

1. **Fusión de técnicas:** combina máscaras de magnitudes con ponderación por acuerdo entre pares y el módulo acotado de una razón compleja inspirada en v3. Esos componentes se ponderan 50 %, 35 % y 15 %. La máscara resultante es real y se aplica por canal al STFT del Mix.
2. **Motor propio:** combina log-razones de las magnitudes de las guías, reduce el peso de las que se alejan de la mediana y suaviza la máscara entre frecuencias vecinas. Es una propuesta experimental, sin entrenamiento ni afirmación de novedad científica.

Ambos usan una máscara instrumental complementaria. Trabajan en estéreo con FFT 4096, salto 1024, Hann periódica, exponente 1.8 y 32 tramas por bloque. No realizan normalización, limitación ni correcciones automáticas de alineación, polaridad o ganancia. La fase del Mix se usa en el STFT enmascarado; la calidad de la señal reconstruida sigue requiriendo evaluación.

## Entradas reales utilizadas

Fragmento de 30 segundos, estéreo y 44.100 Hz. Se utilizaron solo la mezcla y los dos pares externos `vocals/instrum` de los conjuntos mt3 y mt4. **No se usaron los SDV o SDI parciales.**

| Entrada | SHA-256 |
|---|---|
| Mix | `73e899d00d73633a388bf178ef7093f90d86395616305845cfaf0e71bffecf90` |
| mt3 vocal | `1f362b4f3a960167851e1ea05e481ba8a1b63e66b0eed3802015779526363375` |
| mt3 instrumental | `947b82497c391952bb8efb1775f47d70213ba6a24861d309028eda702dd7aca1` |
| mt4 vocal | `8180fd00826f207e922683885cc3d9f31da8e0b7838742753ba80f506059305a` |
| mt4 instrumental | `9fbca0e1cf1550141d18f8d89218a4656eff2e2c92f54295884d795a3efdb29e` |

Los hashes se contrastaron antes y después de cada ejecución. Esta comprobación no garantiza inmutabilidad contra un proceso concurrente del mismo usuario.

## Resultados medidos

| Medida | Fusión | Propio |
|---|---:|---:|
| Fotogramas por salida | 1.323.000 | 1.323.000 |
| Reconstrucción SDV + SDI frente al Mix | 152,21 dB SNR | 152,22 dB SNR |
| Pico de muestra SDV | 0,8404 | 0,8255 |
| Pico de muestra SDI | 1,1091 | 1,0987 |

Una comprobación independiente con ffprobe y FFmpeg confirmó cuatro WAV estéreo de 44.100 Hz, 30 segundos y PCM flotante de 32 bits. El RMS del residuo de reconstrucción medido por FFmpeg fue −166,12 dBFS para fusión y −166,18 dBFS para propio. El cálculo usa aritmética flotante de FFmpeg y es distinto del cálculo de SNR incluido en la procedencia.

Los picos SDI superan 1,0: aproximadamente +0,90 y +0,82 dBFS de pico de muestra. El formato flotante conserva esos valores, pero la reproducción o conversión a PCM entero puede saturar. Revise el margen antes de escuchar; no se modificaron los niveles de los archivos entregados.

**La reconstrucción solo demuestra que la suma reproduce el Mix en estas condiciones. No demuestra separación, naturalidad o ausencia de artefactos.**

## Pruebas realizadas

- Ocho pruebas sintéticas: aprobadas, código 0. Cubren dos tonos de fuentes conocidas, reconstrucción, cambios de tamaño de bloque, geometrías incompatibles, mono, frecuencia diferente, NaN, protección de salida existente, señales cortas e impulsos de frontera.
- Ambas ejecuciones CLI reales terminaron con código 0; se midieron los archivos escritos y se registraron hashes y parámetros en cada `procedencia.json`.
- Comprobación independiente de formato y suma mediante FFmpeg/ffprobe: aprobada, código 0.
- Entorno: Ubuntu 26.04.1 x86_64; Python 3.14.4, NumPy 2.5.5, soundfile 0.14.0, FFmpeg 8.0.1-3ubuntu2. La instalación fue aislada en un entorno virtual temporal.

## Identificación de las salidas

| Archivo | SHA-256 |
|---|---|
| Fusión SDV | `d69d9e422c90bf8ae8719693c70fcbc05ac5cd99b528bc971b4bc1ac6602349b` |
| Fusión SDI | `6a8792dd961896fd6989ca74ab3cb2fe6616a80776037b6507e188891f8f0047` |
| Propio SDV | `b7216bffe9fd07b88557f6fa85f29dcbbc22bc5ca22721b8ab8e39c24b14bac4` |
| Propio SDI | `00931106daac15eb7c625bc2a09cb4cc74b98c80255a78d30d90673126b9fecd` |

Código compartido `motor_comun.py`: SHA-256 `2c5253aac223eebef59ededfd949375862dda20419b08f4d2bed4e7069c06673`. Pruebas: SHA-256 `9ab07f08f97b2c288d0fc7230f2e03b8f8002026b2a183a26ce663a383c04947`.

## Límites y siguientes pasos

- No se ha escuchado el resultado ni medido calidad frente a fuentes originales aisladas verificadas. No se declara ganador.
- Las guías mt3 y mt4 son muy similares según el análisis previo; dos pares aquí no representan necesariamente dos fuentes de evidencia independientes.
- No se comprobó alineación ni polaridad de las guías como condición de entrada.
- Los prototipos no han sido validados en Android/Termux, ni contra fallos concurrentes, ni para producción. Un fallo puede dejar archivos incompletos; la existencia de `procedencia.json` junto con código de salida 0 identifica una corrida terminada.
- Se recomienda una escucha de Will a nivel controlado, revisión técnica de Cris y una comparación con fuentes aisladas verificadas antes de decidir el siguiente diseño. Los WAV originales y el repositorio permanecen intactos.
