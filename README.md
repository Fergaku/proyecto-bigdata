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

Para ver predicciones, el clúster debe haber corrido antes `scripts/cargar_hdfs.sh`,
`spark/batch_integracion.py`, `spark/entrenar_modelos.py` y `spark/streaming_alertas.py --desde-inicio`
(ver `docs/FLUJO_STREAMING.md`).

### Capturas

Tomadas el 14-dic-2026 con los mensajes reales del tópico `alertas-riesgo` (1.440 mensajes, modelos
v3 del canal endémico), semana consultada 2025-SE40. Incluyen los paneles que solo aparecen al hacer clic.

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
