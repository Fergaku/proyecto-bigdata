"""Dashboard de alerta temprana de brotes (dengue y leptospirosis) por provincia.

Fuente principal: topico Kafka `alertas-riesgo`. Hay un modo demo con datos simulados.
"""
import json
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import fuentes
from provincias import PROVINCIAS

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "alertas-riesgo")
FUENTE_DEFECTO = os.getenv("DASHBOARD_FUENTE", "demo").lower()
GEOJSON_PATH = Path(os.getenv("GEOJSON_PATH", "data/geo/ecuador_provincias.geojson"))
MAP_STYLE = os.getenv("MAP_STYLE", "carto-positron")
REFRESCO_SEG = int(os.getenv("REFRESCO_SEG", "3"))
# Tabla historica provincia x semana (datos observados: gacetas MSP, CHIRPS). En Docker se monta
# en /app/historico; en local se busca en el repositorio.
HISTORICO_PATH = Path(os.getenv("HISTORICO_PATH", Path(__file__).resolve().parents[1]
                                / "data/processed/modelado/provincia_semana.csv"))
INICIO_A27 = "2023-01-01"  # desde 2023 la gaceta de lepto reporta A270-A279 (antes: confirmados)

NIVELES = ["bajo", "medio", "alto", "sin datos"]
ORDEN_NIVEL = {"bajo": 0, "medio": 1, "alto": 2}
NIVEL_DE_ORDEN = {v: k for k, v in ORDEN_NIVEL.items()}
COLORES = {"bajo": "#2e9e5b", "medio": "#f0a500", "alto": "#d62d20", "sin datos": "#b0b0b0"}
ICONOS = {"bajo": "🟢", "medio": "🟠", "alto": "🔴", "sin datos": "⚪"}
FUENTE_KAFKA, FUENTE_DEMO = "Kafka (alertas-riesgo)", "Demo simulada"

st.set_page_config(page_title="Alerta temprana de brotes", page_icon="🦟", layout="wide")


# ----------------------------------------------------------------- datos
@st.cache_resource
def consumidor():
    return fuentes.AlertasKafka(KAFKA_BOOTSTRAP, KAFKA_TOPIC)


@st.cache_data
def datos_demo():
    return fuentes.generar_demo()


@st.cache_data
def cargar_geojson(ruta, mtime):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def cargar_historico(ruta, mtime):
    cols = ["codigo_provincia", "anio_epi", "semana_epi", "fecha_inicio", "dengue_tasa_semana",
            "lepto_casos_semana", "lepto_definicion", "lluvia_mm"]
    h = pd.read_csv(ruta, usecols=cols, dtype={"codigo_provincia": str}, parse_dates=["fecha_inicio"])
    h["codigo_provincia"] = h.codigo_provincia.str.zfill(2)
    return h.sort_values(["codigo_provincia", "fecha_inicio"])


def historico():
    if not HISTORICO_PATH.exists():
        return None
    return cargar_historico(str(HISTORICO_PATH), HISTORICO_PATH.stat().st_mtime)


def obtener(fuente):
    return consumidor().dataframe() if fuente == FUENTE_KAFKA else datos_demo()


def etiqueta(key):
    return f"{key // 100}-SE{key % 100:02d}"


def resumen_semana(df, key):
    """Una fila por provincia (las 24). El nivel es el mas alto entre las enfermedades filtradas
    (el nivel lo define el modelo en Spark; solo se recalcula si el mensaje no lo trae)."""
    d = df[df.semana_key == key].copy()
    d["nivel_ord"] = d.nivel_riesgo.map(ORDEN_NIVEL)
    cat = pd.DataFrame({"provincia_cod": list(PROVINCIAS)})
    if d.empty:
        agg = pd.DataFrame(columns=["provincia_cod", "prob_brote", "nivel_ord", "casos", "lluvia_mm", "tasa_100k"])
    else:
        agg = d.groupby("provincia_cod", as_index=False).agg(
            prob_brote=("prob_brote", "max"), nivel_ord=("nivel_ord", "max"),
            casos=("casos", lambda x: x.sum(min_count=1)), lluvia_mm=("lluvia_mm", "mean"),
            tasa_100k=("tasa_100k", "max"))
    res = cat.merge(agg, on="provincia_cod", how="left")
    res["provincia"] = res.provincia_cod.map(lambda c: PROVINCIAS[c][0])
    res["lat"] = res.provincia_cod.map(lambda c: PROVINCIAS[c][1])
    res["lon"] = res.provincia_cod.map(lambda c: PROVINCIAS[c][2])
    res["nivel"] = res.nivel_ord.map(NIVEL_DE_ORDEN).fillna("sin datos")
    for enf in ("dengue", "leptospirosis"):
        p = d[d.enfermedad == enf].set_index("provincia_cod").prob_brote
        res[f"prob_{enf}"] = res.provincia_cod.map(p)
    return res


def ordenar_ranking(res, enf_sel):
    """Dengue: por tasa predicha (como el ranking del modelo); leptospirosis: por probabilidad;
    ambas: por nivel y luego probabilidad."""
    r = res.copy()
    r["nivel_ord"] = r.nivel_ord.fillna(-1)
    if enf_sel == "Dengue" and r.tasa_100k.notna().any():
        claves = ["tasa_100k", "prob_brote"]
    elif enf_sel == "Ambas":
        claves = ["nivel_ord", "prob_brote"]
    else:
        claves = ["prob_brote"]
    return r.sort_values(claves, ascending=False, na_position="last").reset_index(drop=True)


# ----------------------------------------------------------------- vistas
def vista_mapa(res):
    res = res.copy()
    res["prob_txt"] = res.prob_brote.map(lambda p: "s/d" if pd.isna(p) else f"{p:.0%}")
    res["casos_txt"] = res.casos.map(lambda c: "s/d" if pd.isna(c) else f"{int(c)}")
    res["tasa_txt"] = res.tasa_100k.map(lambda t: "s/d" if pd.isna(t) else f"{t:.1f}")
    hover = {"provincia": True, "nivel": True, "prob_txt": True, "tasa_txt": True, "casos_txt": True,
             "provincia_cod": False, "lat": False, "lon": False}
    orden = {"nivel": NIVELES}
    if GEOJSON_PATH.exists():
        gj = cargar_geojson(str(GEOJSON_PATH), GEOJSON_PATH.stat().st_mtime)
        fig = px.choropleth_map(
            res, geojson=gj, locations="provincia_cod", featureidkey="properties.codigo",
            color="nivel", color_discrete_map=COLORES, category_orders=orden,
            hover_name="provincia", hover_data=hover, map_style=MAP_STYLE,
            center={"lat": -1.7, "lon": -78.6}, zoom=5.2, opacity=0.8)
        st.caption("Límites provinciales: INEC DPA 2020 (simplificados solo para dibujar). "
                   "Galápagos queda fuera del encuadre inicial: aleja el mapa o consulta el ranking.")
    else:
        res["tamano"] = 12 + res.prob_brote.fillna(0) * 28
        fig = px.scatter_map(
            res, lat="lat", lon="lon", color="nivel", size="tamano", size_max=30,
            color_discrete_map=COLORES, category_orders=orden, hover_name="provincia",
            hover_data=hover, map_style=MAP_STYLE, center={"lat": -1.7, "lon": -78.6}, zoom=5.2)
        st.caption("Mapa de respaldo con centroides: falta `data/geo/ecuador_provincias.geojson` "
                   "(ver README para generarlo desde el shapefile de HDX).")
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=560, legend_title_text="Riesgo")
    st.plotly_chart(fig, width="stretch")


def vista_evolucion(df, cod, enf_sel):
    d = df[df.provincia_cod == cod].sort_values("semana_key")
    if d.empty:
        st.info("Sin datos para esta provincia.")
        return
    hay_casos, hay_lluvia = bool(d.casos.notna().any()), bool(d.lluvia_mm.notna().any())
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if hay_lluvia:
        llu = d.groupby("semana_key", as_index=False).lluvia_mm.mean().dropna()
        fig.add_trace(go.Bar(x=llu.semana_key.map(etiqueta), y=llu.lluvia_mm, name="Lluvia semanal (mm)",
                             marker_color="#7fb3e6", opacity=0.55), secondary_y=True)
    colores_enf = {"dengue": "#8e24aa", "leptospirosis": "#ef6c00"}
    campo, titulo = ("casos", "Casos por semana") if hay_casos else ("prob_brote", "Probabilidad de brote")
    for enf, g in d.groupby("enfermedad"):
        g = g.dropna(subset=[campo])
        fig.add_trace(go.Scatter(x=g.semana_key.map(etiqueta), y=g[campo], mode="lines+markers",
                                 name=f"{'Casos' if hay_casos else 'Prob.'} de {enf}",
                                 line=dict(color=colores_enf.get(enf), width=2.5), marker=dict(size=4)),
                      secondary_y=False)
    fig.update_yaxes(title_text=titulo, secondary_y=False)
    fig.update_yaxes(title_text="Lluvia (mm)", secondary_y=True, showgrid=False, visible=hay_lluvia)
    fig.update_xaxes(title_text="Semana epidemiológica", tickangle=-45, nticks=24)
    fig.update_layout(height=520, hovermode="x unified", margin=dict(l=0, r=0, t=30, b=0),
                      legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig, width="stretch")
    if not (hay_casos and hay_lluvia):
        st.info("Las alertas recibidas no incluyen "
                + ("casos ni lluvia" if not hay_casos and not hay_lluvia else "casos" if not hay_casos else "lluvia")
                + " (campos `casos_dengue`, `casos_lepto` y `lluvia_mm`, ver README). "
                + ("Se muestra la probabilidad de brote en el tiempo." if not hay_casos else ""))
    else:
        st.caption("Los brotes suelen aparecer entre 2 y 6 semanas después de las lluvias intensas: "
                   "observa el desfase entre las barras (lluvia) y las líneas (casos).")


def vista_historico(h, cod, enf_sel):
    """Datos OBSERVADOS: tasa semanal de dengue (por 100 mil) y casos semanales de leptospirosis
    (gacetas MSP, semana de reporte) frente a la lluvia semanal CHIRPS. Las semanas sin dato
    quedan como huecos: no se rellenan con cero."""
    d = h[h.codigo_provincia == cod]
    enfs = {"Dengue": ["dengue"], "Leptospirosis": ["leptospirosis"], "Ambas": ["dengue", "leptospirosis"]}[enf_sel]
    serie = {"dengue": ("dengue_tasa_semana", "Dengue: tasa semanal (x100 mil)", "#8e24aa"),
             "leptospirosis": ("lepto_casos_semana", "Leptospirosis: casos semanales", "#ef6c00")}
    anios = sorted(d.anio_epi.unique())
    desde, hasta = st.select_slider("Años", options=anios, value=(anios[0], anios[-1]), key="rango_hist")
    d = d[d.anio_epi.between(desde, hasta)]
    fig = make_subplots(rows=len(enfs), cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        specs=[[{"secondary_y": True}]] * len(enfs), subplot_titles=[serie[e][1] for e in enfs])
    for i, enf in enumerate(enfs, start=1):
        col, nombre, color = serie[enf]
        fig.add_trace(go.Bar(x=d.fecha_inicio, y=d.lluvia_mm, name="Lluvia semanal CHIRPS (mm)",
                             marker_color="#7fb3e6", opacity=0.5, showlegend=i == 1), row=i, col=1, secondary_y=True)
        fig.add_trace(go.Scatter(x=d.fecha_inicio, y=d[col], name=nombre, mode="lines+markers", connectgaps=False,
                                 line=dict(color=color, width=2), marker=dict(size=3)), row=i, col=1, secondary_y=False)
        fig.update_yaxes(title_text="Tasa x100 mil" if enf == "dengue" else "Casos", row=i, col=1, secondary_y=False, rangemode="tozero")
        fig.update_yaxes(title_text="Lluvia (mm)", row=i, col=1, secondary_y=True, showgrid=False, rangemode="tozero")
        if enf == "leptospirosis" and str(desde) <= INICIO_A27[:4] <= str(hasta):
            fig.add_vline(x=pd.Timestamp(INICIO_A27).timestamp() * 1000, line_dash="dot", line_color="gray",
                          row=i, col=1, annotation_text="cambio de definición", annotation_position="top left")
    fig.update_layout(height=320 * len(enfs) + 80, hovermode="x unified", margin=dict(l=60, r=60, t=70, b=40),
                      legend=dict(orientation="h", y=1.12), bargap=0)
    st.plotly_chart(fig, width="stretch")
    st.caption("Datos observados, no predicciones. Dengue: tasa semanal por 100 mil habitantes (casos MSP / población "
               "INEC hasta 2025-SE20; tasa publicada por el MSP desde 2025-SE21). Leptospirosis: casos por semana de "
               "reporte; hasta 2022 la gaceta informa confirmados y desde 2023 los códigos A270-A279, por lo que los "
               "niveles no son comparables entre ambos periodos. Huecos = semanas sin gaceta o con datos que cubren "
               "varias semanas. Lluvia: CHIRPS acumulada en la semana epidemiológica.")


def vista_ranking(res, enf_sel):
    r = ordenar_ranking(res, enf_sel)
    r.insert(0, "prioridad", range(1, len(r) + 1))
    r["riesgo"] = r.nivel.map(lambda n: f"{ICONOS[n]} {n}")
    columnas = ["prioridad", "provincia", "riesgo", "prob_brote"]
    if enf_sel != "Leptospirosis" and r.tasa_100k.notna().any():
        columnas.append("tasa_100k")
    columnas += ["casos", "lluvia_mm"]
    if enf_sel == "Ambas":
        columnas += ["prob_dengue", "prob_leptospirosis"]
    config = {
        "prioridad": st.column_config.NumberColumn("Prioridad", width="small"),
        "provincia": "Provincia",
        "riesgo": "Riesgo",
        "prob_brote": st.column_config.ProgressColumn("Prob. de brote", min_value=0, max_value=1, format="%.2f"),
        "tasa_100k": st.column_config.NumberColumn("Tasa predicha (x100 mil)", format="%.1f"),
        "casos": st.column_config.NumberColumn("Casos (semana)", format="%d"),
        "lluvia_mm": st.column_config.NumberColumn("Lluvia (mm)", format="%.1f"),
        "prob_dengue": st.column_config.NumberColumn("Prob. dengue", format="%.2f"),
        "prob_leptospirosis": st.column_config.NumberColumn("Prob. leptospirosis", format="%.2f"),
    }
    izq, der = st.columns([3, 2])
    with izq:
        st.dataframe(r[columnas], hide_index=True, column_config=config, height=640, width="stretch")
        st.download_button("Descargar ranking (CSV)", r[columnas].to_csv(index=False).encode("utf-8"),
                           file_name="ranking_provincias.csv", mime="text/csv")
    with der:
        top = r.dropna(subset=["prob_brote"]).head(10).iloc[::-1]
        fig = px.bar(top, x="prob_brote", y="provincia", color="nivel", orientation="h",
                     color_discrete_map=COLORES, category_orders={"nivel": NIVELES})
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=30, b=0), title="Top 10 a intervenir",
                          xaxis_title="Probabilidad de brote", yaxis_title=None, xaxis_range=[0, 1],
                          showlegend=False)
        st.plotly_chart(fig, width="stretch")
        criterio = {"Dengue": "tasa predicha de dengue", "Leptospirosis": "probabilidad de leptospirosis",
                    "Ambas": "nivel de riesgo y probabilidad"}[enf_sel]
        st.caption(f"Orden de prioridad: {criterio}. El nivel (bajo, medio, alto) lo define el modelo de Spark.")


# ----------------------------------------------------------------- panel
def panel(fuente, enf_sel, sem_sel, prov_cod):
    df = obtener(fuente)
    if fuente == FUENTE_KAFKA:
        c = consumidor()
        if c.error and df.empty:
            st.error(f"No se pudo leer Kafka ({KAFKA_BOOTSTRAP}): {c.error}")
            return
    if df.empty:
        st.info(f"Esperando alertas en el tópico `{KAFKA_TOPIC}`… (el dashboard se actualiza solo).")
        return
    if enf_sel != "Ambas":
        df = df[df.enfermedad == enf_sel.lower()]
        if df.empty:
            st.warning(f"Todavía no hay alertas de {enf_sel.lower()} en la fuente seleccionada.")
            return
    if (df.origen == "simulado").any():
        st.warning("⚠️ Datos SIMULADOS para pruebas: las probabilidades no provienen del modelo de Spark MLlib.")

    key = int(df.semana_key.max()) if sem_sel == "Última disponible" else int(sem_sel)
    res = resumen_semana(df, key)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Semana epidemiológica", etiqueta(key))
    c2.metric("Provincias en riesgo alto", int((res.nivel == "alto").sum()))
    c3.metric("Provincias en riesgo medio", int((res.nivel == "medio").sum()))
    top = ordenar_ranking(res, enf_sel).iloc[0]
    c4.metric("Mayor riesgo", top.provincia if pd.notna(top.prob_brote) else "s/d",
              None if pd.isna(top.prob_brote) else f"{top.prob_brote:.0%}", delta_color="off")

    t1, t2, t3 = st.tabs(["🗺️ Mapa de riesgo", "📈 Casos vs lluvia", "🎯 Ranking de intervención"])
    with t1:
        vista_mapa(res)
    with t2:
        st.subheader(PROVINCIAS[prov_cod][0])
        h = historico()
        if h is not None:
            vista_historico(h, prov_cod, enf_sel)
            with st.expander("Probabilidad de brote predicha en el tiempo (alertas recibidas)"):
                vista_evolucion(df, prov_cod, enf_sel)
        else:
            st.caption(f"No se encontró la tabla histórica ({HISTORICO_PATH}); se muestran solo las alertas.")
            vista_evolucion(df, prov_cod, enf_sel)
    with t3:
        vista_ranking(res, enf_sel)

    if fuente == FUENTE_KAFKA:
        c = consumidor()
        modelos = ", ".join(sorted(df.modelo.dropna().unique())) or "s/d"
        horizonte = df.horizonte.dropna().iloc[-1] if df.horizonte.notna().any() else "s/d"
        st.caption(f"Tópico `{KAFKA_TOPIC}` · mensajes recibidos: {c.total} · inválidos: {c.invalidos} "
                   f"· modelo: {modelos} · horizonte: {horizonte} · actualización cada {REFRESCO_SEG} s")


@st.fragment(run_every=REFRESCO_SEG)
def panel_en_vivo(*args):
    panel(*args)


def panel_estatico(*args):
    panel(*args)


# ----------------------------------------------------------------- pagina
st.title("🦟 Sistema de alerta temprana de brotes post-inundación")
st.caption("Dengue y leptospirosis · riesgo por provincia con 2 a 4 semanas de anticipación")

with st.sidebar:
    st.header("Filtros")
    fuente = st.radio("Fuente de datos", [FUENTE_KAFKA, FUENTE_DEMO],
                      index=0 if FUENTE_DEFECTO == "kafka" else 1)
    enf = st.selectbox("Enfermedad", ["Dengue", "Leptospirosis", "Ambas"])
    base = obtener(fuente)
    claves = sorted(base.semana_key.unique(), reverse=True) if not base.empty else []
    semana = st.selectbox("Semana", ["Última disponible"] + [int(k) for k in claves],
                          format_func=lambda k: k if k == "Última disponible" else etiqueta(k))
    nombres = {PROVINCIAS[c][0]: c for c in PROVINCIAS}
    prov = st.selectbox("Provincia (casos vs lluvia)", sorted(nombres),
                        index=sorted(nombres).index("Guayas"))
    st.divider()
    st.caption("Niveles de riesgo por probabilidad de brote. Los datos del MSP son preliminares.")

(panel_en_vivo if fuente == FUENTE_KAFKA else panel_estatico)(fuente, enf, semana, nombres[prov])
