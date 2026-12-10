# Diagnóstico de formatos de gacetas de dengue

## Evidencia visual revisada

Se inspeccionaron directamente `2025_SE01.pdf`, `2025_SE05.pdf`, `2025_SE13.pdf`, `2025_SE23.pdf`, `2026_SE01.pdf` y `2026_SE20.pdf` con `pdfplumber` y renderizado de páginas.

## 2025: recuperable mediante parser específico

Las gacetas contienen una tabla provincial de **casos confirmados**, con columnas de acumulado anterior, acumulado del periodo, casos de la semana vigente y total. Por ejemplo, SE 01 presenta `2024 SE 01`, `2025 SE 01–51`, `2025 SE 01` y `Total`; las filas y el total nacional permiten verificar la aritmética. No es la misma tabla que el formato antiguo: tiene una columna adicional y el `Total` suma columnas de distintos periodos. El extractor actual la descarta porque espera exactamente tres columnas numéricas.

Conclusión: es un error técnico recuperable. La siguiente estrategia debe localizar la última columna semanal antes de `Total`, validar que la suma provincial coincida con el total semanal de esa columna y conservar los acumulados solo como evidencia, no como casos semanales.

## 2026: no contiene la variable requerida

Las gacetas revisadas publican un gráfico histórico de casos nacionales, tablas provinciales de **tasas de incidencia por 100 mil habitantes** y, en algunos casos, un total nacional de casos. No publican una tabla de casos semanales provinciales comparable con 2020–2025.

Conclusión: no es un fallo técnico del extractor. No se deben convertir tasas a casos ni digitalizar gráficas para producir observaciones provinciales. Estos PDFs deben diferenciarse como `variable_no_publicada_en_fuente`, conservando URL y evidencia descriptiva para trazabilidad.

## Matriz de cobertura

La matriz `data/extracted/cobertura_provincial_dengue.csv` ya representa provincia × PDF evaluado. Para entrenamiento solo deben seleccionarse semanas `validado_completo` o, si se justifica explícitamente, observaciones `validado_parcial` con su bandera de calidad. Los huecos no son ceros.

## Prioridad

1. Implementar y probar parser 2025: alto impacto potencial (37 rechazos de formato) y variable semanal observable.
2. Resolver texto superpuesto de 2020–2023 por familias, únicamente si conserva los controles de total.
3. Reclasificar 2026 como limitación de fuente y buscar una fuente oficial alternativa de casos provinciales antes de intentar extracción adicional.
