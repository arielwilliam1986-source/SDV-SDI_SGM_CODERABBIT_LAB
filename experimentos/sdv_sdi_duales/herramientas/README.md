<!-- coderabbit-ai-generated:v1 -->

# Motores duales SDV/SDI — herramientas experimentales

Estos dos modos comparten lectura, síntesis y procedencia. `propio` usa las log-razones y el suavizado del motor propio 0.1.0; `fusion` usa las funciones del prototipo de fusión 0.1.0. El motor de fusión combina métodos inspirados en otros motores; no los ejecuta íntegramente. Las salidas requieren evaluación perceptual. No hay una garantía de calidad o de uso en producción.

## Requisitos y entradas

El código utiliza Python y las dependencias indicadas en `requirements.txt`, tomadas del prototipo existente. Se verificó en Ubuntu 26.04.1, Python 3.14.4, NumPy 2.5.5 y soundfile 0.14.0. Android/Termux no se probó.

El manifiesto indica 17 rutas distintas:

- Mix estéreo.
- Dos modelos Reverb Removal, cada uno con A (Restored), B (Instrument), D (NoReverb).
- Dos modelos Karaoke, cada uno con C (Back), D (Lead), E (Vocals Full).
- Dos instrumentales de apoyo para SDV y dos vocales de apoyo para SDI.

El manifiesto no impone nombres de modelo; registre la procedencia real. Sus rutas relativas se resuelven desde la carpeta donde esté el manifiesto. `manifiesto_ejemplo.json` usa los nombres y carpetas de Highlights; copie ese JSON a la raíz que contiene esos archivos o edite sus rutas. Las entradas han de tener la misma duración exacta en muestras, frecuencia y dos canales. Se comprueba geometría, datos finitos y hashes, pero no se demuestra alineación, polaridad, calidad o procedencia del Mix mediante estas comprobaciones.

## Preparación y ejecución

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e4c99bb846b2b08c0886807fa494e216d07d37f099fa0abb38ed7c2a03e6f2bd -->

python motor_propio_dual.py --manifiesto /ruta/a/manifiesto.json --out /ruta/nueva/propio
python motor_fusion_dual.py --manifiesto /ruta/a/manifiesto.json --out /ruta/nueva/fusion

<!-- /coderabbit-ai-generated:v1 -->
python -B pruebas_duales.py
```

El directorio padre de la salida debe existir y el directorio de salida debe ser nuevo. Un error puede dejar archivos incompletos: una ejecución terminada tiene código de salida 0 y `procedencia.json`. El manifiesto y las rutas deben corresponder a archivos autorizados. No se modifican las entradas, no se usan los archivos SDV/SDI parciales preexistentes ni se aplican normalización, limitación, EQ, resampling, downmix, dither o correcciones automáticas de alineación, ganancia o polaridad.

## Arquitectura y parámetros

Por canal, con FFT 4096, salto 1024, ventana Hann periódica, 32 tramas y exponente 1,8:

1. Para cada modelo Reverb, construir dos pares de guías vocal/instrumental: `(Mix−B, B)` y `(Mix−A+D, A−D)`. Cada par genera su máscara; se promedian las dos alternativas dentro del modelo y después los modelos.
2. Para cada modelo Karaoke, construir alternativas vocales `E` y `C+D`, cada una con complemento `Mix−vocal`. No se suman E y C+D. Cada alternativa genera su máscara instrumental; se promedian dentro del modelo y después los modelos.
3. Para SDV, los dos instrumentales de apoyo generan sus complementos vocales a partir del Mix. Para SDI, los dos vocales de apoyo generan sus complementos instrumentales. Los apoyos de cada rama se combinan con la función de máscara del motor correspondiente.
4. Por defecto cada máscara final combina 75 % de la familia principal y 25 % de los apoyos. Este peso es **heurístico**, no fue optimizado ni validado por escucha. `--peso-principal 1` permite comparar con la familia principal sola. Los parámetros heredados se mantienen.
5. Se aplican ambas máscaras independientes al espectro del Mix y se sintetiza en estéreo. La diferencia `Mix − SDV − SDI` se escribe como tercer WAV. No se fuerza que las dos salidas sean complementarias.

Los resultados incluyen `SDV.wav`, `SDI.wav`, `residual.wav` y `procedencia.json`. Los WAV son float de 32 bits. El residual y el cierre de tres archivos miden coherencia de reconstrucción; no prueban pureza ni fidelidad perceptual. Los pesos y las alternativas de un mismo modelo no son evidencia independiente.

Los archivos `diagnostico_highlights.py` y `verificar_duales.py` conservan los scripts usados en este entorno: dependen de sus rutas de workspace originales. Los JSON contienen resultados y hashes; los WAV de entrada no se distribuyen en este paquete.
