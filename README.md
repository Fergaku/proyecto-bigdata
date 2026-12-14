# proyecto-bigdata

Proyecto final de Procesamiento Masivo de Datos: alerta temprana de dengue.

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
