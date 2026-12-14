# Flujo en tiempo real: Kafka → Spark Structured Streaming → alertas-riesgo

Probado en local (12-dic-2026) con Kafka 4.0 en modo KRaft y Spark 4.0: 3 semanas de 2025 reproducidas → 72 alertas publicadas en `alertas-riesgo` y guardadas en Parquet.

## Qué es real y qué es simulado
- **Real:** los valores de cada mensaje salen de `/processed/provincia_semana` (gacetas MSP, CHIRPS, Open-Meteo, Sentinel-1), partición de prueba 2025–2026, que el modelo no vio al entrenar.
- **Simulado:** el tiempo. Cada semana epidemiológica se envía cada N segundos, como si las fuentes la publicaran en ese momento.
- **Simplificación:** los rezagos (lluvia de 1 a 4 semanas antes, casos previos) vienen ya calculados por el batch. Ninguno usa información posterior a la semana t.

## Piezas
| Archivo | Qué hace |
|---|---|
| `spark/productor_kafka.py` | Lee las semanas de 2025–2026 y publica en `clima` y `casos-reportados` (JSON, una fila por provincia, con la provincia como key). |
| `spark/streaming_alertas.py` | Consume ambos tópicos y une las dos mitades por provincia y semana. Cuando llegan las 24 provincias de una semana, aplica los modelos de `/models` con los umbrales elegidos en 2024. Publica en `alertas-riesgo` y guarda una copia en `/processed/alertas` (Parquet por año y semana). |

## Orden de ejecución (en dos terminales)
Requisitos previos: haber corrido `cargar_hdfs.sh`, `batch_integracion.py` y `entrenar_modelos.py`.

```bash
DC="docker compose -f docker-compose.yml -f docker-compose.spark.yml"
PKG=org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2   # = SPARK_KAFKA_PACKAGE del .env

# Terminal 1: consumidor (se queda escuchando)
$DC exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 \
  --packages $PKG /opt/app/streaming_alertas.py

# Terminal 2: productor (una semana cada 10 s; --max-semanas 5 para una demo corta)
$DC exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 \
  --packages $PKG /opt/app/productor_kafka.py --segundos 10 --desde 2025-30 --max-semanas 5
```
- El consumidor arranca leyendo solo mensajes nuevos. Para releer todo lo que ya está en los tópicos, usa `--desde-inicio`.
- Para empezar de cero, borra el checkpoint: `hdfs dfs -rm -r /processed/streaming /processed/alertas`.
- Los mensajes se pueden ver en kafka-ui: http://localhost:8085.

## Contrato JSON de `alertas-riesgo` (v2, 14-dic-2026: brote según el canal endémico)
```json
{"codigo_provincia":"08","anio_epi":2025,"semana_epi":40,"provincia":"Esmeraldas","horizonte":"t+2 a t+4",
 "evento":"brote = casos sobre el canal endémico (media + 2 DE, 2020-2024)",
 "dengue_prob_brote":0.177,"dengue_nivel":"alto","dengue_ranking":4,"dengue_tasa_predicha_100k":16.11,
 "lepto_prob_brote":0.225,"lepto_nivel":"alto","lepto_ranking":7,
 "modelo_dengue":"gbt","modelo_lepto":"rf","generado_en":"2026-12-14T02:42:07Z"}
```
- **Brote** (Instrucciones.pdf 4.5): casos de la semana sobre el canal endémico de la provincia = media + 2 DE de esa
  semana epidemiológica (±1 semana) en 2020–2024, y al menos 1 caso. Dengue en tasa por 100 000 hab.; leptospirosis en casos.
- `*_prob_brote`: probabilidad de que haya al menos una semana de brote entre t+2 y t+4.
- `*_nivel`: alto = probabilidad ≥ umbral F1; medio = ≥ umbral F2 (prioriza recall); bajo = resto. Umbrales elegidos con
  validación móvil (2023 y 2024), nunca con la prueba.
- `*_ranking`: posición entre las 24 provincias por probabilidad de brote (para priorizar la intervención).
- `dengue_tasa_predicha_100k`: tasa sumada t+2..t+4 predicha por la regresión (contexto, no define el nivel).
- El dashboard (fuentes.py) sigue aceptando el contrato anterior (`dengue_prob_alto`, `lepto_alerta`).
