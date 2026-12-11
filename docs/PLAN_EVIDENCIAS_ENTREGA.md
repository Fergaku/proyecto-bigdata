# Plan de evidencias para informe y video

## Regla de integridad

Cada figura se captura únicamente cuando el componente descrito está funcionando. No se usarán interfaces simuladas, capturas de pruebas fallidas ni imágenes de fuentes externas como sustituto de evidencia del proyecto. La figura debe llevar número, título, fecha de captura y una explicación breve de lo que demuestra.

## Capturas requeridas por el enunciado

| Figura propuesta | Evidencia que debe mostrar | Condición previa | Responsable por componente | Estado |
| --- | --- | --- | --- | --- |
| Figura 1. Clúster del proyecto levantado con Docker Compose | Contenedores HDFS, Kafka y Spark en ejecución | `docker compose up` finaliza correctamente | Infraestructura | Pendiente |
| Figura 2. Estructura de zonas HDFS | Interfaz web de HDFS con `/raw`, `/processed` y `/models` | Directorios creados y datos de prueba cargados | Infraestructura | Pendiente |
| Figura 3. Flujo de mensajes en Kafka | Tópicos `casos-reportados`, `clima` y `alertas-riesgo`, con mensajes observables | Productores históricos ejecutándose | Infraestructura e ingesta | Pendiente |
| Figura 4. Ejecución de procesamiento en Spark | Spark UI con el job batch o streaming y sus etapas | Job terminado o ejecutándose sin errores | Procesamiento | Pendiente |
| Figura 5. Agua superficial potencial por provincia | Mapa en Google Earth Engine del indicador Sentinel-1; fecha, ventana temporal y leyenda visibles | Extractor Sentinel-1 validado con cartografía INEC | Teledetección | Pendiente |
| Figura 6. Métricas de evaluación temporal | Recall, F1 y AUC del modelo, con período de prueba identificado | Dos modelos Spark MLlib evaluados temporalmente | Modelado | Pendiente |
| Figura 7. Dashboard de alerta temprana | Mapa de riesgo, serie casos frente a lluvia y ranking provincial | Datos y alertas persistidos disponibles | Dashboard | Pendiente |

## Evidencias complementarias útiles

| Figura propuesta | Propósito | Estado |
| --- | --- | --- |
| Figura A. Validación de cartografía provincial INEC | Respaldar el uso de 24 provincias y códigos DPA oficiales | Lista para capturar desde `reports/cartography/mapa_provincias_inec_dpa_2020.png` |
| Figura B. Calendario epidemiológico ecuatoriano | Mostrar semanas domingo–sábado y distinguirlas de ISO | Lista para generar si el informe lo requiere |
| Figura C. Cobertura de dengue por año | Explicar por qué faltantes no se imputan como cero | Lista: `reports/dengue_eda/cobertura_por_anio.png` |

Las figuras complementarias no sustituyen ninguna de las siete capturas obligatorias.

## Convención de almacenamiento y nombre

Las capturas finales se guardarán fuera de datos crudos, por ejemplo bajo `reports/evidencias/`, con nombres estables:

```text
figura_01_cluster_docker.png
figura_02_hdfs_zonas.png
figura_03_kafka_mensajes.png
figura_04_spark_ui.png
figura_05_earth_engine_agua_superficial.png
figura_06_metricas_modelo.png
figura_07_dashboard_riesgo.png
```

Junto a cada imagen se registrará: fecha y hora local, commit de Git, comando o pantalla de origen, período de datos mostrado y cualquier limitación visible. Antes de entregar, revisar que no aparezcan tokens, rutas privadas, correos o credenciales en las capturas.

## Guion mínimo para el video

1. Contexto: riesgo post-inundación y unidad provincia × semana epidemiológica.
2. Ingesta: PDF del MSP y variables climáticas/satelitales con procedencia.
3. Flujo: Kafka → Spark → `alertas-riesgo`.
4. Resultado: dashboard y provincias priorizadas.
5. Limitaciones: cobertura de dengue, datos preliminares del MSP y estado de leptospirosis.
