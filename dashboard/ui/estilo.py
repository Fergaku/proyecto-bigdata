"""Identidad visual del tablero: paleta pastel neutra, tipografía Montserrat y CSS.

Colores validados con el validador de paletas (contraste, separación para daltonismo):
- RIESGO: rampa ordinal de un solo tono (durazno -> ladrillo). Más oscuro = más riesgo.
  Siempre va acompañada de la etiqueta escrita (bajo/medio/alto), nunca solo color.
- REGIONES: 4 tonos categóricos en orden fijo (costa, sierra, amazonía, insular).
"""
import streamlit as st

FONDO = "#F6F2EC"       # crema (página)
TARJETA = "#FFFFFF"
TINTA = "#2F2A3B"       # texto principal
TINTA_2 = "#7A7486"     # texto secundario
LINEA = "#E9E3DA"       # cuadrícula y bordes
PRIMARIO = "#7A5C99"    # lavanda oscuro (acentos)

RIESGO = {"bajo": "#E8A083", "medio": "#CC6249", "alto": "#923827", "sin datos": "#E4DED3"}
RIESGO_FONDO = {"bajo": "#FBEDE6", "medio": "#F6DCD4", "alto": "#EFD1CB", "sin datos": "#F1EDE6"}
REGION = {"costa": "#5E93D1", "sierra": "#E0A33E", "amazonia": "#4FA373", "insular": "#9B7FD0"}
REGION_NOMBRE = {"costa": "Costa", "sierra": "Sierra", "amazonia": "Amazonía", "insular": "Insular"}
LLUVIA = "#8FB3DB"
ENFERMEDAD = {"dengue": "#7A5C99", "leptospirosis": "#C0703F"}
EVENTO = "#D9695F"
# Rampa secuencial (un tono, lavanda claro -> oscuro) para el mapa de calor.
SECUENCIAL = ["#F4EFF7", "#DCCDE8", "#BFA6D6", "#9C7DBE", "#7A5C99", "#55406E"]

FUENTE = "Montserrat, 'Proxima Nova', system-ui, -apple-system, 'Segoe UI', sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap');
html, body, .stApp, .stApp *:not([data-testid*="Icon"]):not([class*="material"]):not(.material-symbols-rounded) {{
  font-family: {FUENTE} !important;
}}
.stApp {{ background: {FONDO}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
h1, h2, h3 {{ color: {TINTA}; letter-spacing: -0.01em; }}
[data-testid="stVerticalBlockBorderWrapper"] > div {{ border-radius: 18px; }}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .tarjeta-marca) {{
  border-radius: 18px;
  background: {TARJETA}; border: 1px solid {LINEA} !important; box-shadow: 0 6px 24px rgba(47,42,59,0.05);
}}
.encabezado {{ display:flex; align-items:flex-end; justify-content:space-between; gap:1rem; margin-bottom:.4rem; }}
.encabezado h1 {{ font-size: 1.85rem; font-weight: 700; margin: 0; }}
.encabezado p {{ color:{TINTA_2}; margin:.2rem 0 0 0; font-size:.95rem; }}
.chip {{ display:inline-flex; align-items:center; gap:.35rem; padding:.22rem .7rem; border-radius:999px;
  font-size:.78rem; font-weight:600; background:#EFE9F5; color:{PRIMARIO}; white-space:nowrap; }}
.chip.vivo {{ background:#E3F1E6; color:#2E6B3C; }}
.chip.demo {{ background:#FBEBD5; color:#8A5A12; }}
.punto-vivo {{ width:8px; height:8px; border-radius:50%; background:#3E9A55; animation: latido 1.6s infinite; }}
@keyframes latido {{ 0% {{ box-shadow:0 0 0 0 rgba(62,154,85,.5); }} 70% {{ box-shadow:0 0 0 8px rgba(62,154,85,0); }} 100% {{ box-shadow:0 0 0 0 rgba(62,154,85,0); }} }}
.kpis {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; margin: .6rem 0 1rem 0; }}
.kpi {{ background:{TARJETA}; border:1px solid {LINEA}; border-radius:18px; padding:16px 18px 14px 18px;
  box-shadow: 0 6px 24px rgba(47,42,59,0.05); border-left: 5px solid var(--acento); animation: aparecer .5s ease both; }}
.kpi .titulo {{ color:{TINTA_2}; font-size:.8rem; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }}
.kpi .valor {{ color:{TINTA}; font-size:2rem; font-weight:700; margin:.25rem 0 .1rem 0; line-height:1.1; }}
.kpi .valor small {{ font-size:1rem; color:{TINTA_2}; font-weight:500; }}
.kpi .nota {{ color:{TINTA_2}; font-size:.8rem; display:flex; align-items:center; gap:.4rem; flex-wrap:wrap; }}
.kpi .barra {{ height:7px; background:#F1ECE4; border-radius:99px; margin-top:.6rem; overflow:hidden; }}
.kpi .barra > span {{ display:block; height:100%; border-radius:99px; background:var(--acento); animation: crecer .9s ease both; }}
.delta {{ padding:.08rem .45rem; border-radius:99px; font-weight:600; font-size:.74rem; }}
.delta.sube {{ background:#F6DCD4; color:#8E3626; }} .delta.baja {{ background:#E3F1E6; color:#2E6B3C; }}
.delta.igual {{ background:#EFEAE2; color:{TINTA_2}; }}
@keyframes aparecer {{ from {{ opacity:0; transform: translateY(6px); }} to {{ opacity:1; transform:none; }} }}
@keyframes crecer {{ from {{ width:0; }} }}
.seccion {{ margin: 1.6rem 0 .3rem 0; }}
.seccion h3 {{ font-size:1.2rem; font-weight:700; margin:0; }}
.seccion p {{ color:{TINTA_2}; margin:.15rem 0 0 0; font-size:.9rem; }}
.ranking {{ display:flex; flex-direction:column; gap:8px; }}
.fila-rank {{ display:grid; grid-template-columns: 28px 1fr auto; gap:10px; align-items:center; padding:9px 12px;
  border-radius:14px; background:#FBF9F6; border:1px solid {LINEA}; animation: aparecer .4s ease both; }}
.fila-rank .n {{ font-weight:700; color:{TINTA_2}; text-align:center; }}
.fila-rank .nombre {{ font-weight:600; color:{TINTA}; font-size:.92rem; }}
.fila-rank .sub {{ color:{TINTA_2}; font-size:.74rem; display:flex; gap:.4rem; align-items:center; margin-top:2px; }}
.fila-rank .mini {{ height:5px; background:#EFE9E0; border-radius:99px; margin-top:6px; overflow:hidden; }}
.fila-rank .mini > span {{ display:block; height:100%; border-radius:99px; animation: crecer .8s ease both; }}
.pildora {{ padding:.12rem .55rem; border-radius:99px; font-size:.72rem; font-weight:700; }}
.region {{ display:inline-flex; align-items:center; gap:.25rem; }}
.region i {{ width:8px; height:8px; border-radius:50%; display:inline-block; }}
.valor-rank {{ font-weight:700; color:{TINTA}; font-size:.95rem; text-align:right; }}
.valor-rank small {{ display:block; color:{TINTA_2}; font-weight:500; font-size:.7rem; }}
.datos {{ display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap:14px; }}
.dato {{ background:{TARJETA}; border:1px solid {LINEA}; border-radius:18px; padding:16px 18px; }}
.dato h4 {{ margin:0 0 .4rem 0; font-size:.95rem; }}
.dato ul {{ margin:0; padding-left:1.1rem; color:{TINTA_2}; font-size:.84rem; }}
.dato li {{ margin:.2rem 0; }}
.leyenda {{ display:flex; gap:14px; flex-wrap:wrap; color:{TINTA_2}; font-size:.8rem; align-items:center; }}
.leyenda span {{ display:inline-flex; align-items:center; gap:.35rem; }}
.leyenda i {{ width:11px; height:11px; border-radius:50%; display:inline-block; }}
footer, #MainMenu {{ visibility:hidden; }}
@media (max-width: 1000px) {{ .kpis, .datos {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}
</style>
"""


def aplicar():
    st.markdown(CSS, unsafe_allow_html=True)


def plantilla_plotly(fig, alto=None):
    """Estilo común: fondo transparente, cuadrícula suave, tipografía del tablero, un solo eje Y por panel."""
    fig.update_layout(
        font=dict(family=FUENTE, color=TINTA, size=12), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=30, b=10), hoverlabel=dict(bgcolor="white", bordercolor=LINEA, font=dict(family=FUENTE, color=TINTA)),
        legend=dict(orientation="h", y=1.08, x=0, font=dict(color=TINTA_2)))
    fig.update_xaxes(showgrid=False, linecolor=LINEA, tickfont=dict(color=TINTA_2), zeroline=False)
    fig.update_yaxes(gridcolor=LINEA, gridwidth=1, linecolor=LINEA, tickfont=dict(color=TINTA_2), zeroline=False)
    if alto:
        fig.update_layout(height=alto)
    return fig
