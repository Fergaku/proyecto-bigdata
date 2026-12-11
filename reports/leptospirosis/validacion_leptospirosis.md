# Validación: leptospirosis por provincia y semana (MSP)

Generado con `ingestion/extract_leptospirosis.py` (2026-12-11T21:09:39 UTC). Fuente: MSP Ecuador, gacetas de enfermedades zoonóticas (https://www.salud.gob.ec/enfermedades-zoonoticas/).

## Cobertura de PDFs

- Leídos: 322; aceptados: 292; con error: 23; duplicados de semana: 7.
- Criterio de aceptación: la suma de las provincias coincide con la fila Total publicada (y anterior + semana = total cuando hay esas columnas).

| Año | Semanas aceptadas | Semanas sin dato | Definición de caso | Acumulado al cierre |
|---|---|---|---|---|
| 2020 | 43 | 1, 2, 3, 5, 18, 20, 25, 26, 27, 28 | A270-A279, confirmados | 247 (SE53) |
| 2021 | 42 | 2, 8, 12, 13, 15, 16, 17, 19, 31, 35 | confirmados | 69 (SE52) |
| 2022 | 31 | 1, 2, 3, 4, 5, 10, 14, 15, 20, 22, 26, 29, 34, 35, 36, 37, 38, 39, 40, 41, 45 | confirmados | 134 (SE52) |
| 2023 | 42 | 1, 2, 3, 4, 9, 13, 28, 29, 30, 38 | A270-A279 | 663 (SE52) |
| 2024 | 40 | 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 19 | A270-A279 | 595 (SE52) |
| 2025 | 46 | 23, 24, 26, 41, 47, 48 | A270-A279 | 1369 (SE52) |
| 2026 | 48 | — | A270-A279 | 906 (SE48) |

## Métodos de la columna `casos` (filas provincia × semana)

- diferencia_acumulados: 6005
- diferencia_multisemana: 757
- acumulado_SE1: 96
- sin_gaceta_previa: 72
- gaceta_anomala_excluida: 48
- diferencia_negativa: 30

## PDFs rechazados

| Año | Archivo | Motivo |
|---|---|---|
| 2020 | ZOONOTICAS_03_2020.pdf | Misma semana que ZOONOTICAS-04_2020.pdf |
| 2020 | ZOONOTICAS_SE_18_2020.pdf | Misma semana que ZOONOTICAS_SE_17_2020.pdf |
| 2020 | Leptospira-SE-28.pdf | No se encontró tabla provincial de leptospirosis |
| 2020 | Leptospirosis-SE-26.pdf | No se encontró tabla provincial de leptospirosis |
| 2020 | Leptospirosis-SE-27.pdf | No se encontró tabla provincial de leptospirosis |
| 2020 | ZOONÓTICAS_02_2020.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Zoonoticas-SE_29.pdf | Misma semana que Zoonoticas-SE_28.pdf |
| 2022 | GACETA-ZOONOTICAS-SE-44.pdf | Misma semana que GACETA-ZOONOTICA-SE-45.pdf |
| 2022 | Gaceta-Leptospira-20.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Gaceta-Leptospira-3.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Gaceta-Leptospira-4.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Gaceta-Leptospira-5.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Gaceta-Leptospira-SE-1.pdf | La tabla corresponde a otro año: [2021] |
| 2022 | Gaceta-Leptospira-SE-101.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | Leptospira-SEM-02.pdf | No se encontró tabla provincial de leptospirosis |
| 2022 | ZOONOTICAS-SE_26.pdf | Provincia no reconocida cerca de y=366: [] |
| 2023 | Gaceta-de-zoonoticas-SE-39.pdf | Misma semana que Gaceta-de-zoonoticas-SE-39-1.pdf |
| 2023 | Gaceta-de-zoonoticas-SE-1.pdf | No se encontró tabla provincial de leptospirosis |
| 2023 | Gaceta-de-zoonoticas-SE-2.pdf | No se encontró tabla provincial de leptospirosis |
| 2023 | Gaceta-de-zoonoticas-SE-3.pdf | No se encontró tabla provincial de leptospirosis |
| 2023 | Gaceta-de-zoonoticas-SE-4.pdf | No se encontró tabla provincial de leptospirosis |
| 2024 | Eventos-ZOONOTICAS-SE-18-.pdf | Misma semana que Evento-Zoonoticas-SE-17-.pdf |
| 2024 | Eventos-ZOONOTICAS-SE-19-.pdf | Misma semana que Evento-Zoonoticas-SE-17-.pdf |
| 2025 | Eventos-ETAS-SE-47-1.pdf | No se encontró tabla provincial de leptospirosis |
| 2025 | Eventos-ETAS-SE-48-1.pdf | No se encontró tabla provincial de leptospirosis |
| 2025 | Eventos_Zoo_DNVE-SE-01-23_2025.pdf | No se encontró tabla provincial de leptospirosis |
| 2025 | Eventos_Zoo_DNVE-SE-01-24_2025.pdf | No se encontró tabla provincial de leptospirosis |
| 2025 | Eventos_Zoo_DNVE-SE-01-25_2025.pdf | No se encontró tabla provincial de leptospirosis |
| 2025 | Eventos_Zoo_DNVE-SE-01-41_2025.pdf | Sin acumulado en Total |
| 2025 | Eventos_Zoo_DNVE-SE-01-53_2025.pdf | Sin acumulado en Total |

## Hallazgos que afectan el análisis

1. **Ruptura de definición de caso.** 2020-2022 reportan 'casos confirmados'; desde 2023 (y en algunas gacetas de 2020) 'A270-A279', que según las gacetas 2025-2026 incluye casos probables y confirmados. Cierres anuales: 2021 = 69, 2022 = 134 frente a 2023 = 663 y 2025 = 1.369. No es comparable sin ajuste.
2. **La columna semanal publicada se revisa.** En la mayoría de gacetas con columna 'SE n', el acumulado anterior es mayor que el Total de la gaceta previa (p. ej. 2026 SE05: anterior 58 frente a 38 en SE04). Hay notificación tardía; por eso `casos` usa la diferencia de acumulados (casos notificados en la semana de reporte, como en dengue) y `casos_semana_publicada` se conserva aparte.
3. **Saltos de notificación.** 2020 SE51 pasa de 74 a 240 casos acumulados (el texto de la gaceta confirma 240): carga masiva de casos tardíos. 2026 SE27 publica un Total de 407 entre 497 (SE26) y 550 (SE28): se excluye como base.
4. **Etiquetas inconsistentes del MSP.** 2026 SE02-14 rotulan la columna anterior como 'SE01-52'; varias gacetas 2020 rotulan el rango con una semana distinta al título. Se registran en `nota_encabezado`.
5. **Conteos bajos.** Solo ~20 % de las celdas provincia × semana tienen casos > 0; un modelo de brote semanal por provincia para leptospirosis tendrá muy pocos positivos.

## Verificación manual (contra el PDF)

| Gaceta | Provincia | Valor en PDF | Valor extraído |
|---|---|---|---|
| 2020 SE30 | Zamora Chinchipe | acumulado 18 | acumulado 18 |
| 2022 SE30 | Manabí | acumulado 30 | acumulado 30 |
| 2023 SE31 | Guayas | 243 + 3 = 246 | acumulado 246, semana publicada 3 |
| 2025 SE20 | Guayas | 129 + 6 = 135 | acumulado 135, semana publicada 6 |
| 2026 SE10 | Manabí | 23 + 3 = 26 | acumulado 26, semana publicada 3 |
