"""Explicación local (SHAP) de las probabilidades de brote del periodo de prueba 2025-2026.

Objetivo: para cada provincia y semana, descomponer la probabilidad de brote que dio el modelo en aportes por
variable: probabilidad = valor base + suma de aportes (propiedad de aditividad de SHAP). Así el dashboard puede
mostrar «qué pesó en esta predicción» con números del propio modelo, no con una interpretación a mano.

Método: TreeSHAP exacto (Lundberg et al., 2020) con shap.TreeExplainer sobre los árboles del
RandomForestClassificationModel de Spark MLlib (traducidos en arboles_para_shap). No reentrena ni modifica nada: carga los mismos modelos de /models
que usa streaming_alertas.py y les pasa las mismas variables (entrenar_modelos.preparar + exceso sobre el canal).

Entradas (HDFS):
  /processed/provincia_semana   tabla histórica (batch_integracion.py); se usan las filas con particion = "prueba"
  /models/metricas              algoritmo elegido y umbrales (entrenar_modelos.py)
  /models/{dengue,lepto}_brote_{rf|gbt}
Salidas:
  <salida-local>/shap_{dengue,lepto}_2025_2026.csv   una fila por provincia-semana (el dashboard las lee)
  <salida-local>/shap_resumen_2025_2026.json         valor base, error de aditividad, importancia media |SHAP|
  /processed/explicaciones/shap_{enfermedad}         copia en HDFS (trazabilidad)

Limitaciones (también en docs/EXPLICABILIDAD_SHAP.md):
  - SHAP explica el MODELO, no la epidemiología: un aporte positivo de la lluvia no prueba que la lluvia cause brotes.
  - Con variables correlacionadas (lluvia y sus rezagos, humedad) el crédito se reparte entre ellas: por eso el
    dashboard muestra familias de variables y no cada rezago.
  - Explica la probabilidad, no el nivel (bajo/medio/alto), que depende además de los umbrales.
  - Los valores faltantes se imputan con la mediana del entrenamiento; su aporte es el de la mediana imputada.

Uso (clúster, imagen con shap instalado):
  spark-submit --master spark://spark-master:7077 /opt/app/explicar_shap.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import shap
from pyspark.ml import PipelineModel
from pyspark.ml.classification import RandomForestClassificationModel
from pyspark.ml.functions import vector_to_array
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from entrenar_modelos import CALENDARIO, CANAL, CLIMA, DENGUE, INDICADORES, LEPTO, POBLACION, preparar

LLAVE = ["codigo_provincia", "anio_epi", "semana_epi"]
TOLERANCIA = 1e-6  # error máximo admitido entre base + suma de aportes y la probabilidad de Spark

# Familias para el dashboard: los rezagos de una misma variable están correlacionados y SHAP reparte el crédito
# entre ellos de forma poco estable; la suma por familia sí es interpretable.
FAMILIAS = {
    "casos_recientes": DENGUE + LEPTO,
    "canal_endemico": CANAL["dengue"] + CANAL["lepto"],
    "lluvia": [c for c in CLIMA if c.startswith("lluvia")],
    "temperatura": [c for c in CLIMA if c.startswith("temperatura")],
    "humedad": [c for c in CLIMA if c.startswith("humedad")],
    "agua_superficial": [c for c in CLIMA if c.startswith("s1_agua")],
    "densidad_poblacional": POBLACION,
    "epoca_del_anio": CALENDARIO,
    "datos_faltantes": INDICADORES,
}


def familia(variable: str) -> str:
    return next((f for f, vs in FAMILIAS.items() if variable in vs), "provincia")


def arboles_para_shap(bosque) -> dict:
    """Convierte el RandomForest de Spark al formato de diccionario de shap.TreeExplainer.

    shap 0.54 lee los árboles de Spark, pero se detiene en las divisiones categóricas (CategoricalSplit). Spark las
    crea para las columnas binarias que vienen del OneHotEncoder (provincia), porque el VectorAssembler las marca
    como nominales. Una división categórica sobre una variable binaria {0, 1} es exactamente equivalente a un umbral
    0,5: aquí se traduce así, y se ponen a la izquierda los valores que Spark manda a la izquierda.
    Las hojas guardan la proporción de clases de la hoja dividida por el número de árboles, igual que la
    probabilidad que promedia Spark; la aditividad se comprueba después contra la probabilidad de Spark."""
    pesos = list(bosque.treeWeights)
    total = sum(pesos)
    arboles = []
    for arbol, peso in zip(bosque.trees, pesos):
        izq, der, var, umbral, valor, n = [], [], [], [], [], []

        def nodo(j) -> int:
            i = len(izq)
            stats = list(j.impurityStats().stats())
            izq.append(-1); der.append(-1); var.append(-2); umbral.append(-2.0)
            valor.append([v / sum(stats) * peso / total for v in stats]); n.append(float(j.impurityStats().count()))
            if j.subtreeDepth() == 0:
                return i
            division = j.split()
            var[i] = division.featureIndex()
            hijo_izq, hijo_der = j.leftChild(), j.rightChild()
            if str(division.getClass()).endswith("CategoricalSplit"):
                if division.numCategories() != 2:
                    raise SystemExit(f"división categórica con {division.numCategories()} categorías: no soportada")
                if 0.0 not in list(division.leftCategories()):  # Spark manda el 1 a la izquierda: se invierte
                    hijo_izq, hijo_der = hijo_der, hijo_izq
                umbral[i] = 0.5
            else:
                umbral[i] = division.threshold()  # Spark y shap: x <= umbral va a la izquierda
            izq[i] = nodo(hijo_izq)
            der[i] = nodo(hijo_der)
            return i

        nodo(arbol._java_obj.rootNode())
        arboles.append({"children_left": np.array(izq), "children_right": np.array(der),
                        "children_default": np.array(izq), "feature": np.array(var),
                        "threshold": np.array(umbral, dtype=np.float64), "value": np.array(valor),
                        "node_sample_weight": np.array(n)})
    return {"trees": arboles, "base_offset": 0.0, "tree_output": "raw_value", "input_dtype": np.float64,
            "internal_dtype": np.float64}


def comparar_con_streaming(spark, H: str, e: str, salida: pd.DataFrame) -> dict:
    """Compara la probabilidad explicada con la que publicó la ÚLTIMA corrida del streaming (/processed/alertas).
    Si no coinciden, el streaming se corrió con otros modelos (p. ej. antes de reentrenar): el dashboard ocultará
    la explicación hasta relanzar el streaming con los modelos actuales."""
    try:
        a = spark.read.parquet(f"{H}/processed/alertas").select(*LLAVE, "generado_en", F.col(f"{e}_prob_brote").alias("p"))
    except Exception as err:  # noqa: BLE001 - sin salida de streaming todavía
        return {"estado": f"sin /processed/alertas ({type(err).__name__})"}
    ultima = a.agg(F.max("generado_en")).first()[0]
    a = a.filter(F.col("generado_en").substr(1, 16) == ultima[:16]).dropDuplicates(LLAVE).toPandas()
    a["codigo_provincia"] = a.codigo_provincia.astype(str).str.zfill(2)
    j = salida.assign(codigo_provincia=salida.codigo_provincia.astype(str).str.zfill(2)).merge(a, on=LLAVE)
    if j.empty:
        return {"estado": "sin filas en común", "ultima_corrida": ultima}
    dif = (j.prob_modelo - j.p).abs()
    return {"estado": "coincide" if dif.max() <= 0.0006 else "NO coincide: relanzar streaming_alertas.py --desde-inicio",
            "ultima_corrida": ultima, "filas": int(len(j)), "dif_max": round(float(dif.max()), 4)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hdfs", default="hdfs://namenode:9000")
    ap.add_argument("--salida-local", default="/opt/app/_salidas_shap",
                    help="carpeta del contenedor; /opt/app es ./spark del repo")
    ap.add_argument("--particion", default="prueba")
    args = ap.parse_args()
    H = args.hdfs

    spark = SparkSession.builder.appName("explicar_shap").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    metricas = json.loads("\n".join(r.value for r in spark.read.text(f"{H}/models/metricas", wholetext=True).collect()))
    historico = spark.read.parquet(f"{H}/processed/provincia_semana")

    # Mismas variables que streaming_alertas.puntuar: exceso sobre el límite del canal endémico de 2020-2024.
    canal = historico.select("codigo_provincia", "semana_epi", "dengue_canal_limite", "lepto_canal_limite").distinct()
    df = (historico.filter(F.col("particion") == args.particion)
          .drop("dengue_canal_limite", "lepto_canal_limite").join(canal, ["codigo_provincia", "semana_epi"], "left")
          .withColumn("dengue_exceso_canal", F.col("dengue_tasa_semana").cast("double") - F.col("dengue_canal_limite"))
          .withColumn("lepto_exceso_canal", F.col("lepto_casos_semana").cast("double") - F.col("lepto_canal_limite")))
    base = preparar(df).cache()

    os.makedirs(args.salida_local, exist_ok=True)
    resumen = {"metodo": "TreeSHAP exacto (shap.TreeExplainer) sobre el modelo MLlib guardado",
               "shap_version": shap.__version__, "particion": args.particion, "enfermedades": {}}

    for e in ("dengue", "lepto"):
        m = metricas[f"{e}_brote"]
        alg = m["algoritmo_elegido"]
        u_medio = m[alg].get("umbral_medio", m[alg].get("umbral_medio_f2"))
        u_alto = m[alg].get("umbral_alto", m[alg].get("umbral_alto_f1"))
        modelo = PipelineModel.load(f"{H}/models/{e}_brote_{alg}")
        bosque = modelo.stages[-1]
        if not isinstance(bosque, RandomForestClassificationModel):
            # En GBT de Spark, SHAP trabaja en log-odds y no suma a la probabilidad: se detiene para no mostrar
            # aportes en una escala distinta de la que ve el usuario.
            raise SystemExit(f"{e}: el modelo elegido es {alg}; este script solo explica RandomForest (probabilidad).")

        ensamblador = modelo.stages[-2]
        columnas = list(ensamblador.getInputCols())  # imputadas + INDICADORES + CALENDARIO + provincia_vec
        variables = [c[:-4] if c.endswith("_imp") else c for c in columnas[:-1]]
        crudas = [v for v in variables if v in base.columns]

        x = (PipelineModel(stages=modelo.stages[:-1]).transform(base))
        x = bosque.transform(x).select(*LLAVE, "provincia", *[F.col(v).alias(f"valor_{v}") for v in crudas],
                                       vector_to_array("features").alias("x"),
                                       vector_to_array("probability")[1].alias("prob_modelo"))
        pdf = x.toPandas().sort_values(LLAVE).reset_index(drop=True)
        X = np.vstack(pdf.pop("x").to_numpy())
        n_var = len(variables)
        if X.shape[1] < n_var:
            raise SystemExit(f"{e}: el vector tiene {X.shape[1]} columnas y se esperaban al menos {n_var}")

        explicador = shap.TreeExplainer(arboles_para_shap(bosque))
        sv = np.asarray(explicador.shap_values(X, check_additivity=False))
        sv1 = sv[..., 1] if sv.ndim == 3 else sv  # clase 1 = brote
        ev = np.atleast_1d(explicador.expected_value)
        valor_base = float(ev[1] if ev.size > 1 else ev[0])

        error = np.abs(valor_base + sv1.sum(axis=1) - pdf["prob_modelo"].to_numpy())
        if error.max() > TOLERANCIA:  # shap no verifica aditividad con modelos Spark: se verifica aquí
            raise SystemExit(f"{e}: error de aditividad {error.max():.2e} > {TOLERANCIA}; no se escriben resultados")

        aportes = pd.DataFrame(sv1[:, :n_var], columns=[f"shap_{v}" for v in variables])
        aportes["shap_provincia"] = sv1[:, n_var:].sum(axis=1)  # columnas one-hot de la provincia
        familias = {f"familia_{f}": aportes[[f"shap_{v}" for v in variables if familia(v) == f]].sum(axis=1)
                    for f in list(FAMILIAS) if any(familia(v) == f for v in variables)}
        familias["familia_provincia"] = aportes["shap_provincia"]

        salida = pd.concat([pdf, pd.DataFrame(familias), aportes], axis=1)
        salida.insert(3, "enfermedad", e)
        salida.insert(5, "modelo", alg)
        salida.insert(6, "valor_base", round(valor_base, 6))
        salida["nivel"] = np.select([salida["prob_modelo"] >= u_alto, salida["prob_modelo"] >= u_medio],
                                    ["alto", "medio"], "bajo")
        salida["error_aditividad"] = error
        ruta = os.path.join(args.salida_local, f"shap_{e}_2025_2026.csv")
        salida.to_csv(ruta, index=False, float_format="%.6g")
        spark.createDataFrame(salida).coalesce(1).write.mode("overwrite").option("header", True) \
             .csv(f"{H}/processed/explicaciones/shap_{e}")

        media = {k: round(float(salida[k].abs().mean()), 4) for k in familias}
        streaming = comparar_con_streaming(spark, H, e, salida)
        resumen["enfermedades"][e] = {
            "modelo": alg, "filas": int(len(salida)), "valor_base": round(valor_base, 4),
            "error_aditividad_max": float(error.max()), "umbral_medio": u_medio, "umbral_alto": u_alto,
            "importancia_media_abs_por_familia": dict(sorted(media.items(), key=lambda kv: -kv[1])),
            "coincidencia_con_streaming": streaming}
        print(f"[OK] {e} ({alg}): {len(salida)} filas, base={valor_base:.4f}, error máx={error.max():.1e} -> {ruta}")
        print(f"     vs. streaming: {streaming}")

    with open(os.path.join(args.salida_local, "shap_resumen_2025_2026.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    spark.stop()


if __name__ == "__main__":
    main()
