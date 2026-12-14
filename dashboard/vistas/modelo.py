"""Pronóstico de riesgo: ¿qué riesgo se espera en cada provincia y cuánto podemos confiar en ese pronóstico?

Tres pestañas con revelación progresiva:
  1. Pronóstico por provincia — anillo de probabilidad, tasa predicha, prioridad nacional y comparación (depende de la fuente).
  2. Confiabilidad — rejillas de 100 unidades con lenguaje natural y la definición de «evento» de cada enfermedad.
  3. Detalles técnicos — métricas, modelo frente a persistencia, importancias, regresión y limitaciones.
Las métricas son reales (reports/modelos/metricas*.json) y no dependen de la fuente de alertas.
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

ctx = st.session_state["ctx"]
alertas, fuente, h = ctx["alertas"], ctx["fuente"], ctx["historico"]
ss = st.session_state
CFG = {**tema.CONFIG_PLOTLY, "displayModeBar": False}
m, archivo = carga.metricas()


def coma(v, d=2):
    return f"{v:.{d}f}".replace(".", ",")


def de100(x: float) -> int:
    return int(x * 100 + 0.5)


cab = st.container()
with C.barra_filtros("modelo"):
    f1, f2, f3, _ = st.columns([4, 3, 4, 1], vertical_alignment="bottom")
    enfermedad = F.enfermedad(f1)
    semana, semanas = F.semana(f2, alertas, enfermedad)
    DENGUE = enfermedad == "dengue"
    a = alertas[(alertas.enfermedad == enfermedad) & (alertas.semana_key == semana)].copy()
    a["valor"] = a.tasa_100k if DENGUE else a.prob_brote
    a = a.sort_values("valor", ascending=False, na_position="last").reset_index(drop=True)
    todas = sorted(PROVINCIAS, key=lambda c: PROVINCIAS[c][0])
    cod = F.provincia(f3, todas, a.provincia_cod.iloc[0] if len(a) else "09")
with cab:
    C.cabecera("gauge", "Monitoreo", "Pronóstico de riesgo",
               ("Probabilidad de que la incidencia de dengue alcance un nivel alto" if DENGUE else
                "Probabilidad de que se registren casos de leptospirosis")
               + (f" en {carga.horizonte(h, semana)}" if semana else " 2 a 4 semanas después de la alerta")
               + ", y cuánto podemos confiar en ese pronóstico.")

if m is None:
    C.html('<div class="vacio-bloque"><div class="vacio-titulo">No hay métricas</div><p>Esta vista lee el archivo '
           '<span class="mono">reports/modelos/metricas*.json</span> que genera <span class="mono">spark/entrenar_modelos.py</span>.'
           '</p></div>')
    st.stop()

# Modelos que usa spark/streaming_alertas.py por defecto: GBT (alerta dengue), RF (leptospirosis), RF (tasa).
clave, algoritmo = ("dengue_alerta", "gbt") if DENGUE else ("lepto", "rf")
bloque = m[clave]
mod = bloque[algoritmo]["prueba_2025_2026"]
base = bloque["linea_base_prueba"]
umbral = bloque[algoritmo].get("umbral_elegido_en_2024_f2", mod.get("umbral"))
EVENTO = ("la tasa de dengue sumada en las semanas t+2 a t+4 supera el percentil 90 de esa provincia en 2020–2023 "
          "(con un mínimo de 1 por 100 000 hab.)" if DENGUE else
          "se notifica al menos un caso de leptospirosis en la provincia en las semanas t+2 a t+4")

t1, t2, t3 = st.tabs(["Pronóstico por provincia", "Confiabilidad", "Detalles técnicos"])

# ================================================================== 1 · pronóstico por provincia
with t1:
    if semana is None:  # sin alertas: se explica aquí y las otras pestañas siguen disponibles
        k = ctx.get("consumidor")
        C.sin_alertas(fuente, k.error if k else None, carga.KAFKA_TOPIC, k.topico_existe if k else None)
    else:
        C.aviso_fuente(fuente, ctx["error"])
        fila = a[a.provincia_cod == cod]
        nombre, _, _, reg = PROVINCIAS[cod]
        c1, c2 = st.columns([7, 5], gap="medium")
        with c1, C.tarjeta("pron_prov"):
            C.html(f'<div class="card-cab"><div><div class="prov-region">{T.REGION_NOMBRE[reg]} · alerta de '
                   f'{carga.etiqueta_semana(semana)}</div><div class="prov-nombre">{nombre}</div></div>'
                   f'{C.origen_prediccion(fuente)}</div>')
            if fila.empty or pd.isna(fila.iloc[0].prob_brote):
                C.html('<div class="vacio">Sin pronóstico para esta provincia en la semana elegida.</div>')
            else:
                f = fila.iloc[0]
                nivel = f.nivel_riesgo if pd.notna(f.nivel_riesgo) else "sin dato"
                etiqueta = ({"alto": "Riesgo alto", "medio": "Riesgo medio", "bajo": "Riesgo bajo"}.get(nivel, "Sin dato") if DENGUE
                            else {"alto": "Alerta", "bajo": "Sin alerta"}.get(nivel, "Sin dato"))
                pct = f"{f.prob_brote * 100:.0f} %"
                titulo = ("Probabilidad de alcanzar un nivel alto de incidencia" if DENGUE
                          else "Probabilidad de registrar al menos un caso")
                C.html(f'<div class="anillo-bloque">{C.anillo(float(f.prob_brote), T.RIESGO[nivel], pct, etiqueta)}'
                       f'<div class="txt"><div class="tit">{titulo}</div><p>Entre {carga.horizonte(h, semana)}, es decir, de 2 a 4 semanas después '
                       f'de la alerta. El modelo marca <b>{etiqueta.lower()}</b> '
                       + (f'cuando esta probabilidad llega a {umbral * 100:.0f} % o más.' if fuente == "kafka" else
                          'según sus reglas; en modo demostración la cifra es sintética.') + '</p></div></div>')
                puesto = int(a.index[a.provincia_cod == cod][0]) + 1
                cifras = []
                if DENGUE and pd.notna(f.tasa_100k):
                    cifras.append(("Tasa predicha acumulada", f'{carga.num(f.tasa_100k)}<small>por 100 000 hab.</small>',
                                   "suma de las tres semanas"))
                cifras.append(("Prioridad nacional", f'{puesto}<small>de 24</small>',
                               "por tasa predicha" if DENGUE else "por probabilidad"))
                if h is not None:
                    col = "dengue_tasa_semana" if DENGUE else "lepto_casos_semana"
                    obs = h[(h.codigo_provincia == cod) & (h.semana_key <= semana)].dropna(subset=[col])
                    if len(obs):
                        o = obs.iloc[-1]
                        cifras.append(("Último dato observado", f'{carga.num(o[col], 1 if DENGUE else 0)}<small>'
                                       f'{"por 100 000" if DENGUE else "casos"}</small>',
                                       f'{carga.etiqueta_semana(int(o.semana_key))} · MSP'))
                C.html('<div class="cifras">' + "".join(
                    f'<div><div class="etq">{e}</div><div class="val num">{v}</div><div class="sub">{s}</div></div>'
                    for e, v, s in cifras) + "</div>")
        with c2, C.tarjeta("pron_que"):
            C.card_cab("¿Qué significa cada nivel?", "Reglas fijas del modelo, iguales para todas las provincias.")
            if DENGUE:
                filas = [("alto", "Alto", f"La probabilidad de que {EVENTO} es de {coma(umbral)} o más (umbral elegido en 2024 "
                                          "para no dejar pasar eventos)."),
                         ("medio", "Medio", "No llega al umbral anterior, pero la tasa predicha supera el percentil 75 de la "
                                            "provincia en 2020–2023."),
                         ("bajo", "Bajo", "Ninguna de las dos condiciones.")]
            else:
                filas = [("alto", "Alerta", f"La probabilidad de que {EVENTO} es de {coma(umbral)} o más."),
                         ("bajo", "Sin alerta", "La probabilidad queda bajo ese umbral. El modelo de leptospirosis solo distingue "
                                                "estos dos estados.")]
            C.html('<ul class="lista">' + "".join(
                f'<li><span class="forma" style="color:{T.RIESGO[n]}">{T.RIESGO_FORMA[n]}</span><div><b>{e}</b><span>{d}</span></div></li>'
                for n, e, d in filas) + "</ul>")
            C.nota("El umbral es bajo a propósito: en alerta temprana pesa más no dejar pasar un evento que emitir una falsa "
                   "alarma. Por eso muchas provincias pueden quedar en «alto». Ver Confiabilidad."
                   + (" En modo demostración los niveles son sintéticos y no siguen estas reglas." if fuente == "demo" else ""))

        with C.tarjeta("pron_comp"):
            c_a, c_b = st.columns([9, 3], vertical_alignment="bottom")
            with c_a:
                C.card_cab("Comparación territorial", ("Tasa predicha acumulada" if DENGUE else "Probabilidad de casos")
                           + f" de las 24 provincias para {carga.horizonte(h, semana)}. La provincia elegida está resaltada.",
                           C.origen_prediccion(fuente))
            t = pd.DataFrame({
                "puesto": range(1, len(a) + 1),
                "provincia": a.provincia_cod.map(lambda c: PROVINCIAS[c][0]).values,
                "region": a.provincia_cod.map(lambda c: T.REGION_NOMBRE[PROVINCIAS[c][3]]).values,
                "nivel": a.nivel_riesgo.fillna("sin dato").values,
                "tasa_predicha_100k": a.tasa_100k.round(2).values if DENGUE else None,
                "probabilidad": a.prob_brote.round(3).values,
            }).dropna(axis=1, how="all")
            c_b.download_button("Exportar CSV", t.to_csv(index=False).encode("utf-8"), icon=":material/download:",
                                type="secondary", file_name=f"pronostico_{enfermedad}_{semana}.csv", mime="text/csv",
                                width="stretch")
            st.plotly_chart(viz.barras_pronostico(a, cod, DENGUE), width="stretch", config=CFG,
                            key=f"pron_barras_{enfermedad}_{semana}_{cod}")
            C.leyenda_riesgo(None, ("bajo", "medio", "alto") if DENGUE else ("bajo", "alto"))

# ================================================================== 2 · confiabilidad
with t2:
    rec, prec = de100(mod["recall"]), de100(mod["precision"])
    with C.tarjeta("conf_evento", "gris"):
        C.html(f'<div class="texto"><b>Qué cuenta como «evento».</b> Para {enfermedad}, un evento es una provincia-semana en '
               f'la que {EVENTO}. Lo comparamos con lo que el modelo anticipó en <b>2025–2026</b>, un periodo que no vio al '
               f'entrenarse: <span class="num">{mod["n"]:,}</span> provincia-semanas.</div>'.replace(",", " "))
    c1, c2 = st.columns(2, gap="medium")
    with c1, C.tarjeta("conf_rec"):
        C.card_cab("¿Cuántos eventos anticipó?", "Sensibilidad (recall)", C.origen("metricas"))
        C.html(f'<div class="unidades">{C.rejilla_unidades(rec, T.RIESGO["alto"], T.LINE_STRONG, f"{rec} de 100 eventos anticipados")}'
               f'<div><div class="cifra num">{rec}<small>de cada 100</small></div>'
               f'<p>eventos fueron anticipados por el modelo con 2 a 4 semanas de margen. Los {100 - rec} restantes ocurrieron '
               f'sin alerta previa.</p>'
               + C.leyenda_html([C.item_leyenda(T.RIESGO["alto"], "Anticipado", redondo=True),
                                 C.item_leyenda(T.INK_MUTED, "Sin alerta previa", redondo=True, hueco=True)])
               + '</div></div>')
    with c2, C.tarjeta("conf_prec"):
        C.card_cab("¿Cuántas alertas se confirmaron?", "Precisión", C.origen("metricas"))
        C.html(f'<div class="unidades">{C.rejilla_unidades(prec, T.LAVENDER_INK, T.LINE_STRONG, f"{prec} de 100 alertas confirmadas")}'
               f'<div><div class="cifra num">{prec}<small>de cada 100</small></div>'
               f'<p>alertas emitidas terminaron en un evento. Las otras {100 - prec} fueron falsas alarmas: se avisó y el '
               f'evento no ocurrió.</p>'
               + C.leyenda_html([C.item_leyenda(T.LAVENDER_INK, "Confirmada", redondo=True),
                                 C.item_leyenda(T.INK_MUTED, "Falsa alarma", redondo=True, hueco=True)])
               + '</div></div>')
    with C.tarjeta("conf_pers"):
        C.card_cab("¿Es mejor que no usar un modelo?", "Comparación con la persistencia: suponer que en 2 a 4 semanas pasará "
                   "lo mismo que esta semana.")
        rb, pb = de100(base["recall"]), de100(base["precision"])
        C.html(f'<div class="texto"><p>La persistencia habría anticipado <b>{rb} de cada 100</b> eventos; el modelo, '
               f'<b>{rec}</b>. A cambio, el modelo emite más falsas alarmas: {prec} de cada 100 alertas se confirman frente a '
               f'{pb} con la persistencia.</p><p>Las dos rejillas usan denominadores distintos: la primera cuenta eventos; la '
               f'segunda, alertas. En la prueba, {mod["prevalencia"] * 100:.0f} de cada 100 provincia-semanas fueron evento '
               f'(en la validación 2024, {bloque["linea_base_validacion"]["prevalencia"] * 100:.0f}), lo que cambia la '
               f'precisión esperada.</p></div>')

# ================================================================== 3 · detalles técnicos
with t3:
    with C.tarjeta("tec_resumen", "gris"):
        C.html(f'<div class="texto">Clasificador <b>{algoritmo.upper()}</b> de Spark MLlib. Hiperparámetros y umbral '
               f'(<b>{coma(umbral)}</b>, el que maximiza F2) elegidos ajustando con 2020–2023 y validando en 2024; modelo final '
               f'entrenado con 2020–2024 y evaluado una sola vez en 2025–2026 (<span class="num">{mod["n"]:,}</span> '
               f'provincia-semanas).</div>'.replace(",", " ")
               + f'<div style="margin-top:8px">{C.origen("metricas", archivo)}</div>')
    c1, c2 = st.columns([6, 5], gap="medium")
    with c1, C.tarjeta("tec_manc"):
        C.card_cab("Modelo frente a persistencia", "Escala 0–1; mayor es mejor en todas.")
        filas = [{"metrica": n, "modelo": mod[k], "base": base[k]} for n, k in
                 [("Sensibilidad", "recall"), ("F2", "f2"), ("AUC-ROC", "auc_roc"), ("AUC-PR", "auc_pr"), ("Precisión", "precision")]]
        st.plotly_chart(viz.mancuernas(filas), width="stretch", config=CFG, key=f"mod_manc_{enfermedad}")
        C.leyenda([C.item_leyenda(T.LAVENDER_INK, "Modelo MLlib", redondo=True),
                   C.item_leyenda(T.INK_MUTED, "Persistencia", redondo=True, hueco=True)])
        with st.expander("Qué mide cada métrica", icon=":material/info:"):
            C.ficha([("Sensibilidad (recall)", "Eventos que el modelo anticipó."),
                     ("Precisión", "Alertas que se confirmaron."),
                     ("F2", "Combina ambas, pesando el doble la sensibilidad."),
                     ("AUC-ROC", "Capacidad de ordenar provincias de mayor a menor riesgo."),
                     ("AUC-PR", "Igual, centrada en los positivos; útil con clases desbalanceadas.")])
    with c2, C.tarjeta("tec_imp"):
        C.card_cab("Variables con mayor peso", f"Importancia relativa en el {algoritmo.upper()} (% del total). Indica en qué "
                   "se apoya el modelo, no una relación causal.")
        st.plotly_chart(viz.importancias(bloque[algoritmo]["importancia_top10"]), width="stretch", config=CFG,
                        key=f"mod_imp_{enfermedad}")
    if DENGUE:
        r = m["dengue_regresion"]
        rf, b = r["rf"]["prueba_2025_2026"], r["linea_base_prueba"]
        with C.tarjeta("tec_reg"):
            C.card_cab("Regresión de la tasa predicha (Random Forest)", "Produce la «tasa predicha acumulada» del mapa y "
                       "del ranking.", C.origen("metricas"))
            celdas = []
            for etq, v, vb, menor, fmt in [
                    ("Error absoluto medio", rf["mae"], b["mae"], True, lambda x: f"{coma(x)}<small>por 100 000</small>"),
                    ("Correlación de Spearman semanal", rf["spearman_semanal"], b["spearman_semanal"], False, lambda x: coma(x)),
                    ("Aciertos en el top 5 semanal", rf["precision_top5"], b["precision_top5"], False, lambda x: f"{x * 100:.0f} %")]:
                mejora = (v < vb) if menor else (v > vb)
                igual = abs(v - vb) < 0.005
                color = T.INK_MUTED if igual else (T.RIESGO_INK["bajo"] if mejora else T.RIESGO_INK["alto"])
                txt = "igual" if igual else ("mejora" if mejora else "no mejora")
                celdas.append(f'<div><div class="etq">{etq}</div><div class="val num">{fmt(v)}</div>'
                              f'<div class="sub">persistencia {fmt(vb).split("<small>")[0]} · <b style="color:{color}">{txt}</b></div></div>')
            C.html('<div class="cifras">' + "".join(celdas) + "</div>")
            C.nota(f"La regresión no supera a la persistencia en error (MAE), pero ordena bien las provincias (Spearman "
                   f"{coma(rf['spearman_semanal'])}); por eso se usa para priorizar y no como pronóstico exacto de la tasa.")
    with st.expander("Limitaciones del modelo", icon=":material/warning:"):
        C.html(f'''<div class="texto">
<p>Los casos son por <b>semana de reporte</b> del MSP, no de inicio de síntomas, y las gacetas revisan cifras hacia arriba.
{"Desde 2025-SE21 el MSP publica solo tasas, por eso la tasa de 2025–2026 viene de la gaceta y no de casos ÷ población."
 if DENGUE else "La definición de caso cambió en 2023 (de «confirmados» a A270–A279) y los conteos semanales son bajos."}</p>
<p>Las métricas vienen de una evaluación local ({archivo}); si se reentrena en el clúster, esta vista leerá el archivo nuevo.</p>
</div>''')
