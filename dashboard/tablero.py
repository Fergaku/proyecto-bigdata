"""Tablero de alerta temprana de dengue y leptospirosis post-inundación (diseño propio).

Se ejecuta con:  streamlit run tablero.py
Fuentes:
- Predicciones: tópico Kafka `alertas-riesgo` (Spark Structured Streaming + MLlib), o modo demo SINTÉTICO.
- Observado: tabla histórica provincia x semana (gacetas MSP, población INEC, CHIRPS).
- Métricas del modelo: reports/modelos/*.json (prueba temporal 2025-2026).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

import fuentes
from provincias import PROVINCIAS
from ui import estilo as E
from ui import graficos as G

RAIZ = Path(__file__).resolve().parent
REPO = RAIZ.parent
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "alertas-riesgo")
FUENTE_DEFECTO = os.getenv("DASHBOARD_FUENTE", "demo").lower()
HISTORICO_PATH = Path(os.getenv("HISTORICO_PATH", REPO / "data/processed/modelado/provincia_semana.csv"))
METRICAS_DIR = Path(os.getenv("METRICAS_DIR", REPO / "reports/modelos"))
PUNTOS_PATH = RAIZ / "data/geo/puntos_provincias.json"
REFRESCO_SEG = int(os.getenv("REFRESCO_SEG", "5"))
REGIONES = ["costa", "sierra", "amazonia", "insular"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

st.set_page_config(page_title="Alerta temprana · dengue y leptospirosis", page_icon="🦟", layout="wide",
                   initial_sidebar_state="collapsed")
E.aplicar()


# ------------------------------------------------------------------------------------------ datos
@st.cache_resource
def consumidor():
    return fuentes.AlertasKafka(KAFKA_BOOTSTRAP, KAFKA_TOPIC)


@st.cache_data
def demo():
    return fuentes.generar_demo()


@st.cache_data
def historico(ruta: str, mtime: float) -> pd.DataFrame:
    cols = ["codigo_provincia", "anio_epi", "semana_epi", "fecha_inicio", "fecha_fin", "poblacion_inec",
            "dengue_tasa_semana", "lepto_casos_semana", "lluvia_mm"]
    h = pd.read_csv(ruta, usecols=cols, dtype={"codigo_provincia": str}, parse_dates=["fecha_inicio", "fecha_fin"])
    h["codigo_provincia"] = h.codigo_provincia.str.zfill(2)
    h["region"] = h.codigo_provincia.map(lambda c: PROVINCIAS[c][3])
    h["semana_key"] = h.anio_epi * 100 + h.semana_epi
    return h.sort_values(["codigo_provincia", "fecha_inicio"])


@st.cache_data
def puntos() -> dict:
    return json.loads(PUNTOS_PATH.read_text(encoding="utf-8"))


@st.cache_data
def metricas() -> tuple[dict | None, str]:
    archivos = sorted(METRICAS_DIR.glob("metricas*.json")) if METRICAS_DIR.exists() else []
    if not archivos:
        return None, ""
    return json.loads(archivos[-1].read_text(encoding="utf-8")), archivos[-1].name


def fecha_semana(h: pd.DataFrame | None, key: int) -> str:
    if h is not None:
        f = h.loc[h.semana_key == key, ["fecha_inicio", "fecha_fin"]].head(1)
        if len(f):
            a, b = f.iloc[0]
            return f"{a.day} {MESES[a.month - 1]} – {b.day} {MESES[b.month - 1]} {b.year}"
    return ""


# ------------------------------------------------------------------------------------------ piezas
def kpi(titulo, valor, nota="", acento=E.PRIMARIO, progreso=None, delta=None):
    barra = f'<div class="barra"><span style="width:{progreso:.0%}"></span></div>' if progreso is not None else ""
    return (f'<div class="kpi" style="--acento:{acento}"><div class="titulo">{titulo}</div>'
            f'<div class="valor">{valor}</div><div class="nota">{delta or ""}{nota}</div>{barra}</div>')


def delta_html(actual, previo, menos_es_mejor=True):
    if previo is None:
        return ""
    dif = actual - previo
    clase = "igual" if dif == 0 else ("sube" if (dif > 0) == menos_es_mejor else "baja")
    signo = "+" if dif > 0 else ""
    return f'<span class="delta {clase}">{signo}{dif} vs semana previa</span>'


def seccion(titulo, texto=""):
    st.markdown(f'<div class="seccion"><h3>{titulo}</h3><p>{texto}</p></div>', unsafe_allow_html=True)


def ranking_html(res: pd.DataFrame, enfermedad: str, n: int = 8) -> str:
    filas = []
    maximo = res.valor.max() if res.valor.notna().any() else 1
    for i, r in enumerate(res.head(n).itertuples(), start=1):
        nivel = r.nivel
        reg = PROVINCIAS[r.provincia_cod][3]
        valor = "s/d" if pd.isna(r.valor) else (f"{r.valor:.1f}" if enfermedad == "dengue" else f"{r.valor:.0%}")
        unidad = "por 100 mil (t+2..t+4)" if enfermedad == "dengue" else "prob. de casos"
        ancho = 0 if pd.isna(r.valor) else r.valor / maximo
        filas.append(
            f'<div class="fila-rank" style="animation-delay:{i * 40}ms"><div class="n">{i}</div><div>'
            f'<div class="nombre">{PROVINCIAS[r.provincia_cod][0]}</div>'
            f'<div class="sub"><span class="region"><i style="background:{E.REGION[reg]}"></i>{E.REGION_NOMBRE[reg]}</span>'
            f'<span class="pildora" style="background:{E.RIESGO_FONDO[nivel]};color:{E.RIESGO["alto"] if nivel != "sin datos" else E.TINTA_2}">'
            f'{nivel}</span></div>'
            f'<div class="mini"><span style="width:{ancho:.0%};background:{E.RIESGO.get(nivel, E.LINEA)}"></span></div></div>'
            f'<div class="valor-rank">{valor}<small>{unidad}</small></div></div>')
    return '<div class="ranking">' + "".join(filas) + "</div>"


# ------------------------------------------------------------------------------------------ página
def pagina(fuente: str):
    h_path = HISTORICO_PATH
    h = historico(str(h_path), h_path.stat().st_mtime) if h_path.exists() else None
    if fuente == "kafka":
        c = consumidor()
        alertas = c.dataframe()
    else:
        c, alertas = None, demo()

    # ---------------- encabezado
    if fuente == "kafka":
        chip = ('<span class="chip vivo"><span class="punto-vivo"></span>En vivo · Kafka alertas-riesgo</span>'
                if not c.error else f'<span class="chip demo">Kafka sin conexión</span>')
    else:
        chip = '<span class="chip demo">Demo con datos SIMULADOS</span>'
    st.markdown(
        f'<div class="encabezado"><div><h1>Alerta temprana de brotes post-inundación</h1>'
        f'<p>Dengue y leptospirosis en las 24 provincias del Ecuador · riesgo a 2–4 semanas</p></div>{chip}</div>',
        unsafe_allow_html=True)

    if alertas.empty:
        st.info("Esperando alertas del modelo en Kafka… La sección histórica de abajo ya está disponible."
                if fuente == "kafka" else "Sin datos de demo.")

    # ---------------- filtros
    with st.container(border=True):
        st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
        f1, f2, f3, f4 = st.columns([1.1, 1.4, 1.6, 1.2])
        enf_lbl = f1.segmented_control("Enfermedad", ["Dengue", "Leptospirosis"], default="Dengue", key="enf")
        enfermedad = (enf_lbl or "Dengue").lower()
        a = alertas[alertas.enfermedad == enfermedad]
        semanas = sorted(a.semana_key.unique().tolist())
        if semanas:
            semana = f2.select_slider("Semana epidemiológica de la alerta", options=semanas, value=semanas[-1],
                                      format_func=lambda k: f"{k // 100}-SE{k % 100:02d}", key="sem")
        else:
            semana = None
            f2.caption("Sin semanas con alertas todavía.")
        regiones = f3.pills("Regiones", REGIONES, default=REGIONES, selection_mode="multi",
                            format_func=lambda r: E.REGION_NOMBRE[r], key="reg") or REGIONES
        nombres = sorted(PROVINCIAS[c][0] for c in PROVINCIAS)
        prov_nombre = f4.selectbox("Provincia a detalle", nombres, index=nombres.index("Guayas"), key="prov")
        prov_cod = next(c for c in PROVINCIAS if PROVINCIAS[c][0] == prov_nombre)

    # ---------------- indicadores (tarjetas tipo OKR)
    if semana is not None:
        actual = a[a.semana_key == semana]
        actual = actual[actual.provincia_cod.map(lambda c: PROVINCIAS[c][3] in regiones)]
        n_prov = sum(PROVINCIAS[c][3] in regiones for c in PROVINCIAS)
        previa_key = max([k for k in semanas if k < semana], default=None)
        previa = a[(a.semana_key == previa_key)] if previa_key else None
        previa = previa[previa.provincia_cod.map(lambda c: PROVINCIAS[c][3] in regiones)] if previa is not None else None
        n_alto = int((actual.nivel_riesgo == "alto").sum())
        n_medio = int((actual.nivel_riesgo == "medio").sum())
        p_alto = int((previa.nivel_riesgo == "alto").sum()) if previa is not None else None
        res = actual.assign(valor=actual.tasa_100k if enfermedad == "dengue" else actual.prob_brote)
        res = res.sort_values("valor", ascending=False)
        res["nivel"] = res.nivel_riesgo.fillna("sin datos")
        top = res.iloc[0] if len(res) else None

        # lluvia observada de esa semana frente al promedio de la misma semana en 2020-2024
        lluvia_txt, lluvia_nota = "s/d", "sin dato de lluvia para esta semana"
        if h is not None:
            hs = h[h.region.isin(regiones)]
            esta = hs.loc[hs.semana_key == semana, "lluvia_mm"].mean()
            ref = hs.loc[(hs.semana_epi == semana % 100) & (hs.anio_epi.between(2020, 2024)), "lluvia_mm"].mean()
            if pd.notna(esta):
                lluvia_txt = f"{esta:.0f}<small> mm</small>"
                if pd.notna(ref) and ref > 0:
                    anom = (esta - ref) / ref
                    clase = "sube" if anom > 0.2 else "baja" if anom < -0.2 else "igual"
                    lluvia_nota = f'<span class="delta {clase}">{anom:+.0%}</span> vs promedio SE{semana % 100:02d} 2020–2024'

        etiqueta_medio = "Provincias en riesgo medio" if enfermedad == "dengue" else "Provincias sin alerta"
        valor_medio = n_medio if enfermedad == "dengue" else int((actual.nivel_riesgo == "bajo").sum())
        st.markdown(
            '<div class="kpis">'
            + kpi("Provincias en riesgo alto", f"{n_alto}<small> / {n_prov}</small>", fecha_semana(h, semana),
                  E.RIESGO["alto"], n_alto / max(n_prov, 1), delta_html(n_alto, p_alto))
            + kpi(etiqueta_medio, f"{valor_medio}<small> / {n_prov}</small>",
                  "tasa predicha sobre el p75 de la provincia" if enfermedad == "dengue" else "probabilidad bajo el umbral",
                  E.RIESGO["medio"] if enfermedad == "dengue" else E.RIESGO["bajo"], valor_medio / max(n_prov, 1))
            + kpi("Prioridad n.º 1", PROVINCIAS[top.provincia_cod][0] if top is not None else "s/d",
                  ("" if top is None or pd.isna(top.valor) else
                   (f"{top.valor:.1f} por 100 mil esperados en t+2..t+4" if enfermedad == "dengue" else f"{top.valor:.0%} de probabilidad de casos")),
                  E.PRIMARIO)
            + kpi("Lluvia promedio de la semana", lluvia_txt, lluvia_nota, E.LLUVIA)
            + "</div>", unsafe_allow_html=True)
        if (a.origen == "simulado").any():
            st.caption("⚠️ Modo demo: niveles y probabilidades SIMULADOS para probar la interfaz; no provienen del modelo.")

        # ---------------- mapa + ranking
        seccion("¿Dónde está el riesgo?",
                "Cada punto es un pedazo de territorio; su color es el nivel de riesgo de la provincia. "
                "Los halos marcan riesgo alto. Pulsa ▶ para ver cómo cambia semana a semana.")
        c1, c2 = st.columns([1.65, 1], gap="medium")
        with c1, st.container(border=True):
            st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
            fig = G.mapa_puntos(puntos(), a, semanas[-30:] if semana in semanas[-30:] else semanas, semana, regiones, enfermedad)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        with c2, st.container(border=True):
            st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
            st.markdown("**¿A quién intervenir primero?**")
            st.caption("Dengue: orden por tasa predicha (riesgo absoluto). Leptospirosis: por probabilidad.")
            st.markdown(ranking_html(res, enfermedad), unsafe_allow_html=True)
            conteo = res.nivel.value_counts().to_dict()
            st.plotly_chart(G.anillo_niveles(conteo), width="stretch", config={"displayModeBar": False})
            st.markdown('<div class="leyenda">' + "".join(
                f'<span><i style="background:{E.RIESGO[n]}"></i>{n.capitalize()} · {conteo.get(n, 0)}</span>'
                for n in ["bajo", "medio", "alto"] if enfermedad == "dengue" or n != "medio") + "</div>",
                unsafe_allow_html=True)
            st.download_button("Descargar ranking (CSV)",
                               res.assign(provincia=res.provincia_cod.map(lambda c: PROVINCIAS[c][0]))
                               [["provincia", "nivel", "prob_brote", "tasa_100k"]].to_csv(index=False).encode("utf-8"),
                               file_name=f"ranking_{enfermedad}_{semana}.csv", mime="text/csv")

    if h is None:
        st.warning(f"No se encontró la tabla histórica en {HISTORICO_PATH}.")
        return

    # ---------------- montañitas
    seccion("Las temporadas, en montañas",
            "Casos por mes y región, 2020–2026. El grosor de cada banda es el número de casos; los puntos marcan el pico de cada año.")
    with st.container(border=True):
        st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
        st.plotly_chart(G.montanas(h, enfermedad, regiones), width="stretch", config={"displayModeBar": False})
        st.caption("Datos observados de las gacetas del MSP (semana de reporte). Dengue: tasa semanal × población INEC / 100 mil. "
                   "Si a una provincia le faltan semanas en un mes, se escala el promedio de las semanas con dato solo cuando "
                   "hay al menos la mitad; si no, esa provincia no suma ese mes (por eso el último mes puede verse incompleto). Leptospirosis: hasta 2022 se reportan confirmados y desde 2023 "
                   "los códigos A270-A279, por eso el salto no es un brote.")

    # ---------------- casos y lluvia
    seccion(f"Lluvia y {enfermedad} en {prov_nombre}",
            "La lluvia (arriba) suele anteceder al aumento de casos (abajo) por algunas semanas. Es una asociación, no una prueba de causa.")
    with st.container(border=True):
        st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
        anios = sorted(h.anio_epi.unique().tolist())
        desde, hasta = st.select_slider("Años", options=anios, value=(anios[0], anios[-1]), key="anios")
        hh = h[h.anio_epi.between(desde, hasta)]
        st.plotly_chart(G.casos_lluvia(hh, prov_cod, enfermedad), width="stretch", config={"displayModeBar": False})
        st.caption("Huecos = semanas sin gaceta o con datos que cubren varias semanas (no se rellenan con cero).")

    # ---------------- mapa de calor
    seccion("El calendario del brote", "Cada celda es una provincia en una semana: más oscuro, más casos. Ordenadas por región.")
    with st.container(border=True):
        st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
        anio = st.segmented_control("Año", anios, default=anios[-2] if len(anios) > 1 else anios[-1], key="anio_calor")
        st.plotly_chart(G.mapa_calor(h, anio or anios[-1], enfermedad, regiones), width="stretch", config={"displayModeBar": False})

    # ---------------- sobre los datos
    seccion("Sobre los datos", "Qué es real, qué es derivado y qué es simulado.")
    st.markdown(
        '<div class="datos">'
        '<div class="dato"><h4>🟢 Datos reales (observados)</h4><ul>'
        '<li>Casos y tasas: gacetas epidemiológicas del MSP (2020–2026)</li>'
        '<li>Población y límites provinciales: INEC (DPA 2020)</li>'
        '<li>Lluvia: CHIRPS (Google Earth Engine)</li>'
        '<li>Temperatura y humedad: Open-Meteo · Agua superficial: Sentinel-1</li></ul></div>'
        '<div class="dato"><h4>🟣 Datos derivados</h4><ul>'
        '<li>Tasas por 100 mil, rezagos de 1 a 4 semanas</li>'
        '<li>Predicciones de Spark MLlib (RF y GBT) con validación temporal</li>'
        '<li>Niveles bajo / medio / alto: umbrales p75 y p90 de cada provincia (2020–2023)</li></ul></div>'
        '<div class="dato"><h4>🟠 Simulado</h4><ul>'
        '<li>El <b>tiempo</b> del streaming: el productor reproduce 2025–2026 como si llegara en vivo</li>'
        '<li>El modo demo de este tablero (valores sintéticos)</li></ul></div>'
        '</div>', unsafe_allow_html=True)

    m, nombre = metricas()
    if m:
        with st.container(border=True):
            st.markdown('<span class="tarjeta-marca"></span>', unsafe_allow_html=True)
            clave, modelo = ("dengue_alerta", "gbt") if enfermedad == "dengue" else ("lepto", "rf")
            p, b = m[clave][modelo]["prueba_2025_2026"], m[clave]["linea_base_prueba"]
            st.markdown(f"**¿Qué tan bien avisa el modelo?** · {enfermedad.capitalize()}, {modelo.upper()}, prueba 2025–2026 (n = {p['n']:,})")
            st.plotly_chart(G.barras_metricas([
                {"metrica": "Recall", "modelo": p["recall"], "persistencia": b["recall"]},
                {"metrica": "F2", "modelo": p["f2"], "persistencia": b["f2"]},
                {"metrica": "AUC-ROC", "modelo": p["auc_roc"], "persistencia": b["auc_roc"]},
                {"metrica": "Precisión", "modelo": p["precision"], "persistencia": b["precision"]}]),
                width="stretch", config={"displayModeBar": False})
            st.caption(f"Priorizamos el recall: en salud pública es peor no avisar de un brote real que dar una falsa alarma. "
                       f"Umbral elegido en 2024 con F2 = {m[clave][modelo]['umbral_elegido_en_2024_f2']}. "
                       f"Persistencia = suponer que lo de esta semana se repite. Fuente: reports/modelos/{nombre}.")

    if c is not None:
        st.caption(f"Kafka {KAFKA_BOOTSTRAP} · tópico {KAFKA_TOPIC} · mensajes: {c.total} · inválidos: {c.invalidos}")


# ------------------------------------------------------------------------------------------ arranque
with st.sidebar:
    st.markdown("### Fuente de las alertas")
    fuente = st.radio("Fuente", ["kafka", "demo"], index=0 if FUENTE_DEFECTO == "kafka" else 1,
                      format_func=lambda f: "Kafka en vivo" if f == "kafka" else "Demo simulada", label_visibility="collapsed")
    en_vivo = st.toggle("Actualizar sola", value=True, disabled=fuente != "kafka",
                        help=f"Relee Kafka cada {REFRESCO_SEG} s")

if fuente == "kafka" and en_vivo:
    st.fragment(run_every=REFRESCO_SEG)(pagina)(fuente)
else:
    pagina(fuente)
