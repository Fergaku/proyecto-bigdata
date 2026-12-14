# Dashboard de alerta temprana (Streamlit)

Muestra, para dengue y leptospirosis: **mapa de riesgo por provincia** (bajo, medio, alto),
**casos vs lluvia** por provincia y **ranking de intervención**. Consume el tópico Kafka
`alertas-riesgo` y se actualiza solo cada 3 s.

## 1. Ubicación en el repositorio
```
proyecto-bigdata/
├── docker-compose.yml          <- añadir el servicio de docker-compose.dashboard.yml
└── dashboard/
    ├── app.py  fuentes.py  provincias.py  simulador_alertas.py
    ├── Dockerfile  requirements.txt
    ├── scripts/preparar_geojson.py
    └── data/geo/ecuador_provincias.geojson   <- se genera en el paso 2
```

## 2. GeoJSON de provincias (una vez)
**Opción recomendada (ya incluida en el repo):** `dashboard/data/geo/ecuador_provincias.geojson` (122 KB) se genera
desde la cartografía validada INEC DPA 2020 del repositorio con
`python dashboard/scripts/simplificar_geojson_inec.py` (solo necesita shapely). Las instrucciones de abajo
(shapefile de HDX) quedan como alternativa.

1. Descargar el shapefile de límites administrativos (HDX, enlace en las instrucciones del proyecto) y usar el de **provincias** (24 filas).
2. Desde `dashboard/` (usa pyshp, shapely y pyproj, que ya están en el `requirements.txt` de la raíz del repo; no hace falta geopandas):
   ```powershell
   python scripts/preparar_geojson.py RUTA\archivo_provincias.shp
   ```
   (`--listar` muestra las columnas si no detecta el código de provincia).
   Si aparece un aviso `DeprecationWarning` de shapely, es inofensivo.
3. Sin este archivo el dashboard funciona con un mapa de respaldo (círculos en los centroides).

## 3. Levantar con Docker
```powershell
docker compose up -d --build
```
Abrir http://localhost:8501

## 4. Flujo completo con el pipeline real
Con el clúster arriba (`docker compose up -d --build`) y los modelos entrenados en `/models`:
```powershell
# 1) Job de Structured Streaming (queda corriendo; usar una terminal propia)
docker compose exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.jars.ivy=/tmp/ivy --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2 /opt/app/streaming_alertas.py

# 2) Productor que reproduce el historico en casos-reportados y clima (otra terminal)
#    -> ver el comando del productor_kafka.py del repositorio

# 3) Dashboard
#    http://localhost:8501  (se actualiza solo con cada alerta publicada en alertas-riesgo)
```
(El comando del docstring de `streaming_alertas.py` usa `-f docker-compose.spark.yml`; con el compose unificado basta `docker compose exec`.)

## 5. Probar sin el modelo (datos simulados)
```powershell
docker compose exec dashboard python simulador_alertas.py --bootstrap kafka:9092
```
Publica el historial y luego una semana cada 2 s con el **mismo formato que `streaming_alertas.py`**.
Los mensajes llevan `"origen": "simulado"` y la interfaz muestra un aviso. Sin Docker:
`pip install -r requirements.txt` y `streamlit run app.py` (usa la demo por defecto).

## 6. Formato de los mensajes (`alertas-riesgo`)
El dashboard acepta dos formatos.

**Formato de Spark** (el que publica `streaming_alertas.py`, un mensaje por provincia y semana):
```json
{"codigo_provincia":"09","anio_epi":2026,"semana_epi":45,"provincia":"GUAYAS","horizonte":"t+2 a t+4",
 "dengue_tasa_predicha_100k":31.2,"dengue_prob_alto":0.81,"dengue_nivel":"alto","dengue_ranking":1,
 "lepto_prob":0.20,"lepto_alerta":false,"modelo":"gbt","generado_en":"2026-12-13T10:00:00-05:00"}
```
- El nivel (bajo, medio, alto) de dengue es el que entrega el modelo (`dengue_nivel`). Para leptospirosis
  el job entrega `lepto_alerta`: si es verdadera se muestra como **alto**; si no, **medio** o **bajo** según `lepto_prob`.
- El ranking de dengue se ordena por `dengue_tasa_predicha_100k`, igual que `dengue_ranking`.

**Campos opcionales para el gráfico de casos vs lluvia** (no están en el job actual; sin ellos el
gráfico muestra la probabilidad de brote en el tiempo): `casos_dengue`, `casos_lepto`, `lluvia_mm`.
Si el job usa otros nombres, se cambian en `CAMPOS_CASOS` y `CAMPOS_LLUVIA` de `fuentes.py`.

**Formato largo** (un mensaje por provincia, enfermedad y semana): `provincia_cod`, `enfermedad`, `anio`, `se`,
`prob_brote` y, opcionales, `casos`, `lluvia_mm`, `nivel_riesgo`, `origen`.

## 7. Agregar casos y lluvia a las alertas de Spark
1. Ver las columnas de la tabla histórica: copiar `integracion/ver_esquema.py` a `spark/` y ejecutar
   `docker compose exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.jars.ivy=/tmp/ivy /opt/app/ver_esquema.py`
2. En `puntuar()` de `streaming_alertas.py`, unir esas columnas (con los nombres reales) y añadirlas al `select` final:
```python
extras = base.select(*LLAVE,
    F.col("<COLUMNA_CASOS_DENGUE>").alias("casos_dengue"),
    F.col("<COLUMNA_CASOS_LEPTO>").alias("casos_lepto"),
    F.col("<COLUMNA_LLUVIA_SEMANAL>").alias("lluvia_mm"))
# ... .join(extras, LLAVE) antes del .select final, y agregar "casos_dengue", "casos_lepto", "lluvia_mm" al select
```

## Variables de entorno
`KAFKA_BOOTSTRAP`, `KAFKA_TOPIC`, `DASHBOARD_FUENTE` (`kafka`|`demo`), `GEOJSON_PATH`, `MAP_STYLE`, `REFRESCO_SEG`.

## Casos vs lluvia (datos observados)
La pestaña "Casos vs lluvia" lee la tabla histórica `data/processed/modelado/provincia_semana.csv`
(en Docker se monta en `/app/historico`, variable `HISTORICO_PATH`). Muestra la tasa semanal de dengue
(`dengue_tasa_semana`), los casos semanales de leptospirosis (`lepto_casos_semana`) y la lluvia CHIRPS
(`lluvia_mm`). Son datos observados, no predicciones; las semanas sin dato quedan como huecos.
La probabilidad predicha por el modelo queda en un desplegable debajo del gráfico.
