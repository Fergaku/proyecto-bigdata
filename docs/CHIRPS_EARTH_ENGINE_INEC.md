# CHIRPS con cartografía INEC y semanas epidemiológicas

## Qué quedó corregido localmente

- El GeoJSON validado INEC DPA_2020 se verifica con 24 DPA y se convierte a un ZIP Shapefile compatible con Earth Engine.
- El nuevo script Earth Engine usa intervalos domingo–domingo. El validador local asigna `anio_epi` y `semana_epi` desde `dim_calendario_epidemiologico_2020_2026.csv`, por lo que no depende de patrones de fecha de Earth Engine en cruces de año.
- Las semanas con menos de siete imágenes CHIRPS quedan en el CSV de cobertura; no se reducen ni se convierten en lluvia cero.
- El procesador local rechaza duplicados, lluvia nula/negativa y cobertura no completa. Los rezagos 1–4 no cruzan huecos.

## Paso manual requerido en Earth Engine

1. Ejecuta desde la raíz:

   ```bash
   .venv/bin/python ingestion/prepare_inec_earth_engine_upload.py
   ```

2. En Earth Engine Code Editor, abre **Assets → NEW → Table upload** y carga `data/extracted/cartography/provincias_inec_dpa_2020_earth_engine.zip`. Earth Engine acepta este ZIP Shapefile (`.shp`, `.shx`, `.dbf`, `.prj`), no el GeoJSON directamente en este flujo.
3. Asigna un asset nuevo, por ejemplo `projects/TU_PROYECTO/assets/inec_dpa_2020_provincias`. No reemplaces `projects/calcium-aria-419017/assets/provincias_earth_engine`.
4. Copia el identificador del asset en `earthengine/chirps_provincial_epidemiological_inec.js`, reemplazando solo `PROVINCES_ASSET`.
5. Ejecuta el script en Code Editor y lanza ambas tareas desde **Tasks**. Descarga ambos CSV a `data/raw/chirps/` con estos nombres:

   ```text
   chirps_inec_se_epi_2020_2026.csv
   chirps_inec_cobertura_epi_2020_2026.csv
   ```

6. Ejecuta el validador local:

   ```bash
   .venv/bin/python ingestion/prepare_chirps_epidemiological.py
   ```

## Resultado esperado

La salida canónica será `data/processed/climate/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv`. Solo aparecerá tras una exportación nueva que pase los controles. El CSV ISO heredado se conserva sin modificar como evidencia histórica, pero no se usará para modelado.

## Evidencia para la entrega

Cuando el script se ejecute correctamente, captura el mapa/resultados en Earth Engine para la figura obligatoria de agua superficial o para documentar la extracción CHIRPS. Registra el identificador del asset, fecha de exportación y enlace/tarea de Earth Engine en el manifiesto de ejecución.
