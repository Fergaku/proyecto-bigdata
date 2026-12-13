"""Muestra el esquema y una fila de la tabla historica en HDFS, para saber que columnas de casos y
lluvia existen y poder agregarlas a las alertas de streaming_alertas.py.

Copiar a spark/ y ejecutar:
  docker compose exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 \
    --conf spark.jars.ivy=/tmp/ivy /opt/app/ver_esquema.py
"""
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("ver_esquema").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
df = spark.read.parquet("hdfs://namenode:9000/processed/provincia_semana")
df.printSchema()
df.limit(1).show(1, truncate=False, vertical=True)
print("filas:", df.count())
spark.stop()
