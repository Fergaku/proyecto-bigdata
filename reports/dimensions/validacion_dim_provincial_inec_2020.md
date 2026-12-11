# Validación de la dimensión provincial canónica

## Resultado

- Estado: **APROBADA**.
- Dimensión geográfica: 24 provincias, códigos DPA 01–24.
- Hecho poblacional: 168 filas, grano provincia × año, 2020–2026.
- Geometrías válidas heredadas: 24/24.

## Contrato de datos

`dim_provincia_inec_dpa_2020.csv` contiene atributos geográficos estables y una referencia al GeoJSON INEC validado. `fact_poblacion_provincia_anual_inec_epp_revision_2024.csv` contiene población a 30 de junio de cada año. La unión permitida es `codigo_provincia`; para hechos semanales se deberá unir población por el año de la fecha epidemiológica, sin rellenar años ausentes.

La columna `superficie_geodesica_calculada_km2` es un cálculo técnico WGS84 heredado de la validación cartográfica. No se presenta como superficie oficial de INEC y no se calcula densidad en esta fase.

## Totales de población heredados

| Año | Población provincial total |
| --- | ---: |
| 2020 | 17,526,455 |
| 2021 | 17,614,396 |
| 2022 | 17,715,301 |
| 2023 | 17,834,831 |
| 2024 | 17,966,573 |
| 2025 | 18,103,660 |
| 2026 | 18,243,816 |

## Errores

- Ninguno.
