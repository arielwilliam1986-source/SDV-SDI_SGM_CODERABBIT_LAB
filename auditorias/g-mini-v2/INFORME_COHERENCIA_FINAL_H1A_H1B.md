<!-- coderabbit-ai-generated:v1 -->

# Investigación 6 — coherencia final de H1a y H1b

Base: [candidato integrado en `bb24da4`](https://github.com/arielwilliam1986-source/SDV-SDI_SGM_CODERABBIT_LAB/blob/bb24da4f6207d73c217ba76b317113af8e94a76f/auditorias/g-mini-v2/CANDIDATO_INTEGRADO_INVESTIGACION_6.md). Entrega para auditoría independiente: [candidato actualizado](./CANDIDATO_INTEGRADO_INVESTIGACION_6.md) y [diff unificado](./coherencia_final_h1a_h1b.diff) contra esa base.

- **§2.1, fila de dos entradas.** La complementariedad entre onda y espectro se atribuye solo a H1a. H1a usa pesos estáticos de Inv. 1 y bancos STFT, con una posible rama interna `waveform` sujeta a las condiciones de síntesis. H1b usa pesos de Inv. 3 y únicamente bancos STFT. La fila remite a §2.2.
- **§5.3, comparación E1.** Se desglosan H1a y H1b con esa misma distinción. Se conservan las referencias comparativas de Inv. 1, Inv. 3 e Inv. 5, el conjunto mixto, la escucha ciega y el objetivo sobre graves armónicos, ataques y coloración en las zonas de cruce. No se añaden experimentos ni parámetros.

Verifiqué que el diff se aplica sobre la base, reproduce el candidato byte por byte y se revierte exactamente. La matriz de §2.2, las formulaciones matemáticas y las soluciones de los Bloques A–D permanecen intactas. El cambio se limita a los dos pasajes y sus marcas de procedencia. No se modificaron G-mini_v2, `main`, Investigaciones 1–5, Plan Maestro, índice, código, motores ni especificaciones. No se ejecutaron motores, pruebas experimentales ni procesamiento de audio, ni se evaluaron resultados perceptuales.

Investigación 6 sigue **en investigación**, sin aprobación documental global. Se mantienen los estados «no ejecutado», «no implementado» y «no evaluado auditivamente», y C7 como `NOT_EXECUTED`.
