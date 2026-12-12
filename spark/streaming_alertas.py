"""Spark Structured Streaming: Kafka (casos-reportados + clima) -> riesgo -> Kafka alertas-riesgo.

Flujo de cada micro-lote:
  1. Lee los mensajes nuevos de 'casos-reportados' y 'clima' (JSON enviados por productor_kafka.py).
  2. Junta ambas mitades por provincia y semana. Una semana se procesa cuando llegaron las 24
     provincias; lo incompleto queda en espera (en memoria del driver) hasta el siguiente micro-lote.
  3. Prepara las mismas variables que en el entrenamiento (entrenar_modelos.preparar) y aplica los
     modelos guardados en /models con los umbrales elegidos en la validación 2024.
  4. Calcula el nivel de riesgo de dengue (bajo/medio/alto) y el ranking semanal de provincias.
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

from entrenar_modelos import preparar

LLAVE = ["codigo_provincia", "anio_epi", "semana_epi"]
pendientes: dict[str, DataFrame | None] = {"casos-reportados": None, "clima": None}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hdfs", default="hdfs://namenode:9000")
    ap.add_argument("--bootstrap", default="kafka:9092")
    ap.add_argument("--modelo-tasa", default="rf", help="rf o gbt (regresión: ranking)")
    ap.add_argument("--modelo-alerta", default="gbt", help="rf o gbt (riesgo alto de dengue)")
    ap.add_argument("--modelo-lepto", default="rf", help="rf o gbt (leptospirosis)")
    ap.add_argument("--desde-inicio", action="store_true", help="leer los tópicos desde el principio")
    ap.add_argument("--segundos", type=int, default=5, help="intervalo entre micro-lotes")
    args = ap.parse_args()
    H = args.hdfs

    spark = SparkSession.builder.appName("streaming_alertas_riesgo").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    # --- Artefactos del batch: modelos, umbrales de decisión y umbrales de nivel por provincia ---
    metricas = json.loads("\n".join(r.value for r in spark.read.text(f"{H}/models/metricas", wholetext=True).collect()))
    u_alerta = metricas["dengue_alerta"][args.modelo_alerta]["umbral_elegido_en_2024_f2"]
    u_lepto = metricas["lepto"][args.modelo_lepto]["umbral_elegido_en_2024_f2"]
    modo_tasa = metricas["dengue_regresion"][args.modelo_tasa].get("modo_elegido", "directo")
    m_tasa = PipelineModel.load(f"{H}/models/dengue_regresion_{args.modelo_tasa}")
    m_alerta = PipelineModel.load(f"{H}/models/dengue_alerta_{args.modelo_alerta}")
    m_lepto = PipelineModel.load(f"{H}/models/lepto_{args.modelo_lepto}")
    historico = spark.read.parquet(f"{H}/processed/provincia_semana")
    umbrales = historico.select("codigo_provincia", "umbral_dengue_medio", "umbral_dengue_alto").distinct().cache()
    n_provincias = umbrales.count()
    # El esquema de los mensajes es el de la tabla histórica (mismos nombres y tipos).
    esquema = historico.withColumn("fecha_inicio", F.col("fecha_inicio").cast("string")).schema
    print(f"Modelos cargados. Umbral alerta dengue={u_alerta}, leptospirosis={u_lepto}, regresión modo={modo_tasa}")

    def puntuar(df: DataFrame) -> DataFrame:
        base = preparar(df)
        tasa = m_tasa.transform(base.withColumn("log_base", F.log1p(F.coalesce("base_dengue_tasa", F.lit(0.0)))))
        tasa = tasa.select(*LLAVE, F.expm1(F.col("pred_log") + (F.col("log_base") if modo_tasa == "cambio" else F.lit(0.0)))
                           .alias("dengue_tasa_predicha_100k"))
        alerta = m_alerta.transform(base).select(*LLAVE, vector_to_array("probability")[1].alias("dengue_prob_alto"))
        lepto = m_lepto.transform(base).select(*LLAVE, vector_to_array("probability")[1].alias("lepto_prob"))
        w = Window.partitionBy("anio_epi", "semana_epi").orderBy(F.desc("dengue_tasa_predicha_100k"))
        return (base.select(*LLAVE, "provincia").join(tasa, LLAVE).join(alerta, LLAVE).join(lepto, LLAVE)
                .join(umbrales, "codigo_provincia", "left")
                .withColumn("dengue_nivel", F.when(F.col("dengue_prob_alto") >= u_alerta, "alto")
                            .when(F.col("dengue_tasa_predicha_100k") > F.col("umbral_dengue_medio"), "medio").otherwise("bajo"))
                .withColumn("dengue_ranking", F.rank().over(w))
                .withColumn("lepto_alerta", F.col("lepto_prob") >= u_lepto)
                .select(*LLAVE, "provincia", F.lit("t+2 a t+4").alias("horizonte"),
                        F.round("dengue_tasa_predicha_100k", 2).alias("dengue_tasa_predicha_100k"),
                        F.round("dengue_prob_alto", 3).alias("dengue_prob_alto"), "dengue_nivel", "dengue_ranking",
                        F.round("lepto_prob", 3).alias("lepto_prob"), "lepto_alerta",
                        F.lit(args.modelo_alerta).alias("modelo"),
                        F.date_format(F.current_timestamp(), "yyyy-MM-dd'T'HH:mm:ssXXX").alias("generado_en")))

    def procesar(lote: DataFrame, id_lote: int) -> None:
        partes = {}
        for topico in pendientes:
            nuevos = (lote.filter(F.col("topic") == topico)
                      .select(F.from_json(F.col("value").cast("string"), esquema).alias("m")).select("m.*"))
            previos = pendientes[topico]
            partes[topico] = nuevos if previos is None else previos.unionByName(nuevos)
        casos, clima = partes["casos-reportados"], partes["clima"]
        col_clima = [c for c in clima.columns if c not in casos.columns or c in LLAVE]
        unidos = casos.join(clima.select(*col_clima), LLAVE)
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
            .select("anio_epi", "semana_epi", "dengue_ranking", "provincia", "dengue_tasa_predicha_100k", "dengue_nivel",
                    "lepto_alerta").show(20, truncate=False)

    flujo = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", args.bootstrap)
             .option("subscribe", "casos-reportados,clima")
             .option("startingOffsets", "earliest" if args.desde_inicio else "latest").load())
    consulta = (flujo.writeStream.foreachBatch(procesar)
                .option("checkpointLocation", f"{H}/processed/streaming/_checkpoint")
                .trigger(processingTime=f"{args.segundos} seconds").start())
    consulta.awaitTermination()


if __name__ == "__main__":
    main()
