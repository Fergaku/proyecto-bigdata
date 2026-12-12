# Validación de la extracción de dengue (gacetas vectoriales del MSP)

Fecha: 2026-12-12. Fuente: gacetas semanales de enfermedades transmitidas por vectores del Ministerio de Salud Pública del Ecuador (`data/raw/dengue/{año}_SE{nn}.pdf`; URL de cada PDF en `errores_dengue_v2.csv` / reporte de descargas).

## 1. Por qué hay dos extractores

El MSP cambió el formato de la tabla provincial de dengue a mitad de 2025:

| Periodo | Qué publica la tabla provincial | Extractor |
|---|---|---|
| 2020 a 2025-SE20 | Casos (acumulado SE1-(n-1), SE n, Total) | `ingestion/extract_dengue_v2.py` |
| 2025-SE21 a ~SE34 | Casos y tasas en la misma tabla (dos columnas Total) | `ingestion/extract_dengue_tasas.py` (usa la última, la de tasas) |
| 2025-SE35 a 2026-SE34 | Solo tasas por 100 mil hab. por clasificación (DCSA, DG, DSSA) | `extract_dengue_tasas.py` |
| 2026-SE01 y SE02 | Solo tasa acumulada del año (SE01 trae además el bloque 2025) | `extract_dengue_tasas.py` (bloque bajo la etiqueta del año) |
| 2026-SE35 en adelante | Tres niveles de encabezado: semana / Tasa-Casos / clasificación | `extract_dengue_tasas.py` |

Decisión de Pau (12-dic-2026): la variable objetivo de dengue es la **tasa por 100 mil habitantes** en todos los años. 2020 a 2025-SE20 se convierte con la población INEC; desde 2025-SE21 se usa la tasa tal como la publica el MSP (no se reconstruyen casos).

## 2. Casos 2020 a 2025-SE20 (`dengue_historico_v2.csv`)

- 237 de 283 PDF aceptados (antes 150). Semanas por año: 2020: 33, 2021: 42, 2022: 48, 2023: 44, 2024: 51, 2025: 19.
- Regla de aceptación: la suma de las provincias cuadra con el Total publicado.
- Regresión: en las 150 semanas comunes con la versión anterior, 3.485 celdas coinciden exactamente (0 diferencias).
- Comprobaciones manuales contra el PDF: 2022-SE10 Guayas 569 + 95 = 664; 2023-SE10 Manabí 106 / 763; 2024-SE30 El Oro 132 / 5.596; 2020-SE21 Los Ríos 16 / 1.749. Todas coinciden.
- Métodos de la serie semanal: diferencia_acumulados 5.071; diferencia_multisemana 396; acumulado_SE1 96; diferencia_negativa 53; sin_gaceta_previa 48; gaceta anómala excluida 24.
- Fallos sin resolver (46): texto superpuesto en 2021-SE32 a SE37, Total que no cuadra en 2023-SE25, tabla bianual en 2025-SE01, y gacetas sin tabla reconocible. La gaceta 2025-SE25 no se descargó.

## 3. Tasas 2025-SE21 a 2026-SE48 (`dengue_tasas.csv`)

- 74 gacetas aceptadas: 27 de 2025 (SE21 a SE53) y 47 de 2026 (SE01 a SE48).
- Regla de aceptación por provincia: la suma de las tasas por clasificación cuadra con la tasa Total (tolerancia de redondeo de 0,05 por celda), y al menos 12 provincias leídas.
- Semanas faltantes: 2025-SE25 (sin PDF), SE26 y SE33 (tabla no reconocida), SE31, SE32 y SE34 (falta la columna Total en una provincia); 2026-SE40 (el PDF publicado es copia exacta del de SE39).
- Erratas del MSP: en 2026 el encabezado de la tabla repite la semana anterior en los archivos SE07, SE28, SE29, SE45 y SE48, pero el texto de la gaceta y las tasas son de la semana del archivo. Se usa la semana del archivo y se guarda la del encabezado en `semana_encabezado_pdf`.
- Métodos: diferencia_acumulados 1.637; diferencia_multisemana 71; sin_gaceta_previa 30 (24 son 2025-SE21, primera tabla de tasas); acumulado_SE1 18; ausente_en_tabla 12 (provincias que no aparecen en las primeras semanas de 2026); diferencia_negativa 8.
- Las 8 diferencias negativas son revisiones a la baja del propio MSP (casos reclasificados), comprobadas en el PDF: 2025-SE29 Santa Elena 156,7 → 144,5 y 2026-SE44 Imbabura 24,49 → 18,91 (casos 123 → 95). Se dejan como faltantes, no como cero.
- Comprobaciones contra el PDF: 2025-SE40 Manabí 349,28; 2026-SE39 Napo 540,48; 2026-SE44 Imbabura 18,91; 2025-SE29 Santa Elena 144,5. Todas coinciden.
- Coherencia interna: la tasa semanal obtenida por diferencia de acumulados y la columna semanal publicada tienen correlación 0,957 (mediana de la diferencia 0,03 por 100 mil).

## 4. Limitaciones para el ensayo

1. **Semana de reporte, no de inicio de síntomas.** La diferencia de acumulados mide lo notificado esa semana; el MSP revisa los acumulados (al alza y a veces a la baja).
2. **Cambio de denominador en 2025-SE21.** Antes se usa población INEC; después, la del MSP. Con datos 2025 la diferencia en casos implícitos es de ~1,2 % (35.163 frente a 34.755).
3. **Cambio de fuente coincide con el periodo de prueba.** El entrenamiento (2020–2024) usa tasas derivadas de casos; la prueba (2025–2026) mezcla ambas fuentes. Hay que reportarlo como amenaza a la validez.
4. **Semanas faltantes**, sobre todo 2020, 2021 y 2025-SE25 a SE34. Las diferencias multisemana se marcan con `semanas_cubiertas` > 1 y no deben tratarse como una semana.
5. Provincias ausentes en la tabla al inicio de 2026: probablemente cero casos, pero no se asume.

## 5. Cómo reproducir

```bash
python ingestion/extract_dengue_v2.py                 # casos 2020–2025
python ingestion/extract_dengue_tasas.py              # tasas 2025–2026
python -m unittest tests.test_extract_dengue_tasas tests.test_extract_leptospirosis
```

En equipos lentos se puede ejecutar por año con `--anios 2026 --cache <carpeta>` y luego `--cache <carpeta> --ensamblar`.
