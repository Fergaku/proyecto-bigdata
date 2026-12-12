# Bitácora de ingesta

## 2026-12-10 — Transferencia y respaldo

- Decisión: preservar el avance local antes de integrar Google Drive.
- Verificación: repositorio `proyecto-bigdata`, rama `ingestion-datos`; se partió de `ecd56cf`.
- Resultado: commit local `1310487` (`chore: respaldar avance de ingesta historica de dengue`), sin push.
- Verificación de insumos: 331 PDF locales de dengue, 562.353.963 bytes; 95 validaciones completas, 53 parciales y 183 errores en `cobertura_dengue.csv`.
- Seguridad: se actualizó `.gitignore` para credenciales OAuth, tokens, secretos y claves antes de generar credenciales.
- Pendiente inmediato: diseñar cliente de Google Drive y pedir intervención del usuario únicamente al requerir Google Cloud/OAuth.

## 2026-12-10 — Cliente de Google Drive sin OAuth

- Decisión: implementar la lógica reutilizable sin crear credenciales, tokens ni abrir un navegador.
- Resultado: `ingestion/drive_client.py` ofrece autenticación diferida, carpetas idempotentes, deduplicación SHA-256, subida resumible, descarga validada y metadatos de procedencia.
- Control: el módulo importa SDKs de Google únicamente durante autenticación/transferencia para permitir pruebas offline de su lógica local.
- Pendiente: instalar las dependencias, configurar un proyecto Google Cloud y ejecutar la prueba de un único PDF con autorización del usuario.

## 2026-12-10 — Prueba real de Google Drive

- OAuth autorizado para la cuenta configurada; `secrets/token.json` se generó localmente y permanece ignorado por Git.
- Prueba ejecutada sobre `2020_SE37.pdf`, que ya tenía validación completa.
- Resultado: carga a `proyecto-bigdata-ingesta/dengue/2020`, descarga y SHA-256 idéntico (`5689f959…365afe`), tamaño 2.282.856 bytes y 24 registros extraídos idénticos a la copia local.
- Evidencia: `data/extracted/drive_manifest.csv` conserva URL MSP, hash, identificador Drive, enlace de visualización y fecha de consulta.
- Pendiente: crear el ejecutable de migración idempotente y migrar los 331 PDF por enfermedad/año.

## 2026-12-10 — Carpeta compartida y migración idempotente

- Arquitectura acordada: Drive archiva documentos originales; no reemplaza HDFS ni es una dependencia del pipeline, Kafka, Spark, backend o demostración offline. Git conserva código, documentación y CSV procesados razonables.
- Comprobación de acceso mínimo: el token `drive.file` no puede localizar por nombre la carpeta compartida preexistente `Universidad/Procesamiento Masivo de Datos/Proyecto 2do parcial`; no se creó ni modificó contenido remoto.
- Implementación: `ingestion/migrate_drive.py` recibe explícitamente `--root-folder-id`, valida esa carpeta, crea la estructura `01 - Datos originales/MSP/Dengue/<año>`, reutiliza archivos por SHA-256 y registra un manifiesto actualizable tras cada PDF.
- Pendiente bloqueante: obtener el ID de la carpeta raíz y autorizar el acceso de mínimo privilegio que permita utilizarla. No migrar en masa hasta verificar una copia en la ubicación definitiva.

## 2026-12-10 — Validación de carpeta compartida definitiva

- Raíz validada por ID: `Proyecto 2do parcial` (`1Ywx_pQzcz_WvZpdWo1tHqdGp9ZEVGp-Z`).
- OAuth se renovó con el alcance `drive`, necesario para acceder programáticamente a una carpeta preexistente; el token anterior `drive.file` se conservó solo como respaldo local ignorado por Git.
- Prueba definitiva: `2020_SE37.pdf` se reutilizó y movió, sin duplicarse, a `01 - Datos originales/MSP/Dengue/2020/`.
- Verificación posterior: tamaño y SHA-256 coincidentes; descarga desde la ubicación definitiva y extracción idéntica a la local (24 registros).
- Pendiente: lanzar la migración idempotente de los 331 PDF y registrar los resultados por archivo.

## 2026-12-10 — Migración completa de dengue

- Primera pasada: 331 transferencias verificadas sin errores de red, hash o tamaño; no se eliminó ningún PDF local.
- Auditoría del manifiesto detectó que dos semanas distintas comparten contenido binario. Se corrigió la deduplicación: ahora conserva cada identidad documental (`archivo`, año, semana) y reutiliza solo una carga previa con el mismo nombre y SHA-256. Evita duplicados de reejecución sin ocultar una semana distinta.
- Pendiente inmediato: migrar la entrada lógica faltante `2026_SE39.pdf`, repetir auditoría y hacer commit del manifiesto completo.
- Corrección final: `2026_SE39.pdf` y `2026_SE40.pdf` quedaron como archivos físicos y entradas de manifiesto separadas, aunque comparten el mismo contenido. La auditoría final confirma 331/331 entradas con URL MSP, SHA-256, tamaño e ID Drive.

## 2026-12-10 — Evaluación exploratoria de dengue

- Se creó `ingestion/analyze_dengue.py`, que lee los CSV sin modificarlos y genera reporte, tablas y gráficas reproducibles.
- Hallazgos: 3.443 registros, 148/331 PDFs con validación (95 completos y 53 parciales), 183 errores, cero nulos y cero duplicados en la clave epidemiológica.
- Limitación: la cobertura es heterogénea; 2024 alcanza 98,0% de aceptación, mientras 2026 no tiene PDFs aceptados. No se imputaron semanas o provincias como cero.
- Salidas: `docs/ANALISIS_HISTORICO_DENGUE.md` y `reports/dengue_eda/`.

## 2026-12-10 — Recuperación de formato 2023

- Inspección visual: las gacetas SE 04–05 de 2023 usan encabezado `SE 1 a SE n`; el extractor solo reconocía rangos con guion.
- Cambio: se aceptó `a` como separador de rango, sin relajar las validaciones de suma, total nacional, duplicados ni cobertura.
- Resultado: recuperados 2 PDF como `validado_parcial` (21 provincias cada uno), 42 registros nuevos; cobertura pasó de 148 a 150 PDF aceptados y errores de 183 a 181.
- No se recuperaron 2025–2026: 2025 tiene una tabla de corte con columnas adicionales que requiere un parser separado; 2026 muestra tasas/gráficos, no una tabla semanal provincial equivalente. No se infirieron casos.

## 2026-12-10 — Diagnóstico de fuentes 2025–2026

- 2025: inspección visual confirma tabla provincial de casos semanales y acumulados; es recuperable por un parser específico.
- 2026: se publican tasas provinciales, gráficos y totales nacionales, pero no casos semanales provinciales. Se clasifica como limitación de fuente, no error de extracción; no se convierten tasas ni gráficas a casos.

## 2026-12-10 — Dimensión provincial y prueba climática

- Decisión: continuar con las fuentes independientes de las gacetas para no bloquear a la rama de infraestructura.
- Implementación: `build_provinces.py` crea la dimensión de 24 provincias con DPA, población del Censo INEC 2022, centroide y geometría ADM1 de geoBoundaries. La superficie/densidad se rotulan como cálculo de geometría, no como cifra oficial.
- Prueba: `fetch_open_meteo.py --start 2020-01-01 --end 2020-01-31 --limit 1` obtuvo tres semanas completas para Azuay con temperatura media y humedad relativa media.
- Control: se preserva DPA como texto de dos dígitos; las semanas incompletas no se publican. La salida de prueba se ejecuta con `--output` distinto para no reemplazar el dataset canónico.
- Descarga completa: Open-Meteo retornó 8.664 filas semanales (361 semanas completas × 24 provincias) entre 2020 y la semana cerrada más reciente de 2026. Se verificaron cero claves duplicadas, 24 DPA únicos y compatibilidad completa con los DPA del histórico de dengue.
- Pendiente: empezar CHIRPS agregado por polígono y reemplazar la superficie calculada por una cifra oficial si el informe exige una cartografía oficial.

## 2026-12-10 — Preparación de lluvia CHIRPS

- Decisión: agregar CHIRPS por polígono provincial en Earth Engine, no por centroide, para obtener el promedio espacial de precipitación acumulada semanal.
- Implementación: `earthengine/chirps_provincial_weekly.js` exporta 2020-SE02 a 2026-SE49 a Drive usando `UCSB-CHG/CHIRPS/DAILY`; `prepare_chirps.py` valida el CSV y genera rezagos de 1–4 semanas por provincia.
- Pendiente bloqueante: autenticar una cuenta académica de Earth Engine, subir `provincias.geojson` como Table asset, ejecutar la tarea de exportación y descargar el CSV. No se afirma todavía que el dataset de lluvia esté generado.

## 2026-12-10 — Compatibilidad Shapefile de Earth Engine

- Hallazgo: el formulario actual de Earth Engine no admite GeoJSON como Table asset; solo admite Shapefile para geometrías vectoriales.
- Implementación: `export_provinces_shapefile.py` genera `data/processed/provincias_earth_engine.zip` con `.shp`, `.shx`, `.dbf` y `.prj` en EPSG:4326. Se verificaron 24 formas y los campos DPA/provincia.
- Control: el script CHIRPS renombra `codigo_dpa` de Shapefile a `codigo_provincia` en la exportación, preservando la llave de los CSV del proyecto.

## 2026-12-10 — Asset provincial disponible en Earth Engine

- Resultado: el usuario confirmó que el Shapefile provincial fue cargado y quedó listo en `projects/calcium-aria-419017/assets/provincias_earth_engine`.
- Cambio: ese ID se configuró en `earthengine/chirps_provincial_weekly.js`; queda pendiente ejecutar la exportación de CHIRPS a Drive y procesar el CSV descargado.

## 2026-12-10 — Ajuste de ejecución CHIRPS

- Hallazgo: imprimir la colección semanal completa o una muestra en Console fuerza una evaluación interactiva de miles de reducciones y parece congelar Code Editor.
- Cambio: se quitaron las impresiones de la colección. El cálculo se debe iniciar exclusivamente como tarea asíncrona de `Export.table.toDrive` desde la pestaña Tasks.

## 2026-12-10 — Corrección de cobertura CHIRPS

- Error observado: la exportación falló con `Image.reduceRegions: Image has no bands` porque el rango solicitaba semanas posteriores a la disponibilidad de CHIRPS v2 final.
- Cambio: el fin exclusivo se fija en `2026-09-28`, con datos hasta 2026-SE39. No se imputan semanas sin imágenes.

## 2026-12-10 — Corrección de tamaño de exportación CHIRPS

- Hallazgo: la primera exportación completada pesó 182,3 MB porque Earth Engine incluía la geometría provincial completa en cada fila semanal.
- Cambio: se elimina la geometría con `setGeometry(null)` antes de `Export.table.toDrive`; la geometría se conserva solo en el asset independiente. La primera descarga no debe moverse ni usarse en el pipeline.

## 2026-12-10 — Validación de exportación CHIRPS

- Archivo recibido: `chirps_provincial_semanal_2020_2026_tabla.csv`, 1,7 MB; 8.424 filas, 24 provincias y fechas semanales de 2020-SE02 a 2026-SE39.
- Hallazgo: las columnas `anio`/`semana` exportadas por Earth Engine generan 24 duplicados al cruzar un cambio de año, aunque las fechas semanales son correctas.
- Cambio: `prepare_chirps.py` recompone la clave ISO desde `fecha_inicio`, verifica intervalos de siete días, descarta metadatos de exportación y después calcula rezagos por provincia.

## 2026-12-10 — Preparación de piloto Sentinel-1

- Decisión: probar primero enero de 2024 para comprobar cobertura y coste antes de ejecutar el histórico completo.
- Implementación: `sentinel1_agua_superficial_piloto.js` usa VH de `COPERNICUS/S1_GRD`, excluye agua permanente JRC y produce porcentaje provincial semanal a 100 m, sin exportar geometrías.
- Limitación: el resultado es proxy de agua superficial potencial, no evidencia directa de agua estancada; se conservarán semanas sin imágenes como ausencia de observación.

## 2026-12-11 — Corrección del calendario epidemiológico (auditoría)

- Hallazgo: la regla "semana ISO del lunes" asignaba 2025-12-28..2026-01-03 a 2026-SE01. El MSP publicó esa semana como 2025-SE53 (gaceta ETV SE 53, corte 03/01/2026) y la 2026-SE01 con corte 10/01/2026; el calendario MMWR de los CDC coincide.
- Cambio: `build_epidemiological_calendar.py` asigna la semana al año de su miércoles (domingo + 3 días). Anclas verificadas: 2013-SE10, 2020-SE01, 2020-SE53, 2025-SE53, 2026-SE01. Pruebas en `tests/test_epidemiological_calendar.py` (5/5 OK).
- Resultado: 2025 pasa a 53 semanas y 2026 a 52; cambian 53 etiquetas (todas las semanas desde 2025-12-28). Las fechas no cambian.
- Reetiquetado: `prepare_chirps_epidemiological.py` (8.568 filas; valores de lluvia y rezagos idénticos por fecha) y `extract_open_meteo_era5_epidemiological.py --from-raw` (opción nueva; reagrega el crudo diario sin consultar la API; 8.664 semanas completas). No se volvió a ejecutar Earth Engine.
- Comandos: `python -m unittest discover -s tests`; `python ingestion/build_epidemiological_calendar.py`; `python ingestion/prepare_chirps_epidemiological.py`; `python ingestion/extract_open_meteo_era5_epidemiological.py --from-raw data/raw/open_meteo/open_meteo_era5_diario_2020_2026.csv --as-of-date 2026-12-05`.

## 2026-12-11 — Leptospirosis: descarga y extracción de gacetas zoonóticas del MSP

- **Fuente:** páginas anuales de gacetas zoonóticas del MSP (2020-2023 `enfermedades-zoonoticas-{año}`, 2024-2026 `gacetas-enfermedades-zoonoticas-{año}`).
- **Scripts:** `ingestion/download_leptospirosis.py` (322 PDF en `data/raw/leptospirosis/{año}/`, nombre original) y `ingestion/extract_leptospirosis.py`.
- **Salidas:** `data/extracted/leptospirosis_historico.csv`, `cobertura_leptospirosis.csv`, `errores_leptospirosis.csv`, `manifiesto_leptospirosis.json`, `reporte_descargas_leptospirosis.csv`; reporte `reports/leptospirosis/validacion_leptospirosis.md`.
- **Resultado:** 292/322 PDF aceptados (la suma provincial cuadra con el Total publicado); 23 rechazados (sin tabla de leptospirosis, tabla cortada o de otro año) y 7 duplicados de semana.
- **Decisiones:** semana leída del PDF y no del nombre del archivo; provincia ausente de una tabla validada = 0; `casos` = diferencia de acumulados (casos notificados en la semana de reporte); la columna 'SE n' publicada se conserva como `casos_semana_publicada` porque el MSP la revisa al alza; gacetas con Total anómalo se excluyen como base.
- **Limitaciones:** ruptura de definición (confirmados 2020-2022 frente a A270-A279 con probables desde 2023); semanas faltantes (sobre todo 2022 y 2024); conteos semanales bajos.
- **Pruebas:** `tests/test_download_leptospirosis.py` (2) y `tests/test_extract_leptospirosis.py` (9), OK.

## 2026-12-12 — Dengue: rescate de gacetas y tablas de tasas por 100 mil

- **Hallazgo:** solo 150/331 gacetas de dengue se leían. Causas: ~100 tablas de casos con formatos no reconocidos y, desde 2025-SE21, tablas que publican solo tasas por 100 mil por clasificación (DCSA, DG, DSSA).
- **Scripts nuevos:** `ingestion/extract_dengue_v2.py` (casos 2020 a 2025-SE20; reutiliza el lector de leptospirosis) e `ingestion/extract_dengue_tasas.py` (tasas 2025-SE21 a 2026). `extract_leptospirosis.py` se generalizó (patrón de título, etiquetas de mapa, fila "Zona no delimitada", agrupación por columnas) sin cambiar sus resultados (+1 gaceta: 2022 ZOONOTICAS-SE_26).
- **Salidas:** `data/extracted/dengue_historico_v2.csv`, `cobertura_dengue_v2.csv`, `errores_dengue_v2.csv`, `manifiesto_dengue_v2.json`, `dengue_tasas.csv`, `cobertura_dengue_tasas.csv`. El antiguo `dengue_historico.csv` no se modificó.
- **Resultado:** casos 237/283 PDF (antes 150), sin diferencias con la versión anterior en las semanas comunes; tasas 74 gacetas (2025: 27, 2026: 47).
- **Decisión (Pau):** objetivo de dengue = tasa por 100 mil en todos los años (INEC para los años con casos, tasa MSP desde 2025-SE21).
- **Reglas:** semana de la gaceta = semana del archivo cuando el encabezado tiene errata; gacetas idénticas a la anterior se descartan (2026-SE40 = SE39); diferencias negativas (revisiones del MSP) quedan como faltantes.
- **Validación:** `reports/dengue/validacion_dengue.md`. Pruebas: `tests/test_extract_dengue_tasas.py` (3) y `tests/test_extract_leptospirosis.py` (9), OK.
