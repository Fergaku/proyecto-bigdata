# Transferencia de contexto: proyecto final de Procesamiento Masivo de Datos

Fecha de actualización: 10 de diciembre de 2026 (America/Guayaquil).
Repositorio local: `proyecto-bigdata`; rama de trabajo: `ingestion-datos`.

## Propósito y fecha de entrega

El proyecto es un sistema de alerta temprana de brotes post-inundación de dengue y leptospirosis en Ecuador. La unidad de análisis es **provincia × semana epidemiológica**. Debe predecir y ordenar el riesgo provincial con 2 a 4 semanas de anticipación para priorizar fumigación, brigadas y prevención.

La entrega indicada es el domingo 13 de diciembre de 2026. Un integrante desarrolla Docker Compose, HDFS, Kafka y Spark; esta rama cubre principalmente ingesta de datos y después el frontend. No modificar su rama, no hacer merge ni push sin autorización.

## Estado confirmado del repositorio

- Commit previo auditado: `ecd56cf` (`feat: automatizar descarga y extraccion de gacetas del MSP`).
- Respaldo local creado durante esta transferencia: `1310487` (`chore: respaldar avance de ingesta historica de dengue`). Está un commit por delante de `origin/ingestion-datos`; **no se hizo push**.
- Se configuró `.gitignore` antes de generar OAuth: ignora `.env`, secretos, archivos de credenciales, tokens y claves. No guardar credenciales en Git ni en el frontend.
- Los 331 PDF originales están bajo `data/raw/dengue/`, ignorados por Git; se verificaron 562.353.963 bytes en total. No eliminarlos.

## Requisitos académicos (confirmados en el enunciado)

### Datos, periodo y modelo

- Entrenar con 2020–2024 (incluye El Niño 2023–2024) y probar con 2025–2026.
- Definir brote como casos superiores al canal endémico: media histórica + 2 desviaciones estándar.
- Comparar al menos dos algoritmos Spark MLlib (ejemplos: Random Forest y GBT), con validación temporal, nunca partición aleatoria.
- Reportar Recall, F1 y AUC; justificar por qué Recall es prioritario en salud pública.
- Variables mínimas: lluvia acumulada con rezagos de 1–4 semanas, porcentaje provincial de agua estancada, temperatura media, humedad, casos previos y densidad poblacional.

### Infraestructura y flujo

- Docker Compose debe levantar HDFS, Kafka y Spark con un solo comando.
- HDFS debe usar `/raw`, `/processed` y `/models`; procesados en Parquet, particionados por año y semana.
- Kafka requiere, como mínimo, `casos-reportados`, `clima` y `alertas-riesgo`.
- Productores deben reproducir los datos históricos como flujo en tiempo real.
- Spark debe hacer batch histórico y Spark Structured Streaming: Kafka → cálculo de riesgo → `alertas-riesgo`.
- El dashboard debe mostrar mapa de riesgo bajo/medio/alto, evolución de casos frente a lluvia y ranking de intervención.

### Entregables

- GitHub: código, `docker-compose.yml` y README de despliegue.
- Informe APA 7 de 15–20 páginas: resumen, palabras clave, introducción, marco teórico, metodología, resultados, discusión, conclusiones y referencias. Incluir capturas tituladas del clúster, HDFS, Kafka, Spark UI, Earth Engine, métricas y dashboard.
- Video de máximo 10 minutos: flujo dato en Kafka → Spark → alerta → dashboard, con participación de todo el grupo y enlace público/no listado.
- Dashboard funcional local o publicado. Prepararse para explicar arquitectura, clúster, visualización y trabajo realizado.

## Fuentes acordadas

| Fuente | Uso | Enlace |
|---|---|---|
| MSP, gacetas de ETV | Dengue provincial semanal; PDF preliminar | [Ejemplo 2026](https://www.salud.gob.ec/wp-content/uploads/2026/11/ETV_Gaceta_45.pdf) |
| MSP, eventos zoonóticos | Leptospirosis provincial semanal | [Ejemplo 2025](https://www.salud.gob.ec/wp-content/uploads/2025/06/Eventos_Zoo_DNVE-SE-01-25_2025.pdf) |
| Sentinel-1 SAR | Agua estancada; preferir polarización VH | [Catálogo Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD), [guía UN-SPIDER](https://un-spider.org/advisory-support/recommended-practices/recommended-practice-google-earth-engine-flood-mapping/step-by-step) |
| CHIRPS | Lluvia diaria 0,05° desde 1981 | [UCSB](https://www.chc.ucsb.edu/data/chirps), [NOAA ERDDAP](https://coastwatch.pfeg.noaa.gov/erddap/griddap/chirps20GlobalDailyP05.html), [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/UCSB_CHG_CHIRPS_DAILY) |
| Open-Meteo Historical / ERA5 | Temperatura y humedad; sin API key | [Documentación](https://open-meteo.com/en/docs/historical-weather-api) |
| INEC / Geoportal | Población, densidad y marco geográfico | [INEC](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Geografia_Estadistica/Micrositio_geoportal/index.html) |
| HDX | Alternativa de límites administrativos en shapefile | [Dataset](https://data.humdata.org/dataset/ab3c7592-3b0c-41cd-999a-2919a6b243f2) |
| OPS/PLISA y OpenDengue | Contexto y validación externa | [PLISA](https://www.paho.org/plisa), [OpenDengue](https://opendengue.org/data.html) |

Earth Engine requiere cuenta académica gratuita. Para CHIRPS reciente usar UCSB o ERDDAP, porque la copia de Earth Engine puede llegar con retraso. El análisis por cantón es opcional y da puntos extra únicamente si se obtienen datos del MSP vía solicitud LOTAIP.

## Implementado y verificado

### Descarga de dengue

`ingestion/download_msp.py` recorre 2020–2026, descubre PDFs en las páginas anuales del MSP, interpreta nombres históricos variables, excluye material de fiebre amarilla/zoonótico/leptospirosis, deduplica por semana y descarga incrementalmente. Valida la firma `%PDF-`, conserva la URL original, limita la carga al MSP y escribe `data/extracted/reporte_descargas.csv` con fecha UTC de consulta.

La auditoría verificó 331 PDF. El reporte tiene 332 filas (incluye un registro no asociado a un PDF descargado). El nombre local canónico es `AAAA_SEss.pdf`.

### Extracción y validación de dengue

`ingestion/extract_dengue.py` usa `pdfplumber`, busca la página de dengue sin suponer número de página ni rectángulo fijo, detecta el encabezado `PROVINCIA ... TOTAL`, deriva columnas por posición y excluye el mapa lateral. Normaliza las 24 provincias a código DPA.

Reglas implementadas:

- La semana del encabezado debe coincidir con el nombre del archivo.
- La suma provincial debe cuadrar con el total nacional publicado.
- Por provincia, acumulado anterior + semana debe ser igual al acumulado. Para SE 1, semanal debe igualar acumulado.
- Una celda semanal vacía se convierte en cero solo si ambos acumulados publicados prueban que el valor es cero.
- No se inventan provincias ausentes. Los PDF con cobertura parcial que superan las reglas aritméticas se conservan con estado `validado_parcial`.
- Se rechazan duplicados provinciales y se conserva el motivo de error.

Salidas versionadas:

- `dengue_historico.csv`: 3.443 registros sin duplicados; columnas `anio`, `semana`, `codigo_provincia`, `provincia`, `enfermedad`, `casos`, `fuente`, `pagina_tabla`, `url_fuente`.
- `cobertura_dengue.csv`: 331 PDFs; 95 `validado_completo`, 53 `validado_parcial`, 183 `error`.
- `cobertura_provincial_dengue.csv`: 3.552 filas de presencia/ausencia por provincia.
- `errores_dengue.csv`: 183 errores clasificados.
- Directorios `regresion_antes_refactor/` y `regresion_2024_antes_historico/`: resultados de comparación conservados, no borrar.

Pruebas ya realizadas: extracción correcta de `2020_SE37.pdf` y `2020_SE40.pdf`; detección deliberada de error para `2020_SE19.pdf`.

## Problemas conocidos y decisiones vigentes

- Los formatos del MSP cambian por año y algunos PDFs tienen texto superpuesto, nombres truncados, tablas sin encabezado reconocible, totales inconsistentes o discrepancia entre semana en nombre y encabezado.
- Ejemplos: `2020_SE19.pdf` no tiene tabla provincial reconocible; 2024 SE 01–09 omiten provincias o tienen cobertura no completa; 2024 SE 07 declara SE 06 internamente y necesita revisar su URL antes de incorporarse como semana 07.
- El estado parcial es válido si las filas presentes satisfacen los controles aritméticos. La ausencia no equivale a cero.
- Las gacetas son preliminares y pueden cambiar: preservar URL y fecha de consulta; documentar fecha de corte para el informe.
- La evidencia histórica está en CSV versionados y los PDFs locales no se deben borrar ni versionar por su tamaño.

## Investigación realizada, aún no implementada

- Se identificaron las fuentes oficiales anteriores y los requisitos de sus credenciales/actualización.
- Sentinel-1 debe procesarse en Google Earth Engine y exportar **solo agregados provinciales/semanales** (porcentaje o indicador de agua estancada), no imágenes crudas.
- Open-Meteo es candidato para el productor Kafka de clima, porque no necesita clave.
- CHIRPS debe agregarse por provincia y semana, creando además rezagos 1–4.

No hay evidencia en este repositorio de ingesta implementada de leptospirosis, Open-Meteo, CHIRPS, Sentinel-1, INEC, cartografía, Earth Engine, HDFS, Kafka, Spark, modelo predictivo, backend ni frontend. No presentar estas piezas como terminadas.

## Implementación posterior a la auditoría

Se añadió `ingestion/drive_client.py`, sin ejecutar OAuth ni transferir archivos. Incluye autenticación diferida con archivos locales ignorados, creación idempotente de carpetas, SHA-256 por streaming, deduplicación por hash almacenado en `appProperties`, carga resumible, metadatos de procedencia y descarga con verificación SHA-256. Sus dependencias están declaradas en `requirements.txt`. Falta instalar las dependencias y probarlo con autorización del usuario.

La autorización OAuth y una prueba real se completaron el 10 de diciembre: `2020_SE37.pdf` se cargó en Drive, se descargó de nuevo, conservó SHA-256 y tamaño, y produjo los mismos 24 registros extraídos. El manifiesto de esta primera copia es `data/extracted/drive_manifest.csv`. La migración masiva todavía no se ha ejecutado.

Drive se limita al archivo documental auxiliar; HDFS será el almacenamiento principal del pipeline. La carpeta compartida definitiva debe suministrarse por ID a `ingestion/migrate_drive.py`; la exploración por nombre no es posible con el alcance OAuth mínimo `drive.file`. El migrador crea `01 - Datos originales/MSP/Dengue/<año>`, reutiliza una copia por SHA-256 en vez de duplicarla, valida tamaño y hash, y actualiza el manifiesto después de cada archivo. Los PDF locales y CSV procesados se conservan para ejecución offline.

La carpeta compartida definitiva fue validada por ID y la prueba se completó en `01 - Datos originales/MSP/Dengue/2020/`: la gaceta `2020_SE37.pdf` se movió desde la zona temporal de pruebas sin duplicarla, se descargó y volvió a extraer con resultados idénticos. La automatización usa el alcance `drive` exclusivamente porque `drive.file` no puede acceder a una carpeta existente por API; el código opera solo bajo el ID raíz configurado.

La migración completa conserva una entrada de manifiesto por PDF lógico, no solo por hash. Si dos semanas distintas tienen contenido binario idéntico, se archivan con sus nombres y procedencia propios; la deduplicación se aplica a reejecuciones del mismo archivo lógico (nombre + SHA-256), nunca para borrar u ocultar semanas distintas.

## Propuesta técnica pendiente

1. Crear un cliente Python reutilizable de Google Drive con configuración por variables de entorno, autenticación OAuth local, subida resumible, SHA-256, metadatos y manejo de reintentos. Antes, registrar en el log el proyecto/carpeta de Drive y pedir autorización del usuario para Google Cloud/OAuth.
2. Probar un solo PDF de extremo a extremo: subir, verificar hash/tamaño, descargar, extraer y comparar los registros con la copia local. No migrar el lote hasta que esta prueba pase.
3. Migrar los 331 PDFs agrupados por enfermedad/año, de forma idempotente. Producir un manifiesto versionable (sin secretos) con nombre local, enfermedad, año, semana, URL MSP, tamaño, SHA-256, ID Drive, enlace de visualización, fecha de consulta y resultado de integridad. Evitar duplicados por hash y/o clave lógica.
4. Adaptar los scripts para elegir almacenamiento local/remoto mediante una abstracción o argumento; conservar compatibilidad offline y las mismas validaciones. Añadir a los CSV de salida ID Drive, enlace de visualización y fecha de consulta sin perder procedencia MSP.
5. Implementar leptospirosis con reglas de extracción y cobertura separadas; no reutilizar silenciosamente supuestos de las tablas de dengue.
6. Construir datasets climáticos, lluvia, límites/población y agregados Sentinel-1 por provincia × semana; unir por código DPA y semana.
7. Entregar el conjunto histórico reproducible y offline al compañero de infraestructura: CSV/Parquet versionados o artefactos de entrega, más manifiesto de PDFs. Docker/HDFS/Kafka/Spark/backend/frontend deben poder demostrar el flujo sin depender de internet.
8. Finalmente crear frontend/dashboard a partir de alertas persistidas o tópicos de salida del backend; nunca exponer tokens o credenciales en cliente.

## Orden de continuación y controles

1. Consultar `git status` y no tocar archivos ajenos. Ejecutar pruebas pequeñas y hacer commits descriptivos, sin push.
2. Mantener `docs/INGESTION_LOG.md` con fecha, decisión, comando, resultado, error y siguiente tarea.
3. Configurar Google Cloud y autorizar OAuth solo con intervención del usuario. Usar credenciales fuera de Git conforme a `.gitignore`.
4. Antes de procesar cada fuente, registrar esquema, cobertura temporal, unidad espacial y licencia/condiciones de uso.
5. Validar unicidad de `(enfermedad, anio, semana, codigo_provincia)`, procedencia y sumas antes de publicar datasets procesados.
6. Mantener siempre una demostración offline con históricos, infraestructura, backend y frontend.

## Límites de autorización

No eliminar PDFs locales, no revertir cambios, no hacer push, no hacer merge, ni modificar ramas del compañero sin autorización explícita. Solicitar intervención solamente para crear/configurar Google Cloud, completar autorización OAuth o realizar otra acción que requiera confirmación del usuario.
