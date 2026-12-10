# Evaluación exploratoria del histórico de dengue

Fecha de ejecución: datos versionados actuales. Este reporte no imputa valores ausentes ni altera los CSV fuente.

## Resumen ejecutivo

- Hay **3,485 registros** de dengue, procedentes de **150 de 331 PDFs** con validación aritmética (95 completos y 55 parciales).
- Existen **181 PDFs con error**; por ello, el histórico no es una serie provincial completa para todas las semanas de 2020–2026.
- No se detectaron duplicados en la clave `(anio, semana, codigo_provincia, enfermedad)`: **0**. Los valores nulos se detallan en la tabla generada.
- Es apto para exploración, demostración offline y prototipos con separación temporal cuidadosa. No es todavía una base suficiente para afirmar cobertura nacional semanal continua ni para evaluar rigurosamente un modelo provincial en todo el periodo.

## Cobertura

| anio | pdfs | completos | parciales | errores | aceptacion_pct |
| --- | --- | --- | --- | --- | --- |
| 2020 | 34 | 13 | 2 | 19 | 44.1 |
| 2021 | 50 | 0 | 27 | 23 | 54.0 |
| 2022 | 49 | 21 | 7 | 21 | 57.1 |
| 2023 | 47 | 15 | 2 | 30 | 36.2 |
| 2024 | 51 | 42 | 8 | 1 | 98.0 |
| 2025 | 52 | 4 | 9 | 39 | 25.0 |
| 2026 | 48 | 0 | 0 | 48 | 0.0 |

![Cobertura por año](../reports/dengue_eda/cobertura_por_anio.png)

Las tablas [cobertura_anual.csv](../reports/dengue_eda/cobertura_anual.csv), [semanas_e_intervalos.csv](../reports/dengue_eda/semanas_e_intervalos.csv) y [cobertura_provincial.csv](../reports/dengue_eda/cobertura_provincial.csv) muestran los huecos sin convertirlos en cero.

![Cobertura provincial](../reports/dengue_eda/cobertura_provincial.png)

## Tendencia y distribución

![Tendencia semanal](../reports/dengue_eda/tendencia_semanal_por_anio.png)

La tendencia suma únicamente provincias observadas en PDFs aceptados. Cualquier comparación entre años debe considerar los huecos de cobertura, en especial las semanas con validación parcial.

La distribución descriptiva está disponible en [distribucion_casos.csv](../reports/dengue_eda/distribucion_casos.csv) y los agregados semanales en [casos_semanales.csv](../reports/dengue_eda/casos_semanales.csv).

| estadistico | casos |
| --- | --- |
| count | 3485.0 |
| mean | 23.45 |
| std | 43.15 |
| min | 0.0 |
| 25% | 1.0 |
| 50% | 6.0 |
| 75% | 25.0 |
| 95% | 121.8 |
| 99% | 201.0 |
| max | 352.0 |

## Errores y formatos pendientes

![Errores por patrón](../reports/dengue_eda/errores_por_patron.png)

Los patrones pendientes se concentran en: encabezados no reconocidos (`formato_sin_encabezado_reconocido`), texto superpuesto o nombres truncados, discrepancias de totales, celdas incompletas y nombre/encabezado de semana inconsistentes. El detalle auditable está en [errores_por_patron.csv](../reports/dengue_eda/errores_por_patron.csv) y [errores_por_patron_y_anio.csv](../reports/dengue_eda/errores_por_patron_y_anio.csv).

## Viabilidad para modelado

Usar ahora: prototipo de pipeline, visualizaciones, simulación Kafka y experimentos temporales limitados a intervalos completos/consistentes. No usar todavía: imputación automática de semanas o provincias faltantes, ni evaluación aleatoria.

Prioridades:

1. Resolver formatos con texto superpuesto y encabezados no reconocidos, porque concentran la mayor parte de los errores.
2. Recuperar primero periodos consecutivos de 2020–2024 para entrenamiento, preservando una bandera de calidad por observación.
3. Mantener `validado_parcial` separado de `validado_completo`; no asumir que una provincia ausente tiene cero casos.
4. Incorporar lluvia, clima, población y agua estancada solo después de fijar una matriz provincia × semana con indicadores explícitos de cobertura.
5. Para un primer modelo, usar únicamente semanas/provincias con cobertura completa y validación temporal; documentar la reducción de muestra.

## Reproducibilidad

Ejecutar desde la raíz:

```bash
.venv/bin/python ingestion/analyze_dengue.py
```
