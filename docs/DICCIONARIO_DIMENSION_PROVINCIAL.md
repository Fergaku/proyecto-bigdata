# Diccionario e inventario de la dimensión provincial

## Inventario de fuentes

| Identificador | Institución responsable | Producto y versión | Original conservado | Tipo en el proyecto | Limitación relevante |
| --- | --- | --- | --- | --- | --- |
| `inec_dpa_2020` | INEC | FeatureServer `DPA_2020`, capa `INEC_PRO_A` | `data/raw/cartography/inec_dpa_2020_provincias_original.geojson` | original y luego derivada validada | El servicio publica 25 entidades; `I* / ISLA` no es provincia DPA 01–24 y se excluye solo de la salida provincial. |
| `inec_epp_revision_2024` | INEC | Estimaciones y Proyecciones de Población, Revisión 2024, hoja 2.1 | `data/raw/population/inec_epp_revision_2024_original.xlsx` | original y luego extraída validada | La población corresponde al 30 de junio. 2020–2022 son estimaciones y 2023–2026 proyecciones, no conteos censales anuales. |

Los manifiestos de cada extracción contienen URL, hashes, fecha de ejecución, referencia y reglas aplicadas. Las geometrías originales no se editan.

## `dim_provincia_inec_dpa_2020.csv`

Grano: una fila por provincia. Clave primaria: `codigo_provincia`.

| Columna | Tipo | Descripción | Uso posterior |
| --- | --- | --- | --- |
| `codigo_provincia` | texto | Código DPA INEC de dos dígitos, `01` a `24` | clave de unión obligatoria |
| `provincia` | texto | Nombre normalizado de presentación | dashboard y controles de legibilidad |
| `nombre_publicado_inec` | texto | Nombre literal publicado por INEC | trazabilidad con la fuente |
| `tipo_geometria` | texto | Tipo de geometría del GeoJSON validado | control técnico |
| `superficie_geodesica_calculada_km2` | decimal | Área WGS84 calculada desde la geometría | posible denominador, nunca cifra oficial declarada |
| `perimetro_geodesico_calculado_km` | decimal | Perímetro WGS84 calculado | control técnico |
| `vertices` | entero | Vértices de la geometría | control de complejidad |
| `bbox_min_lon`, `bbox_min_lat`, `bbox_max_lon`, `bbox_max_lat` | decimal | Caja envolvente en EPSG:4326 | revisión y preparación espacial |
| `geometria_valida` | booleano | Resultado de validación GEOS/Shapely | bloqueo si es falso |
| `crs` | texto | CRS de la geometría entregada | reproyección y Earth Engine futura |
| `fuente_geometria`, `version_fuente` | texto | Identidad de la fuente INEC | procedencia |
| `metodo_superficie`, `uso_superficie` | texto | Limitaciones de la superficie calculada | evitar interpretar cálculo como estadística oficial |
| `referencia_geometria` | texto | Ruta al GeoJSON INEC validado | agregación CHIRPS y Sentinel-1 futura |

## `fact_poblacion_provincia_anual_inec_epp_revision_2024.csv`

Grano: una fila por provincia y año. Clave primaria: `codigo_provincia`, `anio`.

| Columna | Tipo | Descripción | Uso posterior |
| --- | --- | --- | --- |
| `codigo_provincia` | texto | DPA de dos dígitos | unión con dimensión y hechos semanales |
| `provincia` | texto | Nombre publicado por INEC | comprobación humana |
| `anio` | entero | Año calendario de referencia | seleccionar población del hecho semanal |
| `poblacion` | entero | Población provincial publicada | denominador de tasas; posible densidad con metodología explícita |
| `fecha_referencia` | fecha ISO | 30 de junio del año | interpretación temporal |
| `tipo_dato` | texto | `estimación` o `proyección` | advertencia para dashboard y modelo |
| `fuente`, `hoja_origen`, `fila_origen_excel` | texto/entero | Procedencia exacta dentro del tabulado | auditoría y reproducción |

## No incluidos aún

- Casos de dengue o leptospirosis.
- Semanas epidemiológicas en las filas de población.
- Densidad poblacional publicada o calculada.
- CHIRPS, Sentinel-1, Open-Meteo y cualquier activo de Earth Engine.

Esas variables se incorporarán como hechos separados y se validarán contra la clave DPA y el calendario epidemiológico antes de construir variables predictoras.
