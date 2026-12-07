<!-- coderabbit-ai-generated:v1 -->

# Informe de ejecución del banco sintético aislado

## Alcance y procedencia

Diseño de referencia: commit 284c8dc861873798d3baea8531988a955690e117. Implementación inicial b338f0df8fce3126bd9938c5eee175a462a48631; código y resultados corregidos en 57eeaa442ac3bcb70e6264232efb4a0afa80a2dd. Este informe se entrega en un commit posterior de la misma rama experimental coderabbit/use-preferred-name/68ba415c.

El banco implementa W, proyección y proyección acotada, orientaciones, controles de signo y fusión fija, sin selector automático. El control de contradicción de F9 usa una etiqueta explícita del fixture; no pretende detectar contradicción en señales desconocidas. Se conservan M0/M1 y su código sin cambios. La implementación usa arreglos sintéticos y no importa ni ejecuta el motor. No se procesó audio real.

## Entorno y pruebas

Ubuntu 26.04.1 LTS x86_64, Linux 6.18.56, Python 3.14.4, GCC 15.2.0 y NumPy 2.5.5. Sin servicios. Se utilizó un entorno virtual temporal y la versión de NumPy ya especificada por el proyecto.

Desde la carpeta banco_sintetico_auxiliares:

~~~bash
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B -m unittest -v test_banco
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B banco.py --salida /tmp/sgm-banco-v2a.json
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B banco.py --salida /tmp/sgm-banco-v2b.json
cmp /tmp/sgm-banco-v2a.json /tmp/sgm-banco-v2b.json
~~~

- Suite final: **25 pruebas ejecutadas, 25 aprobadas, 0 fallos, 0 errores; salida 0**. Tolerancia absoluta 10⁻¹² en las comparaciones numéricas ordinarias; los estados y conteos se comparan exactamente.
- Ambas ejecuciones del banco y cmp: salida 0, resultados idénticos byte por byte. No se generan marcas de tiempo.
- Registro individual de identificadores y resultados: pruebas_ejecutadas.txt.
- Primer intento desde la raíz: ERROR de importación de test_banco, salida 1, por directorio de trabajo incorrecto.
- Primera suite en el directorio correcto: 21 ejecutadas, 19 aprobadas y 2 ERROR (F9 y F10); los tests indexaban la representación compleja como si fuera escalar. Se corrigieron los índices, conservando los resultados esperados; las siguientes suites pasaron.
- El diseño prevé algunas pruebas futuras de estrategias adaptativas y audio, no autorizadas aquí. Termux y escucha: NOT_EXECUTED.

## Inventario y resultados

| Fixture | Objetivo y resultado observado |
|---|---|
| F1–F4 | C, D_K, E y C+D_K individualmente: las comprobaciones esperadas pasaron. |
| F5–F8 | A−B, D_R, B y A−D_R: las comparaciones sintéticas esperadas pasaron. |
| F9 | Contradicción declarada; el control registró CONTRADICCION y ABSTENER. No se infiere cuál guía es correcta. |
| F10 normal e invertida | Las diferencias esperadas entre R+, R− y B pasaron; no se selecciona signo. |
| F11 | Media de W con una guía correcta y una degradada: 0,288093; con tres copias de la degradada: 0,182140. |
| F12 | Máscaras repetidas iguales conservaron su valor. |
| ESTEREO | Oráculo L EVALUABLE y R PARCIALMENTE_EVALUABLE; cambiar L no cambió las métricas de R. |
| FASE | Con guía 0,5i, proyección 0 y W ≈0,190233; para guía 0,5 ambas 0,5. |
| BATERIA | 16×16 combinaciones de valores y fases por canal; ambos canales parcialmente evaluables. |

Son **16 fixtures con nombre**, contando las dos variantes F10 y la batería. Sus entradas, hashes, máscaras, métricas y resultados por celda y canal están en resultados_sinteticos.json.

## Cobertura y métricas observadas

Para la candidata histórica E con W, F1–F12 y FASE tuvieron 1/1 celdas evaluables por canal. ESTEREO tuvo L 4/4 y R 2/4; BATERIA tuvo L 228/256 y R 228/256. Las celdas restantes se registran como abstenciones con sus motivos; sus valores no se usan para calcular métricas.

En F12, para cada canal, el error cuadrático de la fuente vocal fue 0 y las energías de fuga vocal e instrumental fueron 0,0625; la fuga vocal relativa conjunta fue 0,25. Una reconstrucción exacta de la suma no prueba separación perfecta. Las métricas de todas las demás candidatas y el resumen conjunto están en el JSON, con numeradores, denominadores e índices evaluados.

## Integridad SHA-256

- banco.py: 199bd475bb7febd9d6247b96657f9766c7660b08503d6dc8256557c92d2a9508
- fixtures.py: fe87cdf1ca91bc663b7e3aa0efe7cfa93f21f06ef8be7efef77e384157cfb737
- test_banco.py: 2d6671aefa46369c8c55e79c82ddf98c7f588c3c8b49196d640139c173e5cf31
- resultados_sinteticos.json: 9daa45ff129ab555284e8e95217d079f3acf96d80251af81e780b004ebcca785
- pruebas_ejecutadas.txt: 14922561f0cd3879861b51b59c1c6f2ef41f8517139b7802db40491973c76e19

## Limitaciones

Los coeficientes complejos pueden no corresponder a una STFT consistente; la evidencia obtenida es algebraica y sintética. No demuestra calidad perceptual, no valida la separación acústica y no sustituye pruebas con audio real autorizado. La polaridad real de D_R es UNKNOWN. La independencia de las guías y su utilidad con canciones reales siguen UNKNOWN. No se declara ninguna candidata ganadora.
