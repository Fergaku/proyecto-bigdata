"""Visualizaciones de la nueva interfaz (estilo "atlas"). Colores y fuentes salen de ui/tokens.py."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from provincias import PROVINCIAS
from ui import tokens as T



# =================================================================== mapas (proyección propia, sin teselas)
LON = [-84.7, -75.0]
LAT = [-5.1, 1.75]
GAL_CAJA = ([-84.5, -81.35, -81.35, -84.5, -84.5], [-1.85, -1.85, 1.0, 1.0, -1.85])
FUERA = "#F1EEF3"


def _caja_redondeada(x0: float, x1: float, y0: float, y1: float, r: float = 0.28, pasos: int = 8):
    """Contorno de un rectángulo con esquinas redondeadas (para trazos de mapa, que no aceptan border-radius)."""
    import math
    xs, ys = [], []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(pasos + 1):
            t = math.radians(a0 + 90 * i / pasos)
            xs.append(cx + r * math.cos(t))
            ys.append(cy + r * math.sin(t))
    return xs + xs[:1], ys + ys[:1]


GAL_REDONDA = _caja_redondeada(GAL_CAJA[0][0], GAL_CAJA[0][1], GAL_CAJA[1][0], GAL_CAJA[1][2])


def _geo(fig: go.Figure, alto: int) -> go.Figure:
    fig.update_geos(scope="south america", resolution=110, projection_type="mercator", fitbounds=False,
                    lonaxis_range=LON, lataxis_range=LAT, visible=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(height=alto, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, dragmode=False,
                      clickmode="event+select")
    return fig


def _recuadro_galapagos(fig: go.Figure):
    """Recuadro discontinuo: Galápagos está dibujada más cerca del continente (posición no real)."""
    fig.add_trace(go.Scattergeo(lon=GAL_REDONDA[0], lat=GAL_REDONDA[1], mode="lines", hoverinfo="skip", showlegend=False,
                                line=dict(color=T.LINE_STRONG, width=1, dash="dot")))
    fig.add_trace(go.Scattergeo(lon=[-84.42], lat=[1.32], mode="text", text=["Galápagos · posición desplazada"],
                                textposition="middle right", hoverinfo="skip", showlegend=False,
                                textfont=dict(size=10.5, color=T.INK_MUTED, family=T.FUENTE_UI)))


def _rotulos(fig: go.Figure, anclas: dict | None, cods) -> None:
    """Rótulos estratégicos (selección y primeras provincias), no las 24: el mapa sigue legible."""
    cods = [c for c in dict.fromkeys(cods) if c and anclas and c in anclas]
    if not cods:
        return
    fig.add_trace(go.Scattergeo(lon=[anclas[c][0] for c in cods], lat=[anclas[c][1] + 0.16 for c in cods], mode="text",
                                text=[PROVINCIAS[c][0].replace("Santo Domingo de los Tsáchilas", "Sto. Domingo") for c in cods],
                                textposition="top center", hoverinfo="skip", showlegend=False,
                                textfont=dict(size=12, color=T.INK, family=T.FUENTE_UI, weight=600,
                                              shadow="0 0 3px #fff, 0 0 3px #fff, 0 0 2px #fff")))


def _contorno(fig: go.Figure, gj: dict, cod: str | None):
    if cod:
        fig.add_trace(go.Choropleth(geojson=gj, featureidkey="properties.codigo", locations=[cod], z=[1],
                                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                                    hoverinfo="skip", marker=dict(line=dict(color=T.INK, width=2.6))))


def _capa(fig, gj, cods, color, tips, opacidad=0.92, borde="white"):
    fig.add_trace(go.Choropleth(
        geojson=gj, featureidkey="properties.codigo", locations=list(cods), z=[1] * len(cods),
        colorscale=[[0, color], [1, color]], showscale=False,
        marker=dict(line=dict(color=borde, width=1.2), opacity=opacidad), text=list(tips),
        hovertemplate="%{text}<extra></extra>", selected=dict(marker=dict(opacity=1)),
        unselected=dict(marker=dict(opacity=opacidad))))


def _cab(cod: str) -> str:
    return f"<b>{PROVINCIAS[cod][0]}</b>  <span style='color:{T.INK_MUTED}'>{T.REGION_NOMBRE[PROVINCIAS[cod][3]]}</span>"


def _coma(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", " ")


def mapa_riesgo(gj: dict, res: pd.DataFrame, enfermedad: str, seleccion: str | None = None, alto: int = 520,
                atenuar: set[str] | None = None, etiquetas: dict | None = None, rotular=()) -> go.Figure:
    """Riesgo PREDICHO por provincia. res: provincia_cod, nivel_riesgo, prob_brote, tasa_100k."""
    d = pd.DataFrame({"cod": list(PROVINCIAS)}).merge(res, left_on="cod", right_on="provincia_cod", how="left")
    d["nivel"] = d.nivel_riesgo.fillna("sin dato")

    def tip(r):
        partes = [_cab(r.cod), f"<span style='color:{T.RIESGO_INK[r.nivel]}'>{T.RIESGO_FORMA[r.nivel]} Riesgo {r.nivel}</span>"]
        if pd.notna(r.prob_brote):
            partes.append(f"Probabilidad de brote en las semanas 2 a 4: <b>{r.prob_brote * 100:.0f} %</b>")
        if enfermedad == "dengue" and pd.notna(r.tasa_100k):
            partes.append(f"Tasa estimada (modelo de regresión): {_coma(r.tasa_100k)} por 100 000 hab.")
        return "<br>".join(partes)

    d["tip"] = d.apply(tip, axis=1)
    if atenuar:
        fuera = d.cod.isin(atenuar)
        d.loc[fuera, "nivel"] = "fuera"
        d.loc[fuera, "tip"] = d.loc[fuera, "cod"].map(lambda c: f"{_cab(c)}<br>Fuera del filtro de región")
    fig = go.Figure()
    for nivel in ["fuera", "sin dato"] + T.NIVELES:
        s = d[d.nivel == nivel]
        if len(s):
            if nivel == "sin dato":  # ausencia de dato = provincia hueca con contorno (no se confunde con riesgo bajo ni con cero)
                _capa(fig, gj, s.cod, "#FFFFFF", s.tip, 1, borde=T.CONTORNO)
            else:
                _capa(fig, gj, s.cod, FUERA if nivel == "fuera" else T.RIESGO[nivel], s.tip, 0.92)
    _contorno(fig, gj, seleccion)
    _recuadro_galapagos(fig)
    _rotulos(fig, etiquetas, [seleccion, *rotular])
    return _geo(fig, alto)


# Incidencia OBSERVADA: clases fijas (quintiles de las provincia-semanas con incidencia > 0, 2020–2026), así el color
# significa lo mismo en todas las semanas. Cero y «sin dato» tienen color propio.
SIN_DATO_MAPA = "#DAD5DF"
CERO = "#F1E3D3"      # crema de marca: «cero casos»


def cortes_incidencia(h: pd.DataFrame, col: str) -> list[float]:
    v = h[col][h[col] > 0].dropna()
    if v.empty:
        return []
    q = v.quantile([0.2, 0.4, 0.6, 0.8]).tolist()
    return [round(x, 1) if x < 10 else round(x) for x in q]


def clase_incidencia(v: float, cortes: list[float]) -> int:
    """-1 sin dato, 0 cero, 1..5 clase."""
    if pd.isna(v):
        return -1
    if v <= 0:
        return 0
    return 1 + sum(v > c for c in cortes)


def mapa_incidencia(gj: dict, valores: pd.Series, cortes: list[float], unidad: str, etq_semana: str,
                    seleccion: str | None = None, alto: int = 520, atenuar: set[str] | None = None,
                    etiquetas: dict | None = None, rotular=(), nota_tip: dict | None = None) -> go.Figure:
    """Coroplético secuencial (lavanda) de incidencia observada. valores: cod -> valor (NaN = sin dato)."""
    sec = T.SECUENCIAL[1:]
    fig = go.Figure()
    grupos: dict = {}
    for c in PROVINCIAS:
        v = valores.get(c)
        k = "fuera" if atenuar and c in atenuar else clase_incidencia(v, cortes)
        if k == "fuera":
            tip = f"{_cab(c)}<br>Fuera del filtro de región"
        elif k == -1:
            tip = f"{_cab(c)}<br>Sin dato en {etq_semana}: la gaceta no trae esta provincia o no se pudo leer"
        else:
            tip = f"{_cab(c)}<br><b>{_coma(v)}</b> {unidad} · {etq_semana}"
            if nota_tip and nota_tip.get(c):
                tip += f"<br><span style='color:{T.INK_MUTED}'>{nota_tip[c]}</span>"
        grupos.setdefault(k, []).append((c, tip))
    for k, filas in grupos.items():
        color = FUERA if k == "fuera" else SIN_DATO_MAPA if k == -1 else CERO if k == 0 else sec[k - 1]
        _capa(fig, gj, [c for c, _ in filas], color, [t for _, t in filas], 0.95)
    _contorno(fig, gj, seleccion)
    _recuadro_galapagos(fig)
    _rotulos(fig, etiquetas, [seleccion, *rotular])
    return _geo(fig, alto)


D_MAX = 44  # diámetro (px) del círculo para el valor de referencia


def diametro(v: float, ref: float) -> float:
    return max(5.0, D_MAX * (max(v, 0) / ref) ** 0.5) if ref else 5.0


def mapa_casos(gj: dict, anclas: dict, casos: pd.Series, estimado: pd.Series, ref: float, etq_semana: str,
               seleccion: str | None = None, alto: int = 520, atenuar: set[str] | None = None, rotular=()) -> go.Figure:
    """Símbolos proporcionales (área ∝ casos) en un punto representativo de cada provincia.
    No son ubicaciones de casos: el dato es provincial. Círculo lleno = casos reportados; anillo = casos estimados
    (tasa publicada × población INEC). Las provincias sin dato se pintan de gris y no llevan símbolo."""
    fig = go.Figure()
    con = [c for c in PROVINCIAS if pd.notna(casos.get(c)) and not (atenuar and c in atenuar)]
    sin = [c for c in PROVINCIAS if pd.isna(casos.get(c)) and not (atenuar and c in atenuar)]
    fuera = [c for c in PROVINCIAS if atenuar and c in atenuar]
    if con:
        _capa(fig, gj, con, "#F7F4F9", [f"{_cab(c)}<br><b>{_coma(casos[c], 0)}</b> casos{' estimados' if estimado.get(c) else ''} · {etq_semana}"
                                        for c in con], 1)
    if sin:
        _capa(fig, gj, sin, SIN_DATO_MAPA, [f"{_cab(c)}<br>Sin dato en {etq_semana}" for c in sin], 0.9)
    if fuera:
        _capa(fig, gj, fuera, FUERA, [f"{_cab(c)}<br>Fuera del filtro de región" for c in fuera], 1)
    _contorno(fig, gj, seleccion)
    pts = sorted([c for c in con if c in anclas], key=lambda c: -casos[c])  # los grandes debajo
    for est in (False, True):
        g = [c for c in pts if bool(estimado.get(c)) == est and casos[c] > 0]
        if g:
            fig.add_trace(go.Scattergeo(
                lon=[anclas[c][0] for c in g], lat=[anclas[c][1] for c in g], mode="markers", showlegend=False,
                marker=dict(size=[diametro(casos[c], ref) for c in g], sizemode="diameter",
                            color=_rgba(T.ROSE_INK, 0.12 if est else 0.55),
                            line=dict(color=T.ROSE_INK if est else "white", width=1.8 if est else 1)),
                text=[f"{_cab(c)}<br><b>{_coma(casos[c], 0)}</b> casos{' estimados' if est else ' reportados'} · {etq_semana}"
                      for c in g], hovertemplate="%{text}<extra></extra>"))
    ceros = [c for c in pts if casos[c] <= 0]
    if ceros:
        fig.add_trace(go.Scattergeo(lon=[anclas[c][0] for c in ceros], lat=[anclas[c][1] for c in ceros], mode="markers",
                                    marker=dict(size=7, symbol="line-ew", line=dict(color=T.INK_MUTED, width=1.6)),
                                    text=[f"{_cab(c)}<br>0 casos · {etq_semana}" for c in ceros],
                                    hovertemplate="%{text}<extra></extra>", showlegend=False))
    _recuadro_galapagos(fig)
    _rotulos(fig, {c: (x, y + 0.12) for c, (x, y) in anclas.items()}, [seleccion, *rotular])
    return _geo(fig, alto)


# =================================================================== utilidades
def _rgba(hex_: str, a: float) -> str:
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


def _etq(key: int) -> str:
    return f"SE{key % 100:02d}·{key // 100}"


MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def fechas_es(fig: go.Figure, inicio, fin, cada_meses: int = 6, **sel):
    """Marcas del eje de tiempo en español (Plotly no trae el locale es cargado en Streamlit)."""
    inicio, fin = pd.Timestamp(inicio), pd.Timestamp(fin)
    marcas = [m for m in pd.date_range(inicio.to_period("M").to_timestamp(), fin, freq="MS") if (m.month - 1) % cada_meses == 0]
    fig.update_xaxes(tickvals=marcas, ticktext=[f"{MESES[m.month - 1]} {m.year}" for m in marcas], **sel)
    return fig


VALOR_HIST = {"dengue": ("dengue_tasa_semana", "tasa semanal por 100 000 hab."),
              "leptospirosis": ("lepto_casos_semana", "casos semanales")}


# =================================================================== Monitoreo territorial
def mapa_puntos(puntos: dict, a: pd.DataFrame, semanas: list[int], semana: int, enfermedad: str,
                alto: int = 560) -> go.Figure:
    """Mapa de puntos (Dear Data): cada provincia es una rejilla de puntos del color de su nivel.
    Animado por semana con los controles de Plotly (se reproduce en el navegador, sin recargar la página)."""
    base = pd.DataFrame([(c, x, y) for c in PROVINCIAS for x, y in puntos.get(c, [])], columns=["cod", "x", "y"])
    base["nombre"] = base.cod.map(lambda c: PROVINCIAS[c][0])

    def trazas(key):
        n = a[a.semana_key == key].set_index("provincia_cod")
        d = base.copy()
        d["nivel"] = d.cod.map(n.nivel_riesgo).fillna("sin dato")
        d["prob"] = d.cod.map(n.prob_brote)
        out = []
        for nivel in ["sin dato"] + T.NIVELES:
            s = d[d.nivel == nivel]
            txt = [f"<b>{nm}</b><br>{T.RIESGO_FORMA[nivel]} Riesgo {nivel}" + ("" if pd.isna(p) else f"<br>Probabilidad: {p * 100:.0f} %")
                   for nm, p in zip(s.nombre, s.prob)]
            out.append(go.Scatter(x=s.x, y=s.y, mode="markers", name=nivel.capitalize(), text=txt,
                                  hovertemplate="%{text}<extra></extra>", showlegend=False,
                                  marker=dict(size=6.5, color=T.RIESGO[nivel], line=dict(width=0))))
        return out

    i = semanas.index(semana) if semana in semanas else len(semanas) - 1
    fig = go.Figure(data=trazas(semanas[i]), frames=[go.Frame(data=trazas(k), name=str(k)) for k in semanas])
    paso = max(1, len(semanas) // 6)
    fig.update_layout(
        height=alto, margin=dict(l=0, r=0, t=0, b=70), dragmode=False,
        xaxis=dict(visible=False, range=LON, fixedrange=True),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1, range=LAT, fixedrange=True),
        shapes=[dict(type="path", path="M " + " L ".join(f"{x:.4f},{y:.4f}" for x, y in zip(*GAL_REDONDA)) + " Z",
                     line=dict(color=T.LINE_STRONG, width=1, dash="dot"))],
        annotations=[dict(x=-84.42, y=1.32, xanchor="left", text="Galápagos · posición desplazada", showarrow=False,
                          font=dict(size=10.5, color=T.INK_MUTED))],
        updatemenus=[dict(type="buttons", direction="left", x=0, y=-0.02, xanchor="left", yanchor="top", showactive=False,
                          bgcolor="white", bordercolor=T.LINE_STRONG, font=dict(color=T.INK, size=12), pad=dict(t=6, r=6),
                          buttons=[dict(label="▶  Reproducir", method="animate",
                                        args=[None, dict(frame=dict(duration=650, redraw=True), transition=dict(duration=0),
                                                         fromcurrent=True, mode="immediate")]),
                                   dict(label="Pausa", method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])],
        sliders=[dict(active=i, x=0.2, len=0.8, y=-0.02, yanchor="top", pad=dict(t=6, b=0),
                      currentvalue=dict(prefix="", xanchor="right", font=dict(color=T.INK, size=12, family=T.FUENTE_UI)),
                      tickcolor=T.LINE_STRONG, font=dict(color=T.INK_MUTED, size=10), bgcolor=T.LAVENDER_BG,
                      activebgcolor=T.LAVENDER_INK, bordercolor=T.LINE, borderwidth=1,
                      steps=[dict(method="animate", label=_etq(k) if j % paso == 0 else "",
                                  args=[[str(k)], dict(mode="immediate", frame=dict(duration=0, redraw=True),
                                                       transition=dict(duration=0))]) for j, k in enumerate(semanas)])])
    # el texto del deslizador muestra la semana completa aunque la marca esté vacía
    for st_, k in zip(fig.layout.sliders[0].steps, semanas):
        st_.update(name=_etq(k))
    return fig


def linea_tiempo(a: pd.DataFrame, semanas: list[int], semana: int, nivel: str = "alto", alto: int = 190) -> go.Figure:
    """Número de provincias en el nivel indicado por semana de alerta. Eje Y visible (conteo, 0–24),
    pico anotado y valor de la semana activa rotulado. Clic en una barra = cambiar de semana."""
    n = a[a.nivel_riesgo == nivel].groupby("semana_key").size().reindex(semanas, fill_value=0)
    colores = [T.RIESGO[nivel] if k == semana else _rgba(T.RIESGO[nivel], 0.32) for k in semanas]
    x = [_etq(k) for k in semanas]
    texto = [str(v) if k == semana else "" for k, v in zip(semanas, n.values)]
    fig = go.Figure(go.Bar(x=x, y=n.values, marker=dict(color=colores, line=dict(width=0)), customdata=semanas,
                           text=texto, textposition="outside", cliponaxis=False,
                           textfont=dict(family=T.FUENTE_UI, size=12, color=T.INK),
                           hovertemplate="%{x}<br><b>%{y}</b> de 24 provincias en riesgo " + nivel + "<extra></extra>"))
    tope = max(5, int(n.max()) + 2)
    if n.max() > 0:
        kp = n.idxmax()
        if kp != semana:
            fig.add_annotation(x=_etq(kp), y=int(n.max()), text=f"Pico: {int(n.max())}", showarrow=False, yshift=12,
                               font=dict(size=11, color=T.INK_2, family=T.FUENTE_UI))
    paso = max(1, len(semanas) // 8)
    fig.update_layout(height=alto, margin=dict(l=0, r=0, t=10, b=24), bargap=0.25, clickmode="event+select", dragmode=False,
                      xaxis=dict(type="category", tickvals=x[::paso], ticks="", linecolor=T.LINE_STRONG, tickangle=0, fixedrange=True),
                      yaxis=dict(range=[0, tope], fixedrange=True, nticks=4, title=dict(text="Provincias", font=dict(size=12, color=T.INK_MUTED)),
                                 gridcolor=T.LINE))
    return fig


def serie_probabilidad(a_prov: pd.DataFrame, semana: int, umbrales: dict | None = None, alto: int = 190,
                       etiquetas: dict | None = None) -> go.Figure:
    """Probabilidad predicha de brote de una provincia por semana de emisión, con los umbrales medio y alto del modelo.
    Solo dibuja lo que el modelo emitió hasta cada semana (nada observado después)."""
    d = a_prov.sort_values("semana_key")
    x = [(etiquetas or {}).get(k, _etq(k)) for k in d.semana_key]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=d.prob_brote * 100, mode="lines+markers", line=dict(color=T.LAVENDER_INK, width=2),
                             marker=dict(size=4, color=T.LAVENDER_INK),
                             hovertemplate="Emitido la semana del %{x}<br><b>%{y:.0f} %</b> de probabilidad de brote<extra></extra>"))
    for nombre, color in (("medio", T.RIESGO_INK["medio"]), ("alto", T.RIESGO_INK["alto"])):
        u = (umbrales or {}).get(nombre)
        if u is not None:
            fig.add_hline(y=u * 100, line=dict(color=color, width=1, dash="dot"))
            fig.add_annotation(x=1, xref="paper", xanchor="right", y=u * 100, yanchor="bottom", showarrow=False,
                               text=f"umbral {nombre} {u * 100:.0f} %", font=dict(size=10.5, color=color))
    if semana in set(d.semana_key):
        y = float(d.loc[d.semana_key == semana, "prob_brote"].iloc[0] * 100)
        xs = (etiquetas or {}).get(semana, _etq(semana))
        fig.add_trace(go.Scatter(x=[xs], y=[y], mode="markers+text", hoverinfo="skip", text=[f"{y:.0f} %"],
                                 textposition="top center", textfont=dict(size=12, color=T.INK, family=T.FUENTE_UI),
                                 marker=dict(size=10, color=T.LAVENDER_INK, line=dict(width=2, color="white"))))
    fig.update_layout(height=alto, showlegend=False, margin=dict(l=0, r=0, t=14, b=20), dragmode=False,
                      xaxis=dict(type="category", tickvals=x[:: max(1, len(x) // 4)], ticks="", fixedrange=True, tickangle=0),
                      yaxis=dict(range=[0, 108], ticksuffix=" %", tickvals=[0, 50, 100], fixedrange=True))
    return fig


AMBIENTALES = [("s1_agua_nueva_pct", "Agua superficial nueva · Sentinel-1 (% del área)", "line"),
               ("temperatura_media_c", "Temperatura media · ERA5 (°C)", "line"),
               ("humedad_relativa_media_pct", "Humedad relativa media · ERA5 (%)", "line")]


def series_ambientales(h: pd.DataFrame, cod: str, anios: tuple[int, int], alto: int = 520) -> go.Figure:
    """Cuatro paneles con el mismo eje de tiempo (sin doble eje Y). Datos observados por provincia y semana."""
    d = h[(h.codigo_provincia == cod) & h.anio_epi.between(*anios)].sort_values("fecha_inicio")
    fig = make_subplots(rows=len(AMBIENTALES), cols=1, shared_xaxes=True, vertical_spacing=0.07,
                        subplot_titles=[t for _, t, _ in AMBIENTALES])
    for i, (col, _, tipo) in enumerate(AMBIENTALES, 1):
        color = T.TURQUESA if col == "lluvia_mm" else T.TURQUESA_INK if col.startswith("s1") else T.INK_2
        if tipo == "bar":
            fig.add_trace(go.Bar(x=d.fecha_inicio, y=d[col], marker=dict(color=color, line=dict(width=0)),
                                 hovertemplate="%{x|%d %b %Y}<br>%{y:.0f} mm<extra></extra>"), row=i, col=1)
        else:
            fig.add_trace(go.Scatter(x=d.fecha_inicio, y=d[col], mode="lines", connectgaps=False, line=dict(color=color, width=1.8),
                                     hovertemplate="%{x|%d %b %Y}<br>%{y:.1f}<extra></extra>"), row=i, col=1)
    fig.update_layout(height=alto, showlegend=False, bargap=0.1, hovermode="x unified", margin=dict(l=0, r=0, t=26, b=10))
    if len(d):
        fechas_es(fig, d.fecha_inicio.min(), d.fecha_inicio.max(), cada_meses=3 if anios[1] - anios[0] < 2 else 6)
    for an in fig.layout.annotations:
        an.update(x=0, xanchor="left", font=dict(size=12.5, color=T.INK, family=T.FUENTE_UI))
    return fig


def multiples(h: pd.DataFrame, cods: list[str], enfermedad: str, hasta: int, semanas_atras: int = 104,
              alto: int = 230) -> go.Figure:
    """Small multiples con la MISMA escala: serie observada (no predicha) de cada provincia.
    Los huecos sin dato se dejan como huecos."""
    col, unidad = VALOR_HIST[enfermedad]
    d = h[h.semana_key <= hasta]
    claves = sorted(d.semana_key.unique())[-semanas_atras:]
    d = d[d.semana_key.isin(claves)]
    fig = make_subplots(rows=1, cols=len(cods), shared_yaxes=True, horizontal_spacing=0.03,
                        subplot_titles=[PROVINCIAS[c][0] for c in cods])
    for i, c in enumerate(cods, start=1):
        s = d[d.codigo_provincia == c].sort_values("fecha_inicio")
        color = T.REGION[PROVINCIAS[c][3]]
        fig.add_trace(go.Scatter(x=s.fecha_inicio, y=s[col], mode="lines", connectgaps=False, fill="tozeroy",
                                 fillcolor=_rgba(color, 0.18), line=dict(color=color, width=1.6),
                                 hovertemplate=f"<b>{PROVINCIAS[c][0]}</b><br>%{{x|%d %b %Y}}<br>%{{y:.1f}} {unidad}<extra></extra>"),
                      row=1, col=i)
    fig.update_layout(height=alto, showlegend=False, margin=dict(l=0, r=0, t=28, b=10), dragmode=False)
    fig.update_xaxes(fixedrange=True)
    if len(d):
        fechas_es(fig, d.fecha_inicio.min(), d.fecha_inicio.max(), cada_meses=12)
    fig.update_yaxes(fixedrange=True, nticks=4)
    fig.update_yaxes(title=dict(text=unidad, font=dict(size=12, color=T.INK_MUTED)), row=1, col=1)
    for an in fig.layout.annotations:
        an.update(font=dict(size=12.5, color=T.INK, family=T.FUENTE_UI), x=an.x, xanchor="center")
    return fig


# =================================================================== Análisis epidemiológico
def _casos_mes_region(h: pd.DataFrame, enfermedad: str) -> pd.DataFrame:
    """Casos mensuales por región. Dengue: casos estimados = tasa semanal × población / 100 000.
    Leptospirosis: casos semanales. El valor mensual de una provincia = promedio de sus semanas con dato × semanas
    del mes, y solo si al menos la mitad de las semanas tiene dato; si no, la provincia-mes queda fuera (no se pone 0)."""
    d = h.copy()
    d["v"] = d.dengue_tasa_semana * d.poblacion_inec / 1e5 if enfermedad == "dengue" else d.lepto_casos_semana
    d["mes"] = d.fecha_inicio.dt.to_period("M").dt.to_timestamp()
    pm = d.groupby(["codigo_provincia", "region", "mes"]).agg(media=("v", "mean"), n=("v", "size"), k=("v", "count")).reset_index()
    pm["casos"] = (pm.media * pm.n).where(pm.k >= pm.n / 2)
    reg = pm.groupby(["mes", "region"]).casos.sum(min_count=1).unstack("region")
    return reg[[r for r in T.ORDEN_REGIONES if r in reg.columns]].dropna(how="all")


def _periodo(reg: pd.DataFrame, periodo) -> pd.DataFrame:
    return reg if not periodo else reg[(reg.index.year >= periodo[0]) & (reg.index.year <= periodo[1])]


def _bandas_anio(fig: go.Figure, inicio, fin):
    """Años alternos sombreados y rotulados arriba: facilita leer el periodo sin cuadrícula."""
    for anio in range(inicio.year, fin.year + 1):
        x0, x1 = max(pd.Timestamp(f"{anio}-01-01"), inicio), min(pd.Timestamp(f"{anio}-12-31"), fin)
        if anio % 2 == 0:
            fig.add_vrect(x0=x0, x1=x1, fillcolor="#F7F4F9", line_width=0, layer="below")
        fig.add_annotation(x=x0 + (x1 - x0) / 2, y=1, yref="paper", yanchor="bottom", text=str(anio), showarrow=False,
                           font=dict(size=11, color=T.INK_MUTED, family=T.FUENTE_UI))


def streamgraph(h: pd.DataFrame, enfermedad: str, periodo=None, region: str = "todas", alto: int = 440) -> go.Figure:
    """Casos mensuales por región como corriente simétrica. Con una región elegida, las demás se atenúan y los
    picos anotados son los de esa región."""
    reg = _periodo(_casos_mes_region(h, enfermedad), periodo).fillna(0)
    fig = go.Figure()
    if reg.empty:
        return fig
    total = reg.sum(axis=1)
    piso = -total / 2
    fig.add_trace(go.Scatter(x=reg.index, y=piso, mode="lines", line=dict(width=0, shape="spline", smoothing=0.7),
                             hoverinfo="skip", showlegend=False))
    acum, techos = piso.copy(), {}
    for r in reg.columns:
        acum = acum + reg[r]
        techos[r] = acum.copy()
        activa = region in ("todas", r)
        fig.add_trace(go.Scatter(
            x=reg.index, y=acum, mode="lines", fill="tonexty", name=T.REGION_NOMBRE[r],
            line=dict(width=1, color="white", shape="spline", smoothing=0.7),
            fillcolor=_rgba(T.REGION[r], 0.85 if activa else 0.18), customdata=reg[r].round(0),
            hovertemplate=f"<b>{T.REGION_NOMBRE[r]}</b> · %{{x|%m/%Y}}<br>%{{customdata:,.0f}} casos en el mes<extra></extra>"))
        interior = reg[r].iloc[3:-3] if len(reg) > 8 else reg[r]
        if activa and interior.max() > total.max() * 0.25:
            m = interior.idxmax()
            fig.add_annotation(x=m, y=float(acum[m] - reg[r][m] / 2), text=T.REGION_NOMBRE[r], showarrow=False,
                               font=dict(color="white", size=12, family=T.FUENTE_UI))
    serie = total if region == "todas" else reg.get(region, total * 0)
    techo = total / 2 if region == "todas" else techos.get(region, total / 2)
    _bandas_anio(fig, reg.index.min(), reg.index.max())
    for anio, m in serie.groupby(serie.index.year).idxmax().items():  # pico de cada año, calculado de los datos
        if serie[m] > 0:
            fig.add_annotation(x=m, y=float(techo[m]), text=f"<b>{serie[m]:,.0f}</b> · {MESES[m.month - 1]}".replace(",", " "),
                               showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=T.INK_MUTED, ax=0, ay=-22,
                               font=dict(size=11, color=T.INK, family=T.FUENTE_UI), bgcolor="rgba(255,255,255,.85)")
    if enfermedad == "leptospirosis" and reg.index.min() < pd.Timestamp("2023-01-01") < reg.index.max():
        fig.add_vline(x=pd.Timestamp("2023-01-01").timestamp() * 1000, line=dict(dash="dot", color=T.INK_MUTED, width=1))
        fig.add_annotation(x=pd.Timestamp("2023-01-01"), y=float(-total.max() / 2), text="cambio de definición<br>(A270–A279)",
                           showarrow=False, xanchor="right", yanchor="bottom", xshift=-6, font=dict(size=12, color=T.INK_MUTED))
    fig.update_layout(height=alto, showlegend=False, hovermode="closest", margin=dict(l=0, r=0, t=26, b=10))
    fig.update_yaxes(visible=False, range=[-total.max() / 2 * 1.08, total.max() / 2 * 1.32])
    fechas_es(fig, reg.index.min(), reg.index.max())
    return fig


def lineas_region(h: pd.DataFrame, enfermedad: str, periodo=None, region: str = "todas", alto: int = 440) -> go.Figure:
    """Alternativa cuantitativa: un panel por región, eje Y propio en casos por mes, pico anotado."""
    reg = _periodo(_casos_mes_region(h, enfermedad), periodo)
    if region != "todas" and region in reg.columns:
        reg = reg[[region]]
    fig = make_subplots(rows=len(reg.columns), cols=1, shared_xaxes=True, vertical_spacing=0.07,
                        subplot_titles=[T.REGION_NOMBRE[r] for r in reg.columns])
    for i, r in enumerate(reg.columns, start=1):
        fig.add_trace(go.Scatter(x=reg.index, y=reg[r], mode="lines", connectgaps=False, line=dict(color=T.REGION[r], width=2),
                                 hovertemplate=f"<b>{T.REGION_NOMBRE[r]}</b> · %{{x|%m/%Y}}<br>%{{y:,.0f}} casos en el mes<extra></extra>"),
                      row=i, col=1)
        if reg[r].notna().any():
            m = reg[r].idxmax()
            fig.add_trace(go.Scatter(x=[m], y=[reg[r][m]], mode="markers+text", text=[f"{reg[r][m]:,.0f}".replace(",", " ")],
                                     textposition="middle right", hoverinfo="skip", marker=dict(size=7, color=T.REGION[r]),
                                     textfont=dict(size=11, color=T.INK, family=T.FUENTE_UI)), row=i, col=1)
    fig.update_layout(height=alto if len(reg.columns) > 1 else 280, showlegend=False, margin=dict(l=0, r=30, t=24, b=10))
    fig.update_yaxes(nticks=3, rangemode="tozero")
    fig.update_yaxes(title=dict(text="casos / mes", font=dict(size=12, color=T.INK_MUTED)), row=1, col=1)
    if len(reg):
        fechas_es(fig, reg.index.min(), reg.index.max())
    for an in fig.layout.annotations:
        an.update(x=0, xanchor="left", font=dict(size=12, color=T.INK, family=T.FUENTE_UI))
    return fig


def lluvia_incidencia(h: pd.DataFrame, cod: str, enfermedad: str, anios: tuple[int, int], alto: int = 460) -> go.Figure:
    """Dos paneles con el mismo eje de tiempo (sin doble eje Y): lluvia arriba, enfermedad abajo."""
    col, unidad = VALOR_HIST[enfermedad]
    d = h[(h.codigo_provincia == cod) & h.anio_epi.between(*anios)].sort_values("fecha_inicio")
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1, row_heights=[0.4, 0.6],
                        subplot_titles=["Precipitación semanal · CHIRPS (mm)", f"{enfermedad.capitalize()} · {unidad}"])
    fig.add_trace(go.Bar(x=d.fecha_inicio, y=d.lluvia_mm, marker=dict(color=T.TURQUESA, line=dict(width=0)),
                         hovertemplate="%{x|%d %b %Y}<br>%{y:.0f} mm<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=d.fecha_inicio, y=d[col], mode="lines", connectgaps=False,
                             line=dict(color=T.ROSE_INK if enfermedad == "dengue" else T.LAVENDER_INK, width=2),
                             hovertemplate="%{x|%d %b %Y}<br>%{y:.1f}<extra></extra>"), row=2, col=1)
    if enfermedad == "leptospirosis" and anios[0] <= 2023 <= anios[1]:
        fig.add_vline(x=pd.Timestamp("2023-01-01").timestamp() * 1000, line=dict(dash="dot", color=T.INK_MUTED, width=1),
                      row=2, col=1)
    fig.update_layout(height=alto, showlegend=False, bargap=0.1, hovermode="x unified", margin=dict(l=0, r=0, t=26, b=10))
    if len(d):
        fechas_es(fig, d.fecha_inicio.min(), d.fecha_inicio.max(), cada_meses=3 if anios[1] - anios[0] < 2 else 6)
    for an in fig.layout.annotations:
        an.update(x=0, xanchor="left", font=dict(size=12.5, color=T.INK, family=T.FUENTE_UI))
    return fig


SIN_DATO = "#FFFFFF"  # hueco blanco con borde: «sin dato»


def calendario(h: pd.DataFrame, anio: int, enfermedad: str, provincias: list[str] | None = None) -> tuple[go.Figure, float | None]:
    """Heatmap provincia × semana con tres estados: sin dato (hueco), cero (crema) e incidencia (escala lavanda→ciruela,
    con tope en el p95 del año). Provincias agrupadas por región."""
    col, unidad = VALOR_HIST[enfermedad]
    d = h[h.anio_epi == anio]
    orden = {r: i for i, r in enumerate(["costa", "sierra", "amazonia", "insular"])}
    provs = sorted(provincias or PROVINCIAS, key=lambda c: (orden[PROVINCIAS[c][3]], PROVINCIAS[c][0]))
    con_dato = d.dropna(subset=[col])
    ult = int(con_dato.semana_epi.max()) if len(con_dato) else 52  # no se dibujan semanas futuras o aún sin gaceta
    m = d.pivot_table(index="codigo_provincia", columns="semana_epi", values=col, aggfunc="first").reindex(
        index=provs, columns=range(1, ult + 1))
    x = [f"SE{s:02d}" for s in m.columns]
    y = [PROVINCIAS[c][0] for c in m.index]
    pos = m.where(m > 0)
    tope = float(pd.Series(pos.values.ravel()).dropna().quantile(0.95)) if pos.notna().any().any() else None
    cero = m.where(m == 0).notna().astype(float).where(m == 0)
    sec = T.SECUENCIAL[1:]  # el tono más claro se reserva: cualquier incidencia > 0 debe verse claramente lavanda
    escala = [[i / (len(sec) - 1), c] for i, c in enumerate(sec)]
    fig = go.Figure()
    fig.add_trace(go.Heatmap(z=cero.values, x=x, y=y, colorscale=[[0, CERO], [1, CERO]], showscale=False, xgap=2, ygap=2,
                             hovertemplate="<b>%{y}</b> · %{x}<br>0 " + unidad + "<extra></extra>"))
    fig.add_trace(go.Heatmap(z=pos.values, x=x, y=y, colorscale=escala, zmin=0, zmax=tope, xgap=2, ygap=2,
                             hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.1f} " + unidad + "<extra></extra>",
                             colorbar=dict(thickness=8, len=0.5, outlinewidth=0, y=1, yanchor="top",
                                           tickfont=dict(color=T.INK_MUTED, size=11.5, family=T.FUENTE_UI))))
    # «Sin dato» = celda vacía (fondo blanco con las líneas de la rejilla), distinta de cero (crema) y de incidencia (lavanda)
    fig.add_trace(go.Heatmap(z=m.isna().astype(float).where(m.isna()).values, x=x, y=y, showscale=False, xgap=2, ygap=2,
                             colorscale=[[0, "white"], [1, "white"]], hovertemplate="<b>%{y}</b> · %{x}<br>sin dato<extra></extra>"))
    fig.update_layout(height=24 * len(y) + 70, plot_bgcolor=T.LINE_STRONG, margin=dict(l=0, r=0, t=8, b=10))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(family=T.FUENTE_UI, size=12, color=T.INK_2))
    fig.update_xaxes(side="top", nticks=13, showline=False, ticks="")
    return fig, tope


# =================================================================== Modelo predictivo
def mancuernas(filas: list[dict], alto: int | None = None) -> go.Figure:
    """Modelo frente a persistencia en la escala completa 0–1. La diferencia va rotulada a la derecha con flecha y
    palabra (mejora / empeora), no solo con color. filas: [{metrica, modelo, base}], mayor = mejor en todas."""
    d = pd.DataFrame(filas)
    fig = go.Figure()
    for _, r in d.iterrows():
        mejor = r.modelo >= r.base
        fig.add_trace(go.Scatter(x=[r.base, r.modelo], y=[r.metrica] * 2, mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(color=_rgba(T.RIESGO["bajo"] if mejor else T.RIESGO["alto"], 0.55), width=4)))
    fig.add_trace(go.Scatter(x=d.base, y=d.metrica, mode="markers", name="Persistencia",
                             marker=dict(size=12, color="white", line=dict(color=T.INK_MUTED, width=2)),
                             hovertemplate="Persistencia · %{y}: %{x:.3f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=d.modelo, y=d.metrica, mode="markers", name="Modelo MLlib",
                             marker=dict(size=13, color=T.LAVENDER_INK, line=dict(color="white", width=1.5)),
                             hovertemplate="Modelo · %{y}: %{x:.3f}<extra></extra>"))
    for _, r in d.iterrows():
        dif = r.modelo - r.base
        color = T.RIESGO_INK["bajo"] if dif >= 0 else T.RIESGO_INK["alto"]
        txt = f"{'▲' if dif >= 0 else '▼'} {abs(dif):.2f} {'mejora' if dif >= 0 else 'empeora'}".replace(".", ",")
        fig.add_annotation(x=1.0, xref="paper", xanchor="left", xshift=14, y=r.metrica, text=txt, showarrow=False,
                           font=dict(size=12, color=color, family=T.FUENTE_UI))
        fig.add_annotation(x=r.modelo, y=r.metrica, text=f"{r.modelo:.2f}".replace(".", ","), showarrow=False, yshift=14,
                           font=dict(size=11, color=T.LAVENDER_INK, family=T.FUENTE_UI))
        fig.add_annotation(x=r.base, y=r.metrica, text=f"{r.base:.2f}".replace(".", ","), showarrow=False, yshift=-15,
                           font=dict(size=11, color=T.INK_MUTED, family=T.FUENTE_UI))
    fig.update_layout(height=alto or 60 * len(d) + 40, margin=dict(l=0, r=118, t=10, b=10), dragmode=False, showlegend=False,
                      xaxis=dict(range=[0, 1.0], tickvals=[0, 0.25, 0.5, 0.75, 1], ticktext=["0", "0,25", "0,5", "0,75", "1"],
                                 showgrid=True, gridcolor=T.LINE, fixedrange=True, linecolor="rgba(0,0,0,0)"),
                      yaxis=dict(autorange="reversed", fixedrange=True, gridcolor="rgba(0,0,0,0)",
                                 tickfont=dict(family=T.FUENTE_UI, size=12.5, color=T.INK)))
    return fig


NOMBRES_VARIABLE = {
    "dengue_tasa_semana": "Tasa de dengue (semana t)", "lepto_casos_semana": "Casos de leptospirosis (semana t)",
    "provincia": "Provincia", "densidad_hab_km2": "Densidad poblacional", "semana_sin": "Estacionalidad (seno)",
    "semana_cos": "Estacionalidad (coseno)", "temperatura_media_c": "Temperatura media (t)", "falta_dengue_t": "Falta el dato de t",
    "lluvia_4sem_mm": "Lluvia acumulada 4 semanas", "humedad_lag2": "Humedad (t−2)", "s1_agua_lag2": "Agua superficial S1 (t−2)",
    "dengue_exceso_canal": "Exceso sobre el canal endémico (dengue, t)", "lepto_exceso_canal": "Exceso sobre el canal endémico (lepto, t)",
    "falta_lepto_t": "Falta el dato de t", "lluvia_mm": "Lluvia de la semana (t)", "humedad_relativa_media_pct": "Humedad relativa (t)",
}


def nombre_variable(v: str) -> str:
    if v in NOMBRES_VARIABLE:
        return NOMBRES_VARIABLE[v]
    for pref, nom in [("dengue_tasa_lag", "Tasa de dengue"), ("lepto_casos_lag", "Casos de leptospirosis"),
                      ("temperatura_lag", "Temperatura"), ("lluvia_lag", "Lluvia"), ("humedad_lag", "Humedad"),
                      ("s1_agua_lag", "Agua superficial S1")]:
        if v.startswith(pref):
            return f"{nom} (t−{v[len(pref):]})"
    return v


def importancias(pares: list[list], alto: int | None = None) -> go.Figure:
    """Importancia relativa (% de la importancia total del modelo, que suma 100 % entre TODAS las variables)."""
    d = pd.DataFrame(pares, columns=["v", "imp"]).iloc[::-1]
    d["nombre"] = d.v.map(nombre_variable)
    d["pct"] = d.imp * 100
    fig = go.Figure(go.Bar(x=d.pct, y=d.nombre, orientation="h", marker=dict(color=T.LAVENDER, line=dict(width=0)),
                           text=[f"{v:.1f} %".replace(".", ",") for v in d.pct], textposition="outside",
                           textfont=dict(family=T.FUENTE_UI, size=11.5, color=T.INK_2), cliponaxis=False,
                           hovertemplate="%{y}: %{x:.1f} % de la importancia total<extra></extra>"))
    fig.update_layout(height=alto or 26 * len(d) + 40, margin=dict(l=0, r=48, t=4, b=24), bargap=0.35, dragmode=False,
                      xaxis=dict(fixedrange=True, ticksuffix=" %", nticks=4, showgrid=True, gridcolor=T.LINE,
                                 title=dict(text="% de la importancia total", font=dict(size=12, color=T.INK_MUTED))),
                      yaxis=dict(fixedrange=True, gridcolor="rgba(0,0,0,0)", tickfont=dict(family=T.FUENTE_UI, size=12, color=T.INK_2)))
    return fig


def barras_pronostico(a: pd.DataFrame, seleccion: str, dengue: bool) -> go.Figure:
    """Las 24 provincias ordenadas por el valor predicho; color = nivel, la elegida en negrita y con contorno."""
    d = a.dropna(subset=["valor"]).iloc[::-1]
    nombres = [PROVINCIAS[c][0].replace("Santo Domingo de los Tsáchilas", "Sto. Domingo de los Tsáchilas") for c in d.provincia_cod]
    etq = [f"<b>{n}</b>" if c == seleccion else n for n, c in zip(nombres, d.provincia_cod)]
    niveles = d.nivel_riesgo.fillna("sin dato")
    x = d.valor * 100  # probabilidad de brote, en ambas enfermedades
    texto = [f"{v:.0f} %" for v in x]
    fig = go.Figure(go.Bar(
        x=x, y=etq, orientation="h", text=texto, textposition="outside", cliponaxis=False,
        textfont=dict(family=T.FUENTE_UI, size=11.5, color=T.INK_2),
        marker=dict(color=[T.RIESGO[n] for n in niveles],
                    line=dict(color=[T.INK if c == seleccion else "rgba(0,0,0,0)" for c in d.provincia_cod], width=1.5)),
        customdata=[[n.capitalize()] for n in niveles],
        hovertemplate="%{y}<br>Probabilidad de brote: %{x:.0f} %"
                      + "<br>Riesgo %{customdata[0]}<extra></extra>"))
    fig.update_layout(height=22 * len(d) + 40, margin=dict(l=0, r=48, t=4, b=28), bargap=0.3, dragmode=False,
                      xaxis=dict(fixedrange=True, showgrid=True, gridcolor="#EDEDF0", nticks=6,
                                 ticksuffix=" %",
                                 title=dict(text="probabilidad de brote en las semanas 2 a 4",
                                            font=dict(size=12, color=T.INK_MUTED))),
                      yaxis=dict(fixedrange=True, tickfont=dict(family=T.FUENTE_UI, size=12, color=T.INK_2)))
    return fig
