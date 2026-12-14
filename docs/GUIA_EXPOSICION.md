# Guía para exponer Vigía

Esta guía sigue el orden de la demo. En cada pantalla tienes tres cosas:

- **Qué se ve:** para ubicarte.
- **Qué decir:** frases para decir en voz alta, tal cual o con tus palabras.
- **Cuidado:** lo que conviene no afirmar.

El ejemplo es siempre el mismo: **Chimborazo, dengue, semana 43 de 2026 (25 al 31 de octubre)**.

## Si solo tienes un minuto

> «Vigía estima en qué provincias del Ecuador podría haber un brote de dengue o leptospirosis en las próximas 2 a 4 semanas. El modelo aprendió de lo que pasó entre 2020 y 2024. Mira los casos y el clima de una semana, los compara con lo aprendido y da una probabilidad. Sirve para decidir dónde vigilar primero; no diagnostica ni dice la causa.»

## Cuatro palabras que tienes que dominar

| Palabra | Qué significa |
|---|---|
| **Canal endémico** | Lo normal para *esa* provincia en *esa* época del año. Su límite es el promedio de 2020–2024 más dos desviaciones estándar, es decir, el promedio más un margen. |
| **Brote** | Superar ese límite en al menos una de las semanas 2, 3 o 4 siguientes. |
| **Riesgo** | La probabilidad de que eso ocurra. No mide cuántos enfermos habrá ni qué tan graves estarán. |
| **Semana epidemiológica (SE)** | La semana del calendario de salud, de domingo a sábado. SE43 es la semana 43 del año. |

## Antes de empezar

1. Abre http://localhost:8501 y espera a que cargue.
2. En «Semana consultada», escribe `SE43` y elige **25 oct – 31 oct 2026 · SE43**. Fíjate en el año, porque también aparece la de 2025.
3. El tablero abre en la SE48 de 2026, la última con casos observados. Cámbiala a la SE43: la SE48 todavía no tiene datos de lluvia, temperatura ni humedad.

La semana y la provincia que elijas se mantienen al cambiar de pantalla.

---

## 1. Pantalla de carga

<img src="guia_exposicion/01_carga.png" width="520" alt="Pantalla de carga de Vigía">

**Qué se ve:** el logo mientras el tablero se conecta con Kafka y carga los datos.

**Qué decir**
> «Este es Vigía, nuestro sistema de alerta temprana. Ahora se conecta con Kafka, que es por donde llegan las alertas que calculó Spark.»

---

## 2. Panorama nacional

<img src="guia_exposicion/02_panorama.png" width="820" alt="Panorama nacional en la SE43 de 2026">

**Qué decir al abrir**
> «Aquí vemos todo el país en una semana. La pregunta que responde es: ¿dónde podría haber un brote en las próximas 2 a 4 semanas?»

### Los cuatro indicadores

<img src="guia_exposicion/03_indicadores.png" width="820" alt="Indicadores: 15 en riesgo alto, 0 en medio, 2 subieron de nivel, 41 mm de lluvia">

**Qué se ve**
- **Riesgo alto, 15 de 24:** provincias con 27 % de probabilidad o más. Son 2 más que la semana anterior.
- **Riesgo medio, 0:** ninguna quedó entre 22 % y 27 %.
- **Subieron de nivel, 2:** Carchi y Napo.
- **Lluvia de la semana, 41 mm:** promedio de las 24 provincias, 52 % más que en esa semana de 2020–2024.
- **Los puntitos:** cada uno es una provincia. Relleno significa que cumple el indicador; vacío, que no.

**Qué decir**
> «Esa semana, 15 de las 24 provincias estaban en riesgo alto de dengue, dos más que la semana anterior.»

### El mapa y la prioridad

<img src="guia_exposicion/04_mapa_nacional.png" width="400" alt="Mapa de riesgo"> <img src="guia_exposicion/05_ranking.png" width="300" alt="Ranking de provincias">

**Qué se ve:** en el mapa, rojo es alto, naranja es medio y verde es bajo. A la derecha, las provincias ordenadas de mayor a menor probabilidad. Cotopaxi va primera con 57 % y Chimborazo quinta con 52 %.

**Qué decir**
> «El mapa muestra dónde y la lista muestra el orden. Si hay pocos recursos, la lista ayuda a decidir por dónde empezar.»

**Cuidado**
- Las seis primeras son de la Sierra, donde hay **pocos casos** y el límite es muy bajo. Estar primera no significa tener más enfermos: esa semana Manabí tenía unos 589 casos y Chimborazo unos 3.

### Dengue y leptospirosis a la vez

<img src="guia_exposicion/06_dengue_y_lepto.png" width="820" alt="Provincias en riesgo alto de cada enfermedad">

**Qué decir**
> «Cada enfermedad tiene su propio modelo. Diez provincias estaban en riesgo alto de las dos.»

**Cuidado:** las probabilidades de las dos enfermedades no se suman ni se comparan entre sí, porque sus umbrales son distintos.

### Esta semana en Ecuador

<img src="guia_exposicion/07_esta_semana.png" width="820" alt="Cambios de nivel, riesgo por región y lluvia observada">

**Qué se ve:** tres resúmenes automáticos: qué provincias cambiaron, cómo se reparte el riesgo por región y dónde llovió más que su promedio.

**Qué decir**
> «Son hallazgos calculados con reglas fijas. Por ejemplo, 20 de 24 provincias tuvieron más lluvia que su promedio.»

**Cuidado:** la pantalla dice que la Sierra concentra 7 de 15 provincias en riesgo alto, pero la Sierra tiene más provincias. En proporción, la Costa está más afectada: 6 de 7.

### Acerca de Vigía

<img src="guia_exposicion/08_acerca_de_vigia.png" width="460" alt="Panel Acerca de Vigía">

**Cuándo usarlo:** si te pones nerviosa, abre este botón. Resume qué vigila, qué anticipa, qué datos usa y para qué sirve.

---

## 3. Explorar por provincia: Chimborazo

<img src="guia_exposicion/09_explorar_provincia.png" width="820" alt="Explorar por provincia con Chimborazo seleccionada">

**Qué decir al abrir**
> «Ahora entramos a una sola provincia. A la izquierda está el mapa, que puede mostrar distintos datos, y a la derecha el resumen de Chimborazo.»

### El panel derecho

<img src="guia_exposicion/10_panel_derecho.png" width="400" alt="Panel derecho de Chimborazo con las partes numeradas">

| N.º | Qué es | Cómo explicarlo |
|---|---|---|
| **1** | **52 %, riesgo alto, puesto 5 de 24** | «Hay 52 % de probabilidad de que Chimborazo supere su límite normal. Es la quinta más alta del país.» |
| **2** | **Barra de dengue** | La rayita negra marca el 52 %. Verde es bajo (menos de 22 %), naranja es medio (22 a 27 %) y rojo es alto (27 % o más). |
| **3** | **Barra de leptospirosis** | Tiene 9 % y es «medio», porque su modelo usa otros cortes: medio desde 1 % y alto desde 11 %. |
| **4** | **Semana consultada** | La semana en la que nos paramos: 25 al 31 de octubre. |
| **5** | **Pronóstico para** | Las semanas 2 a 4 siguientes: del 8 al 28 de noviembre. |
| **6** | **Tasa estimada (regresión)** | Otro modelo, que estima *cuánto* dengue habría: 5,0 por cada 100 000 habitantes, **sumando las tres semanas**. |
| **7** | **Definición de brote** | Superar el canal endémico de la provincia. |

**Qué decir**
> «Este panel resume la predicción. Con los datos de fines de octubre, el modelo estima un 52 % de probabilidad de brote entre el 8 y el 28 de noviembre. Es riesgo alto porque pasa el umbral de 27 %.»

**Cuidado**
- Es una probabilidad, no una certeza: no digas «va a haber un brote».
- No te apoyes en la tasa estimada. Aquí falló por mucho: estimó 5,0 y lo observado en esas tres semanas sumó 0,6.

### Por qué sale 52 %

Entra a la pestaña **«Pronóstico de riesgo»**, debajo del mapa, y busca «Qué pesó en esta predicción».

<img src="guia_exposicion/19_que_peso.png" width="640" alt="Aportes: canal endémico +22,6; temperatura +4,5; casos +4,3; densidad +2,4; humedad +1,6; otras +3,0">

La cuenta es una suma:

> 13,3 + 22,6 + 4,5 + 4,3 + 2,4 + 1,6 + 3,0 = **51,7 %**, que la pantalla redondea a 52 %

| Parte | Qué significa en Chimborazo |
|---|---|
| **Punto de partida, 13 %** | Lo que el modelo diría sin conocer la provincia ni la semana. Entre 2020 y 2024, cerca de 13 de cada 100 registros (una provincia en una semana) terminaron en brote. |
| **Posición en el canal endémico, +22,6** | Chimborazo ya estaba un poco por encima de su límite. Es lo que más pesa. Se explica abajo. |
| **Temperatura, +4,5** | Fue de 11,4 °C, algo más que su promedio de 10,5 °C. |
| **Casos de las últimas semanas, +4,3** | Venía con más dengue: la semana anterior la tasa fue 2,88. |
| **Densidad poblacional, +2,4** | 80 habitantes por km². |
| **Humedad, +1,6** | Fue 82 %, parecida a su promedio de 79 %. |
| **Otras 5 familias, +3,0** | Lluvia, agua superficial, la provincia, la época del año y los datos que faltan. La lluvia sola aporta 1,2. |

**Qué decir**
> «El modelo parte de 13 %, que es lo habitual, y va sumando o restando según los datos de la provincia. Lo que más suma es que Chimborazo ya había pasado su límite normal. Después vienen la temperatura y los casos recientes.»

**Cuidado:** esto explica la cuenta del modelo, no la causa del brote. El método se llama SHAP.

### De dónde sale «Posición en el canal endémico»

Es la comparación entre el dengue de esa semana y lo normal para Chimborazo:

| | Tasa por 100 000 | En casos, aproximadamente |
|---|---|---|
| Promedio normal (2020–2024) | 0,12 | menos de 1 |
| Límite (promedio + 2 desviaciones) | 0,50 | 2,4 |
| **Lo observado en la SE43** | **0,61** | **3** |
| Diferencia con el límite | **+0,11** | lo pasó por poco |

Para calcular lo normal se miran las semanas 42, 43 y 44 de cada año entre 2020 y 2024. Son 14 valores, porque falta uno.

**Qué decir**
> «Para cada provincia calculamos qué es lo normal en esa época del año. En Chimborazo, el límite es 0,50 por cien mil habitantes y esa semana hubo 0,61. Como ya lo había superado, el modelo sube el riesgo.»

**Cuidado**
- En provincias con poco dengue el límite es frágil: en Chimborazo bastan 3 casos para superarlo. Dilo tú antes de que te lo pregunten.
- En la pestaña «Resumen», la tasa de dengue dice «sin referencia». Esa comparación usa solo la semana 43, que tuvo cero casos en 2020–2024, y no se puede calcular un porcentaje sobre cero. El canal usa también las semanas vecinas.

### ¿Y qué pasó después?

Las tasas están en la misma pestaña, en «Ver lo que se observó después». Los límites no salen en pantalla; los tienes aquí:

| Semana | Observado | Límite | ¿Lo superó? |
|---|---|---|---|
| SE45 (8–14 nov) | 0,00 | 0,22 | No |
| SE46 (15–21 nov) | 0,41 | 0,12 | **Sí** |
| SE47 (22–28 nov) | 0,21 | 0,17 | **Sí, por poco** |

**Qué decir**
> «La alerta se cumplió: Chimborazo superó su límite en dos de las tres semanas. Pero fueron muy pocos casos, unos dos y uno. Es un brote según la definición estadística, no una emergencia.»

### Las pestañas del mapa

<img src="guia_exposicion/12_mapa_incidencia.png" width="270" alt="Capa de incidencia"> <img src="guia_exposicion/13_mapa_casos.png" width="270" alt="Capa de casos"> <img src="guia_exposicion/14_mapa_lluvia.png" width="270" alt="Capa de lluvia"> <img src="guia_exposicion/16_mapa_animacion.png" width="270" alt="Capa de animación">

| Pestaña | Qué muestra | Frase |
|---|---|---|
| **Riesgo** | La predicción del modelo. | «Esto es lo que el modelo *anticipa*.» |
| **Incidencia** | Casos por cada 100 000 habitantes. | «Permite comparar provincias grandes y pequeñas.» |
| **Casos** | Número de casos: círculo más grande, más casos. | «Aquí se ve la cantidad: Manabí y Guayas tienen más.» |
| **Lluvia** | Milímetros de lluvia de la semana. | «Es la lluvia medida por satélite y estaciones, de CHIRPS.» |
| **Agua (S1)** | Porcentaje del área con agua nueva, según el radar Sentinel-1. | «Nos aproxima a las zonas inundadas.» |
| **Animación** | El riesgo semana a semana. Se activa con «Reproducir». | «Cada provincia está hecha de puntitos del color de su nivel.» |

**Cuidado**
- Solo «Riesgo» y «Animación» son predicciones. Las demás son datos observados.
- En «Casos», los anillos son casos *estimados*: desde mediados de 2025 el MSP publica tasas y no conteos. El círculo está en un punto representativo, no donde viven los enfermos.
- **No abras «Agua (S1)» en la SE43:** sale toda gris porque esa semana no tiene datos. Si quieres mostrarla, usa la SE42 o la SE44 de 2026.

### Las pestañas del perfil, debajo del mapa

**Resumen**

<img src="guia_exposicion/17_resumen.png" width="700" alt="Condiciones analizadas en la SE43">

> «Son los datos de esa semana comparados con los de años anteriores. Por ejemplo, llovió 31 mm cuando lo habitual son 11.»

Es contexto, no la explicación del 52 %. La lluvia casi se triplicó y aun así pesó poco en esta predicción.

**Pronóstico de riesgo**

<img src="guia_exposicion/18_pronostico_provincia.png" width="700" alt="Probabilidad semana a semana y explicación de la predicción">

> «La línea muestra la probabilidad que dio el modelo cada semana. Las líneas punteadas son los umbrales de riesgo medio y alto.»

**Historial de casos**

<img src="guia_exposicion/20_historial_casos.png" width="700" alt="Casos observados en Chimborazo, Cotopaxi y Cañar">

> «Comparamos Chimborazo con otras provincias en la misma escala. Se ve que tiene menos dengue que Cañar o Cotopaxi.»

**Condiciones ambientales**

<img src="guia_exposicion/21_condiciones.png" width="700" alt="Lluvia y dengue en Chimborazo">

> «Arriba está la lluvia y abajo el dengue, en el mismo tiempo. La línea morada es la semana consultada: lo que está a su derecha pasó después.»

**Cuidado:** que dos líneas suban juntas no prueba que una cause la otra.

### Provincias en riesgo alto por semana

<img src="guia_exposicion/22_provincias_alto.png" width="700" alt="Número de provincias en riesgo alto por semana">

> «Cada barra cuenta cuántas provincias estaban en riesgo alto esa semana. El máximo fue 17.»

Si tocas una barra, cambias la semana en toda la aplicación. Evita hacerlo sin querer.

---

## 4. Historial epidemiológico

**Qué decir al abrir**
> «Esta pantalla no tiene predicciones. Solo muestra lo que ya pasó, con datos reales de 2020 a 2026.»

### Casos y lluvia

<img src="guia_exposicion/23_casos_y_lluvia.png" width="760" alt="Lluvia y dengue en Chimborazo, 2020–2026">

**Cómo leerlo:** barras verdes arriba, lluvia de cada semana. Línea roja abajo, tasa de dengue. Donde la línea se corta, falta el dato.

> «Ponemos juntas la lluvia y el dengue para ver si coinciden en el tiempo. Es una asociación, no una prueba de causa.»

**Cuidado:** hay un pico aislado en la SE22 de 2024, con 57 casos en una sola semana. No hemos confirmado su causa. Si preguntan: «Es el dato que sale de las gacetas; podría ser un ajuste del reporte, pero no lo hemos verificado.»

### Estacionalidad

<img src="guia_exposicion/24_estacionalidad.png" width="760" alt="Casos por mes y región, 2020–2026">

**Qué es:** la estacionalidad es que algo se repita en ciertas épocas del año.

**Cómo leerlo:** cada color es una región. Cuanto **más gruesa** es la banda, **más casos** hubo ese mes. El número sobre cada pico es el máximo mensual del año.

> «Se parece a un río: donde se ensancha, hubo más dengue. En cinco de los siete años el pico cae entre marzo y mayo, y la mayor parte de los casos viene de la Costa. El mes más alto fue marzo de 2024, con unos 9 500 casos.»

**Cuidado**
- No siempre se cumple: en 2023 el máximo fue en octubre, y en 2026, hasta ahora, en noviembre.
- El eje vertical no tiene escala. Si piden valores, cambia a «Líneas con escala».
- Los casos están estimados a partir de la tasa y la población.

### Calendario semanal

<img src="guia_exposicion/25_calendario.png" width="760" alt="Calendario semanal de incidencia por provincia en 2026">

**Cómo leerlo:** cada fila es una provincia y cada columna, una semana. Más oscuro es más dengue, crema es cero y blanco es sin dato.

> «Es como un calendario del dengue. Si seguimos una fila, vemos cuándo empeoró esa provincia. Por ejemplo, Manabí se va oscureciendo a lo largo de 2026.»

**Cuidado:** blanco no es cero. Las columnas blancas de la SE40 y la SE41 son semanas sin dato.

---

## 5. Pronóstico de riesgo

### Pronóstico por provincia

<img src="guia_exposicion/26_pronostico.png" width="420" alt="Chimborazo: 52 %, puesto 5, tasa estimada 5,0"> <img src="guia_exposicion/27_niveles.png" width="300" alt="Qué significa cada nivel">

> «Es la misma predicción de Chimborazo, con la explicación de los niveles: alto desde 27 %, medio desde 22 % y bajo por debajo de eso.»

<img src="guia_exposicion/28_comparacion.png" width="700" alt="Probabilidad de las 24 provincias">

> «Y aquí la comparamos con las otras 23 provincias.»

**De dónde salen 22 % y 27 %:** se eligieron con datos de años anteriores. El corte de 27 % separa el 13 % de pronósticos con mayor probabilidad, porque esa fue la frecuencia de brotes entre 2020 y 2024.

### Confiabilidad

<img src="guia_exposicion/29_eventos_anticipados.png" width="390" alt="48 de cada 100 brotes anticipados"> <img src="guia_exposicion/30_alertas_confirmadas.png" width="390" alt="70 de cada 100 alertas confirmadas">

**Qué se ve**
- **48 de cada 100 brotes** fueron anticipados (esto se llama *recall* o sensibilidad).
- **70 de cada 100 alertas altas** terminaron en brote (esto se llama *precisión*).

**Qué decir**
> «Probamos el modelo con 2025 y 2026, años que no usó para aprender. Cuando da una alerta alta, acierta 7 de cada 10 veces. Pero solo detecta cerca de la mitad de los brotes. Por eso es un apoyo para decidir, no un reemplazo de la vigilancia.»

**Cuidado:** más abajo, en «¿Es mejor que no usar un modelo?», verás que la regla simple detecta más brotes de dengue (67 de cada 100) que el modelo (48), con falsas alarmas parecidas. No lo escondas; la respuesta está en «Preguntas probables».

### Comparación con otros métodos

<img src="guia_exposicion/32_algoritmos.png" width="760" alt="Comparación entre Random Forest, GBT y persistencia">

La **persistencia** es una regla muy simple: «si hubo brote en las últimas 4 semanas, lo seguirá habiendo». La pantalla la resume como «lo mismo que esta semana», pero el cálculo mira las últimas 4.

> «Comparamos el modelo con una regla muy simple: si hubo brote hace poco, seguirá habiendo. Para dengue, esa regla todavía gana en F1, que equilibra aciertos y falsas alarmas: 0,68 contra 0,57. Nuestro modelo gana al ordenar las provincias por riesgo: 0,84 contra 0,78 en AUC-ROC.»

### Detalles técnicos

<img src="guia_exposicion/33_modelo_vs_persistencia.png" width="380" alt="Modelo frente a persistencia"> <img src="guia_exposicion/34_variables.png" width="320" alt="Variables con mayor peso">

> «A la derecha están las variables que más usa el modelo en general. La primera es la posición frente al canal endémico, con 15 % del peso.»

**Cuidado:** este gráfico es el promedio de *todas* las predicciones. Para explicar *una* provincia, usa «Qué pesó en esta predicción».

---

## 6. Fuentes y metodología

<img src="guia_exposicion/36_flujo.png" width="760" alt="Flujo de procesamiento en cinco etapas">

**Qué decir**
> «Este es el recorrido de los datos. Primero los recogemos de gacetas y satélites. Luego los unimos en una tabla por provincia y semana. Spark la guarda en HDFS y entrena los modelos. Kafka envía las semanas una por una, Spark calcula el riesgo y el tablero lo muestra.»

| Herramienta | Para qué la usamos |
|---|---|
| **HDFS** | Guardar los datos y los modelos repartidos en varios nodos. En la demo, los nodos son contenedores en una sola computadora. |
| **Kafka** | Transportar los mensajes: casos, clima y alertas. |
| **Spark** | Procesar los datos, entrenar los modelos y calcular las alertas. |
| **Docker Compose** | Levantar todo el sistema junto. |

<img src="guia_exposicion/37_fuentes.png" width="760" alt="Tabla de fuentes">

**Los tipos de dato**
- **Observado:** publicado por la fuente, como los casos del MSP.
- **Derivado:** calculado a partir de una fuente, como la lluvia promedio de una provincia.
- **Predicho:** calculado por nuestro modelo.
- **Sintético:** inventado para probar la interfaz. **No lo usamos en esta demo.**

<img src="guia_exposicion/38_cobertura.png" width="420" alt="Cobertura de datos"> <img src="guia_exposicion/39_limitaciones.png" width="300" alt="Limitaciones">

> «No tenemos todo: falta el 22 % de los datos semanales de dengue y el 30 % de los de leptospirosis. Lo que falta no lo rellenamos con cero.»

---

## Preguntas probables

**¿La lluvia o la inundación causan el brote?**
> «Con estos datos no podemos afirmarlo. Vemos variables que ayudan a anticipar, no causas.»

**¿Esto es en vivo?**
> «No. Es una reproducción histórica: son datos reales de 2025 y 2026 que Kafka reenvía semana por semana, como si fueran llegando.»

Nunca digas «en vivo» ni «en tiempo real».

**¿Cómo funciona el modelo?**
> «Es un Random Forest: 150 árboles de decisión. Cada uno da su estimación y el resultado es el promedio.»

**¿Qué pasa cuando se equivoca?**
> «En Azuay, en la semana 40 de 2025, dio 30 %, riesgo alto, y no hubo brote. Fue una falsa alarma. Ocurre en 3 de cada 10 alertas altas.»

**¿Un 52 % es mucho?**
> «Para este modelo, sí. En la prueba, cuando dio 50 % o más, hubo brote en 69 de 71 ocasiones. Pero son pocos casos y muchos son semanas seguidas de la misma provincia, así que no es una garantía.»

**¿Y un acierto?**
> «En Esmeraldas, en la semana 44 de 2025, dio 30 % cuando la provincia todavía estaba justo debajo de su límite: 5,40 contra 5,49. Tres semanas después lo superó, y a la cuarta casi lo duplicó: 10,64 contra 5,44.»

Este es tu mejor ejemplo, porque la alerta llegó *antes* de superar el límite.

**Si la regla simple gana en F1, ¿para qué el modelo?**
> «Porque un brote suele durar varias semanas, y decir "sigue igual" acierta mucho. Pero esa regla no puede avisar si no hubo un brote reciente. El modelo sí puede, como en Esmeraldas, y además ordena mejor las provincias.»

**Cuidado:** anticipar un brote nuevo es lo más difícil. En la prueba, de las 66 alertas altas dadas sin un brote registrado en las 4 semanas previas, acertaron 19. No digas que el modelo «siempre se adelanta».

**¿Es confiable donde hay pocos casos?**
> «Menos. Ahí el límite es muy bajo y uno o dos casos pueden cruzarlo. Por eso miramos también el número de casos, no solo el porcentaje.»

**¿De dónde salen la temperatura y la humedad?**
> «De ERA5, a través de Open-Meteo. Usamos un solo punto por provincia, así que no representa todos sus climas. Es una limitación, sobre todo en la Sierra.»

**¿Cómo evitaron hacer trampa con los datos?**
> «Entrenamos con 2020 a 2024 y evaluamos con 2025 y 2026. El modelo nunca vio esos años al aprender, y el canal endémico tampoco los usa.»

**Si no sabes una respuesta**
> «Ese punto no lo verificamos, así que prefiero no afirmarlo. Lo que sí podemos mostrar es…» y vuelve a una pantalla que domines.

---

## Semanas que debes evitar

No tienen ningún dato de dengue, así que los mapas salen grises. El modelo igual da un porcentaje, rellenando lo que falta con valores típicos, pero no es confiable.

- **2025:** SE1, SE2, SE21, SE25 a SE27 y SE31 a SE35
- **2026:** SE40, SE41 y SE49 a SE52

## Tu chuleta

| Dato | Valor |
|---|---|
| Ejemplo principal | Chimborazo, dengue, SE43 de 2026 |
| Probabilidad | 52 %, alto, puesto 5 de 24 |
| Tasa observada y límite | 0,61 y 0,50 por 100 000 |
| Lo que más pesa | Canal endémico (+22,6) |
| Umbrales de dengue | Medio 22 %, alto 27 % |
| Alertas altas que se cumplen | 70 de cada 100 |
| Brotes que detecta | 48 de cada 100 |
| Años de entrenamiento y de prueba | 2020–2024 y 2025–2026 |

---

*De dónde salen las cifras: alertas de la corrida del 14 de diciembre de 2026, 14:05 UTC (tópico `alertas-riesgo`); explicaciones en `reports/modelos/shap_dengue_2025_2026.csv`; métricas en `reports/modelos/metricas_canal_endemico_v3_2026-12-14.json`; datos observados en `data/processed/modelado/provincia_semana.csv`, y límites del canal en HDFS (`/processed/provincia_semana`). Si se vuelven a generar las alertas o los modelos, hay que revisar esta guía.*
