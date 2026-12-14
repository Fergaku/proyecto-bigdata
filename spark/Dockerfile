# Imagen oficial de Apache Spark + numpy (requerido por pyspark.ml / MLlib) + shap (explicar_shap.py).
# shap 0.49.1: última versión que admite Python < 3.11 (la imagen de Spark trae el Python de Ubuntu).
ARG SPARK_IMAGE=apache/spark:4.0.2-scala2.13-java17-python3-ubuntu
FROM ${SPARK_IMAGE}
USER root
RUN pip3 install --no-cache-dir numpy==2.2.6 shap==0.49.1
USER spark
