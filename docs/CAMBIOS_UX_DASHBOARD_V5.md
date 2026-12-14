# Cambios de comprensión y UX del dashboard (v5, 14-dic-2026)

Base: rama `dashboard-mejoras` en d6907e0 (paleta celeste de Pau). No hay rediseño estético: solo cambian textos,
navegación y contenido. Auditoría de requisitos: `docs/AUDITORIA_REQUISITOS_2026-12-14.md`. Modelo:
`docs/CANAL_ENDEMICO_RESULTADOS.md`.

## Qué cambió

| Pedido | Cambio | Archivos |
|---|---|---|
| Propósito de Vigía | Bloque «Vigía es un sistema de alerta temprana…» en Panorama: qué vigila, qué anticipa, con qué datos, para qué sirve; glosario brote / alerta / riesgo. Aviso de reproducción histórica sin cambios. | `ui/componentes.py` (`proposito`), `vistas/general.py` |
| Fechas legibles | El selector muestra «28 sep – 4 oct 2025 · SE40»; el pronóstico, «12 oct – 1 nov 2025 · SE42–SE44». Usa las fechas de la tabla integrada (calendario MSP, año del miércoles), no ISO. | `carga.py` (`semana_legible`, `horizonte`, `semana_corta`), `ui/filtros.py` |
| Vista conjunta | Sección «Dengue y leptospirosis a la vez»: provincias con alto en ambas, solo en una, y tabla de niveles lado a lado. Sin sumar ni promediar probabilidades. | `vistas/general.py` |
| KPI | «Provincias donde aumentó el riesgo» (subieron de nivel), «Lluvia registrada esta semana» (frente a la misma semana 2020–2024). Leyenda de los puntos («cada punto es una provincia…») y pie de las mini-series con su fecha final. Lepto con 3 niveles. | `vistas/general.py` |
| Prioridad en dengue (decisión de Pau) | Se prioriza por puesto en el ranking (5 primeras); niveles visibles con nota de limitación. | `vistas/general.py`, `vistas/modelo.py` |
| Hallazgos | Sin pills: «A, B, C y N más» + botón «Ver las N provincias». Titulares con el hallazgo; empates detectados en la mayor probabilidad; cada tarjeta dice semana de emisión y periodo del pronóstico. Hora de Kafka marcada como hora de recepción. | `vistas/general.py`, `ui/componentes.py` |
| Perfil de provincia | «Volver al Panorama» (conserva filtros). Ficha con semana, periodo, probabilidad, nivel de la otra enfermedad y definición de brote. Pestañas: Resumen (condiciones analizadas en la semana de emisión, comparadas con 2020–2024, con mini-series), Pronóstico de riesgo (solo pronósticos emitidos hasta esa semana; lo observado después va aparte y rotulado «retrospectivo»), Historial de casos, Condiciones ambientales (casos vs lluvia + S1, temperatura y humedad, con rango de años y la semana consultada marcada). | `vistas/territorial.py`, `ui/viz.py` |
| Contexto post-inundación | Capas de mapa «Lluvia» y «Agua (S1)» por provincia (sin geometría inventada). | `vistas/territorial.py` |
| Casos vs lluvia | Primera pestaña de Historial epidemiológico y pestaña del perfil provincial. | `vistas/analisis.py` |
| Sidebar compacta | Variante real: icono de streaming con punto de estado y texto corto; detalle en tooltip; sin desbordes. | `ui/componentes.py`, `ui/tema.py` |
| Pronóstico de riesgo | Lee `metricas_canal_endemico*.json` (antes tomaba el último por orden alfabético, que era v4). Algoritmo desde `algoritmo_elegido`; umbrales medio (F2) y alto (F1); F1 en las métricas; tabla RF vs GBT vs persistencia; ranking por probabilidad de brote. Si el archivo es de una versión anterior, la vista lo dice en lugar de mostrar cifras viejas. | `carga.py`, `vistas/modelo.py`, `ui/viz.py` |
| Pruebas de interfaz | `VIGIA_DEMO=1` activa la demo sintética (solo pruebas; por defecto sigue Kafka). La demo de lepto ahora tiene 3 niveles. | `inicio.py`, `fuentes.py` |

## Evaluación de comprensión (persona que no conoce Vigía)

| Pregunta | Dónde se responde |
|---|---|
| ¿Para qué sirve? | Bloque de propósito en Panorama. |
| ¿Qué enfermedad consulto? | Selector de enfermedad; títulos «Riesgo de brote de dengue…», etiquetas de hallazgos. |
| ¿Qué fechas analizo? | «Semana consultada: 28 sep – 4 oct 2025 · SE40» en el bloque de propósito, el selector y la ficha. |
| ¿Qué periodo anticipa? | «Pronóstico para 12 oct – 1 nov 2025» en filtros, mapa, ficha y hallazgos. |
| ¿Observado o predicho? | Etiquetas de origen en cada tarjeta (Observado / Predicho / Sintético); capas del mapa separadas. |
| ¿Qué evento significa la probabilidad? | Glosario del propósito y nota de la ficha: superar el canal endémico en las semanas 2 a 4. |
| ¿Alerta frente a brote? | Glosario del propósito. |
| ¿Qué provincias priorizar y por qué? | Ranking por probabilidad; en dengue, las 5 primeras (nota de limitación). |
| ¿Qué condiciones se analizaron? | Pestaña Resumen del perfil provincial. |
| ¿Qué tan confiable es? | Pronóstico de riesgo › Confiabilidad (recall, precisión, F1, AUC, comparación con persistencia y algoritmos). |
| ¿Cómo exploro una provincia y vuelvo? | «Explorar provincia» en Panorama → «Volver al Panorama» (filtros conservados en la sesión). |

## Limitaciones
- En dengue los niveles discriminan poco (99,6 % «alto» en la prueba); el ranking es el criterio de prioridad.
- El rango temporal del historial se elige por años, no por fechas exactas.
- «Condiciones analizadas» muestra las entradas del modelo; no hay explicabilidad individual (SHAP). La importancia de variables es global.
- Temperatura y humedad provienen de un punto por provincia (ERA5/Open-Meteo); Sentinel-1 no tiene dic-2021–feb-2022.
- El `Dockerfile` del dashboard sigue arrancando `app.py` (Diego); acordar con él si pasa a `inicio.py`.
- Capturas tomadas con la demo sintética; con Kafka las cifras serán las del modelo.
