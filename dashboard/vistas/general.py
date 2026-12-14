"""Panorama nacional: ¿cuántas provincias necesitan atención esta semana, dónde están y qué cambió?

Orden de lectura: encabezado → filtros → 4 indicadores → mapa y ranking → «Esta semana en Ecuador» (hallazgos con
reglas fijas, sin interpretación causal). El detalle técnico vive en Pronóstico de riesgo y en Fuentes y metodología.
"""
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

cab = st.container()
with C.barra_filtros("general", "se aplican a toda la página"):
    f1, f2, f3 = st.columns([4, 4, 4], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    semana, semanas = F.semana(f2, alertas, enfermedad)
    if semana:
        f3.markdown(f'<div class="filtro-info"><span><i class="ico-filtro">{svg("trending-up", 15)}</i>Pronóstico para</span>'
                    f'<b>{carga.horizonte(h, semana)}</b></div>',
                    unsafe_allow_html=True)
DENGUE = enfermedad == "dengue"
with cab:
    acciones = C.cabecera("layout-dashboard", "Monitoreo", "Panorama nacional",
                          (f'Situación de las 24 provincias en <span class="num">{carga.etiqueta_semana(semana)}</span> '
                           f'({carga.fechas_semana(h, semana)}).' if semana else "Situación de las 24 provincias."), 3)
C.requiere_alertas(ctx, semana)
C.aviso_fuente(fuente, ctx["error"])

a = alertas[alertas.enfermedad == enfermedad]
actual = a[a.semana_key == semana].copy()
anteriores = [k for k in semanas if k < semana]
previa = a[a.semana_key == anteriores[-1]] if anteriores else None
actual["valor"] = actual.tasa_100k if DENGUE else actual.prob_brote
actual = actual.sort_values(["valor"], ascending=False, na_position="last").reset_index(drop=True)
conteo = actual.nivel_riesgo.fillna("sin dato").value_counts().to_dict()
conteo["sin dato"] = conteo.get("sin dato", 0) + N - len(actual)
nivel_de = dict(zip(actual.provincia_cod, actual.nivel_riesgo.fillna("sin dato")))
orden_prov = list(actual.provincia_cod) + [c for c in PROVINCIAS if c not in set(actual.provincia_cod)]
ref_previa = carga.etiqueta_semana(anteriores[-1]).split(" ·")[0] if anteriores else ""
recientes = [k for k in semanas if k <= semana][-12:]
VACIO = "#E8E8ED"


def puntos(marcar: set, color: str, titulo: str) -> str:
    return C.puntos24([color if c in marcar else VACIO for c in orden_prov], titulo)


def serie_conteo(nivel: str) -> list[int]:
    return a[a.nivel_riesgo == nivel].groupby("semana_key").size().reindex(recientes, fill_value=0).tolist()


def spark(valores, color, titulo, ancho=84) -> str:
    return f'<span class="spark">{C.sparkline(valores, color, titulo, ancho, 26)}<small>últimas {len(valores)} sem.</small></span>'


# Exportación de las 24 provincias (acción de página, secundaria)
tabla = pd.DataFrame({
    "puesto": range(1, len(actual) + 1),
    "provincia": actual.provincia_cod.map(lambda c: PROVINCIAS[c][0]),
    "nivel": actual.nivel_riesgo.fillna("sin dato"),
    "tasa_predicha_100k": actual.tasa_100k.round(2) if DENGUE else None,
    "probabilidad": actual.prob_brote.round(3),
    "semana": carga.etiqueta_semana(semana), "fuente": "demostración (sintético)" if fuente == "demo" else "modelo vía Kafka",
}).dropna(axis=1, how="all")
acciones.download_button("Exportar CSV", tabla.to_csv(index=False).encode("utf-8"), icon=":material/download:",
                         file_name=f"panorama_{enfermedad}_{semana}.csv", mime="text/csv", type="secondary")

# ================================================================== indicadores
n_alto = conteo.get("alto", 0)
altos = set(actual.provincia_cod[actual.nivel_riesgo == "alto"])
k1, k2, k3, k4 = st.columns(4, gap="medium")
with k1, C.tarjeta("alto", "kpi"):
    det = (C.delta(n_alto - int((previa.nivel_riesgo == "alto").sum()), f"respecto a {ref_previa}")
           if previa is not None and len(previa) else "sin semana previa para comparar")
    C.kpi("triangle-alert", "Provincias en riesgo alto", str(n_alto), f"de {N}", det,
          puntos(altos, T.RIESGO["alto"], f"{n_alto} de {N} provincias en riesgo alto")
          + spark(serie_conteo("alto"), T.RIESGO["alto"], "Provincias en riesgo alto por semana"), color_icono=T.RIESGO["alto"])
with k2, C.tarjeta("medio", "kpi"):
    nivel2 = "medio" if DENGUE else "bajo"
    marc = set(actual.provincia_cod[actual.nivel_riesgo == nivel2])
    if DENGUE:
        det = (C.delta(len(marc) - int((previa.nivel_riesgo == "medio").sum()), f"respecto a {ref_previa}")
               if previa is not None and len(previa) else "tasa predicha sobre el p75 de la provincia")
        C.kpi("activity", "Provincias en riesgo medio", str(len(marc)), f"de {N}", det,
              puntos(marc, T.RIESGO["medio"], f"{len(marc)} de {N} provincias en riesgo medio")
              + spark(serie_conteo("medio"), T.RIESGO["medio"], "Provincias en riesgo medio por semana"), color_icono=T.RIESGO["medio"])
    else:
        C.kpi("shield-check", "Provincias sin alerta", str(len(marc)), f"de {N}", "probabilidad bajo el umbral del modelo",
              puntos(marc, T.RIESGO["bajo"], f"{len(marc)} de {N} provincias sin alerta"), color_icono=T.RIESGO["bajo"])
with k3, C.tarjeta("sube", "kpi"):
    if previa is not None and len(previa):
        antes = previa.set_index("provincia_cod")["tasa_100k" if DENGUE else "prob_brote"]
        ahora = actual.set_index("provincia_cod")["valor"]
        dif = (ahora - antes.reindex(ahora.index)).dropna()
        suben = set(dif[dif > (0.5 if DENGUE else 0.01)].index)
        C.kpi("trending-up", "Pronóstico en aumento", str(len(suben)), f"de {N}",
              f"{'tasa predicha' if DENGUE else 'probabilidad'} mayor que en {ref_previa}",
              puntos(suben, T.LAVENDER_INK, f"{len(suben)} provincias con pronóstico en aumento"), color_icono=T.LAVENDER_INK)
    else:
        C.kpi("trending-up", "Pronóstico en aumento", "—", detalle="sin semana previa para comparar", color_icono=T.LAVENDER_INK)
with k4, C.tarjeta("lluvia", "kpi"):
    esta = ref = None
    if h is not None:
        esta = h.loc[h.semana_key == semana, "lluvia_mm"].mean()
        ref = h.loc[(h.semana_epi == semana % 100) & h.anio_epi.between(2020, 2024), "lluvia_mm"].mean()
    if esta is None or pd.isna(esta):
        C.kpi("cloud-rain", "Precipitación observada", "—", detalle="sin dato CHIRPS para esta semana", color_icono=T.TURQUESA_INK)
    else:
        det = ""
        if pd.notna(ref) and ref > 0:
            anom = (esta - ref) / ref
            det = (f'<b class="num">{"+" if anom >= 0 else "−"}{abs(anom) * 100:.0f} %</b> frente al promedio 2020–2024 '
                   f'({carga.num(ref, 0)} mm)')
        lluvia_rec = h[h.semana_key.isin(recientes)].groupby("semana_key").lluvia_mm.mean().reindex(recientes).tolist()
        C.kpi("cloud-rain", "Precipitación observada", carga.num(esta, 0), "mm", det,
              f'<span class="kpi-nota">media de las 24 provincias · CHIRPS</span>'
              + spark(lluvia_rec, T.TURQUESA, "Precipitación media por semana"), color_icono=T.TURQUESA_INK)

# ================================================================== mapa + ranking
sel = ss.get("prov_sel") if ss.get("prov_sel") in PROVINCIAS else (actual.provincia_cod.iloc[0] if len(actual) else "09")
c_mapa, c_rank = st.columns([7, 5], gap="medium")
with c_mapa, C.tarjeta("mapa", "apila"):
    C.card_cab("Distribución geográfica del riesgo", f"Pronóstico para {carga.horizonte(h, semana)}. "
               "Toca una provincia para seleccionarla.", C.origen_prediccion(fuente))
    fig = viz.mapa_riesgo(carga.geojson(), actual, enfermedad, seleccion=sel, alto=460, etiquetas=carga.anclas(),
                          rotular=list(actual.provincia_cod[actual.nivel_riesgo == "alto"].head(3)))
    evento = st.plotly_chart(fig, width="stretch", config={**tema.CONFIG_PLOTLY, "displayModeBar": False, "scrollZoom": False},
                             on_select="rerun", selection_mode="points", key=f"mapa_general_{sel}_{semana}_{enfermedad}")
    pts = (evento or {}).get("selection", {}).get("points", []) if evento else []
    if pts and pts[0].get("location") and pts[0]["location"] != sel:
        ss["prov_sel"] = pts[0]["location"]
        st.rerun()
    C.leyenda_riesgo(conteo, ("bajo", "medio", "alto", "sin dato") if DENGUE else ("bajo", "alto", "sin dato"))

with c_rank, C.tarjeta("ranking", "apila"):
    C.card_cab("Provincias prioritarias", "Las 10 con mayor tasa predicha (por 100 000 hab.)." if DENGUE
               else "Las 10 con mayor probabilidad de registrar casos.")
    top10 = actual.head(10)
    tope = float(top10.valor.max() or 1)
    filas = []
    for i, r in enumerate(top10.itertuples(), 1):
        nivel = r.nivel_riesgo if pd.notna(r.nivel_riesgo) else "sin dato"
        celdas = {"nivel": C.nivel_html(nivel),
                  "valor": carga.num(r.tasa_100k) if DENGUE and pd.notna(r.tasa_100k) else
                  (f"{r.prob_brote * 100:.0f} %" if pd.notna(r.prob_brote) else "—")}
        filas.append({"cod": r.provincia_cod, "pos": i, "prov": PROVINCIAS[r.provincia_cod][0].replace(
            "Santo Domingo de los Tsáchilas", "Sto. Domingo"), "barra": (r.valor or 0) / tope,
            "color": T.RIESGO[nivel], "celdas": celdas})
    C.ranking(filas, [("nivel", "Nivel"), ("valor", "Tasa" if DENGUE else "Prob.")], seleccion=sel)
    p1, p2 = st.columns([1, 1], vertical_alignment="bottom")
    opciones = list(actual.provincia_cod) + [c for c in PROVINCIAS if c not in set(actual.provincia_cod)]
    elegida = p1.selectbox("Provincia seleccionada", opciones, index=opciones.index(sel),
                           format_func=lambda c: PROVINCIAS[c][0], key=f"gen_prov_{sel}")
    if elegida != sel:
        ss["prov_sel"] = elegida
        st.rerun()
    if p2.button("Explorar provincia", icon=":material/arrow_forward:", type="primary", width="stretch", key="ir_prov"):
        ss["prov_sel"] = sel
        st.switch_page(ss["paginas"]["territorial"])

# ================================================================== Esta semana en Ecuador (reglas fijas, deterministas)
C.seccion_pagina("Esta semana en Ecuador", "Hallazgos generados con reglas fijas a partir de las cifras de esta página. "
                 "Describen lo que muestran los datos; no son interpretaciones causales.",
                 f"Hallazgos epidemiológicos · {carga.etiqueta_semana(semana).replace(' · ', ' de ')}")
tiempo_pred = (f"{carga.etiqueta_semana(semana)} · " + ("niveles sintéticos de demostración" if fuente == "demo"
                                                        else "predicción del modelo vía Kafka"))
n1, n2 = st.columns([7, 5], gap="medium")
with n1, C.tarjeta("noticia_alerta"):
    nombres = [PROVINCIAS[c][0] for c in actual.provincia_cod if c in altos]
    if previa is not None and len(previa):
        antes = int((previa.nivel_riesgo == "alto").sum())
        d = n_alto - antes
        cambio = ("El mismo número que la semana anterior." if d == 0 else
                  f"{abs(d)} {'más' if d > 0 else 'menos'} que en {ref_previa} ({antes}).")
    else:
        cambio = ""
    if n_alto:
        titulo = f"{n_alto} {'provincia presenta' if n_alto == 1 else 'provincias presentan'} riesgo alto"
        C.noticia("triangle-alert", "Alerta epidemiológica", T.RIESGO_INK["alto"], titulo,
                  cambio + (" Requieren atención prioritaria." if n_alto > 1 else " Requiere atención prioritaria."),
                  visual=puntos(altos, T.RIESGO["alto"], f"{n_alto} de 24 provincias en riesgo alto") + C.chips(nombres),
                  tiempo=tiempo_pred, grande=True)
    else:
        C.noticia("shield-check", "Sin alertas altas", T.RIESGO_INK["bajo"], "Ninguna provincia en riesgo alto",
                  cambio + " Ninguna supera el umbral de alerta del modelo esta semana.", tiempo=tiempo_pred, grande=True)
    if st.button("Explorar provincias", icon=":material/arrow_forward:", type="secondary", key="ir_terr_noticia"):
        st.switch_page(ss["paginas"]["territorial"])

top = actual.iloc[0] if len(actual) and pd.notna(actual.iloc[0].valor) else None
with n2, C.tarjeta("noticia_top"):
    if top is None:
        C.noticia("map-pin", "Pronóstico territorial", T.LAVENDER_INK, "Sin pronóstico disponible esta semana")
    else:
        serie_top = a[(a.provincia_cod == top.provincia_cod) & a.semana_key.isin(recientes)].sort_values("semana_key")
        valores = (serie_top.tasa_100k if DENGUE else serie_top.prob_brote * 100).tolist()
        siguen = [PROVINCIAS[c][0] for c in actual.provincia_cod.iloc[1:3]]
        C.noticia("map-pin", "Pronóstico territorial", T.LAVENDER_INK, PROVINCIAS[top.provincia_cod][0],
                  ("Mayor tasa predicha del país" if DENGUE else "Mayor probabilidad de casos del país")
                  + f", para {carga.horizonte(h, semana)}. Le siguen {' y '.join(siguen)}.",
                  cifra=(f'{carga.num(top.valor)}<small> por 100 000 hab.</small>' if DENGUE
                         else f'{top.valor * 100:.0f} %<small> de probabilidad</small>'),
                  visual=spark(valores, T.LAVENDER_INK, "Evolución del pronóstico de la provincia", 160),
                  tiempo=tiempo_pred)

columnas = [6, 6] if fuente != "kafka" else [4, 4, 4]
filas_n = st.columns(columnas, gap="medium")
with filas_n[0], C.tarjeta("noticia_cambios"):
    if previa is not None and len(previa):
        antes_alto = set(previa.provincia_cod[previa.nivel_riesgo == "alto"])
        entran = [PROVINCIAS[c][0] for c in actual.provincia_cod if c in altos - antes_alto]
        salen = [PROVINCIAS[c][0] for c in previa.provincia_cod if c in antes_alto - altos]
        if entran or salen:
            partes = []
            if entran:
                partes.append(f"{len(entran)} {'entra' if len(entran) == 1 else 'entran'}")
            if salen:
                partes.append(f"{len(salen)} {'sale' if len(salen) == 1 else 'salen'}")
            vis = ""
            if entran:
                vis += f'<div class="mini-cab">{C.delta(len(entran), "entran al riesgo alto")}</div>' + C.chips(entran)
            if salen:
                vis += f'<div class="mini-cab">{C.delta(-len(salen), "salen del riesgo alto")}</div>' + C.chips(salen)
            C.noticia("trending-up", "Cambios de nivel", T.INK_2, f"{' y '.join(partes)} del riesgo alto respecto a {ref_previa}",
                      visual=vis, tiempo=tiempo_pred)
        else:
            C.noticia("minus", "Cambios de nivel", T.INK_2, f"Las mismas provincias en riesgo alto que en {ref_previa}",
                      tiempo=tiempo_pred)
    else:
        C.noticia("minus", "Cambios de nivel", T.INK_2, "Primera semana disponible: no hay semana previa para comparar")
with filas_n[1], C.tarjeta("noticia_region"):
    reg_alto = pd.Series([PROVINCIAS[c][3] for c in altos], dtype=object).value_counts()
    filas_r = [(T.REGION_NOMBRE[r], int(reg_alto.get(r, 0)), T.REGION[r], str(int(reg_alto.get(r, 0))))
               for r in T.ORDEN_REGIONES]
    if n_alto:
        lider = reg_alto.index[0]
        tit = (f"La {T.REGION_NOMBRE[lider]} concentra {reg_alto.iloc[0]} de las {n_alto} provincias en riesgo alto"
               if reg_alto.iloc[0] > 1 and (len(reg_alto) == 1 or reg_alto.iloc[0] > reg_alto.iloc[1])
               else "Las provincias en riesgo alto se reparten entre regiones")
    else:
        tit = "Ninguna región tiene provincias en riesgo alto"
    C.noticia("compass", "Distribución regional", T.INK_2, tit, visual=C.barras_comparadas(filas_r, "provincias"),
              tiempo="Provincias en riesgo alto por región natural")
if fuente == "kafka":
    with filas_n[2], C.tarjeta("noticia_feed"):
        ult = a.dropna(subset=["recibido_en"]).sort_values("recibido_en", ascending=False).head(5)
        if ult.empty:
            C.noticia("radio-tower", "Últimas alertas recibidas", T.LAVENDER_INK, "Aún no llegan mensajes")
        else:
            filas_html = "".join(
                f'<div class="fila"><span class="hora">{r.recibido_en:%H:%M:%S}</span>'
                f'<span>{PROVINCIAS[r.provincia_cod][0]}</span><span>{C.nivel_html(r.nivel_riesgo)}</span></div>'
                for r in ult.itertuples())
            C.noticia("radio-tower", "Últimas alertas recibidas", T.LAVENDER_INK, "Mensajes del tópico alertas-riesgo",
                      visual=f'<div class="feed">{filas_html}</div>', tiempo="Reproducción histórica: no es vigilancia en vivo")
if st.button("Cómo se generan estas alertas", icon=":material/arrow_forward:", type="tertiary", key="ir_metodo"):
    st.switch_page(ss["paginas"]["datos"])
