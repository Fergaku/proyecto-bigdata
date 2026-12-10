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
