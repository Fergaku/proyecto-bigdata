"""Panorama nacional: dónde podría haber un brote en las próximas 2 a 4 semanas y qué cambió.

Primer vistazo (1440×900): encabezado compacto → filtros → aviso de fuente → 4 indicadores → mapa + prioridad.
Después: dengue y leptospirosis a la vez → hallazgos de la semana (reglas fijas, sin causalidad).
«Acerca de Vigía» (propósito, datos, glosario) vive en un panel bajo demanda del encabezado.
"""
from html import escape
import pandas as pd
import streamlit as st

import carga
from provincias import PROVINCIAS
from ui import componentes as C
from ui import filtros as F
from ui import tema
from ui import tokens as T
from ui import viz
from ui.iconos import svg

ctx = st.session_state["ctx"]
alertas, h, fuente = ctx["alertas"], ctx["historico"], ctx["fuente"]
ss = st.session_state
N = len(PROVINCIAS)

# Encabezado en una sola franja (identidad v3, decisión de Pau 14-dic): título y contexto a la izquierda,
# filtros y acciones a la derecha. Sin tarjeta de filtros.
izq, der = st.columns([5, 7], gap="large", vertical_alignment="top")
with der:
    f1, f2 = st.columns([5, 6], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    semana, semanas = F.semana(f2, alertas, enfermedad)
    acciones = st.container(horizontal=True, horizontal_alignment="right", gap="small", key="acciones_pagina")
DENGUE = enfermedad == "dengue"
NOMBRE_ENF = "dengue" if DENGUE else "leptospirosis"


def _restablecer():
    for c in C.FILTROS_VISTA:
        ss.pop(c, None)


with izq:
    meta = (f'<span>{carga.semana_legible(h, semana)}</span><span class="div"></span>'
            f'<span>{svg("trending-up", 14)} Pronóstico para <b>{carga.horizonte(h, semana)}</b></span>' if semana else "")
    C.html(f'<div class="cab7"><div class="cab7-ctx">{NOMBRE_ENF.capitalize()} · Ecuador, {N} provincias</div>'
           f'<h1 class="titulo-pagina">Panorama nacional</h1>'
           f'<div class="subtitulo-pagina">Dónde podría haber un brote en las próximas 2 a 4 semanas.</div>'
           f'<div class="cab7-meta">{meta}</div></div>')
with acciones:
    st.button("Restablecer", key="btn_reset_general", type="tertiary", on_click=_restablecer, icon=":material/restart_alt:",
              help="Volver a dengue y a la última semana con datos observados")
    C.acerca_vigia(width="content")
    ac2 = st.container()
C.requiere_alertas(ctx, semana)
C.aviso_fuente(fuente, ctx["error"])

RANGO = {"bajo": 0, "medio": 1, "alto": 2}
a = alertas[alertas.enfermedad == enfermedad]
actual = a[a.semana_key == semana].copy()
anteriores = [k for k in semanas if k < semana]
previa = a[a.semana_key == anteriores[-1]] if anteriores else None
actual["valor"] = actual.prob_brote
actual = actual.sort_values(["valor"], ascending=False, na_position="last").reset_index(drop=True)
conteo = actual.nivel_riesgo.fillna("sin dato").value_counts().to_dict()
conteo["sin dato"] = conteo.get("sin dato", 0) + N - len(actual)
nivel_de = dict(zip(actual.provincia_cod, actual.nivel_riesgo.fillna("sin dato")))
orden_prov = list(actual.provincia_cod) + [c for c in PROVINCIAS if c not in set(actual.provincia_cod)]
ref_previa = carga.semana_corta(h, anteriores[-1]) if anteriores else ""
recientes = [k for k in semanas if k <= semana][-12:]
hasta = carga.fechas_semana(h, semana).split("–")[-1].strip().rsplit(" ", 1)[0] if h is not None else ""
VACIO = "#E8E8ED"


# % de provincia-semanas de prueba 2025–2026 en «alto», deducido de las métricas vigentes (v2: ≈99 %).
# Si el nivel «alto» satura (> 80 %), el dengue se prioriza por ranking y se muestra la nota de limitación.
LIMITE_DENGUE = carga.pct_alto_prueba("dengue")
SATURA = LIMITE_DENGUE is not None and LIMITE_DENGUE > 80


prob_de = dict(zip(actual.provincia_cod, actual.prob_brote))
nombres_prov = [f"{PROVINCIAS[c][0]} · " + (f"{prob_de[c] * 100:.0f} %" if pd.notna(prob_de.get(c)) else "sin dato")
                for c in orden_prov]


def puntos(marcar: set, color: str, titulo: str) -> str:
    """24 puntos, uno por provincia, en orden de probabilidad: relleno = cumple; anillo = no cumple."""
    return C.puntos24([color if c in marcar else None for c in orden_prov], titulo, nombres=nombres_prov)


def spark(valores, color, titulo, ancho=84) -> str:
    return f'<span class="spark">{C.sparkline(valores, color, titulo, ancho, 26)}</span>'


def serie_conteo(nivel: str) -> list[int]:
    return a[a.nivel_riesgo == nivel].groupby("semana_key").size().reindex(recientes, fill_value=0).tolist()


# Exportación de las 24 provincias (acción de página, secundaria)
tabla = pd.DataFrame({
    "puesto": range(1, len(actual) + 1),
    "provincia": actual.provincia_cod.map(lambda c: PROVINCIAS[c][0]),
    "nivel": actual.nivel_riesgo.fillna("sin dato"),
    "probabilidad_brote": actual.prob_brote.round(3),
    "tasa_estimada_100k": actual.tasa_100k.round(2) if DENGUE else None,
    "semana_consultada": carga.semana_legible(h, semana), "pronostico_para": carga.horizonte(h, semana),
    "fuente": "demostración (sintético)" if fuente == "demo" else "modelo vía Kafka (reproducción histórica)",
}).dropna(axis=1, how="all")
ac2.download_button("Exportar CSV", tabla.to_csv(index=False).encode("utf-8"), icon=":material/download:",
                    file_name=f"panorama_{enfermedad}_{semana}.csv", mime="text/csv", type="secondary", width="content")

# ================================================================== indicadores
n_alto = conteo.get("alto", 0)
altos = set(actual.provincia_cod[actual.nivel_riesgo == "alto"])
hay_previa = previa is not None and len(previa) > 0
vs = (f'<span title="Comparado con {escape(ref_previa)}">vs. semana anterior</span>' if hay_previa else "")
celdas = []
det = C.delta(n_alto - int((previa.nivel_riesgo == "alto").sum()), vs) if hay_previa else ""
RANK = DENGUE and SATURA and actual.prob_brote.notna().any()
if RANK:
    # Dengue: con los umbrales del modelo casi todo sale «alto» (LIMITE_DENGUE), así que la cifra útil es el top 5
    # del ranking por probabilidad (decisión de Pau, 14-dic: «Ranking + niveles con nota»).
    top = actual.dropna(subset=["prob_brote"]).head(5)
    p1, p5 = top.prob_brote.iloc[0] * 100, top.prob_brote.iloc[-1] * 100
    nom1 = PROVINCIAS[top.provincia_cod.iloc[0]][0].replace("Santo Domingo de los Tsáchilas", "Sto. Domingo")
    pmax = a[a.semana_key.isin(recientes)].groupby("semana_key").prob_brote.max().reindex(recientes).mul(100).tolist()
    celdas.append(dict(icono="triangle-alert", color=T.RIESGO_INK["alto"], etiqueta="Top 5 por probabilidad",
                       valor=f"{p1:.0f} %", unidad=nom1,
                       detalle=f'<span class="kpi-sec">1.º–5.º: {p1:.0f}–{p5:.0f} % · {n_alto}/{N} en alto</span>',
                       lateral=spark(pmax, T.RIESGO["alto"], "Probabilidad máxima de brote, últimas 12 semanas"),
                       pie=puntos(set(top.provincia_cod), T.RIESGO["alto"], f"Top 5 de {N} provincias por probabilidad")))
else:
    celdas.append(dict(icono="triangle-alert", color=T.RIESGO_INK["alto"], etiqueta="Riesgo alto", valor=str(n_alto),
                       unidad=f"de {N}", detalle=det,
                       lateral=spark(serie_conteo("alto"), T.RIESGO["alto"], "Provincias en riesgo alto, últimas 12 semanas"),
                       pie=puntos(altos, T.RIESGO["alto"], f"{n_alto} de {N} provincias en riesgo alto")))

def _corto(c):
    return PROVINCIAS[c][0].replace("Santo Domingo de los Tsáchilas", "Sto. Domingo")


if RANK and hay_previa and previa.prob_brote.notna().any():
    # Dengue: todo está en «alto», así que el movimiento se mide en el ranking y en la probabilidad (Pau, 14-dic).
    top_now = set(actual.dropna(subset=["prob_brote"]).head(5).provincia_cod)
    top_prev = set(previa.dropna(subset=["prob_brote"]).sort_values("prob_brote", ascending=False).head(5).provincia_cod)
    nuevos = [c for c in actual.provincia_cod if c in top_now - top_prev]
    det = (f'<span class="kpi-sec">{C.nombres_resumen([_corto(c) for c in nuevos], 2)}</span>' if nuevos
           else f'<span class="kpi-sec">mismo top 5 · {vs}</span>')
    celdas.append(dict(icono="activity", color=T.RIESGO_INK["medio"], etiqueta="Entraron al top 5", valor=str(len(nuevos)),
                       unidad="de 5", detalle=det,
                       pie=puntos(set(nuevos), T.RIESGO["medio"], f"{len(nuevos)} provincias entraron al top 5")))
    dprob = (actual.set_index("provincia_cod").prob_brote
             - previa.set_index("provincia_cod").prob_brote.reindex(actual.provincia_cod).values).dropna() * 100
    suben = set(dprob[dprob > 0].index)
    if len(dprob) and dprob.max() > 0:
        mejor = dprob.idxmax()
        valor, unidad = f"+{dprob.max():.0f} pp", _corto(mejor)
    else:
        valor, unidad = "0 pp", ""
    celdas.append(dict(icono="trending-up", color=T.LAVENDER_INK, etiqueta="Mayor subida de probabilidad", valor=valor,
                       unidad=unidad, detalle=f'<span class="kpi-sec">{len(suben)} de {N} subieron · {vs}</span>',
                       pie=puntos(suben, T.LAVENDER_INK, f"{len(suben)} provincias subieron de probabilidad")))
else:
    marc = set(actual.provincia_cod[actual.nivel_riesgo == "medio"])
    det = C.delta(len(marc) - int((previa.nivel_riesgo == "medio").sum()), vs) if hay_previa else ""
    celdas.append(dict(icono="activity", color=T.RIESGO_INK["medio"], etiqueta="Riesgo medio", valor=str(len(marc)),
                       unidad=f"de {N}", detalle=det,
                       lateral=spark(serie_conteo("medio"), T.RIESGO["medio"], "Provincias en riesgo medio, últimas 12 semanas"),
                       pie=puntos(marc, T.RIESGO["medio"], f"{len(marc)} de {N} provincias en riesgo medio")))
    if hay_previa:
        antes = previa.set_index("provincia_cod").nivel_riesgo.map(RANGO)
        ahora = actual.set_index("provincia_cod").nivel_riesgo.map(RANGO)
        dif = (ahora - antes.reindex(ahora.index)).dropna()
        suben = set(dif[dif > 0].index)
        celdas.append(dict(icono="trending-up", color=T.LAVENDER_INK, etiqueta="Subieron de nivel", valor=str(len(suben)),
                           unidad=f"de {N}", detalle=f'<span class="kpi-sec">{int((dif < 0).sum())} bajaron · {vs}</span>',
                           pie=puntos(suben, T.LAVENDER_INK, f"{len(suben)} provincias subieron de nivel")))
    else:
        celdas.append(dict(icono="trending-up", color=T.LAVENDER_INK, etiqueta="Subieron de nivel", valor="—",
                           detalle='<span class="kpi-sec">sin semana previa</span>'))
esta = ref = None
if h is not None:
    esta = h.loc[h.semana_key == semana, "lluvia_mm"].mean()
    ref = h.loc[(h.semana_epi == semana % 100) & h.anio_epi.between(2020, 2024), "lluvia_mm"].mean()
if esta is None or pd.isna(esta):
    celdas.append(dict(icono="cloud-rain", color=T.TURQUESA_INK, etiqueta="Lluvia de la semana", valor="—",
                       detalle='<span class="kpi-sec">sin dato CHIRPS</span>'))
else:
    det = ""
    if pd.notna(ref) and ref > 0:
        anom = (esta - ref) / ref
        det = (f'<b class="num">{"+" if anom >= 0 else "−"}{abs(anom) * 100:.0f} %</b> '
               f'<span class="kpi-sec">vs. 2020–2024</span>')
    lluvia_rec = h[h.semana_key.isin(recientes)].groupby("semana_key").lluvia_mm.mean().reindex(recientes).tolist()
    celdas.append(dict(icono="cloud-rain", color=T.TURQUESA_INK, etiqueta="Lluvia de la semana", valor=carga.num(esta, 0),
                       unidad="mm", detalle=det,
                       lateral=C.barras_mini(lluvia_rec, T.TURQUESA, "Lluvia media semanal, últimas 12 semanas", 84, 26),
                       pie=f'<span class="kpi-sec">media de las 24 provincias, CHIRPS</span>'))
with st.container(key="kpis7"):
    C.kpi_franja(celdas)
    C.html(f'<div class="kpi-ley"><span>{C.puntos24([T.INK_2, None], "Punto relleno y anillo")}<span>Cada punto, una provincia: '
           f'<b>relleno</b> cumple el indicador, <b>anillo</b> no</span></span><span class="sep"></span>'
           f'<span>{C.sparkline([1, 2, 1.5, 3], T.INK_2, "Línea de tendencia", 26, 12)}<span>Tendencia de las últimas 12 semanas '
           f'(hasta el {hasta})</span></span></div>')
# ================================================================== mapa + ranking
sel = ss.get("prov_sel") if ss.get("prov_sel") in PROVINCIAS else (actual.provincia_cod.iloc[0] if len(actual) else "09")
c_mapa, c_rank = st.columns([7, 5], gap="medium")
with c_mapa, C.tarjeta("mapa", "apila"):
    C.card_cab(f"Riesgo de brote de {NOMBRE_ENF}", "Probabilidad de superar el canal endémico, por provincia",
               C.origen_prediccion(fuente))
    fig = viz.mapa_riesgo(carga.geojson(), actual, enfermedad, seleccion=sel, alto=450, etiquetas=carga.anclas(),
                          rotular=list(actual.provincia_cod.head(3)))
    evento = st.plotly_chart(fig, width="stretch", config={**tema.CONFIG_PLOTLY, "displayModeBar": False, "scrollZoom": False},
                             on_select="rerun", selection_mode="points", key=f"mapa_general_{sel}_{semana}_{enfermedad}")
    pts = (evento or {}).get("selection", {}).get("points", []) if evento else []
    if pts and pts[0].get("location") and pts[0]["location"] != sel:
        ss["prov_sel"] = pts[0]["location"]
        st.rerun()
    C.leyenda_riesgo(conteo, ("bajo", "medio", "alto", "sin dato"))

with c_rank, C.tarjeta("ranking", "apila"):
    C.card_cab("Prioridad de intervención", "Ordenadas por probabilidad de brote")
    if DENGUE and SATURA:
        C.limite(f"<b>{carga.num(LIMITE_DENGUE, 1)} %</b> de las semanas de prueba salen «alto» en dengue: el nivel distingue "
                 "poco. Prioriza por puesto.", "Ver por qué", "modelo")
    top10 = actual.head(10)
    u = carga.umbrales(enfermedad) or {}
    marcas = [(u.get("medio"), "Umbral de riesgo medio"), (u.get("alto"), "Umbral de riesgo alto")]
    filas = []
    for i, r in enumerate(top10.itertuples(), 1):
        nivel = r.nivel_riesgo if pd.notna(r.nivel_riesgo) else "sin dato"
        celdas = {"nivel": C.nivel_html(nivel),
                  "valor": f"{r.prob_brote * 100:.0f} %" if pd.notna(r.prob_brote) else "—"}
        filas.append({"cod": r.provincia_cod, "pos": i, "prov": PROVINCIAS[r.provincia_cod][0].replace(
            "Santo Domingo de los Tsáchilas", "Sto. Domingo"), "barra": float(r.prob_brote) if pd.notna(r.prob_brote) else 0.0,
            "color": T.RIESGO[nivel], "celdas": celdas})
    C.ranking(filas, [("nivel", "Nivel"), ("valor", "Prob.")], seleccion=sel, corte=5 if DENGUE and SATURA else None,
              marcas=marcas, titulo_barra="Probabilidad")
    C.html('<div class="rank-esc">Barras en escala fija de 0 a 100 %. Las marcas <b>|</b> son los umbrales de '
           'riesgo medio y alto.</div>')
    p1, p2 = st.columns([1, 1], vertical_alignment="bottom")
    opciones = list(actual.provincia_cod) + [c for c in PROVINCIAS if c not in set(actual.provincia_cod)]
    elegida = p1.selectbox("Provincia", opciones, index=opciones.index(sel), label_visibility="collapsed",
                           format_func=lambda c: PROVINCIAS[c][0], key=f"gen_prov_{sel}")
    if elegida != sel:
        ss["prov_sel"] = elegida
        st.rerun()
    if p2.button("Explorar provincia", icon=":material/arrow_forward:", type="primary", width="stretch", key="ir_prov"):
        ss["prov_sel"] = sel
        st.switch_page(ss["paginas"]["territorial"])

# ================================================================== dengue y leptospirosis a la vez
ambas = alertas[alertas.semana_key == semana].pivot_table(index="provincia_cod", columns="enfermedad",
                                                          values="nivel_riesgo", aggfunc="first")
for col in ("dengue", "leptospirosis"):
    if col not in ambas:
        ambas[col] = None
ambas = ambas.reindex(list(PROVINCIAS)).fillna("sin dato")
d_alto, l_alto = ambas.dengue.eq("alto"), ambas.leptospirosis.eq("alto")
sin = ambas.dengue.eq("sin dato") | ambas.leptospirosis.eq("sin dato")
grupos = [("Alto en ambas", list(ambas.index[d_alto & l_alto]), T.RIESGO["alto"]),
          ("Solo dengue", list(ambas.index[d_alto & ~l_alto & ~sin]), T.ROSE_INK),
          ("Solo leptospirosis", list(ambas.index[l_alto & ~d_alto & ~sin]), T.LAVENDER_INK),
          ("Ninguna en alto", list(ambas.index[~d_alto & ~l_alto & ~sin]), "#C9CED4"),
          ("Sin dato", list(ambas.index[sin & ~(d_alto & l_alto)]), "#E8E8ED")]
nom = lambda cods: sorted(PROVINCIAS[c][0] for c in cods)
with C.tarjeta("conjunta"):
    C.card_cab("Dengue y leptospirosis a la vez", "Provincias en riesgo alto de cada enfermedad · cada modelo con su "
               "propio umbral; no se combinan", C.origen_prediccion(fuente))
    j1, j2 = st.columns([7, 5], gap="large")
    with j1:
        C.html(C.barra_apilada([(e, len(c), col) for e, c, col in grupos if len(c)], N, "provincias"))
    with j2:
        dos = nom(grupos[0][1])
        C.html(f'<div class="coinc-cab"><span class="num">{len(dos)}</span><span>con riesgo alto de las dos</span></div>'
               + (f'<div class="coinc-nombres">{C.nombres_resumen(dos, 4)}</div>' if dos else ""))
        C.ver_lista(dos, "Riesgo alto en dengue y leptospirosis", "lista_ambas", 4)
    with st.expander("Ver el nivel de las 24 provincias en ambas enfermedades"):
        orden = sorted(PROVINCIAS, key=lambda c: (-RANGO.get(ambas.at[c, "dengue"], -1) - RANGO.get(ambas.at[c, "leptospirosis"], -1),
                                                  PROVINCIAS[c][0]))
        st.dataframe(pd.DataFrame({"Provincia": [PROVINCIAS[c][0] for c in orden],
                                   "Dengue": [ambas.at[c, "dengue"] for c in orden],
                                   "Leptospirosis": [ambas.at[c, "leptospirosis"] for c in orden]}),
                     hide_index=True, width="stretch")

# ================================================================== Esta semana en Ecuador (reglas fijas, deterministas)
C.seccion_pagina("Esta semana en Ecuador", f"Hallazgos de {NOMBRE_ENF} calculados con reglas fijas a partir de estas cifras.")
n1, n2, n3 = st.columns(3, gap="medium")
with n1, C.tarjeta("noticia_cambios"):
    if hay_previa:
        antes_alto = set(previa.provincia_cod[previa.nivel_riesgo == "alto"])
        entran = sorted(PROVINCIAS[c][0] for c in altos - antes_alto)
        salen = sorted(PROVINCIAS[c][0] for c in antes_alto - altos)
        if entran or salen:
            ne, ns = len(entran), len(salen)
            v_e = "entra" if ne == 1 else "entran"
            v_s = "sale" if ns == 1 else "salen"
            if entran and salen:
                tit = f"{ne} {v_e} al riesgo alto y {ns} {v_s}"
            elif entran:
                tit = f"{ne} {v_e} al riesgo alto"
            else:
                tit = f"{ns} {v_s} del riesgo alto"
            vis = ""
            if entran:
                vis += f'<div class="cambio sube">{svg("arrow-up-right", 15)}<span>{C.nombres_resumen(entran, 3)}</span></div>'
            if salen:
                vis += f'<div class="cambio baja">{svg("arrow-down-right", 15)}<span>{C.nombres_resumen(salen, 3)}</span></div>'
            C.noticia("trending-up", "Cambios de nivel", T.INK_2, tit, visual=vis, tiempo=vs)
            C.ver_lista(entran + [f"{n} (sale)" for n in salen], "Cambios de riesgo alto", "lista_cambios", 3)
        else:
            C.noticia("minus", "Cambios de nivel", T.INK_2, "Las mismas provincias siguen en riesgo alto", tiempo=vs)
    else:
        C.noticia("minus", "Cambios de nivel", T.INK_2, "Sin semana previa para comparar")
with n2, C.tarjeta("noticia_region"):
    reg_alto = pd.Series([PROVINCIAS[c][3] for c in altos], dtype=object).value_counts()
    tot_reg = pd.Series([PROVINCIAS[c][3] for c in PROVINCIAS]).value_counts()
    filas_r = [(T.REGION_NOMBRE[r], int(reg_alto.get(r, 0)), T.REGION[r], f"{int(reg_alto.get(r, 0))} de {int(tot_reg[r])}")
               for r in T.ORDEN_REGIONES]
    if n_alto:
        lider = reg_alto.index[0]
        tit = (f"La {T.REGION_NOMBRE[lider]} concentra {reg_alto.iloc[0]} de {n_alto} provincias en riesgo alto"
               if reg_alto.iloc[0] > 1 and (len(reg_alto) == 1 or reg_alto.iloc[0] > reg_alto.iloc[1])
               else "El riesgo alto se reparte entre regiones")
    else:
        tit = "Ninguna región tiene provincias en riesgo alto"
    C.noticia("compass", "Por región", T.INK_2, tit, visual=C.barras_comparadas(filas_r, "provincias"))
with n3, C.tarjeta("noticia_lluvia"):
    if h is not None:
        sem_h = h[h.semana_key == semana].set_index("codigo_provincia").lluvia_mm
        ref_h = (h[(h.semana_epi == semana % 100) & h.anio_epi.between(2020, 2024)]
                 .groupby("codigo_provincia").lluvia_mm.mean())
        comp = pd.DataFrame({"obs": sem_h, "prom": ref_h}).dropna()
        sobre = comp[comp.obs > comp.prom]
        if len(comp):
            tit = (f"{len(sobre)} de {len(comp)} provincias con más lluvia que su promedio" if len(sobre)
                   else "Ninguna provincia superó su lluvia promedio")
            top = (comp.obs - comp.prom).sort_values(ascending=False).head(3)
            filas_l = [(PROVINCIAS[c][0], float(v), T.TURQUESA, f"+{carga.num(v, 0)} mm") for c, v in top.items() if v > 0]
            C.noticia("cloud-rain", "Lluvia observada", T.TURQUESA_INK, tit,
                      visual=C.barras_comparadas(filas_l, "mm sobre el promedio") if filas_l else "",
                      tiempo="Diferencia con la misma semana en 2020–2024 · CHIRPS")
        else:
            C.noticia("cloud-rain", "Lluvia observada", T.TURQUESA_INK, "Sin dato CHIRPS para esta semana")
if fuente == "kafka":
    with C.tarjeta("noticia_feed"):
        ult = a.dropna(subset=["recibido_en"]).sort_values("recibido_en", ascending=False).head(5)
        if not ult.empty:
            filas_html = "".join(
                f'<div class="fila"><span class="hora">{r.recibido_en:%H:%M:%S}</span>'
                f'<span>{PROVINCIAS[r.provincia_cod][0]} · SE{int(r.se):02d}</span><span>{C.nivel_html(r.nivel_riesgo)}</span></div>'
                for r in ult.itertuples())
            C.noticia("radio-tower", "Últimos mensajes de Kafka", T.LAVENDER_INK, "Hora de recepción en el tablero",
                      visual=f'<div class="feed">{filas_html}</div>', tiempo="Reproducción histórica, no vigilancia en vivo")
