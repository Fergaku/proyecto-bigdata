# Validación de clima Open-Meteo ERA5 por semana epidemiológica

- Estado: **APROBADA**.
- Modelo solicitado explícitamente: `era5`.
- Provincias consultadas: 24.
- Semanas completas publicadas: 8664.
- Cobertura completa: 8664; incompleta o ausente: 24; fuera de fecha de corte: 96.
- Convención temporal: semana epidemiológica ecuatoriana domingo–sábado, unida desde `dim_calendario_epidemiologico_2020_2026.csv`.

## Alcance espacial

Cada consulta usa un punto representativo de la geometría provincial oficial INEC. Open-Meteo puede devolver una celda ERA5 distinta del punto solicitado; ambas coordenadas se conservan. El resultado no es un promedio areal de provincia.

## Fuente y limitaciones

- Endpoint: `https://archive-api.open-meteo.com/v1/archive`.
- Variables: `temperature_2m_mean,relative_humidity_2m_mean`.
- Zona horaria: `America/Guayaquil`.
- Documentación: <https://open-meteo.com/en/docs/historical-weather-api>.
- ERA5 es un reanálisis. No sustituye mediciones de estación ni la lluvia CHIRPS del proyecto.

## Errores

- Ninguno.
