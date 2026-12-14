"""Componentes de interfaz reutilizables. Solo usan clases definidas en ui/tema.py (que a su vez usa tokens)."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from ui import tokens as T
from ui.iconos import svg


def html(fragmento: str):
    st.markdown(fragmento, unsafe_allow_html=True)


# ================================================================== marca
_GOTA = "M12 3.2c-.4.5-6.3 7.2-6.3 11.5a6.3 6.3 0 0 0 12.6 0C18.3 10.4 12.4 3.7 12 3.2z"
_PULSO = "7.9,15.2 10,15.2 11.1,12.6 12.8,17.6 14,15.2 16.1,15.2"


def _simbolo(trazo: float = 1.5) -> str:
    return (f'<path d="{_GOTA}" fill="rgba(255,255,255,.16)" stroke="#fff" stroke-width="{trazo}" stroke-linejoin="round"/>'
            f'<polyline points="{_PULSO}" fill="none" stroke="#fff" stroke-width="{trazo}" stroke-linecap="round" '
            f'stroke-linejoin="round"/>')


def _degradado(id_: str) -> str:
    return (f'<defs><linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{T.CELESTE}"/><stop offset="1" stop-color="{T.TURQUESA}"/></linearGradient></defs>')


def logo_svg(tam: int = 36, id_: str = "lg") -> str:
    """Isotipo: gota de lluvia con una línea de pulso (lluvia → brote) sobre un cuadrado redondeado cobalto→turquesa."""
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" role="img" aria-label="{escape(T.PRODUCTO)}">'
            f'{_degradado(id_)}<rect width="24" height="24" rx="6.5" fill="url(#{id_})"/>{_simbolo()}</svg>')


def splash(mensaje: str = "Conectando con Kafka y preparando el panorama…", saliendo: bool = False, retraso: float = 0.0):
    """Pantalla de entrada (solo la primera carga de la sesión): degradado de color, logo en un anillo que gira,
    nombre y estado. inicio.py la vuelve a dibujar con saliendo=True al terminar la carga real: entonces solo se
    desvanece (sin repetir la entrada). Un respaldo de 15 s la retira si algo falla antes."""
    anillo = ('<svg class="splash-anillo" viewBox="0 0 120 120" aria-hidden="true">'
              '<defs><linearGradient id="sp_arco" x1="0" y1="0" x2="1" y2="1">'
              f'<stop offset="0" stop-color="{T.TURQUESA}"/><stop offset="1" stop-color="{T.CELESTE}"/></linearGradient></defs>'
              f'<circle cx="60" cy="60" r="54" fill="none" stroke="{T.PRIMARIO_SUAVE}" stroke-opacity=".55" stroke-width="5"/>'
              '<circle class="arco" cx="60" cy="60" r="54" fill="none" stroke="url(#sp_arco)" stroke-width="5" '
              'stroke-linecap="round" stroke-dasharray="78 262"/></svg>')
    centro = (f'<svg class="splash-logo" viewBox="0 0 24 24" aria-hidden="true">{_degradado("sp_lg")}'
              f'<circle cx="12" cy="12" r="12" fill="url(#sp_lg)"/>'
              f'<g transform="translate(4.2 4.1) scale(.65)">{_simbolo(1.9)}</g></svg>')
    estilo = f' style="animation-delay:{retraso:.2f}s"' if saliendo else ""
    html(f'<div class="splash{" fuera" if saliendo else ""}"{estilo} role="status" aria-live="polite"><div class="splash-centro">'
         f'<div class="splash-marca">{anillo}{centro}</div>'
         f'<div class="splash-titulo">{escape(T.PRODUCTO)}</div>'
         f'<div class="splash-eslogan">Alerta temprana de dengue y leptospirosis en Ecuador</div>'
         f'<div class="splash-msg">{escape(mensaje)}</div></div></div>')


def marca(tam: int = 36):
    """Logo + nombre del producto + eslogan (cabecera de la barra lateral)."""
    html(f'<div class="marca"><div class="logo">{logo_svg(tam)}</div>'
         f'<div><b>{escape(T.PRODUCTO)}</b><span>{escape(T.ESLOGAN)}</span></div></div>')


# ================================================================== estructura de página
def cabecera(icono: str, seccion: str, titulo: str, subtitulo: str, ancho_acciones: int = 0):
    """Encabezado de página: migas (grupo de navegación) · título · qué responde la vista.
    Si ancho_acciones > 0 devuelve una columna a la derecha para acciones de la página (p. ej. Exportar)."""
    cuerpo = (f'<div class="migas">{svg(icono, 14)}<span>{escape(seccion)}</span></div>'
              f'<h1 class="titulo-pagina">{escape(titulo)}</h1><div class="subtitulo-pagina">{subtitulo}</div>')
    if not ancho_acciones:
        html(cuerpo)
        return None
    izq, der = st.columns([12 - ancho_acciones, ancho_acciones], vertical_alignment="bottom")
    with izq:
        html(cuerpo)
    return der.container(key="acciones_pagina")


FILTROS_VISTA = ("v_enf", "v_semana", "v_region", "prov_sel", "v_periodo")


def barra_filtros(vista: str, detalle: str = "", claves=FILTROS_VISTA):
    """Tarjeta de filtros separada del encabezado: cabecera con icono, contexto y «Restablecer filtros».
    Devuelve el contenedor; la vista dibuja dentro sus columnas de filtros."""
    caja = st.container(key=f"filtros_{vista}")
    with caja:
        c1, c2 = st.columns([10, 2], vertical_alignment="center")
        det = f'<span class="det">· {detalle}</span>' if detalle else ""
        c1.markdown(f'<div class="filtros-cab"><span class="ic">{svg("sliders-horizontal", 16)}</span><span>Filtros de análisis</span>{det}</div>',
                    unsafe_allow_html=True)

        def _restablecer():
            for c in claves:
                st.session_state.pop(c, None)
        with c2, st.container(key=f"reset_{vista}"):
            st.button("Restablecer filtros", key=f"btn_reset_{vista}", type="tertiary", on_click=_restablecer,
                      icon=":material/restart_alt:")
    return caja


def separador_filtros(col):
    """Filete vertical entre el grupo de filtros principales y los de territorio."""
    col.markdown('<div class="sep-v"></div>', unsafe_allow_html=True)


def tarjeta(clave: str, variante: str = ""):
    """Contenedor-tarjeta (superficie blanca, borde, radio 12, sombra mínima). variante: '', 'sm', 'gris', 'kpi', 'apila'."""
    return st.container(key=f"card{variante}_{clave}")


def card_cab(titulo: str, nota: str = "", marca: str = ""):
    """Cabecera de tarjeta: título (17 px) + nota opcional a la izquierda y marca de procedencia a la derecha."""
    n = f'<div class="card-nota">{nota}</div>' if nota else ""
    html(f'<div class="card-cab"><div><div class="card-titulo">{titulo}</div>{n}</div>{marca}</div>')


seccion = card_cab  # compatibilidad con el código v3


def seccion_pagina(titulo: str, subtitulo: str = "", eyebrow: str = ""):
    """Título de una sección mayor de la página (fuera de tarjetas), p. ej. «Esta semana en Ecuador»."""
    e = f'<div class="eyebrow">{eyebrow}</div>' if eyebrow else ""
    s = f'<div class="subtitulo-pagina">{subtitulo}</div>' if subtitulo else ""
    html(f'<div class="seccion-pagina">{e}<h2>{titulo}</h2>{s}</div>')


# ================================================================== fuente
def estado_fuente(fuente: str, alertas: pd.DataFrame, k, h: pd.DataFrame | None):
    """Estado compacto de la fuente activa en la barra lateral. Solo información que el tablero conoce de verdad."""
    import carga
    filas = []
    if fuente == "demo":
        n_sem = alertas.semana_key.nunique()
        punto, estado = T.APRICOT_INK, "Alertas sintéticas"
        filas.append(f'{svg("flask-conical", 14)}<span>Generadas en el tablero, no por el modelo</span>')
        if n_sem:
            filas.append(f'{svg("calendar-days", 14)}<span class="num">{n_sem} semanas · '
                         f'{carga.etiqueta_semana(alertas.semana_key.min()).split(" ·")[0]}–'
                         f'{carga.etiqueta_semana(alertas.semana_key.max())}</span>')
    else:
        if k.error:
            punto, estado = T.RIESGO["alto"], "Sin conexión"
        elif k.topico_existe is False:
            punto, estado = T.RIESGO["medio"], "Conectado · tópico sin crear"
        elif k.topico_existe is None:
            punto, estado = T.INK_MUTED, "Comprobando conexión…"
        else:
            punto, estado = T.RIESGO["bajo"], "Conectado"
        filas.append(f'{svg("server", 14)}<span class="mono">{escape(carga.KAFKA_BOOTSTRAP)}</span>')
        filas.append(f'{svg("radio-tower", 14)}<span><span class="mono">{escape(carga.KAFKA_TOPIC)}</span> · '
                     f'<span class="num">{k.total}</span> mensajes</span>')
        if alertas["recibido_en"].notna().any():
            filas.append(f'{svg("history", 14)}<span>Última alerta <span class="num">{alertas["recibido_en"].max():%H:%M}</span>'
                         f' · reproducción histórica</span>')
    if h is not None:
        filas.append(f'{svg("file-text", 14)}<span>Observados MSP · CHIRPS, {int(h.anio_epi.min())}–{int(h.anio_epi.max())}</span>')
    corto = {"Alertas sintéticas": "Demo", "Sin conexión": "Sin conexión", "Conectado": "Conectado"}.get(estado, "Revisar")
    resumen = (f"Streaming de alertas: {estado}"
               + (f" · {k.total} mensajes" if fuente != "demo" and k is not None else "")
               + ". Despliega la barra lateral para ver el detalle.")
    html(f'<div class="sb-mini" title="{escape(resumen)}" aria-label="{escape(resumen)}">'
         f'<span class="sb-mini-ico">{svg("radio-tower", 18)}<i style="background:{punto}"></i></span>'
         f'<span class="sb-mini-txt">{escape(corto)}</span></div>')
    html(f'<div class="sb-tit">{svg("radio-tower", 15)}<span>Streaming de alertas</span></div>'
         f'<div class="sb-estado"><div class="sb-estado-linea"><i style="background:{punto}"></i><b>{estado}</b></div>'
         + "".join(f'<div class="sb-fila">{f}</div>' for f in filas) + "</div>")


def aviso_fuente(fuente: str, error: str | None = None):
    """Aviso de una línea junto al contenido PREDICHO (no se muestra en vistas solo observadas)."""
    if fuente == "demo":
        html(f'<div class="aviso-fuente">{svg("flask-conical", 16)}<div><b>Modo demostración.</b> Niveles y probabilidades '
             'sintéticos, no del modelo. Para ver las alertas reales, cambia la fuente en la barra lateral.</div></div>')
    elif error:
        html(f'<div class="aviso-fuente">{svg("cloud-off", 16)}<div><b>Sin conexión con Kafka.</b> {escape(error)}</div></div>')
    else:
        html(f'<div class="aviso-fuente kafka">{svg("radio-tower", 16)}<div><b>Reproducción histórica vía Kafka.</b> '
             'Predicciones reales del modelo sobre semanas de 2025–2026 reenviadas como si llegaran hoy. '
             'No es vigilancia en vivo.</div></div>')


ORIGEN = {  # icono, etiqueta, color de texto
    "observado": ("file-text", "Observado", T.INK_2),
    "estimado": ("scale", "Estimado", T.APRICOT_INK),
    "derivado": ("layers", "Derivado", T.INK_2),
    "predicho": ("brain-circuit", "Predicho por el modelo", T.LAVENDER_INK),
    "kafka": ("radio-tower", "Predicho · reproducción vía Kafka", T.LAVENDER_INK),
    "sintetico": ("flask-conical", "Sintético (demostración)", T.APRICOT_INK),
    "metricas": ("chart-no-axes-combined", "Resultado real del modelo", T.LAVENDER_INK),
}


def origen(tipo: str, detalle: str = "") -> str:
    """Marca de procedencia en línea (icono + texto, sin fondo) para el título de una sección."""
    ico, etq, color = ORIGEN[tipo]
    det = f'<span class="det"> · {detalle}</span>' if detalle else ""
    return f'<span class="origen"><i style="color:{color}">{svg(ico, 14)}</i><span>{etq}</span>{det}</span>'


def origen_prediccion(fuente: str) -> str:
    return origen("sintetico") if fuente == "demo" else origen("kafka")


# ================================================================== secciones y textos
def nota(texto: str):
    """Nota de datos breve bajo un gráfico (fuente, unidad, advertencia)."""
    html(f'<div class="nota-datos">{texto}</div>')


def ficha(filas: list[tuple[str, str]]):
    """Lista de pares etiqueta/valor sin contenedor (filetes finos entre filas)."""
    html('<dl class="ficha">' + "".join(f"<dt>{e}</dt><dd>{v}</dd>" for e, v in filas) + "</dl>")


def nivel_html(nivel: str) -> str:
    nivel = nivel or "sin dato"
    return (f'<span class="nivel" style="color:{T.RIESGO_INK[nivel]}"><i style="color:{T.RIESGO[nivel]}">'
            f'{T.RIESGO_FORMA[nivel]}</i>{nivel.capitalize()}</span>')


def item_leyenda(color: str, texto: str, cifra=None, forma: str = "", hueco: bool = False, redondo: bool = False,
                 borde: str = "", opacidad: float = 1.0) -> dict:
    return dict(color=color, texto=texto, cifra=cifra, forma=forma, hueco=hueco, redondo=redondo, borde=borde,
                opacidad=opacidad)


def leyenda_html(items: list[dict], nota: str = "") -> str:
    """Leyenda en cajas: cada elemento es una píldora propia con muestra de color (cuadrada o redonda), texto y cifra.
    `forma` dibuja el símbolo del nivel dentro de la muestra para no depender solo del color."""
    partes = []
    for it in items:
        clases = "sw" + (" hueco" if it["hueco"] else "") + (" redondo" if it["redondo"] else "")
        estilo = (f"color:{it['color']}" if it["hueco"] else f"background:{it['color']}")
        if it["borde"]:
            estilo += f";box-shadow: inset 0 0 0 1.5px {it['borde']}"
        if it["opacidad"] < 1:
            estilo += f";opacity:{it['opacidad']}"
        cifra = f'<b class="num">{it["cifra"]}</b>' if it["cifra"] is not None else ""
        partes.append(f'<span class="ley-item"><i class="{clases}" style="{estilo}" aria-hidden="true">{it["forma"]}</i>'
                      f'<span>{it["texto"]}</span>{cifra}</span>')
    n = f'<span class="ley-nota">{nota}</span>' if nota else ""
    return '<div class="leyenda">' + "".join(partes) + n + "</div>"


def leyenda(items: list[dict], nota: str = ""):
    html(leyenda_html(items, nota))


def leyenda_riesgo(conteo: dict | None = None, niveles=("bajo", "medio", "alto", "sin dato")):
    items = []
    for n in niveles:
        if n == "sin dato" and conteo is not None and not conteo.get(n):
            continue  # solo se muestra si hay provincias sin dato
        items.append(item_leyenda(T.RIESGO[n], f"Riesgo {n}" if n != "sin dato" else "Sin dato",
                                  conteo.get(n, 0) if conteo is not None else None, T.RIESGO_FORMA[n]))
    leyenda(items)


def franja(celdas: list[dict]):
    """celdas: [{etq, val, unidad?, ctx?, texto?: bool}] -> fila de indicadores separada por filetes."""
    partes = []
    for c in celdas:
        clase = "val texto" if c.get("texto") else "val"
        unidad = f"<small>{c['unidad']}</small>" if c.get("unidad") else ""
        partes.append(f'<div class="celda"><div class="etq">{c["etq"]}</div><div class="{clase}">{c["val"]}{unidad}</div>'
                      f'<div class="ctx">{c.get("ctx", "")}</div></div>')
    html(f'<div class="franja" style="grid-template-columns: repeat({len(celdas)}, minmax(0,1fr))">{"".join(partes)}</div>')


# ================================================================== mini-visuales (SVG en línea, datos reales)
def puntos24(colores: list[str], titulo: str, n: int | None = None) -> str:
    """Un punto por provincia (12 por fila); el color marca las que cumplen la condición del indicador."""
    r, paso = 4.2, 12.5
    cols = min(12, len(colores))
    filas = (len(colores) + 11) // 12
    circ = "".join(f'<circle cx="{6 + (i % 12) * paso:.1f}" cy="{6 + (i // 12) * paso:.1f}" r="{r}" fill="{c}"/>'
                   for i, c in enumerate(colores))
    return (f'<svg class="mini" width="{cols * paso + 2:.0f}" height="{filas * paso + 1:.0f}" role="img" '
            f'aria-label="{escape(titulo)}"><title>{escape(titulo)}</title>{circ}</svg>')


def sparkline(valores: list[float], color: str, titulo: str, ancho: int = 120, alto: int = 28) -> str:
    """Línea mínima con el último punto marcado. Ignora valores ausentes sin inventar."""
    v = [x for x in valores if x is not None and not pd.isna(x)]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rango = (hi - lo) or 1
    n = len(v)
    pts = [(2 + i * (ancho - 6) / (n - 1), alto - 3 - (x - lo) / rango * (alto - 6)) for i, x in enumerate(v)]
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    ux, uy = pts[-1]
    return (f'<svg class="mini" width="{ancho}" height="{alto}" role="img" aria-label="{escape(titulo)}"><title>{escape(titulo)}</title>'
            f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="2.8" fill="{color}"/></svg>')


def barras_comparadas(filas: list[tuple[str, float, str, str]], unidad: str) -> str:
    """Barras horizontales mínimas: [(etiqueta, valor, color, texto_valor)] en la misma escala."""
    tope = max((v for _, v, _, _ in filas if v is not None and not pd.isna(v)), default=0) or 1
    out = []
    for etq, v, color, txt in filas:
        ancho = 0 if v is None or pd.isna(v) else max(2, v / tope * 100)
        out.append(f'<div class="bc-fila"><span class="bc-etq">{etq}</span><span class="bc-pista">'
                   f'<i style="width:{ancho:.0f}%;background:{color}"></i></span><span class="bc-val num">{txt}</span></div>')
    return f'<div class="bc" aria-label="Comparación en {unidad}">' + "".join(out) + "</div>"


def delta(dif: float | int, texto_ref: str, sube_es_malo: bool = True, fmt=lambda x: f"{abs(x)}") -> str:
    """Cambio frente al periodo previo con flecha y color según si empeora (no solo color: flecha + palabra)."""
    if dif == 0:
        return f'<span class="delta" style="color:{T.INK_MUTED}">{svg("minus", 14)}sin cambio {texto_ref}</span>'
    malo = (dif > 0) == sube_es_malo
    color = T.RIESGO_INK["alto"] if malo else T.RIESGO_INK["bajo"]
    ico = "arrow-up" if dif > 0 else "arrow-down"
    return f'<span class="delta" style="color:{color}">{svg(ico, 14)}<b class="num">{fmt(dif)}</b> {texto_ref}</span>'


def kpi(icono: str, etiqueta: str, valor: str, unidad: str = "", detalle: str = "", visual: str = "",
        valor_texto: bool = False, color_icono: str = T.INK_2):
    """Contenido de una tarjeta KPI: icono + etiqueta, cifra, contexto (delta) y mini-visual con datos reales."""
    clase = "kpi-val texto" if valor_texto else "kpi-val num"
    u = f'<small>{unidad}</small>' if unidad else ""
    html(f'<div class="kpi"><div class="kpi-etq"><i style="color:{color_icono}">{svg(icono, 18)}</i><span>{etiqueta}</span></div>'
         f'<div class="{clase}">{valor}{u}</div><div class="kpi-det">{detalle}</div>'
         + (f'<div class="kpi-vis">{visual}</div>' if visual else "") + "</div>")


def lista(items: list[tuple[str, str, str]]):
    """[(icono, titular, detalle)] -> lista escaneable con filetes: el titular lleva la idea, el detalle la cifra."""
    html('<ul class="lista">' + "".join(
        f'<li>{svg(ico, 18)}<div><b>{tit}</b>' + (f'<span>{det}</span>' if det else "") + "</div></li>"
        for ico, tit, det in items) + "</ul>")


hallazgos = lista


def noticia(icono: str, etiqueta: str, color: str, titulo: str, texto: str = "", cifra: str = "", visual: str = "",
            tiempo: str = "", grande: bool = False):
    """Tarjeta del panel «Esta semana en Ecuador» (estilo Salud de Apple): etiqueta de color, titular, cifra, mini-visual."""
    tit = f'<div class="noticia-tit{"" if grande else " peq"}">{titulo}</div>'
    c = f'<div class="noticia-cifra num">{cifra}</div>' if cifra else ""
    t = f'<div class="noticia-txt">{texto}</div>' if texto else ""
    v = f'<div class="noticia-vis">{visual}</div>' if visual else ""
    ti = f'<div class="noticia-tiempo">{tiempo}</div>' if tiempo else ""
    html(f'<div class="noticia"><div class="noticia-eti" style="color:{color}">{svg(icono, 16)}<span>{etiqueta}</span></div>'
         f'{c}{tit}{t}{v}{ti}</div>')


def barras_verticales(filas: list[tuple[str, float, str, str]], alto: int = 64) -> str:
    """Barras verticales mínimas [(etiqueta, valor, color, texto)] en la misma escala (comparar 2–3 cifras)."""
    tope = max((v for _, v, _, _ in filas if v is not None and not pd.isna(v)), default=0) or 1
    cols = "".join(
        f'<div class="bv-col"><span class="bv-val num">{txt}</span><span class="bv-pista" style="height:{alto}px">'
        f'<i style="height:{max(3, (v or 0) / tope * alto):.0f}px;background:{color}"></i></span>'
        f'<span class="bv-etq">{etq}</span></div>' for etq, v, color, txt in filas)
    return f'<div class="bv">{cols}</div>'


def anillo(pct: float, color: str, centro: str, sub: str = "", tam: int = 148) -> str:
    """Indicador circular (probabilidad 0–1). Pista gris completa; arco del color del nivel; cifra al centro."""
    r = tam / 2 - 9
    circ = 2 * 3.14159265 * r
    largo = max(0.0, min(1.0, pct)) * circ
    c = tam / 2
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 {tam} {tam}" role="img" aria-label="{escape(centro)} {escape(sub)}">'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="#EDEDF0" stroke-width="12"/>'
            f'<circle cx="{c}" cy="{c}" r="{r:.1f}" fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round" '
            f'stroke-dasharray="{largo:.1f} {circ:.1f}" transform="rotate(-90 {c} {c})"/>'
            f'<text x="{c}" y="{c + 2}" text-anchor="middle" font-size="30" font-weight="600" fill="{T.INK}" '
            f'font-family="Geist, -apple-system, sans-serif" letter-spacing="-0.5">{escape(centro)}</text>'
            f'<text x="{c}" y="{c + 24}" text-anchor="middle" font-size="12.5" font-weight="600" fill="{color}" '
            f'font-family="Geist, -apple-system, sans-serif">{escape(sub)}</text></svg>')


def ranking(filas: list[dict], columnas: list[tuple[str, str]], seleccion: str | None = None, corte: int | None = None):
    """Tabla de lectura (no hoja de cálculo): posición, provincia, nivel con forma, barra y cifra.
    filas: [{cod, pos, prov, nivel, barra (0–1), color, celdas{col: html}}]; columnas: [(clave, título)].
    corte: dibuja una línea tras esa posición (p. ej. las 5 prioritarias)."""
    cab = "".join(f'<th class="{"n" if k != "nivel" else ""}">{t}</th>' for k, t in columnas)
    cuerpo = []
    for f in filas:
        celdas = "".join(f'<td class="{"n" if k != "nivel" else ""}">{f["celdas"].get(k, "")}</td>' for k, _ in columnas)
        barra = f'<div class="barra"><i style="width:{max(2, f["barra"] * 100):.0f}%;background:{f["color"]}"></i></div>'
        clases = " ".join(c for c in ("sel" if f["cod"] == seleccion else "", "top" if corte and f["pos"] <= corte else "",
                                      "corte" if corte and f["pos"] == corte else "") if c)
        cuerpo.append(f'<tr class="{clases}"><td class="pos">{f["pos"]}</td>'
                      f'<td class="prov">{f["prov"]}</td><td style="width:22%">{barra}</td>{celdas}</tr>')
    html(f'<table class="ranking"><thead><tr><th></th><th>Provincia</th><th></th>{cab}</tr></thead>'
         f'<tbody>{"".join(cuerpo)}</tbody></table>')


def chips(nombres: list[str]) -> str:
    return '<div class="chips">' + "".join(f"<span>{escape(n)}</span>" for n in nombres) + "</div>"


def rejilla_unidades(n_lleno: int, color: str, color_vacio: str, titulo: str, forma_vacia: str = "anillo") -> str:
    """10 × 10 = 100 unidades (Dear Data). n_lleno de 100 en color; el resto vacío (anillo) para no depender del color."""
    celdas = []
    for i in range(100):
        cx, cy = 7 + (i % 10) * 15, 7 + (i // 10) * 15
        if i < n_lleno:
            celdas.append(f'<circle cx="{cx}" cy="{cy}" r="5.2" fill="{color}"/>')
        else:
            celdas.append(f'<circle cx="{cx}" cy="{cy}" r="4.4" fill="none" stroke="{color_vacio}" stroke-width="1.6"/>')
    return (f'<svg class="rejilla" viewBox="0 0 150 150" width="150" height="150" role="img" aria-label="{escape(titulo)}">'
            f'<title>{escape(titulo)}</title>{"".join(celdas)}</svg>')


# ================================================================== estados vacíos
def sin_alertas(fuente: str, error: str | None, topico: str, topico_existe: bool | None):
    """Estado vacío que explica POR QUÉ no hay alertas y qué hacer, sin inventar datos."""
    if fuente != "kafka":
        motivo, pasos = "La fuente demo no generó semanas.", []
    elif error:
        motivo = "El dashboard no logra conectarse con Kafka, así que no puede leer alertas."
        pasos = ["Levanta Kafka y Spark con docker compose (ver docs/FLUJO_STREAMING.md).",
                 "Lanza el job streaming_alertas.py y luego el productor_kafka.py.",
                 "La vista se actualiza sola en cuanto Kafka responda."]
    elif topico_existe is False:
        motivo = f"Kafka responde, pero el tópico <span class='mono'>{escape(topico)}</span> todavía no existe."
        pasos = ["Lanza el job streaming_alertas.py: crea el tópico al publicar la primera alerta.",
                 "Luego el productor_kafka.py, que envía las semanas de 2025–2026."]
    else:
        motivo = (f"Kafka responde, pero aún no hay mensajes en <span class='mono'>{escape(topico)}</span>. "
                  "La vista se completa sola cuando el job de Spark publique la primera semana completa (24 provincias).")
        pasos = ["Comprueba que el productor_kafka.py esté enviando semanas y que streaming_alertas.py siga corriendo."]
    lista = f'<ol>{"".join(f"<li>{p}</li>" for p in pasos)}</ol>' if pasos else ""
    with tarjeta("vacio_alertas"):
        html(f'<div class="vacio-bloque"><div class="vacio-titulo">Sin alertas que mostrar</div><p>{motivo}</p>{lista}</div>')


def requiere_alertas(ctx: dict, semana):
    """Para vistas que dependen de las alertas: si no hay ninguna, explica por qué y detiene la página.
    Con Kafka, vuelve a comprobar cada 10 s y recarga sola cuando llegan alertas."""
    if semana is not None:
        return
    import carga
    k = ctx.get("consumidor")
    sin_alertas(ctx["fuente"], k.error if k else None, carga.KAFKA_TOPIC, k.topico_existe if k else None)
    if k is not None:
        estado_inicial = (k.error, k.topico_existe)

        @st.fragment(run_every=10)
        def _vigilar():
            if (k.error, k.topico_existe) != estado_inicial or not k.dataframe().empty:
                st.rerun(scope="app")
        _vigilar()
    st.stop()


def espacio(px: int):
    html(f'<div style="height:{px}px"></div>')


def nombres_resumen(nombres: list[str], max_n: int = 3) -> str:
    """«Napo, Pastaza y Orellana» o «Napo, Pastaza, Orellana y 4 más» (sin pills)."""
    if not nombres:
        return ""
    if len(nombres) <= max_n:
        return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]
    return ", ".join(nombres[:max_n]) + f" y {len(nombres) - max_n} más"


def ver_lista(nombres: list[str], etiqueta: str, clave: str, max_n: int = 3):
    """Botón terciario que abre la lista completa cuando hay más nombres de los que caben en el texto."""
    if len(nombres) > max_n:
        with st.popover(f"Ver las {len(nombres)} provincias", icon=":material/list:", width="content"):
            st.markdown(f"**{etiqueta}**")
            st.markdown("\n".join(f"{i}. {n}" for i, n in enumerate(nombres, 1)))


def leyenda_puntos(texto: str) -> str:
    return f'<span class="puntos-ley">{escape(texto)}</span>'


def proposito(semana_txt: str, horizonte_txt: str):
    """Qué es Vigía, qué anticipa y cómo leerlo. Visible en Panorama (requisito de comprensión)."""
    hechos = [
        ("activity", "Qué vigila", "Dengue y leptospirosis en las 24 provincias de Ecuador."),
        ("calendar-days", "Qué anticipa", "Si una provincia superará su <b>canal endémico</b> (más casos de lo habitual "
         "para esa semana del año) en las <b>semanas 2 a 4</b> siguientes."),
        ("database", "Con qué datos", "Gacetas del MSP, lluvia CHIRPS, clima ERA5, agua superficial Sentinel-1 y "
         "población INEC, por provincia y semana."),
        ("shield-check", "Para qué sirve", "Priorizar vigilancia y prevención. No diagnostica ni reemplaza la evaluación "
         "de los equipos de salud."),
    ]
    tiempo = (f'<div class="prop-tiempo"><span>Semana consultada: <b>{semana_txt}</b></span><span class="sep">·</span>'
              f'<span>Pronóstico para: <b>{horizonte_txt}</b></span></div>') if semana_txt else ""
    items = "".join(f'<div class="prop-item"><i>{svg(ic, 16)}</i><div><b>{t}</b><span>{d}</span></div></div>'
                    for ic, t, d in hechos)
    html(f'<div class="proposito"><div class="prop-cab"><div><div class="prop-tit">Vigía es un sistema de alerta '
         f'temprana de brotes tras lluvias e inundaciones</div>{tiempo}</div></div>'
         f'<div class="prop-items">{items}</div>'
         '<div class="prop-glosa"><b>Brote</b>: la provincia supera su canal endémico. <b>Alerta</b>: el modelo estima '
         'una probabilidad de brote igual o mayor a su umbral (nivel medio o alto); puede no terminar en brote. '
         '<b>Riesgo</b> es probabilidad, no gravedad clínica.</div></div>')


def barras_mini(valores: list[float], color: str, titulo: str, ancho: int = 96, alto: int = 26) -> str:
    """Columnas mínimas (lluvia semanal); un hueco = semana sin dato, no cero. La última, más intensa."""
    v = [None if x is None or pd.isna(x) else float(x) for x in valores]
    tope = max((x for x in v if x is not None), default=0) or 1
    n = len(v) or 1
    paso = ancho / n
    rects = "".join(
        f'<rect x="{i * paso + 1:.1f}" y="{alto - max(1.5, x / tope * (alto - 2)):.1f}" width="{paso - 2:.1f}" '
        f'height="{max(1.5, x / tope * (alto - 2)):.1f}" rx="1" fill="{color}" opacity="{1 if i == n - 1 else .55}"/>'
        for i, x in enumerate(v) if x is not None)
    return (f'<svg class="mini" width="{ancho}" height="{alto}" role="img" aria-label="{escape(titulo)}">'
            f'<title>{escape(titulo)}</title>{rects}</svg>')


def barra_apilada(partes: list[tuple[str, int, str]], total: int, unidad: str) -> str:
    """Una barra 100 % con categorías mutuamente excluyentes y su leyenda con cifras (denominador explícito)."""
    seg = "".join(f'<i style="flex:{n};background:{c}" title="{escape(e)}: {n} de {total} {unidad}"></i>' for e, n, c in partes)
    ley = "".join(f'<span><b style="background:{c}"></b>{escape(e)} <em class="num">{n}</em></span>' for e, n, c in partes)
    return f'<div class="apilada"><div class="apilada-barra">{seg}</div><div class="apilada-ley">{ley}</div></div>'


def limite(texto: str, enlace: str = "", pagina: str = ""):
    """Advertencia corta que cambia la interpretación del componente; enlace opcional a la explicación."""
    with st.container(key=f"limite_{pagina or 'x'}"):
        html(f'<div class="limite">{svg("triangle-alert", 15)}<span>{texto}</span></div>')
        if enlace and pagina:
            st.page_link(st.session_state["paginas"][pagina], label=enlace, icon=":material/arrow_forward:")


def acerca_vigia(width: str = "stretch"):
    """Panel bajo demanda: qué es Vigía, qué anticipa, con qué datos y cómo leer brote / alerta / riesgo."""
    with st.popover("Acerca de Vigía", icon=":material/info:", width=width):
        filas = [("activity", "Vigila", "Dengue y leptospirosis en las 24 provincias."),
                 ("calendar-days", "Anticipa", "Si una provincia superará su canal endémico en las semanas 2 a 4."),
                 ("database", "Usa", "Gacetas MSP, lluvia CHIRPS, clima ERA5, agua Sentinel-1, población INEC."),
                 ("shield-check", "Sirve para", "Priorizar vigilancia y prevención. No diagnostica.")]
        html('<div class="acerca">' + "".join(
            f'<div class="acerca-fila">{svg(ic, 16)}<b>{t}</b><span>{d}</span></div>' for ic, t, d in filas)
             + '<div class="acerca-glosa"><b>Brote</b> superar el canal endémico (media + 2 DE de esa semana, 2020–2024). '
               '<b>Alerta</b> probabilidad ≥ umbral del modelo; puede no terminar en brote. '
               '<b>Riesgo</b> es probabilidad, no gravedad clínica.</div></div>')


def kpi_franja(celdas: list[dict]):
    """Indicadores en una sola franja (una tarjeta, celdas separadas por líneas), no cuatro tarjetas idénticas.
    Celda: icono, color, etiqueta, valor, unidad, detalle (comparación), lateral (mini-serie), pie (puntos)."""
    out = []
    for c in celdas:
        u = f'<small>{c.get("unidad", "")}</small>' if c.get("unidad") else ""
        out.append(f'<div class="kfr-c"><div class="kfr-etq" style="--c:{c["color"]}">{svg(c["icono"], 16)}'
                   f'<span>{c["etiqueta"]}</span></div><div class="kfr-fila"><div class="kfr-val num">{c["valor"]}{u}</div>'
                   f'{c.get("lateral", "")}</div><div class="kfr-det">{c.get("detalle", "")}</div>'
                   f'<div class="kfr-pie">{c.get("pie", "")}</div></div>')
    html(f'<div class="kfr">{"".join(out)}</div>')
