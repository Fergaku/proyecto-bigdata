"""Datos y metodología: ¿de dónde sale cada cifra y qué limitaciones tiene? Sin filtros: nada aquí depende de la
enfermedad, la semana ni la fuente de alertas."""
from html import escape

import streamlit as st

import carga
from ui import componentes as C
from ui import tokens as T
from ui.iconos import svg

ctx = st.session_state["ctx"]
C.cabecera("book-open", "Recursos", "Fuentes y metodología",
           "De dónde sale cada cifra del tablero, cómo se procesa y qué limitaciones tiene.")

# ------------------------------------------------------------------ flujo (diagrama)
with C.tarjeta("dat_flujo"):
    C.seccion("Flujo de procesamiento", "De los PDF y los satélites al tablero, en cinco etapas.")
    pasos = [
        ("file-search", "Ingesta", "Gacetas MSP, CHIRPS, Sentinel-1, ERA5", "ingestion/ · earthengine/", ""),
        ("table-2", "Tabla integrada", "Provincia × semana epidemiológica", "provincia_semana.csv", ""),
        ("hard-drive", "Batch en Spark", "Parquet en HDFS y modelos MLlib", "HDFS /processed · /models", ""),
        ("radio-tower", "Streaming", "Kafka reenvía 2025–2026; Spark predice", "clima · casos-reportados", "kafka"),
        ("layout-dashboard", "Tablero", "Predicciones y datos observados", "alertas-riesgo", ""),
    ]
    C.html('<div class="pipeline">' + "".join(
        f'<div class="etapa {cls}"><div class="nodo"><span class="ic">{svg(ico, 20)}</span><span class="linea"></span></div>'
        f'<b>{t}</b><span>{d}</span><div class="art">{x}</div></div>' for ico, t, d, x, cls in pasos) + "</div>")
    C.nota("El streaming reproduce semanas históricas reales a través de Kafka; no es vigilancia en vivo.")
    with st.expander("Detalle técnico de cada etapa", icon=":material/info:"):
        C.ficha([
            ("1 · Ingesta", "Descarga y extracción de tablas de las gacetas del MSP (dengue y zoonóticos). CHIRPS y Sentinel-1 "
                            "se agregan por provincia en Google Earth Engine; temperatura y humedad desde Open-Meteo (ERA5)."),
            ("2 · Tabla integrada", "Una fila por provincia y semana epidemiológica (el año lo define el miércoles). "
                                    "Los faltantes NO se rellenan con cero."),
            ("3 · Batch", "Spark escribe Parquet particionado por año y semana en HDFS y entrena RF y GBT con validación "
                          "temporal: 2020–2024 entrenamiento, 2024 umbral, 2025–2026 prueba."),
            ("4 · Streaming", "El productor envía 2025–2026 a los tópicos clima y casos-reportados; Structured Streaming "
                              "aplica los modelos guardados y publica en alertas-riesgo."),
            ("5 · Tablero", "Lee alertas-riesgo (o la demo sintética) y la tabla histórica observada."),
        ])

# ------------------------------------------------------------------ fuentes (tabla editorial, sin scroll horizontal)
with C.tarjeta("dat_fuentes"):
    C.seccion("Fuentes", "Cada variable con su origen, su resolución y su tipo de dato.")
    TIPO = {"Observado": ("file-text", T.INK_2), "Derivado": ("layers", T.INK_2), "Predicho": ("brain-circuit", T.LAVENDER_INK),
            "Sintético": ("flask-conical", T.APRICOT_INK)}
    fuentes = [
        ("Gacetas epidemiológicas de dengue", "MSP Ecuador", "Casos y, desde 2025-SE21, tasa por 100 000", "Provincia · semana de reporte",
         "2020–2026", "Observado", "https://www.salud.gob.ec/"),
        ("Gacetas de eventos zoonóticos", "MSP Ecuador", "Casos de leptospirosis", "Provincia · semana de reporte", "2020–2026",
         "Observado", "https://www.salud.gob.ec/"),
        ("Estimaciones y proyecciones de población, rev. 2024", "INEC", "Población al 30 de junio", "Provincia · año", "2020–2026",
         "Observado", "https://www.ecuadorencifras.gob.ec/"),
        ("Límites provinciales (DPA)", "INEC", "Geometría de las 24 provincias (simplificada)", "Provincia", "—", "Derivado",
         "https://www.ecuadorencifras.gob.ec/documentos/web-inec/Geografia_Estadistica/Micrositio_geoportal/index.html"),
        ("CHIRPS Daily v2.0 (Earth Engine)", "UCSB Climate Hazards Center", "Precipitación (mm)", "Promedio provincial · semana",
         "2020–2026", "Derivado", "https://developers.google.com/earth-engine/datasets/catalog/UCSB_CHG_CHIRPS_DAILY"),
        ("ERA5 vía Open-Meteo (archivo histórico)", "ECMWF · Open-Meteo", "Temperatura y humedad relativa", "Un punto por provincia · semana",
         "2020–2026", "Derivado", "https://open-meteo.com/en/docs/historical-weather-api"),
        ("Sentinel-1 GRD (Earth Engine)", "ESA Copernicus", "Agua superficial nueva (cambio VH, %)", "Provincia · semana", "2020–2026",
         "Derivado", "https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD"),
        ("Alertas del modelo (tópico alertas-riesgo)", "Este proyecto · Spark MLlib", "Tasa predicha, probabilidades y nivel",
         "Provincia · semana", "2025–2026", "Predicho", ""),
        ("Modo demostración", "Este proyecto", "Niveles y probabilidades de prueba", "Provincia · semana", "—", "Sintético", ""),
    ]
    filas = []
    for nombre, inst, var, res, per, tipo, url in fuentes:
        ico, color = TIPO[tipo]
        enlace = (f'<a href="{escape(url)}" target="_blank" rel="noopener">{svg("arrow-right", 13)}abrir</a>' if url else "")
        filas.append(f'<tr><td><span class="principal">{escape(nombre)}</span><span class="sec">{escape(inst)}</span></td>'
                     f'<td>{escape(var)}</td><td>{escape(res)}</td><td class="n" style="white-space:nowrap">{per}</td>'
                     f'<td style="color:{color};white-space:nowrap">{svg(ico, 14)} {tipo}</td><td>{enlace}</td></tr>')
    C.html('<table class="tabla"><thead><tr><th style="width:30%">Fuente</th><th>Variable</th><th>Resolución</th>'
           '<th style="text-align:right">Periodo</th><th>Tipo</th><th></th></tr></thead><tbody>' + "".join(filas) + "</tbody></table>")
    C.nota("Detalle de cada fuente y de su procesamiento en docs/ del repositorio (CHIRPS_EARTH_ENGINE_INEC.md, "
           "OPEN_METEO_ERA5_EPIDEMIOLOGICO.md, DICCIONARIO_DIMENSION_PROVINCIAL.md).")

# ------------------------------------------------------------------ cobertura 0–100 %
c1, c2 = st.columns([7, 5], gap="medium")
with c1, C.tarjeta("dat_cob"):
    man = carga.manifiesto()
    C.seccion("Cobertura de la tabla integrada", "Provincia-semanas con dato, 2020–2026. La trama es lo que falta.")
    if man and man.get("cobertura_variables_pct"):
        nombres = {"dengue_tasa_semana": "Dengue (tasa semanal)", "lepto_casos_semana": "Leptospirosis (casos)",
                   "lluvia_mm": "Precipitación CHIRPS", "temperatura_media_c": "Temperatura ERA5",
                   "s1_agua_nueva_pct": "Agua superficial S1"}
        pct = sorted(((nombres.get(k, k), v) for k, v in man["cobertura_variables_pct"].items()), key=lambda x: x[1])
        filas_c = "".join(
            f'<div class="cob-fila"><span class="nom">{n}</span><span class="cob-barra" role="img" '
            f'aria-label="{n}: {v:.1f} % con dato"><span class="con" style="width:{v:.1f}%"></span><span class="sin"></span></span>'
            f'<span class="val">{carga.num(v)} % · falta {carga.num(100 - v)} %</span></div>' for n, v in pct)
        C.html(f'<div class="cob">{filas_c}<div class="cob-eje"><span></span><div><span>0 %</span><span>50 %</span>'
               f'<span>100 %</span></div><span></span></div></div>')
        C.nota(f'{man["filas"]:,} filas = {man["provincias"]} provincias × semanas epidemiológicas. '.replace(",", " ")
               + "Lo que falta se debe a gacetas no publicadas o ilegibles y a semanas recientes aún no disponibles.")
    else:
        C.html('<div class="vacio">No se encontró manifiesto_provincia_semana.json.</div>')
with c2, C.tarjeta("dat_lim"):
    C.seccion("Limitaciones que afectan la lectura")
    C.hallazgos([
        ("calendar-days", "Semana de reporte", "Los casos se cuentan cuando se notifican, no al inicio de síntomas; "
                                               "las cifras se revisan al alza."),
        ("scale", "Dengue 2025–2026 en tasas", "Desde 2025-SE21 el MSP publica solo tasas; los casos de esos años son estimados."),
        ("triangle-alert", "Leptospirosis cambia de definición", "Hasta 2022 «confirmados»; desde 2023, A270–A279. "
                                                                  "No comparables a ambos lados."),
        ("map", "Solo nivel provincial", "No hay datos públicos semanales por cantón; ERA5 usa un punto por provincia."),
    ])

# ------------------------------------------------------------------ estado técnico de la conexión
with st.expander("Estado técnico de la conexión con Kafka", icon=":material/lan:"):
    k = ctx.get("consumidor")
    if k is None:
        C.ficha([("Fuente activa", "Modo demostración"), ("Kafka", "no se consulta en modo demostración")])
    else:
        estado = ("sin conexión" if k.error else "conectado, tópico aún no creado" if k.topico_existe is False else "conectado")
        C.ficha([("Estado", estado), ("Broker", f'<span class="mono">{carga.KAFKA_BOOTSTRAP}</span>'),
                 ("Tópico", f'<span class="mono">{carga.KAFKA_TOPIC}</span>'), ("Mensajes leídos", str(k.total)),
                 ("Mensajes inválidos", str(k.invalidos))])
        if k.error:
            C.nota(k.error)
