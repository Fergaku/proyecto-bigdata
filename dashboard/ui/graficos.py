"""Constructores de gráficos Plotly del tablero."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from provincias import PROVINCIAS
from ui import estilo as E

NIVELES = ["bajo", "medio", "alto"]
DESPLAZAMIENTO_GALAPAGOS = 8.6  # igual que scripts/generar_puntos_mapa.py


def _etiqueta(key: int) -> str:
    return f"{key // 100} · SE{key % 100:02d}"


# --------------------------------------------------------------------------- mapa de puntos
def mapa_puntos(puntos: dict, niveles: pd.DataFrame, semanas: list[int], semana_activa: int,
                regiones: list[str], enfermedad: str) -> go.Figure:
    """Mapa de puntos animado por semana. `niveles`: provincia_cod, semana_key, nivel_riesgo, prob_brote, tasa_100k.
    Cada provincia es un grupo de puntos coloreados por su nivel; las provincias en riesgo alto llevan un halo."""
    cods = list(PROVINCIAS)
    base = pd.DataFrame([(c, x, y) for c in cods for x, y in puntos.get(c, [])], columns=["cod", "x", "y"])
    centro = base.groupby("cod")[["x", "y"]].mean()
    activa = [c for c in cods if PROVINCIAS[c][3] in regiones]

    def trazas(key):
        n = niveles[niveles.semana_key == key].set_index("provincia_cod")
        d = base.copy()
        d["nivel"] = d.cod.map(n.nivel_riesgo).fillna("sin datos")
        d.loc[~d.cod.isin(activa), "nivel"] = "fuera"
        d["prov"] = d.cod.map(lambda c: PROVINCIAS[c][0])
        d["prob"] = d.cod.map(n.prob_brote)
        d["tasa"] = d.cod.map(n.tasa_100k)
        d["texto"] = [
            f"<b>{p}</b><br>Riesgo: {nv}" + ("" if pd.isna(pr) else f"<br>Probabilidad: {pr:.0%}")
            + ("" if pd.isna(t) else f"<br>Tasa predicha t+2..t+4: {t:.1f} por 100 mil")
            for p, nv, pr, t in zip(d.prov, d.nivel, d.prob, d.tasa)]
        out = []
        for nivel in ["fuera", "sin datos"] + NIVELES:
            s = d[d.nivel == nivel]
            color = "#EEEAE3" if nivel == "fuera" else E.RIESGO[nivel]
            out.append(go.Scatter(x=s.x, y=s.y, mode="markers", name=nivel.capitalize() if nivel != "fuera" else "Filtrada",
                                  marker=dict(size=6.2, color=color, line=dict(width=0)), text=s.texto,
                                  hovertemplate="%{text}<extra></extra>", showlegend=nivel in NIVELES + ["sin datos"]))
        altos = [c for c in n.index[n.nivel_riesgo == "alto"] if c in activa]
        out.append(go.Scatter(x=centro.loc[altos, "x"], y=centro.loc[altos, "y"], mode="markers",
                              marker=dict(size=46, color="rgba(146,56,39,0.10)", line=dict(width=2, color="rgba(146,56,39,0.55)")),
                              hoverinfo="skip", showlegend=False))
        return out

    activa_idx = semanas.index(semana_activa) if semana_activa in semanas else len(semanas) - 1
    fig = go.Figure(data=trazas(semanas[activa_idx]),
                    frames=[go.Frame(data=trazas(k), name=str(k)) for k in semanas])
    fig.update_layout(
        xaxis=dict(visible=False, range=[-83.2, -74.9], fixedrange=True),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1, range=[-5.15, 1.55], fixedrange=True),
        height=640, legend=dict(orientation="h", y=1.02, x=0, title=None),
        annotations=[dict(x=-90.6 + DESPLAZAMIENTO_GALAPAGOS, y=0.55, text="Galápagos (reubicada)", showarrow=False,
                          font=dict(size=10, color=E.TINTA_2))],
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=0.0, xanchor="left", yanchor="bottom", pad=dict(r=8, t=8),
                          bgcolor="white", bordercolor=E.LINEA, font=dict(color=E.TINTA),
                          buttons=[dict(label="▶ Reproducir", method="animate",
                                        args=[None, dict(frame=dict(duration=700, redraw=True), transition=dict(duration=250),
                                                         fromcurrent=True, mode="immediate")]),
                                   dict(label="❚❚", method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])],
        sliders=[dict(active=activa_idx, x=0.17, len=0.83, y=0.0, yanchor="bottom", pad=dict(t=8, b=0),
                      currentvalue=dict(prefix="", xanchor="right", font=dict(color=E.TINTA, size=12)), tickcolor=E.LINEA,
                      font=dict(color=E.TINTA_2, size=9), bgcolor="#EFE9F5", activebgcolor=E.PRIMARIO, bordercolor=E.LINEA,
                      steps=[dict(method="animate", label=_etiqueta(k) if i % max(1, len(semanas) // 8) == 0 else "",
                                  args=[[str(k)], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                             for i, k in enumerate(semanas)])])
    E.plantilla_plotly(fig)
    fig.update_layout(margin=dict(l=0, r=0, t=30, b=95), legend=dict(orientation="h", y=1.04, x=0))
    fig.update_layout(updatemenus=[dict(fig.layout.updatemenus[0].to_plotly_json(), y=-0.02, yanchor="top")],
                      sliders=[dict(fig.layout.sliders[0].to_plotly_json(), y=-0.02, yanchor="top")])
    return fig


# --------------------------------------------------------------------------- montañitas (streamgraph)
def montanas(h: pd.DataFrame, enfermedad: str, regiones: list[str]) -> go.Figure:
    """Streamgraph mensual por región. Dengue: casos estimados = tasa semanal x población / 100 mil.
    Leptospirosis: casos semanales. Valor mensual por provincia = promedio de sus semanas con dato x semanas
    del mes; un mes sin ninguna semana con dato en una provincia queda fuera (no se rellena con cero)."""
    d = h.copy()
    if enfermedad == "dengue":
        d["v"] = d.dengue_tasa_semana * d.poblacion_inec / 1e5
    else:
        d["v"] = d.lepto_casos_semana
    d["mes"] = d.fecha_inicio.dt.to_period("M").dt.to_timestamp()
    prov_mes = d.groupby(["codigo_provincia", "region", "mes"]).agg(media=("v", "mean"), n=("v", "size"),
                                                                     k=("v", "count")).reset_index()
    # Se escala solo si al menos la mitad de las semanas del mes tiene dato; si no, la provincia-mes queda fuera.
    prov_mes["casos"] = (prov_mes.media * prov_mes.n).where(prov_mes.k >= prov_mes.n / 2)
    reg = prov_mes.groupby(["mes", "region"]).casos.sum(min_count=1).unstack("region")
    orden = [r for r in ["sierra", "insular", "amazonia", "costa"] if r in reg.columns and r in regiones]
    reg = reg[orden].dropna(how="all").fillna(0)
    total = reg.sum(axis=1)
    piso = -total / 2  # línea base simétrica: la "montaña" crece hacia arriba y hacia abajo
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=reg.index, y=piso, mode="lines", line=dict(width=0, shape="spline", smoothing=0.8),
                             hoverinfo="skip", showlegend=False))
    acumulado = piso.copy()
    for r in orden:
        acumulado = acumulado + reg[r]
        fig.add_trace(go.Scatter(
            x=reg.index, y=acumulado, mode="lines", fill="tonexty", name=E.REGION_NOMBRE[r],
            line=dict(width=1.2, color="white", shape="spline", smoothing=0.8), fillcolor=_rgba(E.REGION[r], 0.78),
            customdata=reg[r].round(0), hovertemplate=f"<b>{E.REGION_NOMBRE[r]}</b> · %{{x|%b %Y}}<br>%{{customdata:,.0f}} casos<extra></extra>"))
        # etiqueta directa en el mes en que la banda es más gruesa
        interior = reg[r].iloc[3:-3] if len(reg) > 8 else reg[r]  # evita etiquetas pegadas a los bordes
        if interior.max() > 0:
            m = interior.idxmax()
            fig.add_annotation(x=m, y=float(acumulado[m] - reg[r][m] / 2), text=E.REGION_NOMBRE[r], showarrow=False,
                               font=dict(color="white" if reg[r][m] > total.max() * 0.12 else E.TINTA, size=12, family=E.FUENTE))
    # Picos anuales: "eventos" calculados de los datos (no se anotan hechos externos).
    picos = total.groupby(total.index.year).idxmax()
    for anio, m in picos.items():
        if total[m] <= 0:
            continue
        fig.add_trace(go.Scatter(x=[m], y=[total[m] / 2], mode="markers", marker=dict(size=11, color=E.EVENTO, line=dict(width=2, color="white")),
                                 hovertemplate=f"Pico {anio}: %{{x|%b %Y}} · {total[m]:,.0f} casos<extra></extra>", showlegend=False))
        fig.add_annotation(x=m, y=float(total[m] / 2), text=f"Pico {anio}", showarrow=False, yshift=16,
                           font=dict(size=11, color=E.TINTA))
    if enfermedad == "leptospirosis":
        fig.add_vline(x=pd.Timestamp("2023-01-01").timestamp() * 1000, line=dict(dash="dot", color=E.TINTA_2, width=1))
        fig.add_annotation(x=pd.Timestamp("2023-01-01"), y=float(total.max() / 2), text="cambio de definición<br>(A270-A279)",
                           showarrow=False, xanchor="right", xshift=-6, font=dict(size=10, color=E.TINTA_2))
    E.plantilla_plotly(fig, alto=430)
    fig.update_yaxes(visible=False)
    fig.update_layout(showlegend=False, hovermode="closest")
    return fig


def _rgba(hex_, a):
    h = hex_.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"


# --------------------------------------------------------------------------- casos y lluvia
def casos_lluvia(h: pd.DataFrame, cod: str, enfermedad: str) -> go.Figure:
    """Dos paneles con el mismo eje de tiempo (sin doble eje Y): lluvia arriba, enfermedad abajo."""
    d = h[h.codigo_provincia == cod]
    col, nombre = (("dengue_tasa_semana", "Dengue · tasa semanal por 100 mil") if enfermedad == "dengue"
                   else ("lepto_casos_semana", "Leptospirosis · casos semanales"))
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.09, row_heights=[0.38, 0.62],
                        subplot_titles=["Lluvia semanal (CHIRPS, mm)", nombre])
    fig.add_trace(go.Bar(x=d.fecha_inicio, y=d.lluvia_mm, marker=dict(color=E.LLUVIA, line=dict(width=0)), name="Lluvia",
                         hovertemplate="%{x|%d %b %Y}<br>%{y:.0f} mm<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=d.fecha_inicio, y=d[col], mode="lines", connectgaps=False, name=nombre,
                             line=dict(color=E.ENFERMEDAD[enfermedad], width=2, shape="spline", smoothing=0.5),
                             hovertemplate="%{x|%d %b %Y}<br>%{y:.1f}<extra></extra>"), row=2, col=1)
    if enfermedad == "leptospirosis":
        fig.add_vline(x=pd.Timestamp("2023-01-01").timestamp() * 1000, line=dict(dash="dot", color=E.TINTA_2, width=1), row=2, col=1)
    E.plantilla_plotly(fig, alto=470)
    fig.update_layout(showlegend=False, bargap=0.05, hovermode="x unified")
    for a in fig.layout.annotations:
        a.update(font=dict(size=12, color=E.TINTA_2), x=0, xanchor="left")
    return fig


# --------------------------------------------------------------------------- mapa de calor
def mapa_calor(h: pd.DataFrame, anio: int, enfermedad: str, regiones: list[str]) -> go.Figure:
    col = "dengue_tasa_semana" if enfermedad == "dengue" else "lepto_casos_semana"
    d = h[(h.anio_epi == anio) & (h.region.isin(regiones))]
    orden_reg = {"costa": 0, "sierra": 1, "amazonia": 2, "insular": 3}
    provs = sorted(d.codigo_provincia.unique(), key=lambda c: (orden_reg[PROVINCIAS[c][3]], PROVINCIAS[c][0]))
    m = d.pivot_table(index="codigo_provincia", columns="semana_epi", values=col, aggfunc="first").reindex(provs)
    m = m.reindex(columns=range(1, int(d.semana_epi.max()) + 1))  # semanas sin dato quedan visibles como huecos
    tope = float(pd.Series(m.values.ravel()).quantile(0.95)) if m.notna().any().any() else None
    nombres = [PROVINCIAS[c][0] for c in m.index]
    escala = [[i / (len(E.SECUENCIAL) - 1), c] for i, c in enumerate(E.SECUENCIAL)]
    unidad = "por 100 mil" if enfermedad == "dengue" else "casos"
    fig = go.Figure(go.Heatmap(
        z=m.values, x=[f"SE{s:02d}" for s in m.columns], y=nombres, colorscale=escala, xgap=2, ygap=2, zmin=0, zmax=tope,
        hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.1f} " + unidad + "<extra></extra>",
        colorbar=dict(title=dict(text=unidad + "<br>(tope p95)", font=dict(size=11, color=E.TINTA_2)), thickness=10, len=0.6, outlinewidth=0,
                      tickfont=dict(color=E.TINTA_2))))
    E.plantilla_plotly(fig, alto=max(320, 24 * len(nombres) + 80))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(tickangle=0, nticks=13)
    fig.update_layout(plot_bgcolor="#F4F1EC")  # celdas sin dato = fondo visible (no se rellenan)
    return fig


# --------------------------------------------------------------------------- métricas
def barras_metricas(filas: list[dict]) -> go.Figure:
    """filas: [{metrica, modelo, persistencia}] -> barras horizontales modelo vs persistencia."""
    d = pd.DataFrame(filas)
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d.metrica, x=d.persistencia, orientation="h", name="Persistencia (línea base)",
                         marker=dict(color="#CFC7BB"), text=d.persistencia.map("{:.2f}".format), textposition="outside"))
    fig.add_trace(go.Bar(y=d.metrica, x=d.modelo, orientation="h", name="Modelo MLlib",
                         marker=dict(color=E.PRIMARIO), text=d.modelo.map("{:.2f}".format), textposition="outside"))
    E.plantilla_plotly(fig, alto=60 * len(d) + 70)
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.1, xaxis=dict(range=[0, 1.12], visible=False))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    return fig


def anillo_niveles(conteo: dict) -> go.Figure:
    etiquetas = [n for n in NIVELES + ["sin datos"] if conteo.get(n)]
    fig = go.Figure(go.Pie(labels=[e.capitalize() for e in etiquetas], values=[conteo[e] for e in etiquetas], hole=0.68,
                           marker=dict(colors=[E.RIESGO[e] for e in etiquetas], line=dict(color="white", width=3)),
                           sort=False, direction="clockwise", textinfo="none",
                           hovertemplate="%{label}: %{value} provincias<extra></extra>"))
    E.plantilla_plotly(fig, alto=170)
    fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=0, b=0),
                      annotations=[dict(text=f"<b>{sum(conteo.values())}</b><br><span style='font-size:11px'>provincias</span>",
                                        showarrow=False, font=dict(size=20, color=E.TINTA))])
    return fig
