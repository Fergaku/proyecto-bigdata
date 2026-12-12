#!/usr/bin/env bash
# Copia los CSV del repo (montados en el namenode como /datos, solo lectura) a HDFS.
# Requiere el clúster levantado con docker-compose.spark.yml. Uso: bash scripts/cargar_hdfs.sh
set -euo pipefail
DC="docker compose -f docker-compose.yml -f docker-compose.spark.yml"
$DC exec -T namenode bash -c '
  hdfs dfs -mkdir -p /raw/chirps /raw/clima /raw/dengue /raw/leptospirosis /raw/sentinel1
  hdfs dfs -put -f /datos/processed/climate/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv /raw/chirps/
  hdfs dfs -put -f /datos/processed/climate/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv /raw/clima/
  hdfs dfs -put -f /datos/extracted/leptospirosis_historico.csv /raw/leptospirosis/
  [ -f /datos/extracted/dengue_historico.csv ] && hdfs dfs -put -f /datos/extracted/dengue_historico.csv /raw/dengue/ || echo "(sin dengue_historico.csv, se omite)"
  hdfs dfs -put -f /datos/raw/sentinel1/sentinel1_cambio_v2_inec_*.csv /raw/sentinel1/ 2>/dev/null || echo "(sin CSV Sentinel-1, se omite)"
  hdfs dfs -ls -R /raw | grep -v "^d"
'
