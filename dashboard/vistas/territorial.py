"""Explorar por provincia: el riesgo PREDICHO y la situación OBSERVADA de cada provincia, en el mapa y en su perfil.

Perfil en pestañas: Resumen (condiciones analizadas en la semana de emisión) · Pronóstico de riesgo (lo que el modelo
emitió) · Historial de casos (observado) · Condiciones ambientales (observado, incluye casos vs lluvia). Lo conocido al
emitir el pronóstico se separa de lo observado después."""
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
CFG = {**tema.CONFIG_PLOTLY, "displayModeBar": False, "scrollZoom": False}

# ------------------------------------------------------------------ encabezado + barra de filtros
cab = st.container()
with C.barra_filtros("territorial"):
    f1, f2, fs, f3, f4 = st.columns([4, 3, 0.4, 3, 4], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    semana, semanas = F.semana(f2, alertas, enfermedad)
    C.separador_filtros(fs)
    region = F.region(f3)
    en_region = F.provincias_de(region)
    a = alertas[alertas.enfermedad == enfermedad]
    actual = a[a.semana_key == semana]
    DENGUE = enfermedad == "dengue"
    actual = actual.assign(valor=actual.prob_brote).sort_values("valor", ascending=False)
    cand = [c for c in actual.provincia_cod if c in en_region]
    sel = F.provincia(f4, en_region, cand[0] if cand else en_region[0])
with cab:
    acc = C.cabecera("map", "Monitoreo", "Explorar por provincia",
                     "¿Qué riesgo tiene cada provincia, qué condiciones analizó el modelo y qué se observó?", 3)
    if acc.button("Volver al Panorama", icon=":material/arrow_back:", type="secondary", key="volver_panorama",
                  help="Regresa al mapa nacional con la misma enfermedad y semana."):
        st.switch_page(ss["paginas"]["general"])
C.requiere_alertas(ctx, semana)
fuera = set(PROVINCIAS) - set(en_region)
etq_sem = carga.semana_legible(h, semana)
NOMBRE_ENF = "dengue" if DENGUE else "leptospirosis"
# Umbrales reales del modelo: solo tienen sentido con las alertas del modelo, no con la demo sintética
umbral = carga.umbrales(enfermedad) if fuente == "kafka" else None


def ley_incidencia(cortes, unidad):
    sec = T.SECUENCIAL[1:]
    marcas = ["0"] + [carga.num(c, 1 if c < 10 else 0) for c in cortes]
    escala = "".join(f'<i style="background:{c}"></i>' for c in sec)
    etqs = "".join(f"<span>{x}</span>" for x in marcas[1:])
    return (f'<div class="ley-mapa"><span class="grupo"><span class="caja" style="background:{viz.SIN_DATO_MAPA}"></span>Sin dato</span>'
            f'<span class="grupo"><span class="caja" style="background:{viz.CERO}"></span>0</span>'
            f'<span class="grupo"><span>Menor</span><span><span class="escala">{escala}</span>'
            f'<span class="escala-etq" style="padding:0 30px 0 26px">{etqs}</span></span><span>Mayor</span></span>'
            f'<span>{unidad}</span></div>')


def ley_casos(ref):
    vals = sorted({max(1, int(float(f"{ref * f:.1g}"))) for f in (0.1, 0.4, 1.0)})
    circ = "".join(
        f'<span class="grupo"><svg width="{viz.diametro(v, ref) + 2:.0f}" height="{viz.diametro(v, ref) + 2:.0f}">'
        f'<circle cx="{viz.diametro(v, ref) / 2 + 1:.1f}" cy="{viz.diametro(v, ref) / 2 + 1:.1f}" r="{viz.diametro(v, ref) / 2:.1f}" '
        f'fill="{viz._rgba(T.ROSE_INK, .55)}" stroke="white"/></svg><span class="num">{carga.num(v, 0)}</span></span>' for v in vals)
    return (f'<div class="ley-mapa">{circ}<span>casos en la semana · mayor tamaño = más casos</span>'
            f'<span class="grupo"><svg width="14" height="14"><circle cx="7" cy="7" r="6" fill="{viz._rgba(T.ROSE_INK, .55)}"/></svg>reportados</span>'
            f'<span class="grupo"><svg width="14" height="14"><circle cx="7" cy="7" r="5.5" fill="none" stroke="{T.ROSE_INK}" stroke-width="1.8"/></svg>estimados</span>'
            f'<span class="grupo"><span style="color:{T.INK_MUTED}">—</span>0 casos</span>'
            f'<span class="grupo"><span class="caja" style="background:{viz.SIN_DATO_MAPA}"></span>Sin dato</span></div>')


# ------------------------------------------------------------------ mapa (capas) + ficha
C.aviso_fuente(fuente, ctx["error"])
c_mapa, c_ficha = st.columns([7, 4], gap="medium")
with c_mapa, C.tarjeta("mapa_terr", "apila"):
    CAPAS = ["Riesgo", "Incidencia", "Casos", "Lluvia", "Agua (S1)", "Animación"]
    capa = st.segmented_control("Capa del mapa", CAPAS, default="Riesgo", key="terr_capa",
                                label_visibility="collapsed",
                                help="Riesgo = pronóstico del modelo. Las demás capas son datos observados de la semana "
                                     "consultada.") or "Riesgo"
    anclas = carga.anclas()
    rotular = [c for c in actual.provincia_cod if c in en_region][:3]
    if capa == "Riesgo":
        C.seccion(f"Riesgo predicho para {carga.horizonte(h, semana)}", "Toca una provincia para ver su ficha.",
                  C.origen_prediccion(fuente))
        fig = viz.mapa_riesgo(carga.geojson(), actual, enfermedad, seleccion=sel, alto=500, atenuar=fuera,
                              etiquetas=anclas, rotular=rotular)
    elif capa == "Animación":
        C.seccion("Riesgo predicho, semana a semana", "Cada provincia es una rejilla de puntos del color de su nivel. "
                  "Reproducir recorre todas las semanas con alerta.", C.origen_prediccion(fuente))
        fig = None
        st.plotly_chart(viz.mapa_puntos(carga.puntos(), a, semanas, semana, enfermedad, alto=540), width="stretch",
                        config=CFG, key="terr_puntos")
    elif h is None:
        fig = None
        C.html('<div class="vacio">No se encontró la tabla histórica (HISTORICO_PATH).</div>')
    else:
        obs = h[h.semana_key == semana].set_index("codigo_provincia")
        if capa in ("Lluvia", "Agua (S1)"):
            col = "lluvia_mm" if capa == "Lluvia" else "s1_agua_nueva_pct"
            unidad_c = "mm en la semana" if capa == "Lluvia" else "% del área con agua nueva"
            marca = C.origen("observado", "CHIRPS" if capa == "Lluvia" else "Sentinel-1 (GEE)")
            C.seccion(f"{'Lluvia registrada' if capa == 'Lluvia' else 'Agua superficial nueva'} · {etq_sem}",
                      ("Precipitación acumulada en la semana, promedio de la provincia." if capa == "Lluvia" else
                       "Porcentaje del área con agua nueva frente a la referencia seca 2018–2019 (radar Sentinel-1). "
                       "En la Sierra el radar tiene más ruido; los picos de Los Ríos a fin de año pueden ser arrozales.")
                      + " Clases fijas (quintiles 2020–2026), comparables entre semanas.", marca)
            cortes = viz.cortes_incidencia(h, col)
            fig = viz.mapa_incidencia(carga.geojson(), obs[col], cortes, unidad_c, etq_sem, seleccion=sel, alto=500,
                                      atenuar=fuera, etiquetas=anclas,
                                      rotular=[c for c in obs[col].dropna().sort_values(ascending=False).index if c in en_region][:3])
        elif capa == "Incidencia":
            col = "dengue_tasa_semana" if DENGUE else "lepto_tasa_semana"
            marca = C.origen("observado", "gacetas MSP") if DENGUE else C.origen("derivado", "casos MSP / población INEC")
            C.seccion(f"Incidencia observada · {etq_sem}", "Casos por 100 000 hab. en la semana de reporte. "
                      "Clases fijas (quintiles 2020–2026), comparables entre semanas.", marca)
            nota_tip = obs.dengue_fuente_tasa.to_dict() if DENGUE else None
            cortes = viz.cortes_incidencia(h, col)
            fig = viz.mapa_incidencia(carga.geojson(), obs[col], cortes, "por 100 000 hab.", etq_sem, seleccion=sel,
                                      alto=500, atenuar=fuera, etiquetas=anclas,
                                      rotular=[c for c in obs[col].dropna().sort_values(ascending=False).index if c in en_region][:3],
                                      nota_tip=nota_tip)
        else:
            col = "dengue_casos_mapa" if DENGUE else "lepto_casos_semana"
            est = obs.dengue_casos_estimado if DENGUE else pd.Series(False, index=obs.index)
            hay_est = bool(est.fillna(False).any())
            marca = C.origen("estimado", "tasa MSP × población INEC") if hay_est else C.origen("observado", "gacetas MSP")
            C.seccion(f"Casos observados · {etq_sem}", "Un símbolo por provincia, en un punto representativo; no es la "
                      "ubicación de los casos (el dato es provincial).", marca)
            ref = float(h[col][h[col] > 0].quantile(0.99)) if (h[col] > 0).any() else 1.0
            fig = viz.mapa_casos(carga.geojson(), anclas, obs[col], est.fillna(False), ref, etq_sem, seleccion=sel,
                                 alto=500, atenuar=fuera,
                                 rotular=[c for c in obs[col].dropna().sort_values(ascending=False).index if c in en_region][:3])
        if obs.reindex(list(PROVINCIAS))[col].isna().all():
            C.nota(f"No hay datos observados para {etq_sem}: la gaceta de esa semana no está disponible o no se pudo leer.")
    if fig is not None:
        ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points",
                             key=f"terr_mapa_{capa}_{sel}_{semana}_{region}_{enfermedad}")
        pts = (ev or {}).get("selection", {}).get("points", []) if ev else []
        if pts and pts[0].get("location") and pts[0]["location"] != sel:
            ss["prov_sel"] = pts[0]["location"]
            st.rerun()
    if capa in ("Riesgo", "Animación"):
        C.leyenda_riesgo(None, ("bajo", "medio", "alto"))
    elif h is not None and capa == "Incidencia":
        C.html(ley_incidencia(cortes, "por 100 000 hab."))
    elif h is not None and capa in ("Lluvia", "Agua (S1)"):
        C.html(ley_incidencia(cortes, "mm" if capa == "Lluvia" else "% del área"))
    elif h is not None:
        C.html(ley_casos(ref))
        if DENGUE:
            C.nota("Hasta 2025-SE20 son casos reportados por el MSP. Desde 2025-SE21 el MSP publica solo tasas: los casos "
                   "se estiman como tasa × población INEC / 100 000 y se dibujan como anillo.")

nombre, _, _, reg = PROVINCIAS[sel]
with c_ficha, C.tarjeta("ficha_terr", "apila"):
    fila = actual[actual.provincia_cod == sel]
    C.html(f'<div class="prov-region">{T.REGION_NOMBRE[reg]} · {NOMBRE_ENF}</div><div class="prov-nombre">{nombre}</div>')
    if fila.empty:
        C.html('<div class="vacio">Sin pronóstico para esta provincia en la semana elegida.</div>')
    else:
        f = fila.iloc[0]
        nivel = f.nivel_riesgo if pd.notna(f.nivel_riesgo) else "sin dato"
        puesto = list(actual.provincia_cod).index(sel) + 1
        # Protagonista: probabilidad + nivel, sobre la escala real de umbrales del modelo de esta enfermedad
        prob_txt = f"{f.prob_brote * 100:.0f}" if pd.notna(f.prob_brote) else "—"
        C.html(f'<div class="ficha-prob"><span class="fp-num num">{prob_txt}<small>%</small></span>'
               f'<span class="fp-txt"><span class="nivel-chip" style="color:{T.RIESGO_INK[nivel]};background:'
               f'{viz._rgba(T.RIESGO[nivel], .12)}">{T.RIESGO_FORMA[nivel]} Riesgo {nivel}</span>'
               f'<span class="card-nota">probabilidad de brote · puesto <b class="num">{puesto}</b> de 24</span></span></div>')
        # Dengue y leptospirosis lado a lado: cada una con su propio modelo y sus propios cortes
        comp = []
        for enf, etq_enf in (("dengue", "Dengue"), ("leptospirosis", "Leptospirosis")):
            fe = alertas[(alertas.enfermedad == enf) & (alertas.semana_key == semana) & (alertas.provincia_cod == sel)]
            ue = carga.umbrales(enf) or {}
            pe = fe.iloc[0].prob_brote if len(fe) else None
            ne = fe.iloc[0].nivel_riesgo if len(fe) and pd.notna(fe.iloc[0].nivel_riesgo) else "sin dato"
            comp.append(f'<div class="fc-enf{" act" if enf == enfermedad else ""}"><div class="fc-cab"><b>{etq_enf}</b>'
                        f'{C.nivel_html(ne)}</div>{C.barra_umbrales(pe, ue.get("medio"), ue.get("alto"), compacta=True)}</div>')
        C.html('<div class="ficha-comp"><div class="fc-tit">Las dos enfermedades, cada una con sus umbrales</div>'
               + "".join(comp) + "</div>")
        C.html(f'<div class="ficha-sub">{C.origen_prediccion(fuente)}</div>')
        filas = [("Semana consultada", etq_sem),
                 ("Pronóstico para", carga.horizonte(h, semana))]
        if DENGUE and pd.notna(f.tasa_100k):
            filas.append(("Tasa estimada (regresión)", f'{carga.num(f.tasa_100k)} <span style="color:{T.INK_MUTED}">por 100 000</span>'))
        C.ficha(filas)
        C.nota("«Brote» = superar el canal endémico de la provincia (media + 2 desviaciones estándar de esa semana "
               "del año en 2020–2024). Es una probabilidad, no una medida de gravedad clínica.")

# ------------------------------------------------------------------ perfil de la provincia (pestañas)
C.seccion_pagina(f"Perfil de {nombre}", "Lo que el modelo sabía al emitir el pronóstico, lo que predijo y lo observado.",
                 f"{T.REGION_NOMBRE[reg]} · {NOMBRE_ENF}")
t_res, t_pro, t_his, t_amb = st.tabs([":material/dashboard: Resumen", ":material/speed: Pronóstico de riesgo",
                                     ":material/show_chart: Historial de casos", ":material/water_drop: Condiciones ambientales"])
hp = h[h.codigo_provincia == sel].sort_values("semana_key") if h is not None else None
anios_h = sorted(h.anio_epi.unique().tolist()) if h is not None else []

with t_res, C.tarjeta("perfil_resumen"):
    C.card_cab("Condiciones analizadas en la semana de emisión",
               f"Entradas que usó el modelo para {etq_sem}, comparadas con la misma semana del año en 2020–2024. "
               "Solo datos disponibles hasta esa semana.", C.origen("observado", "MSP · CHIRPS · ERA5 · Sentinel-1 · INEC"))
    if hp is None or semana not in set(hp.semana_key):
        C.html('<div class="vacio">No hay datos observados de esta provincia para la semana consultada.</div>')
    else:
        hasta = hp[hp.semana_key <= semana]
        ult12 = hasta.tail(12)
        fila_t = hasta.iloc[-1]
        misma = h[(h.codigo_provincia == sel) & (h.semana_epi == semana % 100) & h.anio_epi.between(2020, 2024)]
        col_enf = "dengue_tasa_semana" if DENGUE else "lepto_casos_semana"
        variables = [
            ("Lluvia de la semana", "lluvia_mm", "mm", 0),
            ("Lluvia de las últimas 4 semanas", "lluvia_4sem_mm", "mm", 0),
            ("Agua superficial nueva (Sentinel-1)", "s1_agua_nueva_pct", "% del área", 1),
            ("Temperatura media", "temperatura_media_c", "°C", 1),
            ("Humedad relativa media", "humedad_relativa_media_pct", "%", 0),
            ("Tasa de dengue de la semana" if DENGUE else "Casos de leptospirosis de la semana", col_enf,
             "por 100 000" if DENGUE else "casos", 1 if DENGUE else 0),
        ]
        filas_html = []
        for etq, col, uni, dec in variables:
            v = fila_t.get(col)
            ref = misma[col].mean() if col in misma else float("nan")
            if pd.isna(v):
                prev = hasta[col].dropna()
                if len(prev):
                    k_ult = int(hasta.loc[prev.index[-1], "semana_key"])
                    val = f'{carga.num(prev.iloc[-1], dec)} <small>{uni}</small>'
                    comp = f'<span class="muted">sin dato esa semana; último dato: {carga.semana_corta(h, k_ult)}</span>'
                else:
                    val, comp = "—", '<span class="muted">sin dato</span>'
            else:
                val = f'{carga.num(v, dec)} <small>{uni}</small>'
                if pd.notna(ref) and ref != 0:
                    dif = (v - ref) / abs(ref)
                    comp = (f'{"+" if dif >= 0 else "−"}{abs(dif) * 100:.0f} % frente a su promedio '
                            f'({carga.num(ref, dec)})') if abs(dif) >= 0.05 else f"similar a su promedio ({carga.num(ref, dec)})"
                else:
                    comp = '<span class="muted">sin referencia</span>'
            sp = C.sparkline(ult12[col].tolist(), T.INK_2, f"{etq}, últimas 12 semanas", 110, 24)
            filas_html.append(f'<div class="ctx-fila"><span class="ctx-etq">{etq}</span><span class="ctx-val num">{val}</span>'
                              f'<span class="ctx-comp">{comp}</span><span class="ctx-sp">{sp}</span></div>')
        dens = fila_t.get("densidad_hab_km2")
        if pd.notna(dens):
            rk = h[h.semana_key == semana].set_index("codigo_provincia").densidad_hab_km2.rank(ascending=False)
            filas_html.append(f'<div class="ctx-fila"><span class="ctx-etq">Densidad poblacional (INEC)</span>'
                              f'<span class="ctx-val num">{carga.num(dens, 0)} <small>hab./km²</small></span>'
                              f'<span class="ctx-comp">puesto {int(rk.get(sel, 0))} de 24 provincias</span><span class="ctx-sp"></span></div>')
        clave = [("cloud-rain", "Lluvia de la semana", "lluvia_mm", "mm", 0),
                 ("droplets", "Humedad relativa", "humedad_relativa_media_pct", "%", 0),
                 ("layers", "Agua superficial nueva", "s1_agua_nueva_pct", "% del área", 1),
                 ("activity", "Tasa de dengue" if DENGUE else "Casos de leptospirosis", col_enf,
                  "por 100 000" if DENGUE else "casos", 1 if DENGUE else 0)]
        items = []
        for ico, etq, col, uni, dec in clave:
            v, ref = fila_t.get(col), (misma[col].mean() if col in misma else float("nan"))
            items.append(C.comparacion_historica(ico, etq, v, ref, uni, dec))
        C.html('<div class="cond-clave">' + "".join(items) + '</div>')
        C.html('<div class="ctx"><div class="ctx-fila cab"><span>Variable</span><span>Valor</span>'
               '<span>Comparación con la misma semana, 2020–2024</span><span>12 semanas hasta la consultada</span></div>'
               + "".join(filas_html) + "</div>")
        C.html(f'<div class="ctx-aviso">{svg("info", 15)}<span><b>Contexto observado, no la explicación del modelo.</b> '
               'No indica causa. La importancia de variables (Pronóstico › Detalles técnicos) es global. Casos por semana '
               'de reporte.</span></div>')

with t_pro, C.tarjeta("perfil_pronostico"):
    C.card_cab("Probabilidad de brote emitida cada semana",
               f"Cada punto es un pronóstico emitido esa semana para las semanas 2 a 4 siguientes. "
               + ("Líneas punteadas: umbrales medio y alto del modelo." if umbral else
                  "Con la demostración no se dibujan umbrales (son del modelo real)."), C.origen_prediccion(fuente))
    a_p = a[(a.provincia_cod == sel) & (a.semana_key <= semana)]
    etqs = {k: carga.fechas_semana(h, k).split(" –")[0] or carga.etiqueta_semana(k) for k in a_p.semana_key}
    st.plotly_chart(viz.serie_probabilidad(a_p, semana, umbral, alto=230, etiquetas=etqs), width="stretch", config=CFG,
                    key="terr_serie")
    if umbral:
        regla = ("proporción de brotes del entrenamiento" if umbral.get("regla") == "proporcion"
                 else "mejor F2 y mejor F1")
        C.nota(f"Modelo {umbral['algoritmo'].upper()} · umbral medio {umbral['medio'] * 100:.0f} % · umbral alto "
               f"{umbral['alto'] * 100:.0f} % ({regla}, elegidos en la validación 2023–2024).")

    # Explicación local (SHAP): qué familias de variables subieron o bajaron ESTA probabilidad en el modelo
    C.card_cab("Qué pesó en esta predicción",
               f"Aporte de cada grupo de variables a la probabilidad de {etq_sem}, en puntos porcentuales. "
               "Explica el cálculo del modelo, no las causas del brote.", C.origen("derivado", "SHAP sobre el modelo"))
    sh = carga.shap(enfermedad)
    f_sh = sh[(sh.provincia_cod == sel) & (sh.semana_key == semana)] if sh is not None else None
    f_al = a[(a.provincia_cod == sel) & (a.semana_key == semana)]
    if sh is None:
        C.html('<div class="vacio">Aún no se han calculado las explicaciones (spark/explicar_shap.py).</div>')
    elif f_sh.empty:
        C.html('<div class="vacio">Sin explicación para esta provincia y semana.</div>')
    elif len(f_al) and pd.notna(f_al.iloc[0].prob_brote) and abs(f_sh.iloc[0].prob_modelo - f_al.iloc[0].prob_brote) > 0.002:
        # el CSV se generó con otra versión del modelo: no se muestra una explicación que no corresponde
        C.html('<div class="vacio">La explicación guardada corresponde a otra versión del modelo; vuelve a correr '
               'spark/explicar_shap.py.</div>')
    else:
        C.html(C.aportes_shap(f_sh.iloc[0], viz.nombre_variable))
    k_h = carga.horizonte_claves(h, semana)
    if hp is not None and k_h:
        with st.expander("Ver lo que se observó después (retrospectivo, no disponible al emitir)", icon=":material/history:"):
            col_enf = "dengue_tasa_semana" if DENGUE else "lepto_casos_semana"
            obs_h = hp[hp.semana_key.between(*k_h)]
            if obs_h[col_enf].notna().any():
                txt = ", ".join(f"{carga.fechas_semana(h, int(r.semana_key))}: {carga.num(r[col_enf], 1 if DENGUE else 0)}"
                                for _, r in obs_h.iterrows() if pd.notna(r[col_enf]))
                C.html(f'<div class="texto">{"Tasa por 100 000" if DENGUE else "Casos"} reportados en el periodo del '
                       f'pronóstico: {txt}.</div>')
            else:
                C.html('<div class="texto">Aún no hay datos observados para el periodo del pronóstico.</div>')
    if st.button("Ver cómo funciona el modelo", icon=":material/arrow_forward:", type="tertiary", key="ir_pronostico"):
        st.switch_page(ss["paginas"]["modelo"])

with t_his, C.tarjeta("comp_terr"):
    unidad = "tasa semanal por 100 000 hab." if DENGUE else "casos semanales"
    C.card_cab("Casos observados, comparados con otras provincias",
               f"Últimas 104 semanas hasta la consultada, misma escala en todas ({unidad}). Los cortes son semanas sin dato.",
               C.origen("observado", "gacetas MSP"))
    if h is None:
        C.html('<div class="vacio">No se encontró la tabla histórica (HISTORICO_PATH).</div>')
    else:
        sugeridas = [sel] + [c for c in actual.provincia_cod if c != sel and c in en_region][:2]
        elegidas = st.multiselect("Provincias a comparar (hasta 4)", sorted(PROVINCIAS, key=lambda c: PROVINCIAS[c][0]),
                                  default=sugeridas, max_selections=4, format_func=lambda c: PROVINCIAS[c][0],
                                  key=f"terr_comp_{sel}")
        if elegidas:
            st.plotly_chart(viz.multiples(h, elegidas, enfermedad, semana), width="stretch", config=CFG, key="terr_mult")
            with st.expander("Cómo se calcula", icon=":material/info:"):
                C.html('<div class="texto">' + (
                    "Hasta 2025-SE20: casos semanales del MSP divididos para la población INEC (rev. 2024) × 100 000. "
                    "Desde 2025-SE21 el MSP publica directamente la tasa y se usa esa cifra. Son semanas de reporte, no de "
                    "inicio de síntomas." if DENGUE else
                    "Casos semanales = diferencia entre acumulados de gacetas consecutivas (semana de reporte). Hasta 2022 la "
                    "gaceta cuenta «confirmados»; desde 2023, los códigos A270–A279, por eso los niveles no son comparables "
                    "entre ambos periodos.") + "</div>")

with t_amb, C.tarjeta("perfil_ambiente"):
    C.card_cab(f"Casos y lluvia en {nombre}", "Lluvia arriba y casos abajo, con el mismo eje de tiempo. Muestra si coinciden "
               "en el tiempo; no demuestra causa.", C.origen("observado", "MSP · CHIRPS"))
    if h is None:
        C.html('<div class="vacio">No se encontró la tabla histórica (HISTORICO_PATH).</div>')
    else:
        ini = ss.get("v_periodo_amb", (max(anios_h[0], semana // 100 - 1), semana // 100))
        per = st.select_slider("Periodo", options=anios_h, value=tuple(ini), key="w_periodo_amb",
                               on_change=lambda: ss.__setitem__("v_periodo_amb", ss["w_periodo_amb"]))
        f_sem = h.loc[h.semana_key == semana, "fecha_inicio"].min()

        def marcar(fig):
            if pd.notna(f_sem) and per[0] <= semana // 100 <= per[1]:
                fig.add_vline(x=f_sem.timestamp() * 1000, line=dict(color=T.LAVENDER_INK, width=1.2, dash="dot"))
            return fig
        st.plotly_chart(marcar(viz.lluvia_incidencia(h, sel, enfermedad, per, alto=420)), width="stretch", config=CFG,
                        key="terr_lluvia")
        C.nota("Línea punteada morada: semana consultada. Lo que está a su derecha se observó después de emitir el pronóstico.")
        C.card_cab("Otras condiciones ambientales", "Agua superficial nueva, temperatura y humedad en el mismo periodo.")
        st.plotly_chart(marcar(viz.series_ambientales(h, sel, per, alto=460)), width="stretch", config=CFG, key="terr_amb")
        C.nota("Temperatura y humedad: ERA5 (Open-Meteo) en un punto por provincia, que en la Sierra puede caer en "
               "páramo. Sentinel-1: sin observaciones dic-2021 a feb-2022 (falla del satélite S1B).")

# ------------------------------------------------------------------ provincias en riesgo alto por semana
n_sem = a[a.nivel_riesgo == "alto"].groupby("semana_key").size()
n_act = int(n_sem.get(semana, 0))
previas = [k for k in semanas if k < semana]
det = C.delta(n_act - int(n_sem.get(previas[-1], 0)), f"frente a {carga.semana_corta(h, previas[-1])}") if previas else ""
caja_t = C.tarjeta("tiempo_terr")
caja_t.__enter__()
C.card_cab("Provincias en riesgo alto por semana", "Toca una barra para cambiar la semana consultada en toda la aplicación.",
           C.origen_prediccion(fuente))
C.html(f'<div class="cifra-cab"><span class="grande num">{n_act}</span><span class="peq">de 24 provincias, semana del '
       f'{carga.fechas_semana(h, semana)}</span>{det}</div>')
ev_t = st.plotly_chart(viz.linea_tiempo(a, semanas, semana), width="stretch", config=CFG, on_select="rerun",
                       selection_mode="points", key=f"terr_tiempo_{semana}_{enfermedad}")
caja_t.__exit__(None, None, None)
pts = (ev_t or {}).get("selection", {}).get("points", []) if ev_t else []
if pts:
    nueva = pts[0].get("customdata")
    if nueva and nueva != semana:
        ss["v_semana"] = nueva
        st.rerun()
