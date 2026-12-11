# Open-Meteo ERA5 por semana epidemiológica

## Propósito

Este producto entrega temperatura media a 2 m y humedad relativa media a 2 m para cada provincia ecuatoriana y semana epidemiológica. Se utiliza después como variables predictoras y para el dashboard. No sustituye la lluvia CHIRPS ni representa una medición de estación meteorológica.

## Procedencia

| Campo | Valor |
| --- | --- |
| Servicio | Open-Meteo Historical Weather API |
| Endpoint | `https://archive-api.open-meteo.com/v1/archive` |
| Modelo fijado | `era5` |
| Variables diarias | `temperature_2m_mean`, `relative_humidity_2m_mean` |
| Zona horaria diaria | `America/Guayaquil` |
| Cartografía de consulta | GeoJSON provincial validado, INEC DPA_2020 |
| Calendario de agregado | calendario epidemiológico ecuatoriano, domingo–sábado |
| Documentación | <https://open-meteo.com/en/docs/historical-weather-api> |

La API predeterminada puede combinar modelos. Por eso el parámetro `models=era5` se fija en cada consulta y se conserva la URL completa de respuesta en el archivo diario crudo.

## Flujo

```text
GeoJSON provincial INEC ──> punto representativo ──> Open-Meteo ERA5 diario
Calendario epidemiológico ─────────────────────────> unión por fecha
Observaciones diarias ──> siete días completos ────> provincia × semana epidemiológica
```

La consulta es puntual. El punto representativo pertenece a la provincia, pero no equivale a un promedio espacial provincial. La salida conserva tanto coordenadas solicitadas como coordenadas de la celda ERA5 entregada por la API.

## Productos

| Archivo | Tipo | Grano | Uso |
| --- | --- | --- | --- |
| `data/raw/open_meteo/open_meteo_era5_diario_2020_2026.csv` | original descargado | provincia × día | evidencia de respuesta API; no se versiona |
| `data/processed/climate/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv` | derivado validado | provincia × semana epidemiológica | modelo, Spark y dashboard |
| `data/extracted/climate/cobertura_open_meteo_era5_provincia_epi.csv` | control de cobertura | provincia × semana epidemiológica | distinguir completa, incompleta y fuera de corte |
| `data/extracted/climate/manifiesto_open_meteo_era5_provincia_epi.json` | manifiesto | ejecución | parámetros, hashes y fecha de consulta |
| `reports/climate/validacion_open_meteo_era5_provincia_epi.md` | reporte | ejecución | resultados de validación |

## Diccionario de datos semanal

| Columna | Tipo | Definición |
| --- | --- | --- |
| `codigo_provincia` | texto | DPA INEC de dos dígitos |
| `provincia` | texto | nombre de la provincia en cartografía INEC |
| `anio_epi`, `semana_epi` | entero | clave temporal epidemiológica ecuatoriana |
| `temperatura_media_c` | decimal | media de siete promedios diarios de temperatura a 2 m, °C |
| `humedad_relativa_media_pct` | decimal | media de siete promedios diarios de humedad relativa a 2 m, % |
| `dias_observados` | entero | debe ser 7 para una fila publicada |
| `dias_temperatura_no_nula`, `dias_humedad_no_nula` | entero | deben ser 7 para una fila publicada |
| `latitud_solicitada`, `longitud_solicitada` | decimal | punto representativo de la provincia INEC consultado |
| `latitud_celda_era5`, `longitud_celda_era5`, `elevacion_celda_m` | decimal | celda y elevación devueltas por Open-Meteo |
| `modelo` | texto | `era5` |
| `fuente`, `metodo_espacial` | texto | procedencia y limitación espacial |

## Cobertura y faltantes

Solo se publican semanas con siete fechas y siete valores no nulos de ambas variables. Una semana incompleta se conserva en el CSV de cobertura y nunca se reemplaza por cero. Una semana posterior a `--as-of-date` se marca `fuera_fecha_corte`.

En la ejecución con fecha de corte 2026-12-05, 2026-SE49 tuvo siete fechas pero solo seis valores de las dos variables por el rezago de la fuente; no se publicó. Las semanas 2026-SE50 a SE53 quedaron fuera de fecha de corte.

## Ejecución

```bash
.venv/bin/python ingestion/extract_open_meteo_era5_epidemiological.py \
  --start-epi-year 2020 --end-epi-year 2026 --as-of-date 2026-12-05
```

Para una prueba no persistente de una provincia:

```bash
.venv/bin/python ingestion/extract_open_meteo_era5_epidemiological.py \
  --start-epi-year 2020 --end-epi-year 2020 --as-of-date 2020-12-31 \
  --limit 1 --output /tmp/clima.csv --coverage-output /tmp/cobertura.csv \
  --raw-output /tmp/diario.csv --manifest-output /tmp/manifiesto.json \
  --report-output /tmp/reporte.md
```
