"""Spark batch histórico: integra las fuentes de /raw en la tabla provincia x semana epidemiológica.

Es la versión distribuida de ingestion/build_modeling_table.py (misma lógica; el script pandas queda
como referencia y para validar que ambos dan lo mismo).

Entradas (HDFS /raw, cargadas con scripts/cargar_hdfs.sh):
  calendario/   dim_calendario_epidemiologico_2020_2026.csv   semanas MSP (domingo-sábado)
  provincias/   dim_provincia_inec_dpa_2020.csv               24 provincias INEC y superficie
  poblacion/    fact_poblacion_provincia_anual_inec_...csv     población anual INEC
  dengue/       dengue_historico_v2.csv (casos 2020-2025 SE20), dengue_tasas.csv (tasa MSP desde 2025 SE21)
  leptospirosis/leptospirosis_historico.csv
  chirps/       lluvia semanal CHIRPS por provincia
  clima/        temperatura y humedad Open-Meteo ERA5
  sentinel1/    sentinel1_cambio_v2_inec_*.csv (una por semana)

Salida: /processed/provincia_semana  (Parquet particionado por anio_epi y semana_epi)

Reglas (iguales a la versión pandas):
  - Ningún faltante se reemplaza por 0; cada valor semanal conserva su método de origen.
  - Una diferencia multisemana (k semanas) cubre w-k+1..w y no se reparte.
  - Variables de la fila t: solo semanas <= t (rezagos con ventanas de Spark).
  - Objetivo de la fila t: suma de la tasa de dengue en t+2..t+4, solo si esas tres semanas quedan
    cubiertas exactamente por observaciones cuyo intervalo cae dentro de la ventana.
  - BROTE (Instrucciones.pdf, 4.5; decisión de Pau 14-dic-2026): una semana es brote cuando los casos superan
    el canal endémico de la provincia = media histórica + 2 desviaciones estándar de esa semana epidemiológica.
    El canal se calcula SOLO con 2020-2024 (entrenamiento; la prueba 2025-2026 no se usa) y con una ventana de
    ±1 semana para tener 15 valores por semana en vez de 5. Dengue en tasa semanal por 100 mil (desde 2025-SE21
    el MSP solo publica tasas); leptospirosis en casos semanales. Además se exige al menos 1 caso (tasa > 0).
    Objetivo de la fila t: solo se define si las TRES semanas t+2, t+3 y t+4 tienen dato; vale 1 si alguna es brote
    y 0 si ninguna lo es. Si falta alguna queda nulo (antes una ventana incompleta podía ser 1 pero nunca 0, lo que
    inflaba la prevalencia).
  - Canales para la validación móvil: además del canal 2020-2024 (modelo final, prueba y streaming) se guardan
    versiones con sufijo _c2022 (canal 2020-2022, para validar 2023) y _c2023 (canal 2020-2023, para validar 2024),
    de modo que el año validado no influye en su propio límite.
  - (Se conservan los percentiles 75/90 de la tasa t+2..t+4 de 2020-2023 como referencia de la versión anterior.)
  - Partición: entrenamiento (ventana dentro de 2020-2024), prueba (t en 2025-2026), frontera (descartada).

Ejecutar dentro del clúster:
  docker compose -f docker-compose.yml -f docker-compose.spark.yml exec spark-master \\
      /opt/spark/bin/spark-submit --master spark://spark-master:7077 /opt/app/batch_integracion.py
"""
from __future__ import annotations

import argparse

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

LLAVE = ["codigo_provincia", "anio_epi", "semana_epi"]
SEMANAS_VALIDAS = ["diferencia_acumulados", "acumulado_SE1", "diferencia_multisemana"]
H_INI, H_FIN = 2, 4
# Años de referencia del canal endémico por sufijo de columna. "" = modelo final, prueba y streaming.
CANALES = {"": (2020, 2024), "_c2022": (2020, 2022), "_c2023": (2020, 2023)}


def canal_endemico(t: DataFrame, observado: DataFrame, col: str, prefijo: str, anio_ini: int, anio_fin: int, sufijo: str = "") -> DataFrame:
    """Media + 2 DE por provincia y semana epidemiológica con los años anio_ini..anio_fin, ventana ±1 semana
    (52 semanas circulares; la SE53 usa la SE52, la 53 y la 01). Devuelve t con {prefijo}_canal_media, _canal_n,
    _canal_limite, _brote y _exceso_canal, todas con el sufijo indicado. `observado` es la tabla base en caché con los
    valores semanales: el canal se lee de ahí y no de t para que el plan de Spark no se duplique en cada llamada."""
    media, n, limite = (f"{prefijo}_canal_{x}{sufijo}" for x in ("media", "n", "limite"))
    ref = observado.filter(F.col("anio_epi").between(anio_ini, anio_fin) & F.col(col).isNotNull()).select("codigo_provincia", "semana_epi", col)
    s = F.col("semana_epi")
    vecinas = F.when(s == 53, F.array(F.lit(52), F.lit(53), F.lit(1))).otherwise(
        F.array(F.when(s == 1, 52).otherwise(s - 1), s, F.when(s == 52, 1).otherwise(s + 1)))
    extra53 = F.when(s.isin(52, 1), F.array(F.lit(53))).otherwise(F.array().cast("array<int>"))
    ref = ref.withColumn("semana_destino", F.explode(F.array_union(vecinas, extra53)))
    canal = (ref.groupBy("codigo_provincia", F.col("semana_destino").alias("semana_epi"))
                .agg(F.avg(col).alias(media), F.stddev_samp(col).alias("_sd"), F.count(col).alias(n))
                .withColumn(limite, F.col(media) + 2 * F.coalesce("_sd", F.lit(0.0))).drop("_sd"))
    t = t.join(canal, ["codigo_provincia", "semana_epi"], "left")
    v, lim = F.col(col), F.col(limite)
    return (t.withColumn(f"{prefijo}_brote{sufijo}", F.when(v.isNotNull() & lim.isNotNull(), ((v > lim) & (v > 0)).cast("int")))
             .withColumn(f"{prefijo}_exceso_canal{sufijo}", v - lim))


def objetivo_brote(t: DataFrame, prefijo: str, sufijo: str = "") -> DataFrame:
    """Objetivo definido solo con ventanas completas: si t+2, t+3 y t+4 tienen dato vale el máximo de los tres
    (1 = alguna semana es brote, 0 = ninguna); si falta alguna queda nulo, aunque otra sí sea brote.
    También la persistencia: hubo brote en t..t-3 (línea base)."""
    w = Window.partitionBy("codigo_provincia").orderBy("orden")
    brote = f"{prefijo}_brote{sufijo}"
    fut = [F.lead(brote, k).over(w) for k in range(H_INI, H_FIN + 1)]
    completos = sum(F.when(f.isNotNull(), 1).otherwise(0) for f in fut)
    t = t.withColumn(f"objetivo_{prefijo}_brote_t2_t4{sufijo}", F.when(completos == len(fut), F.greatest(*fut)))
    pas = F.max(F.col(brote)).over(w.rowsBetween(-3, 0))
    return t.withColumn(f"base_{prefijo}_brote{sufijo}", F.coalesce(pas, F.lit(0)).cast("double"))


def leer(spark: SparkSession, ruta: str) -> DataFrame:
    """Lee todo como texto; los tipos se fijan explícitamente (así '01' sigue siendo '01')."""
    return spark.read.option("header", True).option("escape", '"').option("multiLine", False).csv(ruta)


def num(df: DataFrame, *cols: str, tipo: str = "double") -> DataFrame:
    for c in cols:
        df = df.withColumn(c, F.col(c).cast(tipo))
    return df


def base(spark, raw):
    cal = num(leer(spark, f"{raw}/calendario/dim_calendario_epidemiologico_2020_2026.csv"), "anio_epi", "semana_epi", tipo="int")
    cal = cal.withColumn("orden", F.dense_rank().over(Window.orderBy("anio_epi", "semana_epi")) - 1)
    prov = leer(spark, f"{raw}/provincias/dim_provincia_inec_dpa_2020.csv").select(
        "codigo_provincia", "provincia", F.col("superficie_geodesica_calculada_km2").cast("double").alias("superficie_km2"))
    pob = num(leer(spark, f"{raw}/poblacion/fact_poblacion_provincia_anual_inec_epp_revision_2024.csv"), "anio", tipo="int")
    pob = pob.select("codigo_provincia", F.col("anio").alias("anio_epi"), F.col("poblacion").cast("double").alias("poblacion_inec"))
    b = prov.crossJoin(cal.select("anio_epi", "semana_epi", "fecha_inicio", "fecha_fin", "orden"))
    return (b.join(pob, ["codigo_provincia", "anio_epi"], "left")
             .withColumn("densidad_hab_km2", F.col("poblacion_inec") / F.col("superficie_km2")))


def dengue(spark, raw, b):
    casos = num(leer(spark, f"{raw}/dengue/dengue_historico_v2.csv"), "anio", "semana", tipo="int")
    casos = (num(casos, "casos", "semanas_cubiertas")
             .withColumnRenamed("anio", "anio_epi").withColumnRenamed("semana", "semana_epi")
             .filter(~((F.col("anio_epi") == 2025) & (F.col("semana_epi") >= 21)))
             .join(b.select(*LLAVE, "poblacion_inec"), LLAVE, "left")
             .select(*LLAVE, F.col("casos").alias("dengue_casos"),
                     (F.col("casos") / F.col("poblacion_inec") * 1e5).alias("dengue_tasa_100k"),
                     F.col("metodo").alias("dengue_metodo"), F.col("semanas_cubiertas").alias("dengue_semanas_cubiertas"),
                     F.lit("casos MSP / poblacion INEC").alias("dengue_fuente_tasa")))
    tasas = num(leer(spark, f"{raw}/dengue/dengue_tasas.csv"), "anio", "semana", tipo="int")
    tasas = (num(tasas, "tasa_semana_100k", "semanas_cubiertas")
             .select(F.col("codigo_provincia"), F.col("anio").alias("anio_epi"), F.col("semana").alias("semana_epi"),
                     F.lit(None).cast("double").alias("dengue_casos"), F.col("tasa_semana_100k").alias("dengue_tasa_100k"),
                     F.col("metodo").alias("dengue_metodo"), F.col("semanas_cubiertas").alias("dengue_semanas_cubiertas"),
                     F.lit("tasa publicada MSP").alias("dengue_fuente_tasa")))
    return casos.unionByName(tasas)


def leptospirosis(spark, raw):
    l = num(leer(spark, f"{raw}/leptospirosis/leptospirosis_historico.csv"), "anio", "semana", tipo="int")
    return num(l, "casos", "semanas_cubiertas").select(
        "codigo_provincia", F.col("anio").alias("anio_epi"), F.col("semana").alias("semana_epi"),
        F.col("casos").alias("lepto_casos"), F.col("metodo").alias("lepto_metodo"),
        F.col("semanas_cubiertas").alias("lepto_semanas_cubiertas"), F.col("era_definicion").alias("lepto_definicion"))


def clima(spark, raw):
    c = num(leer(spark, f"{raw}/chirps/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv"), "anio_epi", "semana_epi", tipo="int")
    c = c.select(*LLAVE, F.col("lluvia_acumulada_mm").cast("double").alias("lluvia_mm"))
    o = num(leer(spark, f"{raw}/clima/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv"), "anio_epi", "semana_epi", tipo="int")
    o = num(o, "temperatura_media_c", "humedad_relativa_media_pct").select(*LLAVE, "temperatura_media_c", "humedad_relativa_media_pct")
    return c.join(o, LLAVE, "full")


def sentinel(spark, raw, b):
    s = leer(spark, f"{raw}/sentinel1/sentinel1_cambio_v2_inec_*.csv")
    s = s.join(b.select("codigo_provincia", "fecha_inicio", "anio_epi", "semana_epi"), ["codigo_provincia", "fecha_inicio"])
    return s.select(*LLAVE, F.when(F.col("estado_observacion") == "observada", F.col("porcentaje_agua_nueva").cast("double"))
                    .alias("s1_agua_nueva_pct"), F.col("estado_observacion").alias("s1_estado"))


def suma_ventana(t: DataFrame, valor: str, cubiertas: str, metodo: str, nombre: str) -> DataFrame:
    """Suma en t+2..t+4 con autounión: cada observación cubre [orden-k+1, orden]."""
    obs = (t.filter(F.col(metodo).isin(SEMANAS_VALIDAS) & F.col(valor).isNotNull())
            .select("codigo_provincia", F.col("orden").alias("fin"),
                    (F.col("orden") - F.coalesce(F.col(cubiertas), F.lit(1.0)).cast("int") + 1).alias("ini"),
                    F.col(valor).alias("v")))
    filas = t.select("codigo_provincia", "orden")
    j = filas.alias("f").join(obs.alias("o"), (F.col("f.codigo_provincia") == F.col("o.codigo_provincia"))
                               & (F.col("o.ini") >= F.col("f.orden") + H_INI) & (F.col("o.fin") <= F.col("f.orden") + H_FIN))
    agg = (j.groupBy(F.col("f.codigo_provincia").alias("codigo_provincia"), F.col("f.orden").alias("orden"))
            .agg(F.sum("o.v").alias("s"), F.sum(F.col("o.fin") - F.col("o.ini") + 1).alias("cubre")))
    agg = agg.select("codigo_provincia", "orden", F.when(F.col("cubre") == H_FIN - H_INI + 1, F.col("s")).alias(nombre))
    return t.join(agg, ["codigo_provincia", "orden"], "left")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="hdfs://namenode:9000/raw")
    ap.add_argument("--salida", default="hdfs://namenode:9000/processed/provincia_semana")
    ap.add_argument("--csv", help="opcional: copia en CSV de un solo archivo (para comparar con pandas)")
    args = ap.parse_args()
    spark = SparkSession.builder.appName("batch_integracion_provincia_semana").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    b = base(spark, args.raw)
    t = (b.join(dengue(spark, args.raw, b), LLAVE, "left").join(leptospirosis(spark, args.raw), LLAVE, "left")
          .join(clima(spark, args.raw), LLAVE, "left").join(sentinel(spark, args.raw, b), LLAVE, "left")
          .withColumn("s1_estado", F.coalesce("s1_estado", F.lit("sin_dato"))))
    t = (t.withColumn("dengue_tasa_semana", F.when(F.coalesce("dengue_semanas_cubiertas", F.lit(0.0)) == 1, F.col("dengue_tasa_100k")))
          .withColumn("lepto_casos_semana", F.when(F.coalesce("lepto_semanas_cubiertas", F.lit(0.0)) == 1, F.col("lepto_casos"))))

    w = Window.partitionBy("codigo_provincia").orderBy("orden")
    rezagos = {"dengue_tasa_semana": ("dengue_tasa", 4), "lepto_casos_semana": ("lepto_casos", 4), "lluvia_mm": ("lluvia", 4),
               "temperatura_media_c": ("temperatura", 2), "humedad_relativa_media_pct": ("humedad", 2),
               "s1_agua_nueva_pct": ("s1_agua", 2)}
    for col, (prefijo, n) in rezagos.items():
        for k in range(1, n + 1):
            t = t.withColumn(f"{prefijo}_lag{k}", F.lag(col, k).over(w))
    w4 = w.rowsBetween(-3, 0)
    t = t.withColumn("lluvia_4sem_mm", F.when(F.count("lluvia_mm").over(w4) == 4, F.sum("lluvia_mm").over(w4)))

    t = suma_ventana(t, "dengue_tasa_100k", "dengue_semanas_cubiertas", "dengue_metodo", "objetivo_dengue_tasa_t2_t4")
    t = suma_ventana(t, "lepto_casos", "lepto_semanas_cubiertas", "lepto_metodo", "objetivo_lepto_casos_t2_t4")
    t = t.withColumn("objetivo_lepto_hay_casos_t2_t4",
                     F.when(F.col("objetivo_lepto_casos_t2_t4").isNotNull(), (F.col("objetivo_lepto_casos_t2_t4") > 0).cast("int")))

    # Niveles de riesgo de dengue (definidos solo con 2020-2023, sin mirar la prueba):
    #   bajo  : objetivo <= umbral medio (p75 de la provincia)
    #   medio : entre p75 y p90
    #   alto  : objetivo > p90 de la provincia  -> es la "alerta"
    # Ambos umbrales tienen un mínimo de 1 caso por 100 mil en 3 semanas, para que en la sierra
    # (p75 ~ 0) un único caso aislado no cuente como riesgo.
    MINIMO = 1.0
    umbral = (t.filter(F.col("anio_epi") <= 2023).groupBy("codigo_provincia")
               .agg(F.expr("percentile(objetivo_dengue_tasa_t2_t4, 0.75)").alias("p75"),
                    F.expr("percentile(objetivo_dengue_tasa_t2_t4, 0.90)").alias("p90"))
               .select("codigo_provincia", F.greatest("p75", F.lit(MINIMO)).alias("umbral_dengue_medio"),
                       F.greatest("p90", F.lit(MINIMO)).alias("umbral_dengue_alto")))
    obj = F.col("objetivo_dengue_tasa_t2_t4")
    t = (t.join(umbral, "codigo_provincia", "left")
          .withColumn("objetivo_dengue_nivel", F.when(obj.isNull(), None).when(obj > F.col("umbral_dengue_alto"), "alto")
                      .when(obj > F.col("umbral_dengue_medio"), "medio").otherwise("bajo"))
          .withColumn("objetivo_dengue_alerta", F.when(obj.isNotNull(), (obj > F.col("umbral_dengue_alto")).cast("int"))))
    # Canal endémico y objetivo de brote (definición del enunciado)
    t = t.cache()
    observado = t.select(*LLAVE, "dengue_tasa_semana", "lepto_casos_semana")
    for sufijo, (ini, fin) in CANALES.items():
        for prefijo, col in (("dengue", "dengue_tasa_semana"), ("lepto", "lepto_casos_semana")):
            t = canal_endemico(t, observado, col, prefijo, ini, fin, sufijo)
            t = objetivo_brote(t, prefijo, sufijo)
    ultimo_2024 = t.filter(F.col("anio_epi") == 2024).agg(F.max("orden")).first()[0]
    t = t.withColumn("particion", F.when(F.col("anio_epi") >= 2025, "prueba")
                     .when(F.col("orden") + H_FIN <= ultimo_2024, "entrenamiento").otherwise("frontera")).drop("orden")

    t = t.cache()
    print(f"Filas: {t.count()} | provincias: {t.select('codigo_provincia').distinct().count()}")
    t.groupBy("particion").agg(F.count("*").alias("filas"), F.count("objetivo_dengue_tasa_t2_t4").alias("con_objetivo_dengue"),
                               F.count("objetivo_lepto_hay_casos_t2_t4").alias("con_objetivo_lepto"),
                               F.avg("objetivo_dengue_brote_t2_t4").alias("prev_brote_dengue"),
                               F.avg("objetivo_lepto_brote_t2_t4").alias("prev_brote_lepto")).show()
    for sufijo, (ini, fin) in CANALES.items():  # etiquetas y positivos por año y canal (sustento de la validación)
        print(f"Brotes por año con canal {ini}-{fin} (sufijo '{sufijo}')")
        t.groupBy("anio_epi").agg(*[f(f"objetivo_{p}_brote_t2_t4{sufijo}").alias(f"{n}_{p}") for p in ("dengue", "lepto")
                                    for n, f in (("etiquetadas", F.count), ("positivas", F.sum))],
                                  *[F.min(f"{p}_canal_n{sufijo}").alias(f"min_n_canal_{p}") for p in ("dengue", "lepto")]
                                  ).orderBy("anio_epi").show()
    t.write.mode("overwrite").partitionBy("anio_epi", "semana_epi").parquet(args.salida)
    print(f"[OK] Parquet particionado por anio_epi/semana_epi en {args.salida}")
    if args.csv:
        t.orderBy("codigo_provincia", "anio_epi", "semana_epi").coalesce(1).write.mode("overwrite").option("header", True).csv(args.csv)
    spark.stop()


if __name__ == "__main__":
    main()
