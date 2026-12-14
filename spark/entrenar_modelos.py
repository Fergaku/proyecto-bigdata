"""Entrenamiento de los modelos de riesgo con Spark MLlib (batch).

Entrada: tabla integrada provincia x semana (ingestion/build_modeling_table.py), cargada en HDFS en
  /processed/modelado/provincia_semana.csv

Modelos (decisión de Pau, 12-dic-2026: "Ambos modelos"):
  1. Regresión de la tasa de dengue por 100 mil sumada en t+2..t+4  -> RandomForestRegressor y GBTRegressor
  2. Brote de dengue en t+2..t+4 (canal endémico: media + 2 DE)     -> RandomForestClassifier y GBTClassifier
  3. Brote de leptospirosis en t+2..t+4 (mismo canal)              -> RandomForestClassifier y GBTClassifier
  (Decisión de Pau, 14-dic-2026: usar la definición de brote de Instrucciones.pdf en ambas enfermedades.
   Antes: dengue = tasa t+2..t+4 > p90 provincial y leptospirosis = al menos un caso.)
Niveles de riesgo, con umbrales elegidos SOLO en la validación móvil 2023-2024:
  medio = probabilidad >= umbral que maximiza F2 (prioriza recall: no dejar pasar brotes)
  alto  = probabilidad >= umbral que maximiza F1 (equilibrio entre recall y precisión)
  bajo  = el resto. Alerta = medio o alto.
El algoritmo (RF o GBT) de cada enfermedad se elige por AUC-PR en esa validación, no en la prueba.
Cada modelo se compara con una línea base de persistencia ("lo que pasó en las últimas semanas se repite").

Validación temporal (sin mezclar al azar):
  - Regresión: ajustar con 2020-2023 y evaluar en 2024.
  - Brotes: validación móvil (ajuste <=2022 -> 2023; ajuste <=2023 -> 2024), con el canal endémico de cada pliegue
    calculado solo con los años de su ajuste.
    En ambos casos se quitan del ajuste las filas cuya ventana objetivo cae en el año validado.
  - Modelo final: ajustar con toda la partición 'entrenamiento' (2020-2024) y evaluar una sola vez en
    'prueba' (2025-2026).
  - La imputación de faltantes (mediana) se ajusta dentro del Pipeline, es decir, solo con las filas de ajuste.

Salidas:
  /processed/predicciones/riesgo_provincia_semana   (Parquet: predicciones de prueba y ranking por semana)
  /models/<modelo>                                   (modelos MLlib guardados)
  /models/metricas/metricas.json                     (métricas de validación y prueba)

Ejecutar dentro del clúster:
  docker compose -f docker-compose.yml -f docker-compose.spark.yml exec spark-master \\
      /opt/spark/bin/spark-submit --master spark://spark-master:7077 /opt/app/entrenar_modelos.py
Prueba local (sin HDFS):
  spark-submit spark/entrenar_modelos.py --entrada data/processed/modelado/provincia_semana.csv --salida /tmp/salida
"""
from __future__ import annotations

import argparse
import json
import math

from pyspark.ml import Pipeline
from pyspark.ml.classification import GBTClassifier, RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import Imputer, OneHotEncoder, StringIndexer, VectorAssembler
from pyspark.ml.functions import vector_to_array
from pyspark.ml.regression import GBTRegressor, RandomForestRegressor
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

SEMILLA = 2026
TOP_K = 5  # provincias priorizadas por semana

CLIMA = ["lluvia_mm", "lluvia_lag1", "lluvia_lag2", "lluvia_lag3", "lluvia_lag4", "lluvia_4sem_mm",
         "temperatura_media_c", "temperatura_lag1", "temperatura_lag2",
         "humedad_relativa_media_pct", "humedad_lag1", "humedad_lag2",
         "s1_agua_nueva_pct", "s1_agua_lag1", "s1_agua_lag2"]
DENGUE = ["dengue_tasa_semana", "dengue_tasa_lag1", "dengue_tasa_lag2", "dengue_tasa_lag3", "dengue_tasa_lag4"]
LEPTO = ["lepto_casos_semana", "lepto_casos_lag1", "lepto_casos_lag2", "lepto_casos_lag3", "lepto_casos_lag4"]
CANAL = {"dengue": ["dengue_exceso_canal"], "lepto": ["lepto_exceso_canal"]}  # tasa/casos de t menos el límite del canal
CALENDARIO = ["semana_sin", "semana_cos"]
POBLACION = ["densidad_hab_km2"]  # variable mínima del enunciado (población INEC / superficie geodésica)
INDICADORES = ["falta_dengue_t", "falta_lepto_t", "falta_s1_t"]


def leer(spark: SparkSession, ruta: str) -> DataFrame:
    if ruta.rstrip("/").endswith(".csv"):
        df = spark.read.option("header", True).option("escape", '"').option("inferSchema", True).csv(ruta)
    else:  # salida de batch_integracion.py: Parquet particionado por anio_epi/semana_epi
        df = spark.read.parquet(ruta)
    return preparar(df)


def preparar(df: DataFrame) -> DataFrame:
    """Variables derivadas comunes al entrenamiento y al streaming (streaming_alertas.py la reutiliza)."""
    df = (df
          .withColumn("codigo_provincia", F.lpad(F.col("codigo_provincia").cast("string"), 2, "0"))
          .withColumn("fecha_inicio", F.to_date("fecha_inicio")))
    angulo = 2 * math.pi * F.col("semana_epi") / 52.0
    df = (df.withColumn("semana_sin", F.sin(angulo)).withColumn("semana_cos", F.cos(angulo))
          .withColumn("falta_dengue_t", F.col("dengue_tasa_semana").isNull().cast("double"))
          .withColumn("falta_lepto_t", F.col("lepto_casos_semana").isNull().cast("double"))
          .withColumn("falta_s1_t", F.col("s1_agua_nueva_pct").isNull().cast("double")))
    if "densidad_hab_km2" not in df.columns:  # CSV de la versión pandas
        df = df.withColumn("densidad_hab_km2", F.lit(None).cast("double"))
    for c in CANAL["dengue"] + CANAL["lepto"]:
        if c not in df.columns:
            df = df.withColumn(c, F.lit(None).cast("double"))
    for c in CLIMA + DENGUE + LEPTO + POBLACION + CANAL["dengue"] + CANAL["lepto"]:
        df = df.withColumn(c, F.col(c).cast("double"))
    # Línea base de persistencia: promedio de las tasas observadas en t..t-3, por 3 semanas.
    obs = [F.col(c) for c in DENGUE[:4]]
    n_obs = sum(F.when(c.isNotNull(), 1).otherwise(0) for c in obs)
    suma = sum(F.coalesce(c, F.lit(0.0)) for c in obs)
    df = df.withColumn("base_dengue_tasa", F.when(n_obs > 0, suma / n_obs * 3))
    df = df.withColumn("base_lepto_hay_casos",
                       F.when(sum(F.coalesce(F.col(c), F.lit(0.0)) for c in LEPTO[:4]) > 0, 1.0).otherwise(0.0))
    return df


def con_canal(df: DataFrame, sufijo: str) -> DataFrame:
    """Sustituye las columnas que dependen del canal endémico (exceso, objetivo y persistencia) por su versión con
    sufijo, calculada en batch_integracion.py solo con años previos al validado."""
    for p in ("dengue", "lepto"):
        for c in (f"{p}_exceso_canal", f"objetivo_{p}_brote_t2_t4", f"base_{p}_brote"):
            df = df.withColumn(c, F.col(f"{c}{sufijo}"))
    return df


def pliegues(df: DataFrame) -> list[tuple[DataFrame, DataFrame]]:
    """Validación móvil (decisión de Pau, 14-dic-2026): ajuste hasta el año A-1 -> valida el año A, para A = 2023 y 2024.
    En cada pliegue se quitan del ajuste las filas cuya ventana t+2..t+4 entra en el año validado, y el canal endémico
    se calcula solo hasta A-1 (_c2022 y _c2023): el año validado no participa en su propio límite."""
    entrenamiento = df.filter(F.col("particion") == "entrenamiento")
    salida = []
    for anio in (2023, 2024):
        inicio = entrenamiento.filter(F.col("anio_epi") == anio).agg(F.min("fecha_inicio")).first()[0]
        datos = con_canal(entrenamiento, f"_c{anio - 1}")
        ajuste = datos.filter((F.col("anio_epi") < anio) & (F.date_add("fecha_inicio", 28) < F.lit(inicio)))
        salida.append((ajuste, datos.filter(F.col("anio_epi") == anio)))
    return salida


def particiones(df: DataFrame):
    entrenamiento = df.filter(F.col("particion") == "entrenamiento")
    # La ventana t+2..t+4 de una fila termina 4 semanas después de su inicio; 2024-SE01 empieza el 2023-12-31.
    ajuste_val = entrenamiento.filter((F.col("anio_epi") <= 2023) & (F.date_add("fecha_inicio", 28) < F.lit("2023-12-31")))
    validacion = entrenamiento.filter(F.col("anio_epi") == 2024)
    prueba = df.filter(F.col("particion") == "prueba")
    return ajuste_val, validacion, entrenamiento, prueba


def etapas(features: list[str]) -> list:
    imputadas = [f"{c}_imp" for c in features]
    return [
        StringIndexer(inputCol="codigo_provincia", outputCol="provincia_idx", handleInvalid="keep"),
        OneHotEncoder(inputCols=["provincia_idx"], outputCols=["provincia_vec"]),
        Imputer(inputCols=features, outputCols=imputadas, strategy="median"),
        VectorAssembler(inputCols=imputadas + INDICADORES + CALENDARIO + ["provincia_vec"], outputCol="features"),
    ]


def metricas_regresion(pred: DataFrame, col_pred: str, col_real: str) -> dict:
    p = pred.filter(F.col(col_pred).isNotNull() & F.col(col_real).isNotNull())
    r = p.agg(F.avg(F.abs(F.col(col_pred) - F.col(col_real))).alias("mae"),
              F.sqrt(F.avg((F.col(col_pred) - F.col(col_real)) ** 2)).alias("rmse"),
              F.count("*").alias("n")).first()
    return {"mae": round(r.mae, 3), "rmse": round(r.rmse, 3), "n": r.n, **metricas_ranking(p, col_pred, col_real)}


def metricas_ranking(pred: DataFrame, col_pred: str, col_real: str) -> dict:
    """Spearman entre provincias en cada semana y aciertos del top-5, promediados sobre semanas."""
    w = Window.partitionBy("anio_epi", "semana_epi")
    r = (pred.withColumn("rk_pred", F.rank().over(w.orderBy(F.desc(col_pred))))
             .withColumn("rk_real", F.rank().over(w.orderBy(F.desc(col_real))))
             .withColumn("n_semana", F.count("*").over(w)))
    por_semana = (r.filter(F.col("n_semana") >= 10).groupBy("anio_epi", "semana_epi")
                  .agg(F.corr("rk_pred", "rk_real").alias("spearman"),
                       (F.sum(((F.col("rk_pred") <= TOP_K) & (F.col("rk_real") <= TOP_K)).cast("int")) / TOP_K)
                       .alias("precision_top5")))
    a = por_semana.agg(F.avg("spearman").alias("s"), F.avg("precision_top5").alias("p"), F.count("*").alias("k")).first()
    return {"spearman_semanal": round(a.s, 3) if a.s is not None else None,
            "precision_top5": round(a.p, 3) if a.p is not None else None, "semanas_rankeadas": a.k}


def elegir_umbral(pred: DataFrame, col_prob: str, col_real: str, beta: float = 2.0) -> float:
    """Umbral de decisión que maximiza F2 en la validación 2024 (pocas filas: se evalúa en el driver).
    F2 pesa el recall el doble que la precisión: en salud pública no detectar un brote (falso negativo)
    cuesta más que una falsa alarma (falso positivo)."""
    filas = pred.filter(F.col(col_real).isNotNull()).select(col_prob, col_real).collect()
    mejor, mejor_f1 = 0.5, -1.0
    b2 = beta * beta
    for k in range(1, 100):  # rejilla de 0,01: con brotes raros en el ajuste, las probabilidades útiles son bajas
        u = k / 100
        vp = sum(1 for s, y in filas if s >= u and y == 1)
        fp = sum(1 for s, y in filas if s >= u and y == 0)
        fn = sum(1 for s, y in filas if s < u and y == 1)
        f1 = (1 + b2) * vp / ((1 + b2) * vp + b2 * fn + fp) if vp else 0.0  # F-beta (beta = 2 -> F2, beta = 1 -> F1)
        if f1 > mejor_f1:
            mejor, mejor_f1 = u, f1
    return mejor


def metricas_clasificacion(pred: DataFrame, col_prob: str, col_real: str, umbral: float = 0.5) -> dict:
    p = (pred.filter(F.col(col_real).isNotNull())
         .withColumn("_y", F.col(col_real).cast("double")).withColumn("_s", F.col(col_prob).cast("double")))
    auc = BinaryClassificationEvaluator(rawPredictionCol="_s", labelCol="_y", metricName="areaUnderROC").evaluate(p)
    aupr = BinaryClassificationEvaluator(rawPredictionCol="_s", labelCol="_y", metricName="areaUnderPR").evaluate(p)
    c = p.agg(F.sum(((F.col("_s") >= umbral) & (F.col("_y") == 1)).cast("int")).alias("vp"),
              F.sum(((F.col("_s") >= umbral) & (F.col("_y") == 0)).cast("int")).alias("fp"),
              F.sum(((F.col("_s") < umbral) & (F.col("_y") == 1)).cast("int")).alias("fn"),
              F.avg("_y").alias("prevalencia"), F.count("*").alias("n")).first()
    precision = c.vp / (c.vp + c.fp) if c.vp + c.fp else 0.0
    recall = c.vp / (c.vp + c.fn) if c.vp + c.fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    f2 = 5 * precision * recall / (4 * precision + recall) if precision + recall else 0.0
    return {"umbral": umbral, "f2": round(f2, 3), "auc_roc": round(auc, 3), "auc_pr": round(aupr, 3), "precision": round(precision, 3),
            "recall": round(recall, 3), "f1": round(f1, 3), "prevalencia": round(c.prevalencia, 3), "n": c.n}


def regresion(ajuste_val, validacion, entrenamiento, prueba, salida: str, resultados: dict) -> DataFrame:
    """Dos formulaciones, elegidas en la validación 2024:
      - 'directo': el modelo predice log(1 + tasa t+2..t+4).
      - 'cambio':  el modelo predice cuánto se aparta la tasa futura de la persistencia, en escala log:
                   log(1 + tasa futura) - log(1 + persistencia). La predicción final es
                   persistencia corregida. Así el árbol aprende cuándo sube o baja, no el nivel."""
    objetivo = "objetivo_dengue_tasa_t2_t4"
    log_base = F.log1p(F.coalesce(F.col("base_dengue_tasa"), F.lit(0.0)))
    preparar = lambda d: (d.withColumn("y_directo", F.log1p(objetivo))
                          .withColumn("y_cambio", F.log1p(objetivo) - log_base).withColumn("log_base", log_base))
    av, va, en = (preparar(d.filter(F.col(objetivo).isNotNull())) for d in (ajuste_val, validacion, entrenamiento))
    pr = preparar(prueba)  # se predicen todas las filas; se evalúa donde hay objetivo
    feats = DENGUE + CLIMA + POBLACION
    crear = {
        "rf": lambda modo, d: RandomForestRegressor(labelCol=f"y_{modo}", numTrees=150, maxDepth=d, seed=SEMILLA),
        "gbt": lambda modo, d: GBTRegressor(labelCol=f"y_{modo}", maxIter=60, maxDepth=d, stepSize=0.1, seed=SEMILLA),
    }
    profundidades = {"rf": (5, 8), "gbt": (3, 5)}
    deshacer = lambda modo: F.expm1(F.col("pred_log") + (F.col("log_base") if modo == "cambio" else F.lit(0.0)))
    res = {"objetivo": objetivo, "transformacion": "log1p", "variables": feats,
           "linea_base_validacion": metricas_regresion(va, "base_dengue_tasa", objetivo),
           "linea_base_prueba": metricas_regresion(pr, "base_dengue_tasa", objetivo)}
    for nombre, fabrica in crear.items():
        evaluados = []
        for modo in ("directo", "cambio"):
            for d in profundidades[nombre]:
                m = Pipeline(stages=etapas(feats) + [fabrica(modo, d).setPredictionCol("pred_log")]).fit(av)
                p = m.transform(va).withColumn("pred", deshacer(modo))
                evaluados.append(({"modo": modo, "profundidad": d, **metricas_regresion(p, "pred", objetivo)}, modo, d))
        met_val, modo, d = min(evaluados, key=lambda x: x[0]["mae"])
        modelo = Pipeline(stages=etapas(feats) + [fabrica(modo, d).setPredictionCol("pred_log")]).fit(en)
        modelo.write().overwrite().save(f"{salida}/models/dengue_regresion_{nombre}")
        col = f"pred_tasa_{nombre}"
        p = modelo.transform(pr).withColumn(col, deshacer(modo))
        res[nombre] = {"modo_elegido": modo, "profundidad_elegida": d, "validacion_2024": met_val,
                       "validacion_todas": [m for m, _, _ in evaluados],
                       "prueba_2025_2026": metricas_regresion(p, col, objetivo),
                       "importancia_top10": importancias(modelo, feats)}
        pr = p.select(*[c for c in pr.columns], col)
    resultados["dengue_regresion"] = res
    return pr


def clasificacion(objetivo: str, feats: list[str], base: str, clave: str, ajuste_val, validacion, entrenamiento,
                  prueba, salida: str, resultados: dict, pliegues_=(), regla: str = "fbeta") -> DataFrame:
    """regla = "fbeta": medio = mejor F2 y alto = mejor F1 en la validación móvil.
    regla = "proporcion" (dengue, decisión de Pau 14-dic): en la validación 2023-2024 la prevalencia de brotes fue 58 %
    (epidemia), así que F1/F2 se maximizaban marcando casi todo (umbrales 0,01/0,03 -> 99,6 % «alto» en prueba).
    Con esta regla el corte de «alto» marca, en las predicciones de validación, la misma proporción de provincia-semanas
    que la frecuencia de brotes del entrenamiento (p); «medio», el doble (2p). Solo usa entrenamiento y validación."""
    filtro = lambda d: d.filter(F.col(objetivo).isNotNull()).withColumn("y", F.col(objetivo).cast("double"))
    en = filtro(entrenamiento)
    pr = prueba.withColumn("y", F.col(objetivo).cast("double"))
    # Persistencia sobre las mismas filas y canales que validan los modelos (2023 y 2024 juntos).
    va_base = None
    for _, va_ in pliegues_:
        q = filtro(va_).select(base, "y", "anio_epi")
        va_base = q if va_base is None else va_base.unionByName(q)
    rejilla = {
        "rf": [RandomForestClassifier(labelCol="y", numTrees=150, maxDepth=d, seed=SEMILLA) for d in (5, 8)],
        "gbt": [GBTClassifier(labelCol="y", maxIter=60, maxDepth=d, stepSize=0.1, seed=SEMILLA) for d in (3, 5)],
    }
    res = {"objetivo": objetivo, "variables": feats,
           "linea_base_validacion": metricas_clasificacion(va_base, base, "y"),
           "validacion": "móvil: ajuste <=2022 -> 2023 y ajuste <=2023 -> 2024 (predicciones juntas); "
                         "canal endémico hasta el año anterior al validado",
           "linea_base_prueba": metricas_clasificacion(pr, base, "y")}
    for nombre, candidatos in rejilla.items():
        evaluados = []
        for modelo in candidatos:
            # predicciones de los dos pliegues (2023 y 2024) juntas: umbral y profundidad se eligen sobre ellas
            p = None
            for aj, va_ in pliegues_:
                m = Pipeline(stages=etapas(feats) + [modelo]).fit(filtro(aj))
                q = m.transform(filtro(va_)).withColumn("prob", vector_to_array("probability")[1]).select("prob", "y", "anio_epi")
                p = q if p is None else p.unionByName(q)
            p = p.cache()
            u = elegir_umbral(p, "prob", "y")
            met = metricas_clasificacion(p, "prob", "y", u)
            met["umbral_f1"] = max(u, elegir_umbral(p, "prob", "y", beta=1.0))
            met["f1_umbral_0_5"] = metricas_clasificacion(p, "prob", "y")["f1"]
            met["por_anio"] = {a: metricas_clasificacion(p.filter(F.col("anio_epi") == a), "prob", "y", u)
                               for a in (2023, 2024)}
            evaluados.append((met, modelo.getMaxDepth(), p))
        met_val, profundidad, p_val = max(evaluados, key=lambda x: x[0]["auc_pr"])
        umbral_f2, umbral_f1 = met_val["umbral"], met_val["umbral_f1"]
        if regla == "proporcion":
            prev = en.agg(F.avg("y")).first()[0]
            umbral_alto, umbral = p_val.approxQuantile("prob", [1 - prev, max(0.0, 1 - 2 * prev)], 0.0)
            umbral_alto, umbral = round(umbral_alto, 4), round(umbral, 4)
        else:
            prev = None
            umbral, umbral_alto = umbral_f2, umbral_f1
        final = candidatos[[c.getMaxDepth() for c in candidatos].index(profundidad)].copy()
        modelo = Pipeline(stages=etapas(feats) + [final]).fit(en)
        modelo.write().overwrite().save(f"{salida}/models/{clave}_{nombre}")
        col = f"prob_{clave}_{nombre}"
        p = modelo.transform(pr).withColumn(col, vector_to_array("probability")[1])
        res[nombre] = {"profundidad_elegida": profundidad, "validacion_2024": met_val,
                       "validacion_todas": [m for m, _, _ in evaluados],
                       "umbral_elegido_en_2024_f2": umbral_f2, "umbral_alto_2024_f1": umbral_f1,
                       "umbral_medio_f2": umbral_f2, "umbral_alto_f1": umbral_f1,
                       # umbrales que usan el streaming y el dashboard (según la regla)
                       "regla_umbrales": regla, "prevalencia_entrenamiento": prev,
                       "umbral_medio": umbral, "umbral_alto": umbral_alto,
                       "validacion_nivel_alto": metricas_clasificacion(p_val, "prob", "y", umbral_alto),
                       "prueba_2025_2026_nivel_medio": metricas_clasificacion(p, col, "y", umbral),
                       "prueba_2025_2026": metricas_clasificacion(p, col, "y", umbral),
                       "prueba_2025_2026_nivel_alto": metricas_clasificacion(p, col, "y", umbral_alto),
                       "prueba_2025_2026_umbral_0_5": metricas_clasificacion(p, col, "y"),
                       "importancia_top10": importancias(modelo, feats)}
        p = p.withColumn(f"alerta_{clave}_{nombre}", (F.col(col) >= umbral).cast("int"))
        pr = p.select(*[c for c in pr.columns], col, f"alerta_{clave}_{nombre}")
    res["algoritmo_elegido"] = max(("rf", "gbt"), key=lambda n: res[n]["validacion_2024"]["auc_pr"])
    resultados[clave] = res
    return pr


def importancias(modelo, feats: list[str]) -> list:
    arbol = modelo.stages[-1]
    nombres = feats + INDICADORES + CALENDARIO
    imp = arbol.featureImportances.toArray()
    pares = [(nombres[i] if i < len(nombres) else "provincia", float(v)) for i, v in enumerate(imp)]
    agregado: dict[str, float] = {}
    for n, v in pares:
        agregado[n] = agregado.get(n, 0.0) + v
    return [[n, round(v, 3)] for n, v in sorted(agregado.items(), key=lambda x: -x[1])[:10]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default="hdfs://namenode:9000/processed/provincia_semana")
    ap.add_argument("--salida", default="hdfs://namenode:9000")
    args = ap.parse_args()
    spark = SparkSession.builder.appName("entrenar_modelos_riesgo").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    # El Parquet viene en ~370 particiones pequeñas (una por semana): se agrupan para no lanzar
    # cientos de tareas diminutas en cada etapa del entrenamiento.
    df = leer(spark, args.entrada).coalesce(8).cache()
    ajuste_val, validacion, entrenamiento, prueba = particiones(df)
    print(f"Filas: total={df.count()} ajuste_val={ajuste_val.count()} validacion_2024={validacion.count()} "
          f"entrenamiento={entrenamiento.count()} prueba={prueba.count()}")
    resultados: dict = {"semilla": SEMILLA, "top_k": TOP_K}

    reg = regresion(ajuste_val, validacion, entrenamiento, prueba, args.salida, resultados)
    den = clasificacion("objetivo_dengue_brote_t2_t4", DENGUE + CANAL["dengue"] + CLIMA + POBLACION, "base_dengue_brote",
                        "dengue_brote", ajuste_val, validacion, entrenamiento, prueba, args.salida, resultados,
                        pliegues(df), regla="proporcion")
    lep = clasificacion("objetivo_lepto_brote_t2_t4", LEPTO + CANAL["lepto"] + CLIMA + POBLACION, "base_lepto_brote",
                        "lepto_brote", ajuste_val, validacion, entrenamiento, prueba, args.salida, resultados,
                        pliegues(df))

    llave = ["codigo_provincia", "anio_epi", "semana_epi"]
    w = Window.partitionBy("anio_epi", "semana_epi").orderBy(F.desc("pred_tasa_rf"))
    pred = (prueba.select(*llave, "provincia", "fecha_inicio", "objetivo_dengue_tasa_t2_t4", "objetivo_dengue_brote_t2_t4",
                          "objetivo_lepto_brote_t2_t4")
            .join(reg.select(*llave, "pred_tasa_rf", "pred_tasa_gbt"), llave, "left")
            .join(den.select(*llave, "prob_dengue_brote_rf", "prob_dengue_brote_gbt"), llave, "left")
            .join(lep.select(*llave, "prob_lepto_brote_rf", "prob_lepto_brote_gbt"), llave, "left"))
    # El ranking se calcula para todas las semanas de prueba, también las que aún no tienen objetivo.
    pred = pred.withColumn("ranking_dengue", F.when(F.col("pred_tasa_rf").isNotNull(), F.rank().over(w)))
    pred.write.mode("overwrite").parquet(f"{args.salida}/processed/predicciones/riesgo_provincia_semana")

    texto = json.dumps(resultados, ensure_ascii=False, indent=2)
    spark.createDataFrame([(texto,)], ["json"]).coalesce(1).write.mode("overwrite").text(f"{args.salida}/models/metricas")
    print(texto)
    spark.stop()


if __name__ == "__main__":
    main()
