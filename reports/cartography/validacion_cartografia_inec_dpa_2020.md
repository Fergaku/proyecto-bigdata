# Validación de cartografía provincial INEC DPA_2020

## Resultado

- Estado: **APROBADA**.
- Provincias aceptadas: 24.
- Códigos DPA esperados y encontrados: 01–24.
- Geometrías válidas según GEOS/Shapely: 24/24.
- Geometrías fuente excluidas del producto provincial: `[{"fid": 25, "codigo_publicado": "I*", "nombre": "ISLA"}]`.
- CRS de la descarga GeoJSON oficial: EPSG:4326. El servicio describe su capa nativa como EPSG:32717.

## Procedencia

- Institución: INEC.
- Servicio: `https://idgn.ecuadorencifras.gob.ec/server/rest/services/Hosted/DPA_2020/FeatureServer/0`.
- Capa: `INEC_PRO_A`.
- Versión/referencia: DPA_2020 (nombre del servicio publicado por INEC). El campo `anio` de las entidades está vacío; no se infiere una fecha más precisa.
- Política de uso: [Políticas del Marco Geoestadístico Nacional](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Geografia_Estadistica/Micrositio_geoportal/assets/acuerdousopoliticasmgn.pdf). La fuente no declara una licencia abierta tipo CC; debe citarse al INEC y respetar dichas políticas.

## Transformaciones

1. Se conserva la respuesta GeoJSON directa del FeatureServer en `data/raw/cartography/` sin alterarla.
2. Se seleccionan únicamente entidades cuyo atributo oficial `provincia` es un código DPA de dos dígitos 01–24.
3. No se simplifican ni editan coordenadas. El GeoJSON validado renombra atributos para el contrato del proyecto.
4. Se calculan superficie y perímetro geodésicos WGS84 únicamente como controles técnicos; no sustituyen una superficie oficial.

## Comparación con geoBoundaries

24 provincias comparadas; Jaccard de área mínimo=0.825762, máximo=0.986751.

La comparación usa intersección/unión de áreas geodésicas; una diferencia no prueba por sí sola un error, pues las fuentes pueden tener fecha, escala o criterios de borde distintos.

## Errores

- Ninguno.
