# Auditoría de Open-Meteo histórico

## Dictamen

**No versionar todavía como producto climático canónico.** Se conserva sin modificar `data/processed/clima_semanal_provincia.csv` como artefacto heredado, pero no debe unirse al calendario epidemiológico ni al modelo en su estado actual.

## Procedencia examinada

- Endpoint utilizado por el script: `https://archive-api.open-meteo.com/v1/archive`.
- Variables solicitadas: `temperature_2m_mean` y `relative_humidity_2m_mean`.
- Zona horaria solicitada: `America/Guayaquil`.
- Documentación oficial: <https://open-meteo.com/en/docs/historical-weather-api>.
- Cita sugerida por la propia fuente: Zippenfenig (2023), Open-Meteo.com Weather API, y Hersbach et al. (2023), ERA5 hourly data on single levels.

Open-Meteo documenta que la selección predeterminada `Best Match` mezcla IFS, ERA5 y ERA5-Land; para series consistentes recomienda seleccionar explícitamente ERA5 o ERA5-Land. El enunciado del proyecto indica Open-Meteo Historical Weather API (ERA5), por lo que la corrección propuesta fijará **ERA5** de forma explícita y lo declarará en la salida.

## Perfil del CSV heredado

| Control | Resultado |
| --- | --- |
| Filas | 8.664 |
| Grano aparente | provincia × semana ISO |
| Provincias | 24 códigos DPA, `01`–`24` |
| Duplicados de provincia × año × semana | 0 |
| Nulos | 0 en las 11 columnas |
| Días observados publicados | 7 en las 8.664 filas |
| Temperatura media | 6,29 a 28,80 °C |
| Humedad relativa media | 49,71 a 97,71 % |
| Fecha de consulta registrada | 2026-12-10T21:02:05.224883+00:00 |

La estructura y los rangos son plausibles, pero no demuestran por sí mismos el modelo de reanálisis usado ni hacen que la tabla sea compatible con la unidad temporal del proyecto.

## Hallazgos que bloquean la publicación canónica

1. **Calendario incorrecto.** `fetch_open_meteo.py` deriva `anio` y `semana` con `isocalendar()`. El proyecto usa semanas epidemiológicas ecuatorianas de domingo a sábado. La semana ISO no es una sustitución válida.
2. **Cobertura no alineada.** Frente al calendario epidemiológico construido, faltan 2020-SE01 y 2026-SE50 a SE53. Esas ausencias no se deben rellenar con cero; deben permanecer no disponibles o recuperarse desde observaciones diarias completas.
3. **Modelo no fijado.** El script no envía el parámetro de modelo. La etiqueta de salida `ERA5/ERA5-Land` no es reproducible ni está respaldada por la solicitud guardada.
4. **Cartografía heredada.** El script toma centroides de `data/processed/dim_provincias.csv`, dimensión antigua basada en geoBoundaries. La cartografía canónica aprobada para el proyecto es INEC DPA_2020.
5. **Procedencia insuficiente.** El CSV no guarda URL completa con parámetros, respuesta de selección de celda/modelo, hash de entrada geográfica ni un manifiesto independiente.
6. **Representatividad espacial.** Una observación de punto/centroide no equivale a promedio provincial. Puede usarse para temperatura y humedad como aproximación documentada, pero no debe presentarse como agregado por polígono.

## Corrección propuesta

1. Crear un extractor nuevo, sin reemplazar `fetch_open_meteo.py` ni su CSV heredado.
2. Leer el GeoJSON provincial INEC validado y obtener un punto representativo por geometría exclusivamente para la consulta puntual.
3. Fijar el modelo ERA5 y registrar en cada ejecución parámetros, coordenadas solicitadas, coordenadas devueltas, periodo, variables, zona horaria y URL de la API.
4. Descargar días que cubran los intervalos domingo–sábado del calendario epidemiológico y unir cada día por `fecha` con `dim_calendario_epidemiologico_2020_2026.csv`.
5. Publicar solo provincia × semana epidemiológica con exactamente siete días no nulos. Las semanas incompletas se reportarán en cobertura, no como ceros.
6. Emitir CSV derivado, manifiesto de procedencia, reporte de validación y diccionario de datos. Solo después de la revisión se crearán un commit y un push propios de Open-Meteo.

## Limitaciones que se conservarán

- ERA5 es reanálisis, no una estación meteorológica local.
- El punto representativo provincial puede no capturar variación de altitud o microclima dentro de la provincia.
- La fuente indica actualizaciones y disponibilidad con rezago; una corrida debe registrar su fecha de consulta.
- La variable lluvia principal seguirá siendo CHIRPS; Open-Meteo se limita aquí a temperatura y humedad.
