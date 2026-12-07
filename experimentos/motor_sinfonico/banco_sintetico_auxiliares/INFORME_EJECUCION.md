<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:35d571d27a7bc4b771cce9d27fbff7e3e98af4b8e2ec43f2e7bc1a4a6f6dae37 -->

# Informe de ejecución del banco sintético aislado

## Alcance y procedencia

Diseño de referencia: commit 284c8dc861873798d3baea8531988a955690e117. Implementación inicial b338f0df8fce3126bd9938c5eee175a462a48631; código y resultados corregidos en 57eeaa442ac3bcb70e6264232efb4a0afa80a2dd. Este informe se entrega en un commit posterior de la misma rama experimental coderabbit/use-preferred-name/68ba415c.

El banco implementa W, proyección y proyección acotada, orientaciones, controles de signo y fusión fija, sin selector automático. El control de contradicción de F9 usa una etiqueta explícita del fixture; no pretende detectar contradicción en señales desconocidas. Se conservan M0/M1 y su código sin cambios. La implementación usa arreglos sintéticos y no importa ni ejecuta el motor. No se procesó audio real.

## Corrección de instrumentación

Base de la corrección: `375326a54f417363b761b3337fab0aebad324010`. Commit de código, pruebas y resultados: `21a198d9d6b22fe6d7a58cf928e65a8d03e8268c`. El presente informe se actualiza en el commit de entrega posterior.

El JSON añade `proyecciones_limitadas` en cada canal de `candidatas.<nombre>.metodos.proyeccion.cobertura_L_R`. Cuenta celdas evaluables para esa proyección y su oráculo cuyo valor anterior a la limitación es estrictamente menor que 0 o mayor que 1. Los extremos 0 y 1 no cuentan. Las celdas no evaluables siguen registradas por separado en `abstenciones`. El método W no incluye este campo.

En el fixture existente ESTEREO, una celda izquierda con Mix 0,25 produce 4 para E y −3 para B: sus máscaras objetivo quedan respectivamente en 1 y 0. Para cada candidata el conteo L/R es 1/0, y las abstenciones son 0/2. Se cotejaron los 320 conteos publicados con las proyecciones sin acotar y la validez de cada celda; al quitar el campo nuevo, el JSON coincide byte por byte con la base. Se conservan fórmulas, criterios, umbrales y fixtures.

## Entorno y pruebas

Ubuntu 26.04.1 LTS x86_64, Linux 6.18.56, Python 3.14.4, GCC 15.2.0 y NumPy 2.5.5. Sin servicios. Se utilizó un entorno virtual temporal y la versión de NumPy ya especificada por el proyecto.

Desde la carpeta banco_sintetico_auxiliares:

~~~bash
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B -m unittest -v test_banco
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B banco.py --salida /tmp/sgm-banco-conteo-a.json
OPENBLAS_NUM_THREADS=1 /tmp/sgm-banco-env/bin/python -B banco.py --salida /tmp/sgm-banco-conteo-b.json
cmp /tmp/sgm-banco-conteo-a.json /tmp/sgm-banco-conteo-b.json
~~~

- Suite final: **26 pruebas ejecutadas, 26 aprobadas, 0 fallos, 0 errores; salida 0**. Tolerancia absoluta 10⁻¹² en las comparaciones numéricas ordinarias; los estados y conteos se comparan exactamente.
- Ambas ejecuciones del banco y cmp: salida 0, resultados idénticos byte por byte. No se generan marcas de tiempo.
- Registro individual de identificadores y resultados: pruebas_ejecutadas.txt.
- Historial de la implementación inicial (fuera de esta corrección): el primer intento desde la raíz: ERROR de importación de test_banco, salida 1, por directorio de trabajo incorrecto.
- En esa implementación inicial, la primera suite en el directorio correcto: 21 ejecutadas, 19 aprobadas y 2 ERROR (F9 y F10); los tests indexaban la representación compleja como si fuera escalar. Se corrigieron los índices, conservando los resultados esperados; las siguientes suites pasaron.
- El diseño prevé algunas pruebas futuras de estrategias adaptativas y audio, no autorizadas aquí. Audio real, Termux y escucha: NOT_EXECUTED.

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

- banco.py: b8025f09533838b4fd1cc25d73b9e6f3e6f56c2cdf71dd2f8792349feca23336
- fixtures.py: fe87cdf1ca91bc663b7e3aa0efe7cfa93f21f06ef8be7efef77e384157cfb737
- test_banco.py: 804c40cb9b7bce0be8fa8c6082cd1a1ff4415500ebf048c2a8b4e83778ade7f9
- resultados_sinteticos.json: d7fe36f3f3ddb33b75b12563dd0130ee6ba86bd7180d5b5e450a00b0f223ca77
- pruebas_ejecutadas.txt: 68e284cf5020dd4a7564fb98e243c5d4b9dc200c66d833a77375404b851d8146

## Limitaciones

Los coeficientes complejos pueden no corresponder a una STFT consistente; la evidencia obtenida es algebraica y sintética. No demuestra calidad perceptual, no valida la separación acústica y no sustituye pruebas con audio real autorizado. La polaridad real de D_R es UNKNOWN. La independencia de las guías y su utilidad con canciones reales siguen UNKNOWN. No se declara ninguna candidata ganadora.

<!-- /coderabbit-ai-generated:v1 -->
