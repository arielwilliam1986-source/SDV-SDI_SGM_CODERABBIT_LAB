<!-- coderabbit-ai-generated:v1 -->

# Motores experimentales SDV/SDI

Prototipos generados por CodeRabbit para investigación de Will. Requieren revisión de Cris y escucha de Will antes de considerar sus salidas como finales aprobados.

## Contenido

- `motor_fusion.py`: integra técnicas inspiradas en los motores estudiados: consenso de magnitudes, acuerdo entre pares de guías y evidencia de una razón compleja acotada. Esta implementación nueva no ejecuta los motores originales ni reproduce todas sus funciones.
- `motor_propio.py`: fusión robusta por log-razones, con pesos según desviación respecto a la mediana y suavizado únicamente en frecuencia. Es un diseño experimental, no un modelo entrenado ni una afirmación de novedad científica.
- `motor_comun.py`: entrada estéreo, STFT por bloques, síntesis, validación y procedencia compartidas.
- `pruebas_sinteticas.py`: ocho pruebas con audio sintético.
- `requirements.txt`: versiones empleadas en el entorno de prueba.

## Instalación

Se ha probado en Ubuntu 26.04.1 x86_64 con Python 3.14.4, NumPy 2.5.5 y soundfile 0.14.0. La instalación y ejecución en Android/Termux no se han verificado.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

## Entradas y ejecución

Cada par debe contener **guía vocal externa y guía instrumental externa**, en ese orden. Puede repetirse `--guia` para hasta ocho pares. El Mix y todas las guías deben ser estéreo, tener igual frecuencia y número de muestras y estar alineados. La herramienta comprueba geometría, pero no comprueba alineación, polaridad ni calidad de las guías.

Los SDV y SDI parciales que Will excluyó no deben utilizarse como entrada para esta misión. No se incluyen los audios originales en el paquete. Use archivos autorizados y rutas propias:

```sh
python motor_fusion.py --mix /ruta/mix.wav   --guia /ruta/vocal_1.wav /ruta/instrumental_1.wav   --guia /ruta/vocal_2.wav /ruta/instrumental_2.wav   --out /ruta/carpeta_nueva_fusion

python motor_propio.py --mix /ruta/mix.wav   --guia /ruta/vocal_1.wav /ruta/instrumental_1.wav   --guia /ruta/vocal_2.wav /ruta/instrumental_2.wav   --out /ruta/carpeta_nueva_propio
```

La carpeta padre de cada salida debe existir y la carpeta de salida debe ser nueva; el programa rechaza una carpeta existente. Cada corrida produce `SDV.wav`, `SDI.wav` y `procedencia.json`. Si ocurre un error, pueden quedar archivos parciales o salidas incompletas: considere terminada una corrida solo si el comando devuelve 0 y existe el informe de procedencia.

Los parámetros por defecto son FFT 4096, salto 1024, Hann periódica, exponente 1.8 y bloques de 32 tramas. `--n-fft`, `--power` y `--chunk-frames` permiten cambiarlos; el salto es siempre un cuarto de la FFT. La máscara se calcula por canal y se aplica al STFT complejo de la mezcla. El archivo instrumental usa la máscara complementaria. No se corrigen automáticamente alineación, polaridad, ganancia ni frecuencia, y no se normaliza ni limita la salida.

## Pruebas

```sh
python -B pruebas_sinteticas.py
```

Ocho pruebas pasaron en el entorno indicado: reconstrucción y dos fuentes conocidas, independencia de bloques, entradas incompatibles, rechazo de mono, frecuencia incorrecta y NaN, preservación de salidas existentes, archivos cortos e impulsos en bordes. No prueban calidad perceptual ni seguridad contra procesos concurrentes maliciosos.

## Limitaciones

- Los WAV se escriben en flotante de 32 bits y pueden superar 0 dBFS. La reproducción o exportación a entero puede saturar: revise niveles antes de escuchar.
- El SNR de SDV + SDI frente al Mix verifica reconstrucción, no calidad vocal/instrumental.
- Las dos guías de Highlights disponibles son muy parecidas; su coincidencia no demuestra calidad ni diversidad de modelos.
- No se ha evaluado la separación contra fuentes originales aisladas verificadas ni mediante escucha. La ejecución concurrente, la conservación ante fallos y Android/Termux requieren validación específica. Los hashes antes y después detectan cambios de entrada, pero no garantizan inmutabilidad frente a otros procesos.
