<!-- coderabbit-ai-generated:v1 -->

# Banco sintético aislado de candidatas auxiliares

Banco experimental basado en el diseño del commit 284c8dc861873798d3baea8531988a955690e117. Opera únicamente con coeficientes complejos artificiales en arreglos estéreo; no abre archivos de audio ni importa el motor o sus máscaras. No incorpora un selector automático. Los coeficientes individuales no garantizan una STFT consistente: estas pruebas no demuestran separación acústica ni calidad perceptual.

## Requisitos y ejecución

Python 3 y NumPy; en Ubuntu se verificaron Python 3.14.4 y NumPy 2.5.5, versión ya declarada por el proyecto. Desde esta carpeta:

~~~bash
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v test_banco
OPENBLAS_NUM_THREADS=1 python -B banco.py --salida resultados_nuevos.json
~~~

La segunda orden crea un archivo nuevo y falla si ya existe. Si se omite --salida, el JSON se imprime en la salida estándar. Todas las entradas se generan internamente; no se necesitan canciones ni manifiestos.

## Archivos

- banco.py: proyección real, versión acotada, máscara W, orientación, controles y métricas.
- fixtures.py: definiciones deterministas F1–F12, estéreo, fase y batería de amplitudes/fases.
- test_banco.py: pruebas unitarias independientes.
- resultados_sinteticos.json: datos completos generados, métricas, cobertura y hashes por fixture.
- pruebas_ejecutadas.txt: salida individual de la suite ejecutada.
- INFORME_EJECUCION.md: inventario, resultados, limitaciones y hashes de entrega.

En JSON, un arreglo complejo se representa por canal como [matriz_real, matriz_imaginaria]; las máscaras se organizan como [canal, frecuencia, trama]. Un valor null indica que no pudo evaluarse. Los índices de las métricas por canal son [frecuencia, trama]; los de abstención son [canal, frecuencia, trama].

La etiqueta CONTRADICCION y el control ABSTENER de F9 proceden de su definición conocida, y no identifican automáticamente contradicciones en entradas desconocidas. Las medias de máscaras son controles con pesos fijos, no un selector de candidatas.

La ruta de uso para audio real y la integración en el motor quedan fuera de esta entrega.
