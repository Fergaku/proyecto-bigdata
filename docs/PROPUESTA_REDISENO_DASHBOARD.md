# Propuesta de rediseño del dashboard epidemiológico

**Estado:** v2 aprobada por Pau (13-dic-2026, 16:22) con ajustes de dirección artística. Implementación en curso por módulos.
**Alcance:** interfaz del dashboard (`dashboard/`). No cambia el pipeline (Kafka, Spark, MLlib, HDFS), los datos ni los modelos.

---

## 0. Resumen en un párrafo

Pasamos de una página larga de scroll a una **aplicación con cinco vistas** y una barra lateral fija: *Vista general*, *Monitoreo territorial*, *Análisis epidemiológico*, *Modelo predictivo* y *Datos y metodología*. La referencia Public Health / OMS (pág. 6) se queda como guía **funcional** (accesibilidad, avisos de datos faltantes, leyendas con unidades), pero **no** como identidad. La identidad es propia: una dirección **editorial contemporánea** con neutros cálidos, pasteles derivados de la paleta de Pau (dusty rose, apricot, cream, sage y lavender) y acentos usados con intención. La tipografía combina **Geist / Geist Mono** con una serif editorial para los titulares. La personalidad sale de la composición, la tipografía y las visualizaciones (mapa de puntos, streamgraph y calendario de incidencia), no de adornos. Seguimos en **Streamlit** con navegación multipágina nativa y tokens centralizados.

---

## 1. Auditoría de la interfaz actual

Revisé las dos interfaces que existen hoy: `app.py` (de Diego, con nuestros arreglos) y `tablero.py` (mi primera versión con diseño propio).

### 1.1 Problemas visuales y de estructura

| Elemento | Problema | Consecuencia |
|---|---|---|
| Arquitectura | `tablero.py` apila seis secciones en una sola página. `app.py` usa tres pestañas sin jerarquía. | Hay que hacer scroll para encontrar algo que pertenece a otro contexto. |
| Navegación | No hay estructura de producto: la barra lateral solo tiene el selector de fuente. | No queda claro dónde está uno ni qué más existe. |
| Tarjetas KPI | Franja lateral de color, radio de 18 px, sombra y barra de progreso decorativa. | Es la estética típica de plantilla generada por IA. La barra no aporta información (4/24 ya se lee en el número). |
| Filtros | Mezcla de *segmented control*, *slider*, *pills* y *select*, cada uno con estilo distinto. | Hay ruido visual y no se distingue qué filtro es global y cuál es local. |
| Jerarquía | Todos los bloques pesan lo mismo (misma tarjeta, mismo título). | El mapa, que es lo principal, compite con el anillo y con la nota de metodología. |
| Layout | Columnas de alturas distintas: queda un gran hueco bajo el mapa mientras el ranking sigue. | Espacio desaprovechado y composición desequilibrada. |
| Ranking | Una tarjeta por provincia, con *pill* y minibarra. | Ocupa demasiado alto (8 filas ≈ 900 px), no se puede ordenar ni exportar bien y no alinea columnas numéricas. |
| Identidad | No hay espacio para logotipo ni nombre del producto. | Parece una página suelta, no un producto. |
| Iconografía | Emojis (🟢 🟣 🟠 ⚠️ 🦟) en secciones técnicas. | Se ve poco profesional y su significado no es consistente. |
| UX writing | Títulos metafóricos: «Las temporadas, en montañas», «El calendario del brote», «¿A quién intervenir primero?». | El texto se vuelve editorial en vez de funcional. |
| Color | Fondo crema, durazno a ladrillo para el riesgo y lavanda como acento. | Los colores no comunican salud pública y el riesgo bajo en durazno se lee como alarma. |
| Tipografía | Gris secundario `#7A7486` sobre crema (≈ 4,0:1); Montserrat redonda. | El contraste es justo y la apariencia es demasiado blanda para una herramienta analítica. |

### 1.2 Problemas de contenido y de rigor (que el rediseño también debe corregir)

- **Se mezclan conceptos:** en `app.py` se llama «probabilidad de brote» a lo que en dengue es la *probabilidad de riesgo alto* y en leptospirosis es la *probabilidad de al menos un caso en t+2..t+4*. Son cosas distintas.
- **El mapa no permite identificar provincias:** los puntos no tienen límites provinciales ni se pueden seleccionar.
- **El heatmap no distingue** ausencia de dato, cero casos e incidencia baja (los tres se ven casi blancos).
- **Las métricas solo muestran fortalezas:** no se dice que la regresión de la tasa **no supera** a la persistencia (MAE 10,0 frente a 9,95) ni que la precisión de la alerta de dengue es 0,54, es decir, casi la mitad de las alertas son falsas alarmas.

### 1.3 Qué funciona y se conserva

- `fuentes.py`: consumidor Kafka en segundo plano, conversión del contrato JSON y modo demo con aviso.
- Lectura de `provincia_semana.csv` (casos, tasas y lluvia observados) y de `reports/modelos/*.json` (métricas).
- La cartografía INEC simplificada (`ecuador_provincias.geojson`) y la rejilla de puntos.
- Las visualizaciones con valor propio: mapa de puntos, streamgraph, series de lluvia e incidencia alineadas y calendario de incidencia.
- Las reglas metodológicas: no rellenar huecos con cero, marcar el cambio de definición de leptospirosis en 2023 y separar lo observado de lo predicho.

---

## 2. Análisis de las referencias (`Inspiracion.pdf`)

Separo las **referencias de interfaz** (estructura y componentes) de las **referencias de visualización** (cómo dibujar los datos).

| Pág. | Referencia | Qué tomamos | Qué no tomamos |
|---|---|---|---|
| 1 | *Active Servers* (mapa de EE. UU.) | Mapa como **protagonista** (~60 % del ancho). Barra lateral con secciones y estado activo. **Panel de detalle a la derecha** que muestra la entidad seleccionada en el mapa (para nosotros, la ficha de la provincia). Halos para marcar el foco. | El avatar de usuario, el violeta y los iconos flotantes sobre el mapa. |
| 2 (arriba) | Plataforma de alertas meteorológicas | **Línea de tiempo bajo el mapa** con mini barras por semana y botón de reproducir: así se recorre la evolución sin salir del mapa. **Tabla de alertas** con nivel e ícono, debajo del mapa. Columna derecha con indicadores y un pronóstico. | La densidad de iconos de colores sobre el mapa. |
| 2 (abajo) | Panel de campañas (hexbin, heatmap, leaderboard) | Estilo del **heatmap semanal** (celdas pequeñas con separación) y **mosaicos de métricas** con mini tendencia. | El hexbin decorativo sin eje. |
| 3 (arriba) | *Droitdash* | **Encabezado de vista con pestañas** debajo del título para subvistas. KPI con número grande, mini tendencia y variación. **Tabla** con columnas alineadas y estado con punto y texto. | El sidebar oscuro y el violeta saturado. |
| 3 (abajo) | Dashboard de *ads* | **Filtros a la derecha del encabezado** (rango de fechas) y fila de KPI compacta. | Los fondos pastel, el radio grande y el negro como acento. |
| 4 | **Dashboard COVID-19** (clave) | Composición completa: **fila de KPI arriba, mapa al centro con leyenda «más / menos afectado», lista de los territorios más afectados pegada al mapa** y **columna de «reportes en vivo»**. Para nosotros, esa columna es el **feed de las últimas alertas recibidas por Kafka**, con su hora real. | Las ilustraciones y las tarjetas de noticias o donaciones. |
| 4 | Streamgraph *How I've Spent My Time* | **Etiquetas dentro de las bandas**, eventos marcados sobre la forma, ejes mínimos y lectura de la proporción en el tiempo. Lo aplicamos solo en *Estacionalidad*. | La textura de papel y la tipografía serif para toda la app. |
| 5 | *Horizon* (logística) | **Blanco, bordes finos y sin sombras pesadas.** Fila de KPI dentro de **una sola tarjeta dividida por separadores verticales**, con ícono pequeño y etiqueta. Sello de **«Última actualización»** arriba a la derecha. Leyenda del mapa en la parte inferior. | El verde como color de marca y la tarjeta de *upgrade*. |
| 5 | *Dear Data* | La idea de que **cada marca es un dato** (visualización por unidades): la usamos en el **mapa de puntos** como vista alternativa y en el calendario de incidencia. | El estilo dibujado a mano para toda la aplicación. |
| 6 | **Public Health / OMS** y *epishiny* | **Paleta institucional** (blanco, *pale teal*, teal, verde, ámbar, crítico). **Paneles con encabezado de ícono + título + descarga.** **Avisos de datos faltantes al pie de cada panel** («Missing/Unknown … for 19 patients»). Panel de filtros con resumen de «Filtros aplicados». Leyenda del coroplético con **rangos explícitos y unidad «tasa / 100 000»**. | Los mapas base de OpenStreetMap con mucho detalle. |

**Síntesis:** estructura y componentes de las páginas 1, 3 y 5; composición de la vista general a partir de la página 4 (COVID); controles temporales y tablas de alertas de la página 2; identidad, accesibilidad y patrones de panel de la página 6. El streamgraph y *Dear Data* se quedan como recursos de visualización dentro de sus vistas.

---

## 3. Arquitectura de información

### 3.1 Inventario de funcionalidades y destino

| Funcionalidad existente | Vista nueva |
|---|---|
| Indicadores (riesgo alto, medio, prioridad n.º 1, lluvia de la semana) | Vista general |
| Mapa de riesgo por provincia (bajo, medio, alto) | Vista general (compacto) y Monitoreo territorial (completo) |
| Ranking de provincias + descarga CSV | Vista general (top 10) y Modelo predictivo (tabla completa) |
| Animación semana a semana | Monitoreo territorial (línea de tiempo bajo el mapa) |
| Probabilidad predicha en el tiempo por provincia | Monitoreo territorial (detalle provincial) |
| Lluvia y casos alineados | Análisis epidemiológico |
| Streamgraph por región | Análisis epidemiológico |
| Heatmap provincia × semana | Análisis epidemiológico |
| Métricas frente a la persistencia | Modelo predictivo |
| Fuentes, real / derivado / simulado | Datos y metodología |
| Estado de Kafka (mensajes, inválidos) | Datos y metodología (+ sello en el encabezado) |
| Selector de fuente (Kafka / demo) | Barra lateral, siempre visible |

### 3.2 Las cinco vistas

**Vista general:** responde *«¿cómo estamos esta semana?»*
- Encabezado: título, semana epidemiológica con fechas y sello de última actualización. A la derecha, los filtros globales (enfermedad y semana).
- Franja de indicadores (una sola tarjeta con 4 o 5 celdas): provincias en riesgo alto (con cambio frente a la semana previa), provincias en riesgo medio, provincia prioritaria, lluvia de la semana frente a su promedio 2020–2024 y última semana con dato observado.
- Mapa de riesgo (8 de 12 columnas) junto a la tabla de **provincias prioritarias** (4 de 12): top 10 con nivel, valor y enlace «Ver detalle».
- **Resumen de la situación:** dos o tres frases generadas con plantilla a partir de los datos («En la SE40 de 2025, 4 de 24 provincias tienen riesgo alto de dengue…»). No se inventa nada: cada número sale del dato.
- **Últimas alertas recibidas** (feed de Kafka con hora), solo con la fuente Kafka.

**Monitoreo territorial:** responde *«¿qué pasa en cada provincia y cómo cambió?»*
- Mapa grande con límites provinciales. Se puede alternar entre **coroplético** (lectura precisa) y **mapa de puntos** (vista Dear Data). Al hacer clic en una provincia se selecciona.
- **Línea de tiempo bajo el mapa:** mini barras con el número de provincias en riesgo alto por semana, botón de reproducir y semana seleccionable (idea de la página 2).
- **Panel de detalle provincial** (columna derecha): nivel actual, probabilidad, tasa predicha t+2..t+4, última tasa observada, lluvia reciente y serie de la probabilidad predicha.
- **Comparación territorial:** hasta 4 provincias en *small multiples*, con la misma escala.
- Filtros locales: región y provincia.

**Análisis epidemiológico:** responde *«¿qué dicen los datos observados?»*
Tres pestañas, justificadas porque son tres análisis distintos sobre el mismo histórico:
1. **Estacionalidad de los casos:** streamgraph por región, con una alternativa de **líneas por región** (*small multiples*) para comparar valores con precisión.
2. **Precipitación e incidencia:** dos paneles con el mismo eje de tiempo y selector de provincia y años.
3. **Incidencia por semana epidemiológica:** heatmap provincia × semana que distingue *sin dato*, *cero* e *incidencia*.

**Modelo predictivo:** responde *«¿cuánto podemos confiar en las alertas?»*
- **Predicciones de la semana:** tabla completa de las 24 provincias (tasa predicha, probabilidad, nivel, puesto), con exportación.
- **Rendimiento del modelo:** recall, F2, AUC y precisión frente a la persistencia, para la alerta de dengue y para leptospirosis. La regresión de la tasa se muestra con su MAE frente a la persistencia, **incluso cuando no la supera**.
- **Interpretación y limitaciones:** por qué priorizamos el recall, qué significa el umbral elegido en 2024, cuántas falsas alarmas se esperan (precisión) y advertencias (semana de reporte, cambio de definición, datos 2025–2026 con tasas del MSP).

**Datos y metodología:** responde *«¿de dónde sale esto?»*
- **Fuentes:** tabla con institución, variable, granularidad, periodo, tipo (observado, derivado o simulado) y enlace.
- **Cobertura y calidad:** porcentaje de provincia-semanas con dato por variable (del manifiesto de la tabla integrada), semanas faltantes y gacetas no procesadas.
- **Flujo de procesamiento:** productor → Kafka → Spark Structured Streaming + MLlib → `alertas-riesgo` → dashboard, más el batch en HDFS.
- **Limitaciones** y **estado de la conexión** con Kafka.

### 3.3 Glosario de la interfaz (para no mezclar conceptos)

| Término | Significado | Unidad | Origen |
|---|---|---|---|
| Casos observados | Casos reportados por el MSP en la semana de reporte | casos | Gacetas MSP (observado) |
| Tasa observada | Casos / población INEC × 100 000; desde 2025-SE21, la tasa publicada por el MSP | por 100 000 hab. | Observado / derivado |
| Tasa predicha | Suma de la tasa esperada en las semanas t+2 a t+4 | por 100 000 hab. | Modelo (predicción) |
| Probabilidad de riesgo alto (dengue) | Probabilidad de superar el p90 de la provincia en t+2..t+4 | 0–100 % | Modelo |
| Probabilidad de casos (leptospirosis) | Probabilidad de al menos un caso en t+2..t+4 | 0–100 % | Modelo |
| Nivel de riesgo | Bajo, medio o alto según los umbrales del modelo | categoría | Derivado |

---

## 4. App shell y wireframes

### 4.1 Estructura persistente

```
┌──────────────┬──────────────────────────────────────────────────────────────────┐
│ [□] Nombre   │ ⚠ Datos simulados: modo demo. Las cifras no provienen del modelo │ ← banda solo en demo
│  del sistema ├──────────────────────────────────────────────────────────────────┤
│  (marcador)  │ Vista general                        [Dengue ▾] [2025 · SE40 ▾]  │
│              │ SE40 · 28 sep – 4 oct 2025 · Actualizado 15:42      [Exportar]   │
│ ▣ General    ├──────────────────────────────────────────────────────────────────┤
│ ◫ Territorial│                                                                  │
│ ∿ Análisis   │                    contenido de la vista                         │
│ ◎ Modelo     │                                                                  │
│ ▤ Datos      │                                                                  │
│              │                                                                  │
│ ──────────── │                                                                  │
│ Fuente       │                                                                  │
│ ● Kafka      │                                                                  │
│ ○ Demo       │                                                                  │
└──────────────┴──────────────────────────────────────────────────────────────────┘
```
- **Logotipo:** recuadro neutro de 28 × 28 px con el nombre provisional «Sistema de alerta temprana». No inventamos una marca.
- **Barra lateral:** ícono y etiqueta para cada vista. La vista activa lleva fondo *pale teal* y texto teal.
- **Encabezado de vista:** título, contexto temporal y filtros globales a la derecha.
- **Indicador de fuente:** el modo demo muestra «Datos sintéticos de demostración». El modo Kafka muestra «Reproducción histórica · 2025–2026 vía Kafka». **No usamos la palabra «en vivo»**, porque los datos son históricos reproducidos; sí es en tiempo real el procesamiento (Kafka → Spark → alerta).
- **Exportar:** en cada tabla (CSV) y en cada gráfico (PNG, desde la barra de Plotly).

### 4.2 Vista general (1440 × 900)

```
┌ Vista general ──────────────────────────────── [Dengue ▾] [SE40 ▾] ┐
│ Alto 4/24 ▲1 │ Medio 10/24 │ Prioritaria: Manabí 31,8 │ Lluvia 33 mm +82 % │   ← 1 tarjeta, 4 celdas
├──────────────────────────────────────────┬─────────────────────────┤
│                                          │ Provincias prioritarias │
│          MAPA DE RIESGO (8 col)          │ #  Provincia   Nivel Tasa│
│     coroplético + límites + leyenda      │ 1  Manabí      ▲Alto 31,8│
│                                          │ 2  Orellana    ▲Alto 31,4│
│                                          │ …  (10 filas)            │
│  Bajo ● Medio ◆ Alto ▲  Sin dato ▨       │ [Ver todas] [CSV]        │
├──────────────────────────────────────────┴─────────────────────────┤
│ Resumen de la situación (texto)  │ Últimas alertas recibidas (Kafka) │
└────────────────────────────────────────────────────────────────────┘
```
El mapa y la tabla comparten altura fija, así no quedan huecos.

### 4.3 Monitoreo territorial

```
┌ Monitoreo territorial ─────────── [Región ▾] [Provincia ▾] [Coroplético | Puntos] ┐
├────────────────────────────────────────────┬──────────────────────────────────────┤
│                                            │ Guayas · Costa                       │
│           MAPA GRANDE (8 col)              │ Nivel: ▲ Alto   Prob.: 81 %          │
│      (clic en provincia = selección)       │ Tasa predicha t+2..t+4: 31,2         │
│                                            │ Última tasa observada: 4,4 (SE39)    │
│ ▶ ▁▂▃▅▇▆▅▃▂▁▁▂▃▅  línea de tiempo semanal │ Probabilidad predicha (serie)        │
├────────────────────────────────────────────┴──────────────────────────────────────┤
│ Comparación territorial: small multiples de 2 a 4 provincias (misma escala)       │
└───────────────────────────────────────────────────────────────────────────────────┘
```

### 4.4 Análisis epidemiológico

```
┌ Análisis epidemiológico ──────────────────────────────────── [Dengue ▾] ┐
│ [Estacionalidad] [Precipitación e incidencia] [Incidencia por semana]   │
├─────────────────────────────────────────────────────────────────────────┤
│ Estacionalidad de los casos            [Streamgraph | Líneas por región] │
│  ≈≈≈≈≈ bandas por región con etiquetas internas y picos anotados ≈≈≈≈≈  │
│ Nota de datos: semana de reporte; meses incompletos; cambio de definición│
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.5 Modelo predictivo

```
┌ Modelo predictivo ───────────────────────────────── [Dengue ▾] [SE40 ▾] ┐
│ Recall 0,96 (pers. 0,75) │ F2 0,83 (0,77) │ AUC 0,88 (0,83) │ Precisión 0,54 (0,86) │
├────────────────────────────────────┬────────────────────────────────────┤
│ Predicciones de la semana (tabla)  │ Modelo vs persistencia (barras)     │
│ 24 provincias, ordenable, CSV      │ Regresión: MAE 10,0 vs 9,95 (no la  │
│                                    │ supera) · Spearman 0,91             │
├────────────────────────────────────┴────────────────────────────────────┤
│ Interpretación y limitaciones (texto estructurado)                      │
└─────────────────────────────────────────────────────────────────────────┘
```
(Las cifras son las de `metricas_prueba_local_v4_2026-12-12.json`: GBT para la alerta de dengue, RF para leptospirosis y RF para la regresión. Si el entrenamiento en el clúster genera otro archivo, la vista lee el más reciente.)

### 4.6 Datos y metodología

```
┌ Datos y metodología ───────────────────────────────────────────────────┐
│ Fuentes (tabla: fuente · variable · granularidad · periodo · tipo · enlace) │
├───────────────────────────────┬────────────────────────────────────────┤
│ Cobertura por variable (barras)│ Flujo de procesamiento (diagrama)     │
├───────────────────────────────┴────────────────────────────────────────┤
│ Limitaciones · Estado de Kafka                                         │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Design system

Todo vive en **un solo módulo de tokens** (`ui/tokens.py`). De ahí se generan el CSS, la plantilla de Plotly y `.streamlit/config.toml`. Ningún componente define colores, espacios ni tamaños sueltos.

### 5.1 Dirección artística (v2)

**Concepto: «atlas editorial».** La interfaz se lee como un atlas o una revista de datos bien diseñada: mucho blanco, tipografía con carácter, cifras tratadas con cuidado y visualizaciones que son parte de la identidad. Los pasteles aparecen como **acentos y codificación de datos**, no como fondos de todo. Los paneles no son todos iguales: algunos elementos viven directamente sobre el lienzo (titulares, franja de indicadores, resumen) y solo lo que necesita delimitarse (mapa, tablas) lleva contenedor.

Reglas:
- La **marca** (lavanda, rosa, albaricoque, crema, salvia) y la **semántica de riesgo** son paletas independientes.
- Fondos de color solo con función: vista activa, aviso de datos simulados o reproducidos, fila seleccionada.
- Las variantes oscuras de cada pastel se usan para texto y estados (contraste ≥ 4,5:1).
- Nada de franjas laterales, *pills* decorativos, barras de progreso sin dato, iconos en recuadros de color, sombras ni radios grandes.

### 5.2 Color

**Neutros**

| Token | Valor | Uso | Contraste sobre blanco |
|---|---|---|---|
| `ink` | `#1F1A2B` | Texto principal, cifras | 16,9:1 |
| `ink.secondary` | `#4A4458` | Texto secundario | 9,3:1 |
| `ink.muted` | `#6B6578` | Notas, ejes, etiquetas | 5,6:1 |
| `canvas` | `#FFFFFF` | Lienzo principal | — |
| `canvas.sidebar` | `#F7F1EA` | Barra lateral (crema suavizada) | — |
| `line` | `#E8E2EA` | Bordes y separadores de 1 px | — |

**Marca** (derivada de la paleta de referencia)

| Token | Base | Variante para texto/estado | Uso |
|---|---|---|---|
| `lavender` | `#8E7DBE` | `#5B4A9B` (7,3:1) · fondo `#EFEBF7` | Color principal: vista activa, enlaces, foco, serie seleccionada |
| `rose` | `#D88C9A` | `#A8566A` (5,0:1) | Acento: provincia seleccionada, picos anotados |
| `apricot` | `#F2D0A9` | fondo `#FBEBD8` · texto `#7A4A12` | Aviso de datos simulados o reproducidos |
| `cream` | `#F1E3D3` | `#F7F1EA` | Superficie de la barra lateral |
| `sage` | `#99C1B9` | — | Precipitación (agua), recesiva |

**Riesgo** (semántica independiente; validada en modo «todas las parejas», porque en el mapa se comparan todas las provincias):

| Nivel | Relleno | Texto | Forma |
|---|---|---|---|
| Bajo | `#3BAA8C` (salvia intensificada) | `#1E6B57` | ● |
| Medio | `#E39D50` (albaricoque intensificado) | `#8F5A1A` | ◆ |
| Alto | `#A3305A` (rosa profundo) | `#A3305A` | ▲ |
| Sin dato | `#DAD5DF` + rayado | `#6B6578` | ○ |

Validador: CVD ΔE ≥ 8,3, visión normal ≥ 20,4 y orden de luminosidad bajo → alto (aprobado). Bajo y medio quedan por debajo de 3:1 frente al blanco, así que siempre van acompañados de forma o etiqueta.

**Regiones** (solo en el análisis, en orden fijo de apilado): costa `#D0798A`, sierra `#7B67C0`, insular `#D9A04E`, amazonía `#2E9C86` (aprobado).

**Incidencia** (secuencial de un tono, lavanda → ciruela): `#F3F0F9 → #D9D1EE → #B5A6DD → #8E7DBE → #66559F → #3F3170`. *Sin dato* = gris rayado; *cero* = blanco con borde.

### 5.2 b Tipografía

- **Instrument Serif** para el titular de cada vista y el número protagonista: es el toque editorial (como el streamgraph de la pág. 4). Es un token y se puede cambiar.
- **Geist** para la interfaz; **Geist Mono** para cifras en tablas, ejes y fechas (alineación tabular).
- Escala: 12 · 13 · 14 · 16 · 20 · 28 · 40 (serif). Pesos de Geist: 400, 500 y 600.
- Las etiquetas de sección van en Geist 11–12 px, mayúsculas pequeñas con espaciado de +0,06 em, en `ink.muted`.

### 5.3 Espaciado, radios, bordes y elevación

- Espaciado en múltiplos de 4: `4, 8, 12, 16, 24, 32, 48`. El *padding* de panel es 16 y el espacio entre paneles es 16.
- Radios: **8 px** en paneles y **6 px** en controles y celdas. Nada de 18 px.
- Bordes de 1 px con `border.default`. **Sin sombras**, salvo los menús desplegables (`0 4px 12px rgba(21,32,43,.08)`).
- Retícula de 12 columnas en escritorio (ancho máximo de 1440 px). Las proporciones de columna salen de la retícula (8/4, 6/6, 4/4/4).

### 5.4 Iconografía

- Streamlit trae **Material Symbols (Rounded)** de forma nativa en la navegación (`:material/map:`), así que es la biblioteca equivalente a Lucide más compatible. Todos los iconos van a 20 px en la barra lateral y 16 px en encabezados, con el mismo grosor.
- Si prefieres Lucide, se puede usar en los encabezados de panel (SVG en línea), pero la barra lateral nativa no lo admite. Recomiendo **una sola biblioteca: Material Symbols**.
- **Cero emojis.**

### 5.5 Componentes

| Componente | Descripción |
|---|---|
| `encabezado_vista` | Título, contexto temporal, sello de actualización y espacio para los filtros globales. |
| `aviso_fuente` | Aviso fijo en todas las vistas que distingue tres casos: **demo sintético**, **reproducción histórica por Kafka** (datos reales de 2025–2026 enviados como si llegaran hoy) y, si algún día existiera, **vigilancia en vivo**. Hoy solo existen los dos primeros. |
| `franja_kpi` | **Una** tarjeta dividida en celdas con separadores verticales. Cada celda tiene etiqueta, valor grande, unidad y una línea de contexto (cambio o referencia). Sin franjas ni barras decorativas. |
| `panel` | Contenedor blanco, borde de 1 px y radio de 8. Encabezado con ícono, título y acciones (descarga), y **pie opcional con nota de datos faltantes** (idea de *epishiny*). |
| `tabla` | `st.dataframe` con columnas alineadas, cifras en Geist Mono, nivel con forma + texto, ordenable, selección de fila → detalle y botón CSV. |
| `leyenda_riesgo` | Forma + color + etiqueta y, en el coroplético, los umbrales con unidad. |
| `nota_datos` | Texto en `text.muted` con ícono de información. |
| `estado_vacio` | Mensaje claro cuando aún no llegan alertas de Kafka. |

### 5.6 UX writing

| Antes | Después |
|---|---|
| Las temporadas, en montañas | Estacionalidad de los casos |
| El calendario del brote | Incidencia por semana epidemiológica |
| ¿A quién intervenir primero? | Provincias prioritarias |
| ¿Qué tan bien avisa el modelo? | Rendimiento del modelo predictivo |
| ¿Dónde está el riesgo? | Distribución geográfica del riesgo |
| Lluvia y dengue en Guayas | Precipitación e incidencia · Guayas |
| Prob. de brote | Probabilidad de riesgo alto (dengue) / Probabilidad de casos (leptospirosis) |
| Demo con datos SIMULADOS | Datos simulados: modo demo. Las cifras no provienen del modelo. |

Reglas de redacción: frases cortas en tono neutro; siempre se indica la unidad; «predicho» y «observado» se nombran explícitamente; y se usa coma decimal (formato del español de Ecuador).

### 5.7 Accesibilidad

- El texto cumple AA (≥ 4,5:1) y los números grandes cumplen ≥ 3:1.
- El riesgo nunca depende solo del color: lleva forma y etiqueta.
- El foco es visible en los controles (anillo teal de 2 px).
- Cada gráfico tiene una tabla equivalente o descarga CSV.

---

## 6. Visualizaciones: evaluación y decisiones

| Visualización | Propósito | Decisión |
|---|---|---|
| Mapa | Identificar provincias y su nivel | **Coroplético con límites INEC** como vista principal, con clic para seleccionar y tooltip (provincia, nivel, probabilidad, tasa predicha). El **mapa de puntos** queda como alternativa en Monitoreo territorial. Galápagos va en un recuadro aparte. |
| Línea de tiempo | Ver cómo cambia el riesgo | Mini barras con el n.º de provincias en riesgo alto por semana, bajo el mapa, con reproducción. |
| Streamgraph | Distribución temporal y regional de los casos | Se mantiene en Estacionalidad, con etiquetas internas y picos anotados. **Alternativa:** líneas por región en *small multiples* para comparar con precisión, porque en un streamgraph es difícil leer valores exactos. |
| Precipitación e incidencia | Relación temporal | Dos paneles con el **mismo eje X** y sin doble eje Y. Los huecos se ven como huecos. |
| Heatmap | Patrón por semana y provincia | Tres estados distintos (sin dato, cero e incidencia), tope en el p95 indicado en la leyenda y provincias agrupadas por región con separador. |
| Métricas | Confianza en el modelo | Modelo frente a persistencia, con **fortalezas y debilidades lado a lado** (recall alto, precisión moderada; la regresión no supera a la persistencia). |
| Anillo de niveles | — | **Se elimina:** repite la información de la franja KPI. |

Las leyendas, unidades, colores y tooltips siguen el glosario 3.3 en todas las vistas.

---

## 7. Límites de Streamlit y alternativas

| Necesidad | ¿Streamlit lo resuelve? | Cómo |
|---|---|---|
| Barra lateral con secciones, iconos y estado activo | Sí | `st.navigation` + `st.Page` (nativo desde 1.36), con secciones e iconos Material. |
| Logotipo | Sí | `st.logo` con un marcador neutro. |
| Estilos centralizados | En parte | `config.toml` (colores, fuente, radios) + una hoja CSS generada desde los tokens. **Riesgo:** el CSS depende de selectores internos (`data-testid`) que pueden cambiar entre versiones, así que fijamos `streamlit==1.68.0`. |
| Tabla profesional con selección | Sí | `st.dataframe` con `column_config` y `on_select`. **Límite:** no admite HTML dentro de las celdas; el nivel se muestra con forma + texto. |
| Clic en el mapa para seleccionar provincia | Sí, con matices | `st.plotly_chart(on_select="rerun")`. Lo verificaré con el coroplético; si no responde, uso marcadores invisibles en los centroides para capturar el clic. |
| Alturas iguales entre columnas | En parte | `st.container(height=…)` con alturas fijas por fila de la retícula. |
| Animación del mapa | Sí | Cuadros (*frames*) de Plotly. |
| Microinteracciones finas (hover de filas, transiciones) | Limitado | Cada interacción vuelve a ejecutar el script; se aceptan transiciones simples. |

**Alternativas evaluadas (no migro sin tu aprobación):**
1. **Seguir en Streamlit (recomendado):** cubre el 90 % de la propuesta, reutiliza todo el código y es lo más seguro para entregar y grabar el video a tiempo.
2. **Dash (Plotly):** más control del layout (CSS grid real) con los mismos gráficos. Habría que reescribir la capa de interfaz y la lógica de estado: aproximadamente 1 o 2 días.
3. **React + FastAPI:** control total del diseño, pero requiere una API sobre Kafka y HDFS, más infraestructura en Docker y más puntos de falla para la demo: aproximadamente 3 o 4 días.

---

## 8. Archivos a crear o modificar

```
dashboard/
├── inicio.py                  NUEVO  punto de entrada: shell, st.navigation, filtros globales
├── vistas/
│   ├── general.py             NUEVO
│   ├── territorial.py         NUEVO
│   ├── analisis.py            NUEVO
│   ├── modelo.py              NUEVO
│   └── datos.py               NUEVO
├── ui/
│   ├── tokens.py              NUEVO  único lugar con colores, tipografía, espacios
│   ├── tema.py                NUEVO  genera CSS y plantilla Plotly desde los tokens
│   ├── componentes.py         NUEVO  encabezado, franja KPI, panel, tabla, leyendas, notas
│   ├── graficos.py            REFACTOR  reutiliza mapa, streamgraph, series, heatmap
│   └── estilo.py              SE ELIMINA (lo reemplazan tokens + tema)
├── datos.py                   NUEVO  carga cacheada: histórico, alertas, métricas, manifiesto
├── .streamlit/config.toml     MODIFICAR  tema desde tokens
├── Dockerfile                 MODIFICAR (1 línea)  CMD → inicio.py (con acuerdo de Diego)
├── fuentes.py                 SE CONSERVA
├── provincias.py              SE CONSERVA
├── app.py                     SE CONSERVA (versión de Diego, como referencia)
└── tablero.py                 SE RETIRA cuando la nueva versión esté aprobada
```
**No se tocan:** `spark/`, `ingestion/`, `docker-compose.yml` (salvo que haga falta montar `reports/modelos`), los datos ni los modelos.

---

## 9. Plan de implementación (modular)

1. **Shell y navegación:** tokens, tema, barra lateral, encabezado, banda de modo simulado y vistas vacías. → Capturas y tu revisión.
2. **Vista general:** franja KPI, coroplético, tabla de provincias prioritarias, resumen y feed. → Capturas y tu revisión.
3. Monitoreo territorial. 4. Análisis epidemiológico. 5. Modelo predictivo. 6. Datos y metodología.
7. **Verificación visual** en el navegador (1440 × 900 y 1280 × 800): composición, alineación, jerarquía, contraste, consistencia y espacios vacíos.

**Capturas útiles para el informe y el video:** la vista general con la fuente Kafka (sello «Reproducción histórica vía Kafka»), el mapa con una provincia seleccionada, la vista del modelo con la comparación frente a la persistencia y la vista de datos con real, derivado y simulado.

---

## 10. Decisiones de la v2 (13-dic-2026)

1. **Identidad propia, no institucional:** se aplica la sección 5.1 (atlas editorial) y la OMS queda como referencia funcional.
2. **Consistencia ≠ uniformidad:** hay tres niveles de contenedor. Algunos elementos van sin contenedor sobre el lienzo (titular, franja de indicadores, resumen); otros llevan contenedor con borde fino (mapa, tablas); y uno solo lleva superficie tintada (el aviso de fuente). Las proporciones varían por vista.
3. **Reproducción histórica frente a en vivo:** la interfaz nunca dice «en vivo». Dice «Reproducción histórica vía Kafka» y muestra la semana epidemiológica de los datos y la hora en que llegó cada alerta.
4. **Verificaciones técnicas pendientes durante la implementación:** clic en el mapa (`on_select`), sincronización de filtros entre vistas (`st.session_state`) y comportamiento a 1280 y 1440 px.
5. **Convivencia de versiones:** `app.py` (Diego) y `tablero.py` se conservan hasta aprobar la nueva implementación. La nueva app entra por `inicio.py`.
6. **Sin datos nuevos:** cada indicador sale de `alertas-riesgo`, `provincia_semana.csv`, el manifiesto o las métricas existentes.
