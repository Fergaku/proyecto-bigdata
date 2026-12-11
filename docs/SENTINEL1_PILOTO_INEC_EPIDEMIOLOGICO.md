# Piloto Sentinel-1: agua superficial potencial por provincia INEC

## Propósito

Ejecutar una prueba reproducible de cinco semanas epidemiológicas de 2024 antes
de plantear un histórico. El resultado es un **proxy experimental de agua
superficial potencial**, no evidencia de agua estancada ni una medición de
vectores o de riesgo epidemiológico.

## Qué entra, qué se procesa y qué sale

| Etapa | Contenido |
| --- | --- |
| Entrada geográfica | Asset existente `projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine`; 24 provincias con DPA. Sólo lectura. |
| Entrada satelital | `COPERNICUS/S1_GRD`, banda VH, modo IW, resolución 10 m, pasada descendente. |
| Máscara auxiliar | `JRC/GSW1_4/GlobalSurfaceWater`, ocurrencia histórica >= 90%; cobertura 1984–2021. |
| Ventanas | 2024-SE01 a 2024-SE05, domingo 2023-12-31 a domingo 2024-02-04; fin exclusivo. |
| Procesamiento | Mediana de escenas por semana; píxeles VH menores que -17 dB fuera de agua permanente histórica; fracción provincial agregada a 500 m. |
| Salida 1 | Indicador provincial-semanal, con porcentaje o nulo explícito si no hay observación válida. |
| Salida 2 | Cobertura provincial-semanal: escenas y píxeles válidos; permite distinguir nulo de cero. |

El valor `-17 dB` es un parámetro experimental heredado del piloto. No se ha
validado contra campo ni debe optimizarse usando resultados epidemiológicos sin
un protocolo explícito.

La escala de agregación se fija en 500 m sólo para que el piloto nacional sea
ejecutable dentro de los límites de memoria de Earth Engine. No cambia la
resolución nativa de las escenas Sentinel-1 (10 m), pero sí el detalle del
estadístico provincial; el histórico deberá declarar y conservar la escala que
se apruebe después de esta prueba.

## Ejecución manual en Earth Engine

1. Abre el Code Editor y crea un script nuevo con el contenido de
   `earthengine/sentinel1_agua_superficial_epidemiologica_inec_piloto.js`.
2. Verifica que la línea `PROVINCES_ASSET` sea exactamente
   `projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine`.
3. Pulsa **Run**. El mapa debe mostrar el contorno de las provincias INEC.
4. En **Tasks**, ejecuta las dos exportaciones. Conserva los nombres propuestos
   y registra el ID de tarea, fecha y cuenta utilizada.
5. Descarga ambos CSV de Drive sin editarlos y guárdalos en
   `data/raw/sentinel1/`. No reemplaces ningún CSV previo.
6. Antes de preparar datos para Spark o el modelo, revisaremos los dos archivos:
   deben tener 24 provincias por cada una de las cinco semanas (120 filas por
   archivo), DPA `01`–`24`, claves únicas y valores nulos explicados por
   `estado_observacion`.

## Límites de interpretación

- Sentinel-1 mide retrodispersión radar; agua lisa puede tener VH bajo, pero
  sombra radar, suelo húmedo y otras superficies también pueden producir firmas
  parecidas.
- JRC v1.4 es histórico y no actualiza cambios de agua permanente posteriores a
  2021.
- La pasada se fija a descendente para mantener comparabilidad. Si no hay
  cobertura suficiente, se reportará y se decidirá documentadamente si se crea
  una serie ascendente separada; no se mezclarán ambas series de forma opaca.
- Un nulo no equivale a cero porcentaje de agua potencial.

## Fuentes

- [Catálogo Earth Engine: Sentinel-1 GRD](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD)
- [Catálogo Earth Engine: JRC Global Surface Water v1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater)
- [Auditoría del piloto heredado](../reports/sentinel/auditoria_sentinel1_piloto_2026-12-11.md)
