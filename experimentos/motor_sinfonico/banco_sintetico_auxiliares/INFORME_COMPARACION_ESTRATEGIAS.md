<!-- coderabbit-ai-generated:v1 -->

# Informe: comparación sintética de estrategias auxiliares

## Dictamen y alcance

Implementación aislada de N01–N12 y estrategias fijas para revisión independiente de Cris y aprobación de Will. Base: commit ed15c71c674fd588b247543fce65cefe1fc70ea2 de coderabbit/use-preferred-name/68ba415c. El commit que contiene este informe es el de entrega; su SHA puede obtenerse mediante el historial de Git del archivo. No se declara una ganadora.

Se añaden exclusivamente, dentro de esta carpeta: estrategias_combinacion.py, fixtures_combinacion.py, comparar_combinacion.py, test_estrategias_combinacion.py, resultados_combinacion_sinteticos.json, pruebas_combinacion_ejecutadas.txt y este informe. Los históricos permanecen como antecedente.

## Arquitectura y controles

- fixtures_combinacion crea N01–N11 y dos casos de N12 (13 instancias), junto con entradas serializadas, parámetros, errores, expectativas anteriores y hashes de entradas. Ningún fixture histórico se modificó.
- estrategias_combinacion recibe X, guías y configuración predeclarada. Forma K, R+, R− y A−B; calcula W o P de forma independiente con funciones del banco anterior, orienta las máscaras y combina votos fijos. El catálogo contiene 31 estrategias: individuales, pares con 25/75, 50/50 y 75/25, duplicación, seis votos y dos familias.
- ESTRICTA exige todos los votos positivos de cada grupo y familia. RENORMALIZADA usa únicamente votos válidos y muestra los pesos efectivos; en la agrupación registra por separado votos dentro de cada familia y pesos externos. Una máscara inválida se serializa como null, nunca se sustituye por una máscara inventada. Los ceros internos son sumandos para votos excluidos y pesos efectivos nulos, no señales ni máscaras válidas.
- comparar_combinacion genera primero máscaras y después evalúa con V/I y proyección ORACULO_NO_DESPLEGABLE. Publica métricas por canal y suma de numeradores/denominadores, cobertura nativa y evaluable, motivos, índices, energía incluida/excluida, fases, pesos, votos y conteos de proyecciones limitadas. La comparación de ocho pares y la de ambas políticas por estrategia se recalculan en su intersección; cobertura vacía se identifica NO_EVALUABLE. Los conteos de proyección son por voto, no se suman como celdas únicas.
- El cierre de mezcla se informa como control algebraico, no como calidad de separación. Las candidatas A, D_R, A−B, R+ y R− conservan sus orientaciones hipotéticas. Polaridad real D_R: UNKNOWN.

**Exclusión del oráculo:** calculate tiene firma (x, guides, spec, method, policy); no recibe fuentes, etiquetas ni métricas. Una prueba inspecciona la firma, nombres y módulos importados del archivo de estrategias. La evaluación se invoca después de construir todas las máscaras. El banco importado carga el módulo histórico fixtures, pero las estrategias no llaman a cases ni acceden a sus fuentes. Esto verifica la separación en la implementación actual; no prueba propiedades de futuras modificaciones. No se importa ni ejecuta el motor principal.

## Ejecución y entorno

Ubuntu 26.04.1 LTS x86_64, Linux 6.18.56, Python 3.14.4, GCC 15.2.0, NumPy 2.5.5; sin servicios. Entorno virtual temporal con la versión de NumPy declarada por el repositorio. Directorio de ejecución: esta carpeta.

Comandos ejecutados:

~~~bash
OPENBLAS_NUM_THREADS=1 /tmp/sgm-combinacion-env/bin/python -B -m unittest -v test_banco
OPENBLAS_NUM_THREADS=1 /tmp/sgm-combinacion-env/bin/python -B -m unittest -v test_estrategias_combinacion
OPENBLAS_NUM_THREADS=1 /tmp/sgm-combinacion-env/bin/python -B comparar_combinacion.py --salida /tmp/sgm-combinacion-final-a.json
OPENBLAS_NUM_THREADS=1 /tmp/sgm-combinacion-env/bin/python -B comparar_combinacion.py --salida /tmp/sgm-combinacion-final-b.json
cmp /tmp/sgm-combinacion-final-a.json /tmp/sgm-combinacion-final-b.json
~~~

- Suite histórica: **26 pruebas, 26 aprobadas, 0 fallos, 0 errores, salida 0**. Ejecutada antes del último ajuste a las trazas del módulo nuevo; sus archivos y entradas permanecieron intactos.
- Suite nueva final: **20 pruebas, 20 aprobadas, 0 fallos, 0 errores, salida 0**. Las dos versiones intermedias de la suite nueva también pasaron, con 19 pruebas cada una. No hubo fallos observados en estas ejecuciones.
- Ambos informes y cmp: salida 0, resultados byte por byte idénticos. El registro completo de ambas suites está en pruebas_combinacion_ejecutadas.txt.
- Las cifras redondeadas del diseño W(0,2) y W(0,5i) se cotejaron con sus fórmulas; las diferencias fueron inferiores a 10⁻¹². Las aserciones de estos casos usan esa tolerancia, no un umbral perceptual.

## Observaciones sintéticas

| Caso | Resultado observado | Alcance |
|---|---|---|
| N01, proyección | C/E=0,35; C/E/E/E≈0,275 frente a oráculo 0,5. | Duplicar la guía degradada empeoró esta celda. |
| N02/N03, proyección | Error medio de máscara individual E=0,30 en ambos; media E/K=0,30 en N02 y 0,15 en N03. | El error compartido no desaparece; los errores cruzados compensan en parte en este fixture. |
| N04, proyección | E/B=0,35; seis votos≈0,266667; dos familias=0,325. | El presupuesto de votos modifica la salida; ninguna agrupación garantiza calidad. |
| N06 | C/E estricta 3/4 y renormalizada 4/4 en cada canal. | Se registra el voto único donde falta una guía, y se compara en cobertura común. |
| N08 | E: W≈0,190233; P=0. E/K: W≈0,345117; P=0,25. | Fase y método producen respuestas distintas. |
| N12 | Según el signo sintético, una reconstrucción es 0,5 y la otra 1,1; P limita la segunda. | No identifica la polaridad de una guía real. |

Estos resultados son específicos de los coeficientes y comparaciones fijados; no se ajustaron pesos con el oráculo ni se declara un ganador.

## Integridad y hashes

Los siguientes archivos protegidos se cotejan con Git en la base y no tienen cambios. SHA-256:

- banco.py: b8025f09533838b4fd1cc25d73b9e6f3e6f56c2cdf71dd2f8792349feca23336
- fixtures.py: fe87cdf1ca91bc663b7e3aa0efe7cfa93f21f06ef8be7efef77e384157cfb737
- test_banco.py: 804c40cb9b7bce0be8fa8c6082cd1a1ff4415500ebf048c2a8b4e83778ade7f9
- resultados_sinteticos.json: d7fe36f3f3ddb33b75b12563dd0130ee6ba86bd7180d5b5e450a00b0f223ca77
- pruebas_ejecutadas.txt: 68e284cf5020dd4a7564fb98e243c5d4b9dc200c66d833a77375404b851d8146
- README.md: e46ea64b142dede94d874d8c3be6311ca9e3d090b91ee824d2fcc9c3f69dac6d
- INFORME_EJECUCION.md: af953d02b243ed649cc263f82e9fd77846d64c6ad70896ab4d9a4810e4af6729
- ../DISENO_BANCO_SINTETICO_AUXILIARES.md: 2c7e8e9d5f7b696274d6726144063c209a684164161031cf378605fa036f88b9
- DISENO_COMPARACION_ESTRATEGIAS_COMBINACION.md: 40df0373074219594552856d58e93e8e5a0e5d491c2532ff00569728f1005896

Archivos nuevos y evidencia:

- estrategias_combinacion.py: 920c9afab8503ada6bcf8a71a7eba6a16e1dda6d090f75614317af15972365ce
- fixtures_combinacion.py: d32770471814749e159138e05565ec3dfc982ea68a3435048875bad83643f19b
- comparar_combinacion.py: 2e12f6406892b15202573b699f9ff90073e208e3e38aceab6cf28738f3a25a50
- test_estrategias_combinacion.py: ec847f15d47b1d17775550bdafe8c858dc5f0d9efee286b04a0bfd80bad45b12
- resultados_combinacion_sinteticos.json: fa0754ea3c72f52a82362ba83a15063595a7c12dee51288f4c0da2a67521b9ee
- pruebas_combinacion_ejecutadas.txt: 47fef45d073cb1dc26bf7c19adf709d6af7c60e8a726f28ae00492f4cf2d6b12

## Limitaciones y próximos pasos

Los coeficientes complejos independientes no garantizan una STFT realizable. La comprobación es algebraica y sintética: no valida separación acústica ni calidad auditiva. Error compartido y dependencia de modelos reales siguen UNKNOWN; compatibilidad Termux UNKNOWN. Procesamiento de canciones, lectura de WAV/FLAC reales, escucha e integración con el motor: NOT_EXECUTED. M0/M1/M2 y perfiles no se modificaron.

El siguiente paso es la auditoría independiente de los cálculos, coberturas y trazas. Cualquier implementación en el motor o experimento con audio requiere una autorización independiente.
