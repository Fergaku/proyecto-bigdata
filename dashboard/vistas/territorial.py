"""Monitoreo territorial: explorar el riesgo PREDICHO y la situación OBSERVADA de cada provincia en el mapa."""
import pandas as pd
import streamlit as st

import carga
from provincias import PROVINCIAS
from ui import componentes as C
from ui import filtros as F
from ui import tema
from ui import tokens as T
from ui import viz

ctx = st.session_state["ctx"]
alertas, h, fuente = ctx["alertas"], ctx["historico"], ctx["fuente"]
ss = st.session_state
CFG = {**tema.CONFIG_PLOTLY, "displayModeBar": False, "scrollZoom": False}

# ------------------------------------------------------------------ encabezado + barra de filtros
cab = st.container()
with C.barra_filtros("territorial"):
    f1, f2, fs, f3, f4 = st.columns([4, 3, 0.4, 3, 4], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    semana, semanas = F.semana(f2, alertas, enfermedad, ":material/calendar_month: Semana")
    C.separador_filtros(fs)
    region = F.region(f3)
    en_region = F.provincias_de(region)
    a = alertas[alertas.enfermedad == enfermedad]
    actual = a[a.semana_key == semana]
    DENGUE = enfermedad == "dengue"
    actual = actual.assign(valor=actual.tasa_100k if DENGUE else actual.prob_brote).sort_values("valor", ascending=False)
    cand = [c for c in actual.provincia_cod if c in en_region]
    sel = F.provincia(f4, en_region, cand[0] if cand else en_region[0])
with cab:
    C.cabecera("map", "Monitoreo", "Explorar por provincia",
               "Pronóstico de riesgo y datos observados de cada provincia, en el mapa y en el tiempo"
               + (f' · <span class="num">{carga.etiqueta_semana(semana)}</span> ({carga.fechas_semana(h, semana)})' if semana else "")
               + ".")
C.requiere_alertas(ctx, semana)
fuera = set(PROVINCIAS) - set(en_region)
etq_sem = carga.etiqueta_semana(semana)
m, _ = carga.metricas()
umbral = None
if fuente == "kafka" and m:  # umbral real del modelo (solo tiene sentido con las alertas del modelo, no con la demo)
    clave, alg = ("dengue_alerta", "gbt") if DENGUE else ("lepto", "rf")
    umbral = m[clave][alg].get("umbral_elegido_en_2024_f2")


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
    CAPAS = ["Riesgo predicho", "Incidencia observada", "Casos observados", "Animación semanal"]
    capa = st.segmented_control("Capa del mapa", CAPAS, default="Riesgo predicho", key="terr_capa",
                                label_visibility="collapsed") or "Riesgo predicho"
    anclas = carga.anclas()
    rotular = [c for c in actual.provincia_cod if c in en_region][:3]
    if capa == "Riesgo predicho":
        C.seccion(f"Riesgo predicho para {carga.horizonte(h, semana)}", "Toca una provincia para ver su ficha.",
                  C.origen_prediccion(fuente))
        fig = viz.mapa_riesgo(carga.geojson(), actual, enfermedad, seleccion=sel, alto=500, atenuar=fuera,
                              etiquetas=anclas, rotular=rotular)
    elif capa == "Animación semanal":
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
        if capa == "Incidencia observada":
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
    if capa in ("Riesgo predicho", "Animación semanal"):
        C.leyenda_riesgo(None, ("bajo", "medio", "alto") if DENGUE else ("bajo", "alto"))
    elif h is not None and capa == "Incidencia observada":
        C.html(ley_incidencia(cortes, "por 100 000 hab."))
    elif h is not None:
        C.html(ley_casos(ref))
        if DENGUE:
            C.nota("Hasta 2025-SE20 son casos reportados por el MSP. Desde 2025-SE21 el MSP publica solo tasas: los casos "
                   "se estiman como tasa × población INEC / 100 000 y se dibujan como anillo.")

with c_ficha, C.tarjeta("ficha_terr", "apila"):
    fila = actual[actual.provincia_cod == sel]
    nombre, _, _, reg = PROVINCIAS[sel]
    C.html(f'<div class="prov-region">{T.REGION_NOMBRE[reg]} · {etq_sem}</div><div class="prov-nombre">{nombre}</div>')
    if fila.empty:
        C.html('<div class="vacio">Sin alerta para esta provincia en la semana elegida.</div>')
    else:
        f = fila.iloc[0]
        nivel = f.nivel_riesgo if pd.notna(f.nivel_riesgo) else "sin dato"
        puesto = list(actual.provincia_cod).index(sel) + 1
        C.html(f'<div class="ficha-nivel"><span class="nivel-chip" style="color:{T.RIESGO_INK[nivel]};background:'
               f'{viz._rgba(T.RIESGO[nivel], .12)}">{T.RIESGO_FORMA[nivel]} Riesgo {nivel}</span>'
               f'<span class="card-nota">Prioridad nacional <b class="num">{puesto}</b> de 24</span></div>')
        C.html(f'<div class="ficha-sub">{C.origen_prediccion(fuente)}</div>')
        filas = []
        if DENGUE:
            filas.append((f"Tasa predicha, {carga.horizonte(h, semana)}", f'{carga.num(f.tasa_100k)} <span style="color:{T.INK_MUTED}">'
                          f'por 100 000</span>' if pd.notna(f.tasa_100k) else "—"))
            filas.append(("Probabilidad de riesgo alto", f"{f.prob_brote * 100:.0f} %" if pd.notna(f.prob_brote) else "—"))
        else:
            filas.append((f"Probabilidad de casos, {carga.horizonte(h, semana)}",
                          f"{f.prob_brote * 100:.0f} %" if pd.notna(f.prob_brote) else "—"))
        C.ficha(filas)
        if h is not None:
            C.html(f'<div class="ficha-sub">{C.origen("observado", "MSP · CHIRPS")}</div>')
            col, _ = viz.VALOR_HIST[enfermedad]
            obs_p = h[(h.codigo_provincia == sel) & (h.semana_key <= semana)]
            con = obs_p.dropna(subset=[col])
            filas = []
            if len(con):
                o = con.iloc[-1]
                filas.append((f"Último dato ({carga.etiqueta_semana(int(o.semana_key)).split(' ·')[0]})",
                              f'{carga.num(o[col], 1 if DENGUE else 0)} <span style="color:{T.INK_MUTED}">'
                              f'{"por 100 000" if DENGUE else "casos"}</span>'))
            ll = obs_p.tail(4)
            if ll.lluvia_mm.notna().any():
                filas.append(("Lluvia, últimas 4 semanas", f"{carga.num(ll.lluvia_mm.sum(), 0)} mm"))
            C.ficha(filas)
        C.html(f'<div class="ficha-sub"><div class="card-titulo peq">Probabilidad predicha por semana</div>'
               f'<div class="card-nota">{"Línea punteada: umbral de alerta del modelo (validación 2024)." if umbral else "Salida de cada alerta recibida para esta provincia."}</div></div>')
        st.plotly_chart(viz.serie_probabilidad(a[a.provincia_cod == sel], semana, umbral, alto=170), width="stretch", config=CFG,
                        key="terr_serie")
        if st.button("Ver pronóstico detallado", icon=":material/arrow_forward:", icon_position="right", type="secondary",
                     key="ir_pronostico"):
            st.switch_page(ss["paginas"]["modelo"])

# ------------------------------------------------------------------ provincias en riesgo alto por semana
n_sem = a[a.nivel_riesgo == "alto"].groupby("semana_key").size()
n_act = int(n_sem.get(semana, 0))
previas = [k for k in semanas if k < semana]
det = C.delta(n_act - int(n_sem.get(previas[-1], 0)), "respecto a la semana anterior") if previas else ""
caja_t = C.tarjeta("tiempo_terr")
caja_t.__enter__()
C.card_cab("Provincias en riesgo alto por semana", "Toca una barra para cambiar la semana en toda la aplicación.",
           C.origen_prediccion(fuente))
C.html(f'<div class="cifra-cab"><span class="grande num">{n_act}</span><span class="peq">de 24 provincias en {etq_sem}</span>{det}</div>')
ev_t = st.plotly_chart(viz.linea_tiempo(a, semanas, semana), width="stretch", config=CFG, on_select="rerun",
                       selection_mode="points", key=f"terr_tiempo_{semana}_{enfermedad}")
caja_t.__exit__(None, None, None)
pts = (ev_t or {}).get("selection", {}).get("points", []) if ev_t else []
if pts:
    nueva = pts[0].get("customdata")
    if nueva and nueva != semana:
        ss["v_semana"] = nueva
        st.rerun()

# ------------------------------------------------------------------ comparación territorial (observado)
caja_c = C.tarjeta("comp_terr")
caja_c.__enter__()
unidad = "tasa semanal por 100 000 hab." if DENGUE else "casos semanales"
C.seccion("Comparación territorial", f"Últimas 104 semanas, misma escala en todas las provincias ({unidad}). "
          "Los cortes son semanas sin dato.", C.origen("observado", "gacetas MSP"))
if h is None:
    C.html('<div class="vacio">No se encontró la tabla histórica (HISTORICO_PATH).</div>')
else:
    sugeridas = [sel] + [c for c in actual.provincia_cod if c != sel and c in en_region][:2]
    elegidas = st.multiselect("Provincias a comparar (hasta 4)", sorted(PROVINCIAS, key=lambda c: PROVINCIAS[c][0]),
                              default=sugeridas, max_selections=4, format_func=lambda c: PROVINCIAS[c][0], key=f"terr_comp_{sel}")
    if elegidas:
        st.plotly_chart(viz.multiples(h, elegidas, enfermedad, semana), width="stretch", config=CFG, key="terr_mult")
        with st.expander("Cómo se calcula", icon=":material/info:"):
            C.html('<div class="texto">' + (
                "Hasta 2025-SE20: casos semanales del MSP divididos para la población INEC (rev. 2024) × 100 000. "
                "Desde 2025-SE21 el MSP publica directamente la tasa y se usa esa cifra. Son semanas de reporte, no de inicio "
                "de síntomas." if DENGUE else
                "Casos semanales = diferencia entre acumulados de gacetas consecutivas (semana de reporte). Hasta 2022 la gaceta "
                "cuenta «confirmados»; desde 2023, los códigos A270–A279, por eso los niveles no son comparables entre ambos "
                "periodos.") + "</div>")
caja_c.__exit__(None, None, None)
