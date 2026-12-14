# Datos provinciales y clima

## Propósito

Estos artefactos proporcionan la llave espacial común del proyecto:
`codigo_provincia` (DPA de dos dígitos) y las claves temporales `anio`,
`semana` (semana ISO). Permiten unir las gacetas de dengue con las fuentes
climáticas y, posteriormente, CHIRPS y Sentinel-1.

## Salidas

- `data/processed/dim_provincias.csv`: 24 provincias, DPA, población, área,
  densidad y centroide.
- `data/processed/provincias.geojson`: geometría ADM1 para mapa y para futuros
  agregados espaciales. No debe enviarse a Kafka.
- `data/processed/clima_semanal_provincia.csv`: temperatura media y humedad
  relativa media semanal; solo se publican semanas con siete días observados.

## Procedencia y limitaciones

- La población es la del **Censo de Población y Vivienda 2022 del INEC**. Se
  usa Pichincha = Distrito Metropolitano de Quito + resto de cantones.
- La geometría ADM1 procede de **geoBoundaries gbOpen**. Es una capa abierta de
  conveniencia; para una entrega cartográfica oficial se debe sustituir por la
  capa de CONALI/IGM. El script conserva URL y fecha de consulta.
- `superficie_geometria_km2` y `densidad_hab_km2` se calculan desde esa
  geometría WGS84 mediante una aproximación equirectangular. Son adecuados para
  la variable de densidad del prototipo y están explícitamente marcados como no
  oficiales.
- El clima proviene de la Historical Weather API de **Open-Meteo**, basada en
  reanálisis ERA5/ERA5-Land, consultada sobre el centroide provincial. No debe
  interpretarse como promedio zonal de una provincia; CHIRPS y Sentinel-1 sí se
  agregarán por polígono.

## Ejecución

```bash
.venv/bin/python ingestion/build_provinces.py
.venv/bin/python ingestion/fetch_open_meteo.py --start 2020-01-01 --end 2026-12-06
```

El cliente espera dos segundos entre provincias y reintenta respuestas HTTP 429
con espera creciente; no lanzar procesos paralelos contra esta API.

Para no sobrescribir el conjunto canónico durante una prueba:

```bash
.venv/bin/python ingestion/fetch_open_meteo.py --start 2020-01-01 --end 2020-01-31 \
  --limit 1 --output /tmp/clima_prueba.csv
```

## Fuentes

- INEC: [Censo de Población y Vivienda 2022](https://www.ecuadorencifras.gob.ec/censo-de-poblacion-y-vivienda/).
- geoBoundaries: [API gbOpen](https://www.geoboundaries.org/api/), licencia y
  versión se consultan al ejecutar el script.
- Open-Meteo: [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api).
- CHIRPS: [catálogo Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY).

## CHIRPS y Earth Engine

La configuración ya está preparada en
`earthengine/chirps_provincial_weekly.js`. Requiere una cuenta de Earth Engine:

1. Generar y subir `data/processed/provincias_earth_engine.zip` como un
   **Shapefile asset**. El ZIP contiene `.shp`, `.shx`, `.dbf` y `.prj`.
2. Sustituir `PROVINCES_ASSET` por el identificador del asset creado.
3. Ejecutar el script y activar la exportación a Drive.
4. Descargar el CSV a `data/raw/chirps/` y ejecutar:

```bash
.venv/bin/python ingestion/prepare_chirps.py
```

El script usa `UCSB-CHG/CHIRPS/DAILY`, suma los siete días de cada semana ISO
y calcula la media espacial provincial; por eso `lluvia_acumulada_mm` se mide
en mm semanales y no depende de un centroide. El preparador rechaza claves
duplicadas, lluvia negativa o ausente, y calcula rezagos sin cruzar provincias.

La clave `anio`/`semana` del dataset procesado se deriva localmente de
`fecha_inicio` usando ISO 8601. Esto evita etiquetas ambiguas de Earth Engine
en los lunes de cambio de año y mantiene compatibilidad con el histórico MSP.

No imprimir la colección semanal en la consola de Earth Engine: la evaluación
interactiva de 8.664 reducciones puede parecer bloqueada. Ejecutar el script
sin impresiones y lanzar la exportación únicamente desde **Tasks**.

CHIRPS v2 final tiene retraso de publicación. El script corta en 2026-SE39, la
última semana completa disponible al preparar este lote; no genera semanas con
colecciones vacías ni rellena lluvia inexistente.

La geometría no se exporta junto a cada observación: permanece como asset
provincial separado. Esto evita un CSV de cientos de MB y deja una tabla apta
para Kafka, Spark y Git/Drive.

## Piloto Sentinel-1

`earthengine/sentinel1_agua_superficial_piloto.js` calcula para enero de 2024
el porcentaje semanal de píxeles con baja retrodispersión VH, tras excluir agua
permanente JRC. Es un **proxy de agua superficial potencial**: superficies
lisas, sombras de radar y otros efectos pueden parecer agua. Antes de usarlo
como variable de “agua estancada” se debe comprobar cobertura, distribución y
coherencia espacial; nunca convertir semanas sin imágenes Sentinel-1 en cero.
