"""Prueba de integracion: Spark <-> HDFS <-> Kafka.
Ejecutar dentro del contenedor spark-master (ver README)."""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

HDFS = "hdfs://namenode:9000"
KAFKA = "kafka:9092"

spark = SparkSession.builder.appName("test-stack").getOrCreate()

df = spark.createDataFrame(
    [(2026, 45, "Guayas", 120), (2026, 45, "Manabi", 80), (2026, 46, "Guayas", 150)],
    ["anio", "se", "provincia", "casos"],
)

# 1) Spark -> HDFS (Parquet particionado por anio y se) -> Spark
path = f"{HDFS}/processed/test_stack"
df.write.mode("overwrite").partitionBy("anio", "se").parquet(path)
n = spark.read.parquet(path).count()
print(f"[OK] HDFS: {n} filas escritas y leidas en /processed/test_stack")

# 2) Spark -> Kafka -> Spark
msgs = df.select(
    F.col("provincia").alias("key"),
    F.to_json(F.struct("*")).alias("value"),
)
(msgs.write.format("kafka")
     .option("kafka.bootstrap.servers", KAFKA)
     .option("topic", "casos-reportados")
     .save())

back = (spark.read.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA)
        .option("subscribe", "casos-reportados")
        .option("startingOffsets", "earliest")
        .load())
print(f"[OK] Kafka: {back.count()} mensajes leidos de casos-reportados")
back.selectExpr("CAST(key AS STRING)", "CAST(value AS STRING)").show(truncate=False)

spark.stop()
