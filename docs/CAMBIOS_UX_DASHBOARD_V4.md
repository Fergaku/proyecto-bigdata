# Dashboard v4 — acabado de producto (14-dic-2026)

Iteración sobre v3 (no se empezó de cero). Lógica, datos, modelos y pipeline sin cambios; solo interfaz.
Referencias: Apple Human Interface Guidelines (layout, sidebars, buttons, typography), Carbon (espaciado de 4 px),
NN/g (heurística 2: lenguaje de la persona; revelación progresiva). Schaman Analytics: pendiente de recibir capturas.

## Sistema
- **Tokens** (`ui/tokens.py`): base neutra (fondo #F5F5F7, superficie blanca, texto #1D1D1F, borde #E5E5EA). La paleta de
  marca queda para datos y detalles; controles neutros; paleta de riesgo semántica sin cambios. Una sola familia: Geist
  (con -apple-system de respaldo); se elimina la serif. Escala de espacio 4/8/12/16/24/32/48, radios 8/12, sombra mínima.
- **Botones** (`ui/tema.py`): primario (tinta, p. ej. «Explorar provincia →»), secundario (blanco con borde, «Exportar
  CSV»), terciario (texto subrayado) e icono (36 × 36, clave `ico_*`); estados hover, pulsado, foco visible y desactivado.
- **Pestañas** distintas de los filtros: texto + subrayado de tinta. Filtros: segmentados tipo macOS y selects de 38 px.
- **Tarjetas** `C.tarjeta(clave, variante)`; en una fila, todas con la misma altura; ≤ 1200 px se apilan.

## Estructura de página
Encabezado (migas · título · qué responde · acción) → barra «Filtros de análisis» en tarjeta propia, con
«Restablecer filtros» y separador entre filtros principales y de territorio → contenido en tarjetas.

## Barra lateral propia
`st.navigation(position="hidden")` + `st.page_link`. Marca, grupos Monitoreo / Recursos, iconos Lucide, estado activo
blanco. Botón para plegarla: solo iconos con descripción emergente. La fuente de las alertas, en tarjeta abajo.

## Nombres orientados a la tarea
Vista general → **Panorama nacional** · Monitoreo territorial → **Explorar por provincia** · Análisis epidemiológico →
**Historial epidemiológico** · Modelo predictivo → **Pronóstico de riesgo** · Datos y metodología → **Fuentes y metodología**.
El horizonte t+2 a t+4 se muestra como semanas reales (p. ej. «SE42 a SE44 de 2025», `carga.horizonte`).

## Vistas
- **Panorama nacional**: 4 KPI (riesgo alto, medio, pronóstico en aumento, precipitación) con puntos de 24 provincias y
  sparklines reales; mapa + ranking de lectura (no hoja de cálculo); panel «Esta semana en Ecuador»: alerta destacada,
  pronóstico territorial, cambios de nivel, distribución regional y, solo con Kafka, últimas alertas. Reglas fijas,
  sin causalidad; en demo cada tarjeta dice «niveles sintéticos».
- **Pronóstico de riesgo** en tres pestañas: (1) por provincia: anillo de probabilidad, tasa predicha acumulada,
  prioridad nacional N de 24, «¿Qué significa cada nivel?» con las reglas reales de `spark/streaming_alertas.py` y
  comparación de las 24 provincias; (2) Confiabilidad: definición de «evento» por enfermedad y rejillas 10 × 10;
  (3) Detalles técnicos: periodos de ajuste/validación/prueba, persistencia, importancias, regresión y limitaciones.
- Explorar por provincia, Historial y Fuentes: mismos contenidos, ahora en tarjetas con el nuevo espaciado.

## Evidencias
Capturas en `/mnt/project-files/dashboard/capturas_v4/` (1440 y 1024 px, demo y Kafka sin broker, barra plegada).
