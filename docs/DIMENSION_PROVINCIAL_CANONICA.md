# Dimensión provincial canónica

## Propósito

Esta capa ofrece una clave geográfica y temporal trazable para integrar, en etapas posteriores, datos epidemiológicos, climáticos y satelitales por provincia. No extrae CHIRPS, Sentinel-1, Open-Meteo ni modifica activos remotos de Google Earth Engine.

## Entradas

| Entrada | Tipo | Procedencia | Uso |
| --- | --- | --- | --- |
| `data/processed/cartography/dim_provincias_inec_dpa_2020.csv` | derivada validada | INEC, servicio `DPA_2020` | códigos DPA, nombres, métricas técnicas y referencia espacial |
| `data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson` | derivada validada | INEC, servicio `DPA_2020` | geometrías provinciales para agregaciones espaciales futuras |
| `data/extracted/population/poblacion_provincial_inec_epp_revision_2024_2020_2026.csv` | extraída y validada | INEC, EPP Revisión 2024, hoja 2.1 | población anual al 30 de junio |

Los originales se conservan bajo `data/raw/` y no los modifica este constructor.

## Salidas y uso posterior

| Salida | Grano | Uso posterior permitido |
| --- | --- | --- |
| `data/processed/dimensions/dim_provincia_inec_dpa_2020.csv` | provincia | dimensión para enlaces por DPA, dashboard y controles geográficos |
| `data/processed/facts/fact_poblacion_provincia_anual_inec_epp_revision_2024.csv` | provincia × año | denominador para tasas y densidad cuando la metodología lo autorice |
| `data/processed/dimensions/manifiesto_dim_provincial_inec_2020.json` | producto | trazabilidad, hashes de entradas y reglas |
| `reports/dimensions/validacion_dim_provincial_inec_2020.md` | ejecución | evidencia de controles y totales |

## Reglas de integración

1. `codigo_provincia` es texto de dos dígitos y es la clave de unión.
2. La población no es un censo para todo el período: 2020–2022 son estimaciones y 2023–2026 son proyecciones, con fecha de referencia 30 de junio.
3. Para una fila epidemiológica semanal, se seleccionará la población del año de su fecha epidemiológica. El calendario epidemiológico ecuatoriano se une en una etapa de hechos semanales, no en esta dimensión.
4. La superficie disponible es geodésica calculada desde la geometría y se etiqueta explícitamente como no oficial. No se usa todavía para publicar densidad.
5. Si falta una provincia o año en una entrada, el constructor falla; no introduce ceros, equivalencias ni interpolaciones.

## Ejecución

Desde la raíz del repositorio, después de ejecutar los extractores de cartografía y población:

```bash
.venv/bin/python ingestion/build_canonical_province_dimension.py
```

Para revisar el resultado:

```bash
sed -n '1,80p' reports/dimensions/validacion_dim_provincial_inec_2020.md
```
