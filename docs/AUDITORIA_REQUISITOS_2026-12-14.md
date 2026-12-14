# Auditoría de cumplimiento frente a Instrucciones.pdf (14-dic-2026)

Fuentes revisadas: `Instrucciones.pdf`, `ingestion/build_modeling_table.py`, `spark/batch_integracion.py`,
`spark/entrenar_modelos.py`, `spark/streaming_alertas.py`, `reports/modelos/metricas_prueba_local_v4_2026-12-12.json`,
`data/processed/modelado/provincia_semana.csv` y el dashboard. Las cifras de la sección 2 son una simulación en pandas
(no se cambió ningún modelo).

## 1. Resumen

| Requisito (sección del PDF) | Estado | Evidencia |
|---|---|---|
| Unidad provincia × semana epidemiológica (3) | Cumple | 8 784 filas, calendario por año del miércoles |
| Entrenamiento 2020–2024, prueba 2025–2026, validación temporal (3.6, 4.5) | Cumple | `entrenar_modelos.py`: ajuste 2020–23, umbral en 2024, prueba 2025–26 |
| Variables mínimas (4.4) | Cumple | lluvia + rezagos 1–4 y acumulada; S1 % agua nueva + rezagos; temperatura y humedad + rezagos; casos rezagados 1–4; densidad poblacional |
| **Definición de brote: canal endémico (media + 2 DE)** (4.5) | **No cumple** | dengue: tasa sumada t+2..t+4 > p90 de la provincia 2020–23; lepto: ≥ 1 caso en t+2..t+4. El canal no se calcula en ningún script |
| Comparar ≥ 2 algoritmos MLlib (4.5) | Cumple en código, **no se muestra** | RF y GBT entrenados y guardados en el JSON; el dashboard solo enseña el elegido |
| Métricas Recall, F1 y AUC (4.5) | Parcial | se calculan las tres; el dashboard muestra F2 y precisión, **no F1** |
| Justificar por qué el recall es prioritario (4.5) | Parcial | umbral por F2; falta el argumento escrito en el informe y en la vista |
| Mapa de riesgo bajo/medio/alto (4.6) | Dengue sí; **lepto no** | lepto solo tiene alerta / sin alerta |
| Evolución temporal de casos frente a lluvia (4.6) | Cumple, poco visible | pestaña «Lluvia e incidencia» del Historial |
| Ranking de provincias (4.6) | Cumple | dengue por tasa predicha; lepto por probabilidad |

## 2. La discrepancia del brote

**Qué predice hoy cada modelo**
- Dengue (GBT): probabilidad de que la **tasa sumada de t+2 a t+4** supere el **percentil 90 de esa provincia en 2020–2023** (mínimo 1 por 100 000). Es un umbral fijo por provincia, sin estacionalidad.
- Leptospirosis (RF): probabilidad de que haya **al menos un caso** en t+2..t+4. No es un brote: en la prueba ocurre en el 56 % de las provincia-semanas.
- Los niveles bajo/medio/alto de dengue salen de esos percentiles (medio = tasa predicha > p75).

**¿Hay justificación?** Hay argumentos (solo 5 años de gacetas, desde 2020; el canal clásico pide 5–7 años sin epidemia; los percentiles son robustos ante el pico de 2023–24), pero **no se documentó como desviación**, y el PDF es explícito. Hay que tratarlo como incumplimiento.

**Simulación del canal endémico** (media + 2 DE de la misma semana ±1, por provincia, con 2020–2024; brote = casos semanales sobre el límite y > 0; objetivo = algún brote en t+2..t+4):

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| Dengue: % de provincia-semanas con objetivo positivo | 4 | 4 | 2 | 17 | 29 | 17 | 37 |
| Lepto: idem | 8 | 4 | 5 | 12 | 19 | 34 | 42 |
| Dengue actual (p90) | 11 | 28 | 18 | 38 | 72 | 50 | 67 |
| Lepto actual (≥ 1 caso) | 18 | 12 | 19 | 35 | 41 | 53 | 58 |

Es aplicable a dengue (23 de 24 provincias tienen algún brote en 2025–26). En leptospirosis el límite mediano es 0,6 casos: con conteos tan bajos, 1–2 casos ya superan el canal; además la definición de caso cambia en 2023 y los casos de 2025 (1 044) duplican los de 2024 (403).

## 3. Otro hallazgo que cambia la lectura de los resultados

Con **F1**, la métrica que pide el PDF, el modelo de **dengue no supera a la persistencia** en la prueba: F1 0,686 (GBT) frente a 0,800 (persistencia). Gana en recall (0,96 frente a 0,75) y AUC (0,88 frente a 0,83). Leptospirosis: F1 0,786 (RF) frente a 0,766. RF frente a GBT: dengue GBT F1 0,686 / RF 0,591; lepto RF 0,786 / GBT 0,793.

## 4. Qué implica corregirlo

Cambiar el objetivo toca `build_modeling_table.py` y `batch_integracion.py` (columnas del canal y objetivo), `entrenar_modelos.py` (reentrenar RF y GBT de ambas enfermedades), `streaming_alertas.py` (reglas de nivel) y el dashboard (textos). Las métricas actuales dejarían de valer y habría que regenerarlas. Con el nuevo objetivo la clase positiva es rara en 2020–2022, por lo que las métricas pueden bajar.

## 5. Decisión y resultado (14-dic, noche)
Pau eligió el canal endémico en ambas enfermedades, validación móvil 2023–2024 y mantener los umbrales resultantes.
Implementación y cifras: `docs/CANAL_ENDEMICO_RESULTADOS.md`.
