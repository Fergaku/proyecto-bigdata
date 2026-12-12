"""Productor Kafka: simula la llegada semanal de datos reales de 2025-2026.

Qué es real y qué es simulado (para el informe):
  - Los valores son reales: salen de /processed/provincia_semana (gacetas MSP, CHIRPS, Open-Meteo,
    Sentinel-1), partición 'prueba' (2025-2026), que el modelo nunca vio al entrenar.
  - Lo simulado es el tiempo: cada semana epidemiológica se publica cada --segundos segundos,
    como si el MSP y las fuentes climáticas la entregaran en ese momento.
  - Simplificación: cada mensaje lleva los rezagos ya calculados por el batch (lo que el sistema
    "sabe" en la semana t). Ninguno usa información posterior a t.

Tópicos (creados por kafka-init en docker-compose.yml):
  casos-reportados : dengue y leptospirosis de la semana t y sus rezagos (una fila por provincia)
  clima            : lluvia, temperatura, humedad y agua Sentinel-1 de la semana t y sus rezagos

Ejecutar dentro del clúster (usa el conector Kafka de Spark, sin librerías extra):
  docker compose -f docker-compose.yml -f docker-compose.spark.yml exec spark-master \\
    /opt/spark/bin/spark-submit --master spark://spark-master:7077 \\
    --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2 /opt/app/productor_kafka.py --segundos 10
"""
from __future__ import annotations

import argparse
import time

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

LLAVE = ["codigo_provincia", "provincia", "anio_epi", "semana_epi", "fecha_inicio"]
CASOS = ["poblacion_inec", "densidad_hab_km2", "dengue_tasa_100k", "dengue_metodo", "dengue_fuente_tasa",
         "dengue_tasa_semana", "dengue_tasa_lag1", "dengue_tasa_lag2", "dengue_tasa_lag3", "dengue_tasa_lag4",
         "lepto_casos", "lepto_metodo", "lepto_definicion",
         "lepto_casos_semana", "lepto_casos_lag1", "lepto_casos_lag2", "lepto_casos_lag3", "lepto_casos_lag4"]
CLIMA = ["lluvia_mm", "lluvia_lag1", "lluvia_lag2", "lluvia_lag3", "lluvia_lag4", "lluvia_4sem_mm",
         "temperatura_media_c", "temperatura_lag1", "temperatura_lag2",
         "humedad_relativa_media_pct", "humedad_lag1", "humedad_lag2",
         "s1_agua_nueva_pct", "s1_agua_lag1", "s1_agua_lag2", "s1_estado"]


def mensajes(df, campos, fuente):
    """key = provincia (las 3 particiones del tópico reparten provincias); value = JSON de la fila."""
    return df.select(F.col("codigo_provincia").alias("key"),
                     F.to_json(F.struct(*LLAVE, *campos, F.lit(fuente).alias("fuente_mensaje"),
                                        F.current_timestamp().alias("enviado_en"))).alias("value"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default="hdfs://namenode:9000/processed/provincia_semana")
    ap.add_argument("--bootstrap", default="kafka:9092")
    ap.add_argument("--segundos", type=float, default=10.0, help="pausa entre semanas")
    ap.add_argument("--desde", default="2025-1", help="primera semana a enviar, formato AAAA-S")
    ap.add_argument("--max-semanas", type=int, default=0, help="0 = todas")
    args = ap.parse_args()

    spark = SparkSession.builder.appName("productor_kafka_replay_2025_2026").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    df = (spark.read.parquet(args.entrada).filter(F.col("particion") == "prueba")
          .withColumn("fecha_inicio", F.col("fecha_inicio").cast("string"))
          .coalesce(1).cache())  # tabla pequeña: se agrupa para no leer cientos de particiones por envío
    anio0, sem0 = map(int, args.desde.split("-"))
    semanas = [(r.anio_epi, r.semana_epi) for r in
               df.select("anio_epi", "semana_epi").distinct().orderBy("anio_epi", "semana_epi").collect()
               if (r.anio_epi, r.semana_epi) >= (anio0, sem0)]
    if args.max_semanas:
        semanas = semanas[:args.max_semanas]
    print(f"Semanas a reproducir: {len(semanas)} ({semanas[0]} a {semanas[-1]}), una cada {args.segundos} s")

    for anio, semana in semanas:
        fila = df.filter((F.col("anio_epi") == anio) & (F.col("semana_epi") == semana))
        for topico, campos, fuente in (("clima", CLIMA, "CHIRPS / Open-Meteo ERA5 / Sentinel-1"),
                                       ("casos-reportados", CASOS, "Gacetas MSP")):
            (mensajes(fila, campos, fuente).write.format("kafka")
             .option("kafka.bootstrap.servers", args.bootstrap).option("topic", topico).save())
        print(f"[enviado] {anio}-SE{semana:02d}: {fila.count()} provincias a 'clima' y 'casos-reportados'", flush=True)
        time.sleep(args.segundos)
    spark.stop()


if __name__ == "__main__":
    main()
