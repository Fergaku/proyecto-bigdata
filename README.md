# proyecto-bigdata

Proyecto final de Procesamiento Masivo de Datos: **Vigía**, alerta temprana de brotes de dengue y leptospirosis en las 24 provincias de Ecuador (2 a 4 semanas de anticipación).

## Dashboard

El tablero (Streamlit + Plotly) lee las alertas del tópico Kafka `alertas-riesgo`, que publica
`spark/streaming_alertas.py`. Es una **reproducción histórica vía Kafka**: predicciones reales del
modelo sobre semanas de 2025–2026 reenviadas como si llegaran hoy, no vigilancia en vivo.

```bash
docker compose up -d --build          # el servicio dashboard arranca dashboard/inicio.py en :8501
# o, en local:  cd dashboard && streamlit run inicio.py
```

Para ver predicciones hay dos caminos: la **ruta rápida**, que carga las alertas ya calculadas, o la **ruta completa**,
que las recalcula desde los datos. Para preparar la exposición, ver [docs/GUIA_EXPOSICION.md](docs/GUIA_EXPOSICION.md).

### Ruta rápida: ver el mismo tablero en otra computadora

`git pull` trae el código, los datos, las métricas, las explicaciones SHAP y las alertas guardadas. Kafka y HDFS viven en
los contenedores de cada computadora, así que falta cargar las alertas. Desde la carpeta del repo, con Docker abierto:

```bash
git pull
docker compose up -d --build
docker compose exec dashboard python cargar_alertas.py
```

Al terminar, abre http://localhost:8501 y recarga la página.

- Carga 2.520 alertas (24 provincias, 105 semanas de 2025 y 2026) de
  `reports/modelos/alertas_reproduccion_historica_2025_2026.jsonl`. Son **predicciones** del modelo sobre semanas
  históricas, calculadas por `spark/streaming_alertas.py` el 14-dic-2026 (14:05 UTC); no son casos observados.
- Esta ruta **no ejecuta Spark ni HDFS**: reproduce un resultado ya calculado. Para demostrar el procesamiento
  completo, usa la ruta de abajo.
- Se puede repetir sin duplicar: solo publica lo que falte o sea distinto. Si ya habías generado alertas propias,
  publica estas encima y el tablero muestra las últimas. Con `--revisar` solo compara.
- `docker compose down` borra el contenido de Kafka y HDFS de esa computadora. Para apagar sin perderlo, usa
  `docker compose stop` y luego `docker compose start`.

### Ruta completa: reconstruir todo desde cero

Recalcula la tabla, los modelos, las alertas y las explicaciones. Parte de un Kafka vacío (recién creado con
`docker compose up`) y sigue este orden, desde la carpeta del repo (en Windows, con Git Bash o WSL):

```bash
docker compose up -d --build                     # HDFS, Kafka, Spark y dashboard (la imagen de Spark incluye shap)
bash scripts/cargar_hdfs.sh                      # 1. CSV del repo -> HDFS /raw
SUBMIT="docker compose exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --total-executor-cores 2 --executor-memory 512m"
PKG="--conf spark.jars.ivy=/tmp/.ivy2 --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2"
$SUBMIT /opt/app/batch_integracion.py            # 2. tabla provincia x semana -> HDFS /processed (Parquet)
$SUBMIT /opt/app/entrenar_modelos.py             # 3. modelos MLlib + métricas -> HDFS /models (tarda varios minutos)
$SUBMIT $PKG /opt/app/productor_kafka.py --desde 2025-1 --segundos 2   # 4. todas las semanas de 2025 y 2026 -> Kafka
$SUBMIT $PKG /opt/app/streaming_alertas.py --desde-inicio   # 5. alertas -> tópico alertas-riesgo (Ctrl+C al terminar)
$SUBMIT /opt/app/explicar_shap.py                # 6. explicaciones SHAP de esos mismos modelos
cp spark/_salidas_shap/shap_* reports/modelos/ && docker compose restart dashboard
```

- El paso 4 envía las 105 semanas de prueba. Para una demostración corta, agrega `--max-semanas 5`.
- En el paso 5, espera a ver las líneas `[lote N] … -> alertas-riesgo` hasta la semana 52 de 2026 antes de
  detenerlo con Ctrl+C.
- Usa `--desde-inicio` **solo si el productor se ejecutó una vez** en ese Kafka. Si se ejecutó varias, los tópicos
  `casos-reportados` y `clima` tienen semanas repetidas y las alertas saldrían duplicadas. En ese caso, vacía Kafka
  y HDFS con `docker compose down -v` y repite todo el orden.
- `explicar_shap.py` imprime `vs. streaming: coincide` cuando las explicaciones corresponden a las alertas
  publicadas. Si dice `NO coincide`, las alertas se calcularon con otros modelos.
- El dashboard lee los umbrales de `reports/modelos/metricas_canal_endemico_v3_2026-12-14.json`. Si al
  reentrenar cambian, exporta las métricas nuevas de HDFS `/models/metricas` a esa carpeta.
- Spark Random Forest depende del reparto de los datos entre particiones, así que otra computadora puede obtener
  probabilidades ligeramente distintas con la misma semilla. Para volver a las de la exposición, usa la ruta rápida y
  recupera las explicaciones con `git checkout -- reports/modelos`.

### Capturas

Tomadas el 14-dic-2026 con los mensajes reales del tópico `alertas-riesgo` (1.440 mensajes, modelos
v3 del canal endémico), semana consultada 2025-SE40. Son anteriores a la corrección del clima en
el streaming, así que algunas probabilidades no coinciden con las del tablero actual; los recortes vigentes están en
`docs/guia_exposicion/`. Incluyen los paneles que solo aparecen al hacer clic.

**Pantalla de carga** (solo al abrir la aplicación)

![Pantalla de carga](docs/capturas/00_pantalla_de_carga.png)

**Panorama nacional**: indicadores, mapa de riesgo bajo/medio/alto y prioridad de intervención

![Panorama nacional, dengue](docs/capturas/01_panorama_dengue.png)

<details><summary>Más capturas del Panorama (leptospirosis, «Acerca de Vigía», selector de semana, barra plegada)</summary>

![Panorama nacional, leptospirosis](docs/capturas/04_panorama_leptospirosis.png)
![Panel Acerca de Vigía](docs/capturas/02_acerca_de_vigia.png)
![Selector de semana](docs/capturas/03_selector_de_semana.png)
![Barra lateral plegada](docs/capturas/05_barra_lateral_plegada.png)

</details>

**Explorar por provincia** (botón «Explorar provincia» o clic en el mapa)

![Ficha de provincia, resumen](docs/capturas/06_provincia_resumen.png)

<details><summary>Pestañas de la ficha y capas del mapa</summary>

![Ficha: pronóstico de riesgo](docs/capturas/07_provincia_pronostico.png)
![Ficha: historial de casos](docs/capturas/08_provincia_historial.png)
![Ficha: condiciones ambientales](docs/capturas/09_provincia_ambiente.png)
![Capa de lluvia](docs/capturas/10_provincia_capa_lluvia.png)
![Capa de agua superficial Sentinel-1](docs/capturas/11_provincia_capa_agua.png)

</details>

**Historial epidemiológico**: casos frente a lluvia, estacionalidad y calendario semanal

![Casos y lluvia](docs/capturas/12_historial_casos_lluvia.png)

<details><summary>Estacionalidad y calendario semanal</summary>

![Estacionalidad](docs/capturas/13_historial_estacionalidad.png)
![Calendario semanal](docs/capturas/14_historial_calendario.png)

</details>

**Pronóstico de riesgo**: por provincia, confiabilidad y detalles técnicos

![Pronóstico por provincia](docs/capturas/15_pronostico_por_provincia.png)

<details><summary>Confiabilidad y detalles técnicos</summary>

![Confiabilidad](docs/capturas/16_pronostico_confiabilidad.png)
![Detalles técnicos](docs/capturas/17_pronostico_detalles_tecnicos.png)

</details>

**Fuentes y metodología**

![Fuentes y metodología](docs/capturas/18_fuentes_y_metodologia.png)


## Extracción de gacetas del MSP

Ejecutar desde la raíz del repositorio:

```bash
.venv/bin/python ingestion/extract_dengue.py
```

El extractor localiza en cada PDF la página que contiene `DENGUE` y el
encabezado `PROVINCIA ... TOTAL`. A partir de ese encabezado identifica las
columnas acumulado anterior, semana actual y acumulado, y usa el borde de
`TOTAL` para excluir el mapa lateral. No depende de una página ni de un
rectángulo fijo. Normaliza las 24 provincias y agrega su código DPA.

Una fila se acepta solo si el acumulado anterior + los casos semanales es igual
al acumulado publicado; el total de las 24 provincias debe ser igual al total
nacional. Las celdas semanales vacías se convierten en 0 únicamente cuando los
dos acumulados publicados son iguales, lo que lo prueba aritméticamente. Una
provincia ausente no se inventa: el PDF se reporta como error.

Resultados generados:

- `data/extracted/dengue_historico.csv`: registros que superaron validación.
- `data/extracted/cobertura_dengue.csv`: estado por PDF, año y semana.
- `data/extracted/errores_dengue.csv`: documentos descartados y causa.
- `data/extracted/regresion_antes_refactor/`: copia de los resultados previos.

En el lote local de 2024, las SE 01–09 tienen formatos tempranos que omiten
provincias de la tabla. Se conservan como errores de cobertura, no como ceros.
La SE 07 además declara SE 06 en su contenido, por lo que requiere revisar la
fuente de descarga antes de incorporarse al histórico.

## Datos provinciales y clima

Primero crear la dimensión provincial (DPA, población Censo 2022, geometría,
centroide, superficie y densidad calculadas desde la geometría):

```bash
.venv/bin/python ingestion/build_provinces.py
```

Después consultar Open-Meteo y agregar temperatura media y humedad relativa por
provincia y semana ISO. Para una prueba rápida se puede limitar a una provincia:

```bash
.venv/bin/python ingestion/fetch_open_meteo.py --start 2020-01-01 --end 2020-01-31 --limit 1
```

La ejecución completa sobrescribe de forma reproducible
`data/processed/clima_semanal_provincia.csv`. No incluye lluvia: esa variable se
obtendrá de CHIRPS para evitar mezclar fuentes en la variable principal de
precipitación.

## Lluvia CHIRPS por provincia

El agregado espacial se prepara en Earth Engine para calcular la media de
precipitación acumulada semanal dentro de cada polígono provincial. Sube
`data/processed/provincias_earth_engine.zip` como Shapefile asset, define su ID en
`earthengine/chirps_provincial_weekly.js`, ejecuta la exportación a Drive y
guarda el CSV descargado bajo `data/raw/chirps/`.

Después genera el dataset canónico y los rezagos de 1 a 4 semanas:

```bash
.venv/bin/python ingestion/prepare_chirps.py
```

## Sentinel-1: agua superficial potencial

`earthengine/sentinel1_agua_superficial_piloto.js` ejecuta una prueba corta de
un proxy SAR semanal: proporción de píxeles con VH bajo, excluyendo agua
permanente. No debe describirse como una medición de agua estancada sin
validación de campo. Usa el mismo asset provincial de Earth Engine y exporta
una tabla sin geometrías.
