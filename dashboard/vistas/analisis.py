"""Análisis epidemiológico: ¿qué dicen los datos OBSERVADOS (gacetas MSP + CHIRPS)? No usa predicciones,
por eso aquí no hay selector de semana de alerta ni aviso de la fuente de alertas."""
import streamlit as st

import carga
from provincias import PROVINCIAS
from ui import componentes as C
from ui import filtros as F
from ui import tema
from ui import tokens as T
from ui import viz

ctx = st.session_state["ctx"]
h = ctx["historico"]
CFG = {**tema.CONFIG_PLOTLY, "displayModeBar": False}

if h is None:
    C.cabecera("chart-spline", "Monitoreo", "Historial epidemiológico", "Casos y lluvia observados.")
    C.html('<div class="vacio-bloque"><div class="vacio-titulo">Falta la tabla histórica</div>'
           '<p>Esta vista lee <span class="mono">data/processed/modelado/provincia_semana.csv</span> '
           '(variable HISTORICO_PATH). Genérala con <span class="mono">ingestion/build_modeling_table.py</span>.</p></div>')
    st.stop()

anios = sorted(h.anio_epi.unique().tolist())
cab = st.container()
with C.barra_filtros("analisis", "solo datos observados; no usa predicciones"):
    f1, f2, fs, f3, f4 = st.columns([4, 4, 0.4, 3, 4], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    periodo = F.periodo(f2, anios)
    C.separador_filtros(fs)
    region = F.region(f3)
    en_region = F.provincias_de(region)
    defecto = "09" if "09" in en_region else en_region[0]
    cod = F.provincia(f4, en_region, defecto)
DENGUE = enfermedad == "dengue"
with cab:
    C.cabecera("chart-spline", "Monitoreo", "Historial epidemiológico",
               f"Qué muestran las gacetas del MSP y la lluvia de CHIRPS entre {periodo[0]} y {periodo[1]}"
               f"{'' if region == 'todas' else ' en la ' + T.REGION_NOMBRE[region]}. Análisis descriptivo de datos observados.")

# «Casos y lluvia» va primero: es el gráfico que pide el enunciado (casos vs precipitación por provincia).
t2, t1, t3 = st.tabs([":material/stacked_line_chart: Casos y lluvia", ":material/area_chart: Estacionalidad",
                     ":material/calendar_month: Calendario semanal"])

with t1:
    with C.tarjeta("an_est"):
        c1, c2 = st.columns([8, 4], vertical_alignment="bottom")
        with c1:
            marca = C.origen("estimado", "tasa × población INEC") if DENGUE else C.origen("observado", "gacetas MSP")
            C.seccion(f"Casos por mes y región, {periodo[0]}–{periodo[1]}",
                      ("Todas las regiones" if region == "todas" else f"Región {T.REGION_NOMBRE.get(region, region)}")
                      + " · no usa el filtro de provincia · cifra sobre cada pico: máximo mensual del año", marca)
        forma = c2.segmented_control("Forma", ["Corriente", "Líneas con escala"], default="Corriente", key="an_forma",
                                     label_visibility="collapsed") or "Corriente"
        fig = (viz.streamgraph(h, enfermedad, periodo, region) if forma == "Corriente"
               else viz.lineas_region(h, enfermedad, periodo, region, alto=520))
        st.plotly_chart(fig, width="stretch", config=CFG, key="an_stream")
        if forma == "Corriente":
            C.leyenda([C.item_leyenda(T.REGION[r], T.REGION_NOMBRE[r], opacidad=1 if region in ("todas", r) else .3)
                       for r in T.ORDEN_REGIONES], "Grosor de banda = casos en el mes")
        with st.expander("Cómo leer y cómo se calcula", icon=":material/info:"):
            C.html('<div class="texto"><p>En la corriente, el grosor de cada banda es el número de casos de la región en el '
                   'mes y el eje vertical no tiene cero porque la forma es simétrica. Para leer valores exactos usa «Líneas con '
                   'escala».</p><p>'
                   + ("Casos estimados = tasa semanal × población INEC / 100 000 (desde 2025-SE21 la tasa es la publicada por el MSP). "
                      if DENGUE else "Casos semanales sumados por mes. ")
                   + 'Un mes con dato en menos de la mitad de sus semanas queda fuera (no se cuenta como cero). Los casos son por '
                   '<b>semana de reporte</b>, no de inicio de síntomas.</p></div>')
        if not DENGUE:
            C.nota("La definición de caso cambia en 2023 (de «confirmados» a A270–A279): los valores no son comparables "
                   "a ambos lados de la línea punteada.")

with t2:
    with C.tarjeta("an_lluvia"):
        C.seccion(f"{PROVINCIAS[cod][0]}: precipitación e incidencia, {periodo[0]}–{periodo[1]}",
                  "Arriba: lluvia semanal (mm, CHIRPS). Abajo: " + ("tasa de dengue por 100 000 hab." if DENGUE
                  else "casos de leptospirosis por semana") + " (MSP).", C.origen("observado", "MSP · CHIRPS"))
        st.plotly_chart(viz.lluvia_incidencia(h, cod, enfermedad, periodo), width="stretch", config=CFG, key="an_lluvia")
        C.nota("Que la lluvia y los casos suban juntos indica asociación temporal, no causalidad. Los cortes en la línea son "
               "semanas sin dato. Cambia la provincia y el periodo en los filtros de arriba.")

with t3:
    with C.tarjeta("an_cal"):
        anios_p = [x for x in anios if periodo[0] <= x <= periodo[1]][::-1]
        c1, _ = st.columns([3, 9])
        if st.session_state.get("an_anio") not in anios_p:
            st.session_state["an_anio"] = anios_p[0]
        anio = c1.selectbox("Año", anios_p, key="an_anio")
        fig, tope = viz.calendario(h, anio, enfermedad, None if region == "todas" else en_region)
        unidad = "por 100 000 hab." if DENGUE else "casos"
        C.seccion(f"Incidencia semanal por provincia, {anio} ({unidad})",
                  "Todas las provincias" if region == "todas" else f"Región {T.REGION_NOMBRE.get(region, region)}",
                  C.origen("observado", "gacetas MSP"))
        C.leyenda([C.item_leyenda("#FFFFFF", "Sin dato", borde=T.CONTORNO),
                   C.item_leyenda(viz.CERO, "Cero"),
                   C.item_leyenda(T.SECUENCIAL[3], f"Incidencia ({unidad})")],
                  f'El color se satura en el p95 del año{": " + carga.num(tope) if tope else ""}')
        st.plotly_chart(fig, width="stretch", config=CFG, key="an_cal")
        C.nota("«Sin dato» significa que la gaceta de esa semana no se publicó, no se pudo leer o no traía la provincia; "
               "no equivale a cero casos.")
