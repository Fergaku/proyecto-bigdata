# Auditoría del piloto Sentinel-1: agua superficial potencial

## Dictamen

**No ejecutar ni versionar como dato canónico el piloto heredado todavía.** El
archivo `earthengine/sentinel1_agua_superficial_piloto.js` se conserva intacto
como antecedente y como prueba conceptual. Antes de una extracción reproducible
debe reemplazarse por un extractor nuevo, con la misma cartografía INEC ya
publicada como asset nuevo, ventanas epidemiológicas ecuatorianas y controles de
cobertura por provincia.

El resultado propuesto será siempre **`porcentaje_agua_superficial_potencial`**;
no una observación de agua estancada confirmada ni una medición entomológica.

## Insumo auditado

| Aspecto | Valor observado |
| --- | --- |
| Archivo | `earthengine/sentinel1_agua_superficial_piloto.js` |
| Periodo | 2024-01-01 a 2024-02-01, fin exclusivo |
| Fuente SAR | `COPERNICUS/S1_GRD`, banda `VH` |
| Máscara auxiliar | `JRC/GSW1_4/GlobalSurfaceWater`, `occurrence >= 90` |
| Estadístico | mediana semanal de escenas; fracción de píxeles `VH < -17 dB` y fuera de la máscara JRC |
| Agregación | media por provincia a escala de 100 m; exportación CSV sin geometrías |

## Procedencia y significado de las fuentes

- [Sentinel-1 GRD en el catálogo de Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD): escenas C-band SAR GRD calibradas y ortocorregidas; los valores de `VH` están en dB. El catálogo advierte que una colección mezclada debe filtrarse a parámetros homogéneos. Incluye propiedades para polarización, resolución y pasada orbital ascendente/descendente.
- [JRC Global Surface Water v1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater): capa Landsat de agua superficial histórica 1984–2021. `occurrence` es el porcentaje de observaciones históricas con agua, no la presencia de agua en una semana de 2024 o posterior. Su uso aquí sólo puede ser una máscara estática de agua muy frecuente, con esa limitación explícita.
- La fuente Sentinel-1 está sujeta a los términos de datos Copernicus; JRC GSW se distribuye bajo el Programa Copernicus y exige reconocimiento de fuente (`EC JRC/Google`) cuando corresponda.

## Hallazgos que bloquean la ejecución histórica

1. **Cartografía distinta de la aprobada.** El piloto usa `projects/calcium-aria-419017/assets/provincias_earth_engine`, que corresponde al flujo heredado. La cartografía aprobada en la fase anterior se cargó como un asset separado: `projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine`. El piloto no debe modificar ninguno de los dos assets; el extractor nuevo sólo leerá el asset INEC.
2. **Calendario incorrecto.** El piloto empieza el lunes `2024-01-01` y avanza cada siete días. La tabla canónica del proyecto emplea semanas epidemiológicas ecuatorianas de domingo a sábado. Por ejemplo, la primera ventana 2024 debe ser 2023-12-31 a 2024-01-07 (fin exclusivo), no 2024-01-01 a 2024-01-08.
3. **Composición SAR no homogénea.** Aunque filtra `instrumentMode = IW` y polarización `VH`, no fija `resolution_meters`, `resolution`, ni `orbitProperties_pass`. Sentinel-1 puede contener distintas resoluciones, combinaciones de polarización y pasadas; combinar ascendente y descendente puede alterar la retrodispersión y el indicador.
4. **Umbral sin calibración demostrada.** `VH < -17 dB` es una regla heurística escrita en el código, sin una justificación, muestra de validación o análisis de sensibilidad para Ecuador. No puede presentarse como clasificación validada de agua ni como evidencia de agua estancada.
5. **Cobertura incompleta.** Sólo se registra `imagenes_s1` a nivel de ventana nacional. No se publica, por provincia, cuántos píxeles válidos participaron en la reducción ni una razón explícita para valores nulos. Una semana sin escenas se omite por completo, lo cual confunde ausencia de observación con ausencia de agua.
6. **Máscara histórica.** JRC GSW v1.4 termina en 2021; por tanto no refleja cambios de cuerpos de agua permanentes desde 2022. Además, las áreas sin agua detectada pueden estar enmascaradas en la banda `occurrence`, por lo que el nuevo método deberá tratar explícitamente máscara y valores válidos.
7. **Sin trazabilidad de ejecución.** No hay manifiesto con asset usado, versión/consulta, parámetros, fechas, tareas de Earth Engine, CSV exportado ni controles de 24 DPA y claves provincia × semana.

## Diseño mínimo del extractor sucesor (aún no implementado)

Entrada:

1. Asset INEC: `projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine`, leído sin modificarlo.
2. Colección `COPERNICUS/S1_GRD`, restringida a una configuración homogénea que se documentará (modo IW, VH, resolución y pasada orbital).
3. Capa JRC GSW v1.4, usada exclusivamente como máscara histórica y con periodo 1984–2021 declarado.
4. Calendario local `data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv` como autoridad para las ventanas domingo–sábado.

Procesamiento:

1. Generar una observación por DPA y semana epidemiológica sólo si existe composición SAR válida para esa ventana.
2. Exportar cobertura separada: escenas de la ventana, píxeles válidos, píxeles evaluados y motivo de faltante cuando aplique.
3. Mantener el umbral como parámetro experimental (`umbral_vh_db`), no como verdad de campo; documentar análisis de sensibilidad antes de usarlo en el modelo.
4. Eliminar geometrías del CSV de hechos, manteniendo DPA para unir con la dimensión INEC.

Salida esperada:

- CSV de indicador: DPA × semana epidemiológica con `porcentaje_agua_superficial_potencial`, parámetros y trazabilidad.
- CSV de cobertura: DPA × semana con diagnóstico de observación.
- Manifiesto de ejecución Earth Engine y reporte de validación (24 DPA, claves únicas, nulos y periodos faltantes).

## Uso posterior y límites de interpretación

El indicador podría entrar al modelo como predictor satelital rezagado 1–4 semanas, después de validar su estabilidad y cobertura. El dashboard deberá mostrarlo con el nombre completo, fecha de la escena/ventana, cobertura y advertencia de proxy. No debe activar una alerta epidemiológica por sí solo, ni etiquetarse como “agua estancada confirmada”.

## Próxima decisión requerida

Preparar un script nuevo, separado del piloto, que implemente el diseño mínimo anterior y primero exporte un periodo de prueba. El umbral de `-17 dB` quedará explícitamente como experimental hasta que exista una validación o una decisión metodológica documentada.
