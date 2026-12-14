# Explicabilidad local con SHAP

**Qué es:** para cada provincia y semana del periodo de prueba (2025–2026), la probabilidad de brote que dio el
modelo se descompone en aportes por variable:

> probabilidad = punto de partida + suma de aportes

El punto de partida es la probabilidad media del modelo en el entrenamiento (≈ la frecuencia de brotes). Un aporte
positivo sube la probabilidad de esa provincia-semana; uno negativo la baja.

**Dónde se ve:** Explorar por provincia → pestaña «Pronóstico de riesgo» → «Qué pesó en esta predicción».

## Cómo se calcula

| Paso | Detalle |
|---|---|
| Script | `spark/explicar_shap.py` (batch, no toca Kafka ni el streaming) |
| Modelos | los mismos de `/models/{dengue,lepto}_brote_<alg>` que usa `streaming_alertas.py` |
| Variables | las mismas: `entrenar_modelos.preparar` + exceso sobre el canal endémico, como en `streaming_alertas.puntuar` |
| Filas | `particion = "prueba"` de `/processed/provincia_semana` (2025–2026) |
| Método | TreeSHAP exacto (`shap.TreeExplainer`, Lundberg et al., 2020) sobre los árboles del RandomForest de Spark |
| Control | para cada fila se comprueba que punto de partida + suma de aportes = probabilidad de Spark (error < 1e-6; en la prueba local, ≈ 1e-15). Si falla, el script se detiene y no escribe nada |
| Salidas | `reports/modelos/shap_{dengue,lepto}_2025_2026.csv`, `shap_resumen_2025_2026.json` y copia en HDFS `/processed/explicaciones/` |

Detalle técnico: shap no lee las divisiones «categóricas» que Spark crea para las columnas one-hot de la provincia.
Sobre una variable 0/1 esa división equivale exactamente a un umbral 0,5, y así se traduce (`arboles_para_shap`).
La comprobación de aditividad confirma que la traducción reproduce la probabilidad de Spark.

## Cómo leerlo (y cómo no)

- **Explica el modelo, no la epidemiología.** «La lluvia aportó +3 puntos» significa que el modelo usó la lluvia para
  subir esa probabilidad, no que la lluvia cause el brote.
- **Familias, no variables sueltas.** La lluvia y sus rezagos están correlacionados y SHAP reparte el crédito entre
  ellos de forma poco estable; por eso el dashboard suma por familia (casos recientes, canal endémico, lluvia,
  temperatura, humedad, agua superficial, densidad, época del año, datos faltantes, provincia).
- **Explica la probabilidad, no el nivel.** El nivel (bajo/medio/alto) depende además de los umbrales.
- **Datos faltantes:** se imputan con la mediana del entrenamiento; el aporte es el de ese valor imputado (el
  tooltip lo indica).
- **«Provincia (efecto propio)»:** lo que el modelo aprendió de la provincia en sí, no una variable medida.
- **Solo periodo de prueba.** Si se reentrena el modelo hay que volver a correr el script; el dashboard compara la
  probabilidad del CSV con la de Kafka y, si no coinciden, no muestra la explicación.

## Diferencia con la importancia global

La «importancia de variables» de Detalles técnicos es **global** (cuánto usa el modelo cada variable en todos los
árboles, impureza de Gini). SHAP es **local**: explica una predicción concreta y tiene signo.

## Referencias

Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. En *Advances in Neural
Information Processing Systems 30* (pp. 4765–4774). Curran Associates.

Lundberg, S. M., Erion, G., Chen, H., DeGrave, A., Prutkin, J. M., Nair, B., Katz, R., Himmelfarb, J., Bansal, N.,
& Lee, S.-I. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine
Intelligence, 2*(1), 56–67. https://doi.org/10.1038/s42256-019-0138-9

Molnar, C. (2022). *Interpretable machine learning: A guide for making black box models explainable* (2.ª ed.).
https://christophm.github.io/interpretable-ml-book/
