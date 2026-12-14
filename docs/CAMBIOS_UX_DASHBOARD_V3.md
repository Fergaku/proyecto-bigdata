# Dashboard v3: cambios de UX/UI y su fundamento

Iteración sobre la v2 (Streamlit, `dashboard/inicio.py`), a partir de la revisión externa del 13-dic-2026. Se mantienen la
arquitectura, los datos y la lógica; `app.py` (Diego) y `tablero.py` (v1) no se tocaron.

## 1. Principios aplicados

| Principio | Fuente | Cómo se aplicó |
|---|---|---|
| Revelación progresiva | NN/g, *Progressive Disclosure* | Tres niveles: cifras, gráficos y hallazgos visibles; detalle en tooltips y notas; fórmulas y metodología en desplegables («Cómo se calcula», «Qué mide cada métrica», «Detalle técnico»). Las advertencias críticas (datos sintéticos, unidades, estimados frente a reportados, cambio de definición) siguen visibles. |
| Lectura en capas | NN/g, *Layer-cake pattern* | Cada sección abre con un título y una marca de procedencia; los hallazgos tienen un titular en negrita y debajo la cifra. |
| Iconos siempre con texto | NN/g, *Icon Usability*; Carbon, *Iconography* | Iconos Lucide de trazo (18–20 px), siempre junto a una etiqueta. Solo se usan donde agregan significado (procedencia, tipo de hallazgo, etapa del flujo). |
| Anatomía de gráfico | Carbon, *Chart anatomy*; UK Analysis Function, *Charts* | Títulos descriptivos con semana o periodo, eje Y con unidad, picos anotados, valor de la selección rotulado y escala completa 0–1 en las métricas. |
| No depender del color | W3C WCAG 1.4.1 *Use of Color* y 1.4.11 *Non-text Contrast* | El riesgo usa forma (● ◆ ▲), los cambios usan flecha y palabra («mejora», «empeora»), los casos estimados usan anillo y los reportados círculo lleno, y lo que falta en la cobertura lleva trama. |
| Describir datos epidemiológicos | CDC, *Describing epidemiologic data*; *Text annotations* | Hallazgos generados con reglas fijas, sin lenguaje causal; las anotaciones van ancladas al dato. |
| Barra lateral de aplicación | Carbon, *UI Shell left panel* | Navegación agrupada (Monitoreo / Recursos), estado activo con fondo, icono y chevron, foco visible, y la fuente global en un solo lugar. |

## 2. Cambios por vista

- **Barra lateral.** Iconos Lucide aplicados con máscara CSS, grupos Monitoreo y Recursos, y estados hover, focus y activo. La tarjeta «Fuente de las alertas» muestra el estado real: conexión, broker, tópico, mensajes, última alerta, o el rango de semanas de la demo. La barra se puede plegar con el control nativo de Streamlit.
- **Filtros contextuales** (`ui/filtros.py`). Cada vista dibuja solo los filtros que la afectan, y los valores se conservan entre vistas.

  | Vista | Filtros |
  |---|---|
  | General | enfermedad y semana |
  | Territorial | enfermedad, semana, región y provincia |
  | Análisis | enfermedad, periodo, región y provincia (sin semana de alerta ni aviso de demo) |
  | Modelo | enfermedad; la semana va junto a la tabla de predicciones |
  | Datos | ninguno |

- **Procedencia.** Cada sección se marca como *Observado*, *Estimado*, *Derivado*, *Predicho · reproducción vía Kafka*, *Sintético (demostración)* o *Resultado real del modelo*. El aviso de fuente aparece solo junto al contenido predicho.
- **Vista general.**
  - Indicadores con mini-visuales reales: 24 puntos (uno por provincia), una sparkline de 12 semanas, cambio frente a la semana previa, y la lluvia de la semana frente a su promedio 2020–2024 en dos barras.
  - «Hallazgos de la semana» reemplaza al párrafo de resumen.
- **Monitoreo territorial.**
  - Capas del mapa:
    - *Riesgo predicho*.
    - *Incidencia observada*: coroplético lavanda con quintiles fijos de 2020–2026; «cero» y «sin dato» tienen color propio.
    - *Casos observados*: símbolos proporcionales en un punto representativo de la provincia, no en coordenadas de pacientes.
    - *Animación semanal*.
  - Rótulos estratégicos, Galápagos dentro de un recuadro «posición desplazada» y umbral real del modelo en la serie de probabilidad (solo con Kafka).
  - Barras «provincias en riesgo alto» con eje Y, pico anotado y valor de la semana activa.
- **Análisis.** La corriente lleva años sombreados, picos anotados con su mes y un resaltado por región. Como alternativa cuantitativa, «Líneas con escala» muestra un eje por región con su pico.
- **Modelo.**
  - Rejillas 10 × 10 con denominadores distintos: eventos reales (sensibilidad) y alertas emitidas (precisión).
  - Comparación con la persistencia en escala completa, con diferencia rotulada (mejora o empeora).
  - Importancia expresada como % del total, con la advertencia de que no demuestra causalidad.
  - La regresión muestra «mejora / no mejora» por métrica.
- **Datos y metodología.** Diagrama del flujo con iconos y conectores, tabla de fuentes en HTML (sin scroll horizontal y con la institución bajo el nombre), cobertura en escala 0–100 % con trama para lo que falta, y limitaciones como lista escaneable.

## 3. Decisiones de datos

- **Casos de dengue desde 2025-SE21.** El MSP publica solo la tasa. Los casos se estiman como tasa × población INEC / 100 000, se marcan «Estimado» y se dibujan como anillo.
- **Incidencia de leptospirosis.** Es *derivada*: casos MSP / población INEC × 100 000.
- **Tamaño de los símbolos.** Área proporcional a los casos, con referencia en el p99 semanal 2020–2026, así el tamaño es comparable entre semanas.
- **Punto representativo.** Es el punto de la rejilla de la provincia más cercano a su centro, que siempre cae dentro de la provincia.
- **Galápagos.** Se dibuja desplazada 7,8° al este, solo para el encuadre.

## 4. Limitaciones técnicas

- Streamlit no permite poner iconos SVG propios en `st.navigation`. Se aplican con `mask-image` sobre los enlaces, según su `url_path`.
- Las tarjetas de indicadores son contenedores con clave (`st-key-kpi_*`). Su altura se iguala con `min-height`, no con la altura de la fila.
- Plotly no admite tramas en el coroplético geográfico, así que «sin dato» se distingue con un gris propio y su leyenda.
- La vista se verificó con la fuente demo y con Kafka sin broker (sin conexión). Falta verificarla con el clúster real publicando alertas.
