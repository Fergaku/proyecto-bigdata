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

## Contrato JSON de `alertas-riesgo`
```json
{"codigo_provincia":"16","anio_epi":2025,"semana_epi":40,"provincia":"Pastaza",
 "horizonte":"t+2 a t+4","dengue_tasa_predicha_100k":12.93,"dengue_prob_alto":0.033,
 "dengue_nivel":"bajo","dengue_ranking":5,"lepto_prob":0.31,"lepto_alerta":true,
 "modelo":"gbt","generado_en":"2026-12-12T13:20:48Z"}
```
- `dengue_ranking`: posición entre las 24 provincias por tasa predicha (riesgo absoluto, para priorizar).
- `dengue_nivel`: riesgo respecto a la historia de la propia provincia.
  - alto: probabilidad ≥ umbral elegido en 2024.
  - medio: tasa predicha > p75 de la provincia.
  - bajo: el resto.
  Por eso una provincia puede estar 1.ª en el ranking con nivel "bajo": la Amazonía tiene tasas altas habituales.
- `lepto_alerta`: probabilidad de al menos un caso en t+2..t+4 ≥ umbral (orientado a recall).
