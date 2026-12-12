#!/usr/bin/env bash
# Copia los CSV del repo (montados en el namenode como /datos, solo lectura) a HDFS.
# Requiere el clúster levantado con docker-compose.spark.yml. Uso: bash scripts/cargar_hdfs.sh
set -euo pipefail
DC="docker compose -f docker-compose.yml -f docker-compose.spark.yml"
$DC exec -T namenode bash -c '
  hdfs dfs -mkdir -p /raw/calendario /raw/provincias /raw/poblacion /raw/chirps /raw/clima /raw/dengue /raw/leptospirosis /raw/sentinel1 /processed /models
  hdfs dfs -put -f /datos/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv /raw/calendario/
  hdfs dfs -put -f /datos/processed/dimensions/dim_provincia_inec_dpa_2020.csv /raw/provincias/
  hdfs dfs -put -f /datos/processed/facts/fact_poblacion_provincia_anual_inec_epp_revision_2024.csv /raw/poblacion/
  hdfs dfs -put -f /datos/processed/climate/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv /raw/chirps/
  hdfs dfs -put -f /datos/processed/climate/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv /raw/clima/
  hdfs dfs -put -f /datos/extracted/dengue_historico_v2.csv /datos/extracted/dengue_tasas.csv /raw/dengue/
  hdfs dfs -put -f /datos/extracted/leptospirosis_historico.csv /raw/leptospirosis/
  hdfs dfs -put -f /datos/raw/sentinel1/sentinel1_cambio_v2_inec_*.csv /raw/sentinel1/
  echo "Archivos en /raw:"; hdfs dfs -count /raw/*
'
