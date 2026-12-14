# Brote según el canal endémico: cambio de objetivo y resultados (14-dic-2026)

**Por qué.** Instrucciones.pdf (4.5) define brote como «casos que superan el canal endémico (media histórica + 2 DE)».
Hasta el 13-dic los modelos predecían otra cosa (dengue: tasa t+2..t+4 > p90 provincial; leptospirosis: ≥ 1 caso).
Decisión de Pau (14-dic): usar el canal en ambas enfermedades. Auditoría: AUDITORIA_REQUISITOS_2026-12-14.md.

## Definición implementada (spark/batch_integracion.py)
- Canal por provincia y semana epidemiológica: media + 2 DE de los valores semanales de **2020–2024** en la misma
  semana **±1** (15 valores en vez de 5). La SE53 usa SE52, SE53 y SE01. La prueba 2025–2026 no entra en el canal.
- Dengue en tasa semanal por 100 000 hab. (desde 2025-SE21 el MSP solo publica tasas); leptospirosis en casos.
- Semana de brote = valor > límite **y** > 0. Objetivo de la fila t = alguna semana de brote en t+2..t+4, definido
  **solo si las tres semanas tienen dato** (si falta alguna, queda nulo). Persistencia = hubo brote en t..t−3.
- Nueva variable: exceso sobre el canal en la semana t (`*_exceso_canal`).

## Entrenamiento (spark/entrenar_modelos.py)
- RF y GBT por enfermedad; validación **móvil** (ajuste ≤2022 → 2023; ajuste ≤2023 → 2024; predicciones juntas),
  con el canal de cada pliegue calculado solo con los años de su ajuste.
- Algoritmo elegido por AUC-PR en esa validación. Niveles: medio = umbral que maximiza F2 (recall), alto = umbral que
  maximiza F1. Modelo final con 2020–2024; prueba única en 2025–2026.

## Correcciones metodológicas (v2, 14-dic-2026)
Decisión de Pau: corregir dos problemas de la primera corrida (v1) y reentrenar.

1. **Solo ventanas completas.** En v1, si faltaba alguna de las semanas t+2..t+4, la etiqueta podía ser 1 (cuando otra
   semana sí era brote) pero nunca 0. Eso inflaba la prevalencia. Ejemplo: en la partición `frontera` de dengue, las 20
   filas etiquetadas valían 1 (prevalencia 1,0). Ahora esas filas quedan nulas.
2. **Canal por pliegue.** En v1, el canal 2020–2024 también definía los brotes de 2023 y 2024 en la validación, así que
   el año validado influía en su propio límite. Ahora 2023 se valida con el canal 2020–2022 (`_c2022`) y 2024 con el
   canal 2020–2023 (`_c2023`). El modelo final, la prueba y el streaming siguen con 2020–2024: la prueba nunca tuvo fuga.

La regla de umbrales y la selección por AUC-PR no cambiaron. La persistencia de validación ahora se mide sobre las
mismas filas y canales que los modelos (antes, solo 2024).

| Prevalencia del brote en t+2..t+4 | v1 | v2 |
|---|---|---|
| Dengue, entrenamiento | 0,150 | 0,133 |
| Dengue, prueba | 0,311 | 0,266 |
| Dengue, frontera (descartada) | 1,000 | sin etiquetas |
| Leptospirosis, entrenamiento | 0,154 | 0,122 |
| Leptospirosis, prueba | 0,458 | 0,422 |
| Leptospirosis, frontera (descartada) | 0,208 | 0,208 |

## Resultados v2 en la prueba 2025–2026 (clúster Spark)
Fuente: `reports/modelos/metricas_canal_endemico_v2_2026-12-14.json` (copia de `/models/metricas` en HDFS) y
`reports/modelos/log_entrenar_canal_v2_2026-12-14.txt`. Filas evaluadas: dengue 1 824, leptospirosis 1 767.

| | Umbral | Recall | Precisión | F1 | AUC-ROC | AUC-PR |
|---|---|---|---|---|---|---|
| **Dengue RF (elegido)**, medio | 0,01 | 1,000 | 0,266 | 0,421 | 0,846 | 0,701 |
| **Dengue RF (elegido)**, alto | 0,03 | 1,000 | 0,268 | 0,422 | 0,846 | 0,701 |
| Dengue GBT, medio | 0,01 | 1,000 | 0,266 | 0,421 | 0,847 | 0,682 |
| Dengue GBT, alto | 0,03 | 1,000 | 0,306 | 0,469 | 0,847 | 0,682 |
| Dengue, persistencia | – | 0,667 | 0,691 | **0,679** | 0,779 | 0,620 |
| **Lepto RF (elegido)**, medio | 0,01 | 1,000 | 0,422 | 0,594 | 0,724 | 0,590 |
| **Lepto RF (elegido)**, alto | 0,11 | 0,786 | 0,558 | **0,653** | 0,724 | 0,590 |
| Lepto GBT, medio | 0,02 | 0,999 | 0,427 | 0,598 | 0,685 | 0,542 |
| Lepto GBT, alto | 0,06 | 0,905 | 0,495 | 0,640 | 0,685 | 0,542 |
| Lepto, persistencia | – | 0,588 | 0,588 | 0,588 | 0,644 | 0,554 |

**Validación móvil 2023–2024 (donde se eligió todo)**

| | Prevalencia | AUC-ROC | AUC-PR |
|---|---|---|---|
| Dengue RF / GBT | 0,580 | 0,701 / 0,696 | 0,744 / 0,733 |
| Dengue, persistencia | 0,580 | 0,735 | 0,752 |
| Lepto RF / GBT | 0,296 | 0,697 / 0,683 | 0,527 / 0,487 |
| Lepto, persistencia | 0,296 | 0,685 | 0,491 |

**Niveles que asigna el modelo elegido en la prueba** (todas las provincia-semanas, 2 520)

| | Bajo | Medio | Alto | Tasa de brote en medio | Tasa de brote en alto |
|---|---|---|---|---|---|
| Dengue | 0 | 10 | 2 510 | 0,00 | 0,27 |
| Leptospirosis | 0 | 1 018 | 1 502 | 0,22 | 0,56 |

**Lectura**
- **Dengue:** con estos umbrales los niveles no sirven para priorizar, porque el 99,6 % de las provincia-semanas sale
  «alto». El recall de 1,0 se debe a que se alerta casi siempre. La probabilidad sí ordena mejor que la persistencia
  (AUC 0,846 frente a 0,779), pero con F1 la persistencia es claramente mejor (0,679 frente a 0,422).
- **Leptospirosis:** el nivel alto supera a la persistencia en recall, F1 y AUC, con precisión algo menor (0,558 frente
  a 0,588). Medio y alto ya se distinguen (22 % y 56 % de brotes), pero ninguna provincia-semana queda en «bajo».
- **Causa probable de los umbrales tan bajos:** la proporción de brotes cambia mucho entre el ajuste y la validación (en
  dengue, 2020–2022 casi no tiene brotes y 2023–2024 tiene 58 %). Las probabilidades salen bajas y F2 premia alertar
  casi siempre. Los umbrales no se ajustaron mirando la prueba.

## Comparación con la corrida anterior (v1 → v2, modelo elegido, clúster)

| | Algoritmo | Medio / alto | Recall alto | Precisión alto | F1 alto | AUC-ROC |
|---|---|---|---|---|---|---|
| Dengue v1 | GBT | 0,01 / 0,05 | 0,997 | 0,388 | 0,558 | 0,848 |
| Dengue v2 | RF | 0,01 / 0,03 | 1,000 | 0,268 | 0,422 | 0,846 |
| Lepto v1 | RF | 0,08 / 0,08 | 0,987 | 0,490 | 0,655 | 0,738 |
| Lepto v2 | RF | 0,01 / 0,11 | 0,786 | 0,558 | 0,653 | 0,724 |

Las filas evaluadas no son las mismas (v1 incluía ventanas incompletas, todas positivas), así que la diferencia no mide
solo el modelo. Que dengue baje en F1 no invalida la corrección: v1 se apoyaba en etiquetas sesgadas y en una validación
con fuga. Corrida v1: `log_entrenar_canal_2026-12-14.txt`; ejecución local previa:
`metricas_canal_endemico_2026-12-14.json` (umbrales de dengue 0,02/0,05 y de leptospirosis 0,07/0,09).

## Limitaciones
- **Pocas observaciones por canal en la validación.** Con ±1 semana, el canal 2020–2022 tiene una mediana de 6 valores por
  provincia y semana (lo normal sería 9). En 24 de 1 272 celdas de dengue y 49 de leptospirosis hay un solo valor: sin
  desviación estándar, el límite es ese mismo valor. El canal final tiene medianas de 11 (dengue) y 10 (leptospirosis).
- Con menos de 6 valores, ninguna semana de los años de referencia puede superar su propia media + 2 DE, así que ahí no
  hay positivos posibles en el ajuste. Ocurre en 342 celdas de dengue y 605 de leptospirosis del canal 2020–2022, y en
  26 y 146 del canal final.
- En el entrenamiento final, cada semana de 2020–2024 forma parte de su propio canal; en la prueba, no.
- Solo 5 años de referencia para el canal (las gacetas empiezan en 2020) e incluyen la epidemia 2023–24.
- Leptospirosis: conteos bajos (límite mediano 0,6 casos) y cambio de definición en 2023; 2025 duplica los casos de 2024.
- Los casos son por semana de reporte, no de inicio de síntomas.
