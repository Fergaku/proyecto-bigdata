"""Spark Structured Streaming: Kafka (casos-reportados + clima) -> riesgo -> Kafka alertas-riesgo.

Flujo de cada micro-lote:
  1. Lee los mensajes nuevos de 'casos-reportados' y 'clima' (JSON enviados por productor_kafka.py).
  2. Junta ambas mitades por provincia y semana. Una semana se procesa cuando llegaron las 24
     provincias; lo incompleto queda en espera (en memoria del driver) hasta el siguiente micro-lote.
  3. Prepara las mismas variables que en el entrenamiento (entrenar_modelos.preparar), añade la posición
     de la semana en el canal endémico (límite de 2020-2024 del batch) y aplica los modelos de /models.
  4. Probabilidad de BROTE en t+2..t+4 (canal endémico, media + 2 DE) para dengue y leptospirosis, y nivel:
       alto  = prob >= umbral F1 · medio = prob >= umbral F2 · bajo = resto
     (umbrales elegidos con validación móvil 2023-2024; ver entrenar_modelos.py). Ranking por probabilidad.
  5. Publica una alerta por provincia en 'alertas-riesgo' y guarda una copia en HDFS
     (/processed/alertas, Parquet particionado por año y semana) para el dashboard.

Ejecutar dentro del clúster (dejarlo corriendo y lanzar el productor en otra terminal):
  docker compose -f docker-compose.yml -f docker-compose.spark.yml exec spark-master \\
    /opt/spark/bin/spark-submit --master spark://spark-master:7077 \\
    --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2 /opt/app/streaming_alertas.py
"""
from __future__ import annotations

import argparse
import json

from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from entrenar_modelos import CLIMA, preparar

LLAVE = ["codigo_provincia", "anio_epi", "semana_epi"]
pendientes: dict[str, DataFrame | None] = {"casos-reportados": None, "clima": None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hdfs", default="hdfs://namenode:9000")
    ap.add_argument("--bootstrap", default="kafka:9092")
    ap.add_argument("--modelo-tasa", default="rf", help="rf o gbt (regresión: ranking)")
    ap.add_argument("--modelo-dengue", default=None, help="rf o gbt (brote de dengue); por defecto, el elegido en validación")
    ap.add_argument("--modelo-lepto", default=None, help="rf o gbt (brote de leptospirosis); por defecto, el elegido")
    ap.add_argument("--desde-inicio", action="store_true", help="leer los tópicos desde el principio")
    ap.add_argument("--segundos", type=int, default=5, help="intervalo entre micro-lotes")
    args = ap.parse_args()
    H = args.hdfs

    spark = SparkSession.builder.appName("streaming_alertas_riesgo").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    # --- Artefactos del batch: modelos, umbrales de decisión y umbrales de nivel por provincia ---
    metricas = json.loads("\n".join(r.value for r in spark.read.text(f"{H}/models/metricas", wholetext=True).collect()))
    alg = {"dengue": args.modelo_dengue or metricas["dengue_brote"]["algoritmo_elegido"],
           "lepto": args.modelo_lepto or metricas["lepto_brote"]["algoritmo_elegido"]}
    def _u(e):  # «umbral_medio/alto» = regla vigente; *_f2/_f1 = métricas antiguas (compatibilidad)
        b = metricas[f"{e}_brote"][alg[e]]
        return b.get("umbral_medio", b["umbral_medio_f2"]), b.get("umbral_alto", b["umbral_alto_f1"])
    umbral = {e: _u(e) for e in alg}
    modo_tasa = metricas["dengue_regresion"][args.modelo_tasa].get("modo_elegido", "directo")
    m_tasa = PipelineModel.load(f"{H}/models/dengue_regresion_{args.modelo_tasa}")
    m_brote = {e: PipelineModel.load(f"{H}/models/{e}_brote_{alg[e]}") for e in alg}
    historico = spark.read.parquet(f"{H}/processed/provincia_semana")
    canal = (historico.select("codigo_provincia", "semana_epi", "dengue_canal_limite", "lepto_canal_limite")
             .distinct().cache())  # límites del canal endémico (2020-2024), por provincia y semana
    n_provincias = historico.select("codigo_provincia").distinct().count()
    # El esquema de los mensajes es el de la tabla histórica (mismos nombres y tipos).
    esquema = historico.withColumn("fecha_inicio", F.col("fecha_inicio").cast("string")).schema
    print(f"Modelos cargados: {alg}; umbrales (medio, alto)={umbral}; regresión modo={modo_tasa}")

    def nivel(prob: str, e: str):
        medio, alto = umbral[e]
        return F.when(F.col(prob).isNull(), None).when(F.col(prob) >= alto, "alto").when(F.col(prob) >= medio, "medio").otherwise("bajo")

    def puntuar(df: DataFrame) -> DataFrame:
        df = (df.drop("dengue_canal_limite", "lepto_canal_limite").join(canal, ["codigo_provincia", "semana_epi"], "left")
                .withColumn("dengue_exceso_canal", F.col("dengue_tasa_semana").cast("double") - F.col("dengue_canal_limite"))
                .withColumn("lepto_exceso_canal", F.col("lepto_casos_semana").cast("double") - F.col("lepto_canal_limite")))
        base = preparar(df)
        tasa = m_tasa.transform(base.withColumn("log_base", F.log1p(F.coalesce("base_dengue_tasa", F.lit(0.0)))))
        tasa = tasa.select(*LLAVE, F.expm1(F.col("pred_log") + (F.col("log_base") if modo_tasa == "cambio" else F.lit(0.0)))
                           .alias("dengue_tasa_predicha_100k"))
        prob = {e: m_brote[e].transform(base).select(*LLAVE, vector_to_array("probability")[1].alias(f"{e}_prob_brote"))
                for e in alg}
        rk = lambda e: F.rank().over(Window.partitionBy("anio_epi", "semana_epi").orderBy(F.desc(f"{e}_prob_brote")))
        return (base.select(*LLAVE, "provincia").join(tasa, LLAVE).join(prob["dengue"], LLAVE).join(prob["lepto"], LLAVE)
                .withColumn("dengue_nivel", nivel("dengue_prob_brote", "dengue"))
                .withColumn("lepto_nivel", nivel("lepto_prob_brote", "lepto"))
                .withColumn("dengue_ranking", rk("dengue")).withColumn("lepto_ranking", rk("lepto"))
                .select(*LLAVE, "provincia", F.lit("t+2 a t+4").alias("horizonte"),
                        F.lit("brote = casos sobre el canal endémico (media + 2 DE, 2020-2024)").alias("evento"),
                        F.round("dengue_prob_brote", 3).alias("dengue_prob_brote"), "dengue_nivel", "dengue_ranking",
                        F.round("dengue_tasa_predicha_100k", 2).alias("dengue_tasa_predicha_100k"),
                        F.round("lepto_prob_brote", 3).alias("lepto_prob_brote"), "lepto_nivel", "lepto_ranking",
                        F.lit(alg["dengue"]).alias("modelo_dengue"), F.lit(alg["lepto"]).alias("modelo_lepto"),
                        F.date_format(F.current_timestamp(), "yyyy-MM-dd'T'HH:mm:ssXXX").alias("generado_en")))

    def procesar(lote: DataFrame, id_lote: int) -> None:
        partes = {}
        for topico in pendientes:
            nuevos = (lote.filter(F.col("topic") == topico)
                      .select(F.from_json(F.col("value").cast("string"), esquema).alias("m")).select("m.*"))
            previos = pendientes[topico]
            partes[topico] = nuevos if previos is None else previos.unionByName(nuevos)
        casos, clima = partes["casos-reportados"], partes["clima"]
        # Ambos tópicos se leen con el esquema completo: en `casos` las columnas de clima existen, pero vacías.
        # Se quitan de ahí para que el clima venga siempre de su propio tópico.
        col_clima = [*CLIMA, "s1_estado"]
        unidos = casos.drop(*col_clima).join(clima.select(*LLAVE, *col_clima), LLAVE)
        # Solo se puntúan semanas completas (las 24 provincias con sus dos mitades): el ranking
        # compara provincias de la misma semana y no puede calcularse con media semana.
        semanas_listas = (unidos.groupBy("anio_epi", "semana_epi").count()
                          .filter(F.col("count") >= n_provincias).select("anio_epi", "semana_epi"))
        completos = unidos.join(semanas_listas, ["anio_epi", "semana_epi"]).localCheckpoint()
        # Lo demás queda en espera para el siguiente micro-lote.
        listas = completos.select(*LLAVE)
        pendientes["casos-reportados"] = casos.join(listas, LLAVE, "left_anti").localCheckpoint()
        pendientes["clima"] = clima.join(listas, LLAVE, "left_anti").localCheckpoint()
        n = completos.count()
        if n == 0:
            return
        alertas = puntuar(completos).localCheckpoint()
        (alertas.select(F.col("codigo_provincia").alias("key"), F.to_json(F.struct(*alertas.columns)).alias("value"))
         .write.format("kafka").option("kafka.bootstrap.servers", args.bootstrap).option("topic", "alertas-riesgo").save())
        alertas.write.mode("append").partitionBy("anio_epi", "semana_epi").parquet(f"{H}/processed/alertas")
        semanas = sorted({(r.anio_epi, r.semana_epi) for r in alertas.select("anio_epi", "semana_epi").distinct().collect()})
        print(f"[lote {id_lote}] {n} provincia-semanas -> alertas-riesgo; semanas {semanas}", flush=True)
        alertas.filter(F.col("dengue_ranking") <= 5).orderBy("anio_epi", "semana_epi", "dengue_ranking") \
            .select("anio_epi", "semana_epi", "dengue_ranking", "provincia", "dengue_prob_brote", "dengue_nivel",
                    "lepto_prob_brote", "lepto_nivel").show(20, truncate=False)

    flujo = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", args.bootstrap)
             .option("subscribe", "casos-reportados,clima")
             .option("startingOffsets", "earliest" if args.desde_inicio else "latest").load())
    consulta = (flujo.writeStream.foreachBatch(procesar)
                .option("checkpointLocation", f"{H}/processed/streaming/_checkpoint")
                .trigger(processingTime=f"{args.segundos} seconds").start())
    consulta.awaitTermination()


if __name__ == "__main__":
    main()
