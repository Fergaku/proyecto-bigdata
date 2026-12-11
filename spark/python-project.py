from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("ProyectoBigData") \
    .master("local[*]") \
    .getOrCreate()

datos = [
    (1, "Java", 90),
    (2, "Python", 95),
    (3, "Spark", 100)
]

df = spark.createDataFrame(
    datos,
    ["id", "lenguaje", "calificacion"]
)

df.show()

spark.stop()