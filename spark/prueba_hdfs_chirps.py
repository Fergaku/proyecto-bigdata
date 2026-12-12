"""Prueba de integración Spark <-> HDFS con datos reales del proyecto.

Lee la lluvia semanal CHIRPS por provincia (24 provincias x semanas epidemiológicas 2020-2026)
desde HDFS, comprueba que llegó completa y escribe un resumen anual en Parquet en /processed.

Ejecutar dentro del clúster:
  docker compose exec spark-master /opt/spark/bin/spark-submit \
      --master spark://spark-master:7077 /opt/app/prueba_hdfs_chirps.py
"""
from pyspark.sql import SparkSession, functions as F

ENTRADA = "hdfs://namenode:9000/raw/chirps/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv"
SALIDA = "hdfs://namenode:9000/processed/prueba/lluvia_anual_provincia"

spark = SparkSession.builder.appName("prueba_hdfs_chirps").getOrCreate()

df = (spark.read.option("header", True).option("escape", '"').option("inferSchema", True)
      .csv(ENTRADA)
      .select("codigo_provincia", "provincia", "anio_epi", "semana_epi", "fecha_inicio",
              "lluvia_acumulada_mm"))

print("Esquema leído desde HDFS:")
df.printSchema()
filas = df.count()
provincias = df.select("codigo_provincia").distinct().count()
print(f"Filas: {filas} | provincias distintas: {provincias} | particiones: {df.rdd.getNumPartitions()}")

duplicados = df.groupBy("codigo_provincia", "anio_epi", "semana_epi").count().filter("count > 1").count()
print(f"Claves provincia-año-semana duplicadas: {duplicados}")

anual = (df.groupBy("anio_epi", "codigo_provincia", "provincia")
         .agg(F.count("*").alias("semanas"),
              F.round(F.sum("lluvia_acumulada_mm"), 1).alias("lluvia_total_mm"))
         .orderBy("anio_epi", "codigo_provincia"))
anual.filter(F.col("provincia").isin("Guayas", "Los Ríos", "Pichincha")).show(30, truncate=False)

anual.write.mode("overwrite").parquet(SALIDA)
print(f"[OK] Resumen anual escrito en {SALIDA}")
spark.stop()
