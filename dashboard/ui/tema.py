"""Tema visual generado desde ui/tokens.py: CSS de la app, plantilla de Plotly y config.toml.

Regenerar .streamlit/config.toml después de cambiar tokens:
    python -m ui.tema            (desde dashboard/)

Estructura de una página (de arriba abajo, separaciones de la escala de 4 px de tokens.ESP):
  encabezado (migas · título · pregunta que responde · acciones)   ── 24 px
  barra de filtros (tarjeta propia, etiquetas arriba, «Restablecer») ── 24 px
  contenido en tarjetas (padding 24 px, radio 12 px, borde 1 px + sombra mínima) ── 24 px entre paneles, 48 px entre secciones
"""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from ui import tokens as T
from ui.iconos import data_uri

# Icono Lucide de cada página (url_path -> icono). Se dibujan con máscara CSS sobre los enlaces de la barra lateral.
ICONOS_NAV = {"general": "layout-dashboard", "territorial": "map", "analisis": "chart-spline",
              "modelo": "gauge", "datos": "book-open"}
E = T.ESP


def _href(ruta: str) -> str:
    return "" if ruta == "general" else ruta  # st.page_link deja href="" en la página por defecto


def css(compacta: bool = False, activa: str = "general") -> str:
    iconos_nav = "\n".join(
        f'[data-testid="stPageLink"] a[href="{_href(ruta)}"] {{ --ico: url("{data_uri(ico)}"); }}' for ruta, ico in ICONOS_NAV.items())
    sel = f'[data-testid="stPageLink"] a[href="{_href(activa)}"]'
    iconos_nav += (f"\n{sel} {{ background: var(--lav-bg); box-shadow: none; }}"
                   f"\n{sel}::before {{ background-color: var(--pri) !important; }}"
                   f"\n{sel} p {{ color: var(--lav-ink) !important; font-weight: 600 !important; }}")
    ancho = 100 if compacta else 292  # incluye 14 px de margen a cada lado de la tarjeta
    base = f"""
<style>
:root {{
  --bg:{T.BG}; --surface:{T.SURFACE}; --surface-2:{T.SURFACE_2}; --sidebar:{T.SIDEBAR};
  --ink:{T.INK}; --ink-2:{T.INK_2}; --muted:{T.INK_MUTED}; --line:{T.LINE}; --line-strong:{T.LINE_STRONG};
  --hover:{T.FILL_HOVER}; --press:{T.FILL_PRESS}; --foco:{T.FOCO};
  --lav:{T.LAVENDER}; --lav-ink:{T.LAVENDER_INK}; --lav-bg:{T.LAVENDER_BG};
  --apricot-bg:{T.APRICOT_BG}; --apricot-ink:{T.APRICOT_INK}; --sage-ink:{T.SAGE_INK};
  --pri:{T.PRIMARIO}; --pri-osc:{T.PRIMARIO_OSC}; --pri-bg:{T.PRIMARIO_BG}; --pri-suave:{T.PRIMARIO_SUAVE};
  --pri-fill:{T.PRIMARIO_FILL}; --celeste:{T.CELESTE};
  --tur:{T.TURQUESA}; --tur-ink:{T.TURQUESA_INK}; --tur-bg:{T.TURQUESA_BG}; --amb-ink:{T.AMBAR_INK}; --amb-bg:{T.AMBAR_BG};
  --sb:{T.SIDEBAR}; --sb-2:{T.SIDEBAR_2}; --sb-txt:{T.SIDEBAR_TXT}; --sb-muted:{T.SIDEBAR_MUTED};
  --mono:{T.FUENTE_MONO}; --ui:{T.FUENTE_UI};
  --r-ctl:{T.RADIO['control']}px; --r-card:{T.RADIO['tarjeta']}px; --r-sm:{T.RADIO['pequeno']}px;
  --sombra:{T.SOMBRA}; --h-ctl:{T.ALTO_CONTROL}px;
}}
html, body, .stApp {{ font-family: var(--ui); -webkit-font-smoothing: antialiased; }}
.stApp {{ background: var(--bg) !important; }}
[data-testid="stMain"], [data-testid="stAppViewContainer"] {{ background: transparent !important; }}
/* ---------- lienzo: márgenes exteriores 32/40 px y 24 px entre bloques de primer nivel */
.block-container {{ padding: 40px 48px 64px 48px !important; max-width: 1440px; }}
/* Separación entre bloques de primer nivel (encabezado, filtros, aviso, filas de tarjetas, secciones).
   El bloque vertical es hijo DIRECTO de stMainBlockContainer (Streamlit ≥ 1.4x). */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {{ gap: {T.SEPARACION}px; }}
/* El contenedor que solo lleva el <style> del tema no debe ocupar un hueco (el CSS sigue aplicándose oculto) */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] [data-testid="stMarkdownContainer"] > style:first-child) {{
  display: none !important; }}
[data-testid="stHorizontalBlock"] {{ row-gap: {E['lg']}px; }}
/* Streamlit da margin-bottom:-1rem al markdown para compensar el margen de <p>; los componentes HTML propios
   (avisos, leyendas, cabeceras) terminan en <div>, así que ese margen negativo se comía la separación. */
[data-testid="stMarkdownContainer"]:has(> div:last-child) {{ margin-bottom: 0 !important; }}
/* mismo ritmo dentro de pestañas y en columnas con varias tarjetas apiladas */
[data-testid="stTabs"] [role="tabpanel"] > [data-testid="stVerticalBlock"],
[data-testid="stTabs"] [data-baseweb="tab-panel"] > [data-testid="stVerticalBlock"] {{ gap: {E['lg']}px; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] ~ [data-testid="stLayoutWrapper"]) {{
  gap: {E['lg']}px; }}
[data-testid="stHeader"] {{ background: transparent; height: 0; }}
[data-testid="stToolbar"] {{ right: 12px; top: 6px; }}
[data-testid="stDecoration"] {{ display:none; }}

/* ================================================================ barra lateral (propia) */
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, var(--sb) 0%, var(--sb-2) 100%) !important; border-right: 1px solid var(--line);
  min-width: {ancho}px !important; max-width: {ancho}px !important; width: {ancho}px !important; transition: none; }}
[data-testid="stSidebarHeader"], [data-testid="stSidebarCollapseButton"], [data-testid="stSidebarNav"] {{ display:none !important; }}
[data-testid="stSidebarContent"] {{ padding: 0 !important; }}
[data-testid="stPageLink"], [data-testid="stPageLink"] > div, [data-testid="stPageLink"] [data-testid="stTooltipHoverTarget"],
[data-testid="stPageLink"] [data-testid="stTooltipIcon"], [data-testid="stPageLink"] a {{ width: 100% !important; max-width: none !important; }}
[data-testid="stSidebarUserContent"] {{ padding: {E['lg']}px {E['md']}px {E['lg']}px {E['md']}px !important; }}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{ gap: 4px; }}
.marca {{ display:flex; align-items:center; gap: 12px; padding: 0 4px; min-height: 44px; }}
.marca .logo {{ width: 38px; height: 38px; border-radius: 11px; display:flex; flex: 0 0 38px;
  box-shadow: 0 6px 16px rgba(142,125,190,.30), 0 1px 2px rgba(31,26,43,.10); }}
.marca .logo svg {{ display:block; width: 38px; height: 38px; }}
.marca > div:last-child {{ min-width: 0; }}
.marca b {{ display:block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 18px; font-weight: 650;
  letter-spacing: -.02em; color: var(--ink); line-height: 1.15; }}
.marca span {{ display:block; white-space: normal; text-wrap: balance; font-size: 12.5px; color: var(--sb-muted); line-height: 1.35; margin-top: 2px; }}
.st-key-sb_cab {{ flex-direction: row !important; align-items: center; justify-content: space-between; margin-bottom: {E['lg']}px;
  padding-bottom: {E['lg']}px; border-bottom: 1px solid rgba(91,74,155,.12); }}
.st-key-sb_cab button[data-testid="stBaseButton-tertiary"] {{ color: var(--sb-muted) !important; }}
.st-key-sb_cab button[data-testid="stBaseButton-tertiary"]:hover {{ background: rgba(91,74,155,.08) !important; color: var(--ink) !important; }}
.st-key-sb_cab > div:first-child {{ flex: 1; min-width: 0; }}
.st-key-sb_cab > div:last-child {{ flex: 0 0 auto; width: auto !important; }}
.st-key-sb_cab {{ gap: 10px !important; }}
.st-key-sb_cab > div:last-child {{ align-self: flex-start; margin-top: 4px; }}
.st-key-ico_sb_toggle button {{ width: 34px; height: 34px; min-height: 34px; padding: 0 !important; border-radius: 10px !important;
  justify-content: center !important; }}
.st-key-ico_sb_toggle button span {{ width: auto !important; min-width: 0 !important; gap: 0 !important; justify-content: center; }}
.st-key-ico_sb_toggle button [data-testid="stMarkdownContainer"] {{ display: none !important; }}
.sb-grupo {{ font-size: 12.5px; font-weight: 600; color: var(--sb-muted); padding: {E['xs']}px 12px {E['xs']}px 12px; }}
.sb-sep {{ height: 1px; background: rgba(91,74,155,.12); margin: {E['md']}px 4px; }}
[data-testid="stPageLink"] a {{ display:flex; align-items:center; gap: 12px; padding: 0 12px !important; min-height: 40px;
  border-radius: var(--r-ctl); color: var(--sb-txt); text-decoration: none; transition: background-color .12s ease; }}
[data-testid="stPageLink"] a::before {{ content:""; flex: 0 0 18px; width:18px; height:18px; background-color: var(--sb-muted);
  -webkit-mask: var(--ico) center / 18px 18px no-repeat; mask: var(--ico) center / 18px 18px no-repeat; }}
{iconos_nav}
[data-testid="stPageLink"] a span, [data-testid="stPageLink"] a p {{ font-size: 14px !important; font-weight: 500; color: var(--sb-txt); }}
[data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.65); }}
[data-testid="stPageLink"] a:hover::before {{ background-color: var(--sb-txt); }}
[data-testid="stPageLink"] a:active {{ background: #fff; }}
[data-testid="stPageLink"] a:focus-visible {{ outline: 2px solid var(--pri); outline-offset: 1px; }}
[data-testid="stPageLink"] a[aria-current="page"], [data-testid="stPageLink"] a.activo {{ background: var(--surface); }}
[data-testid="stPageLink"] a[aria-current="page"]::before {{ background-color: var(--pri); }}
[data-testid="stPageLink"] a[aria-current="page"] span, [data-testid="stPageLink"] a[aria-current="page"] p {{ color: var(--ink); font-weight: 600; }}
[data-testid="stPageLink"] [data-testid="stIconMaterial"] {{ display:none; }}
/* tarjeta de la fuente, abajo de la navegación */
.st-key-sb_fuente {{ margin-top: {E['lg']}px; background: rgba(255,255,255,.75); border: 1px solid rgba(91,74,155,.12);
  border-radius: var(--r-card); padding: {E['md']}px; gap: {E['sm']}px !important; }}
.sb-tit {{ display:flex; align-items:center; gap: 8px; font-size: 13px; font-weight: 600; color: var(--ink); }}
.sb-tit svg {{ color: var(--pri); }}
.sb-estado {{ display:flex; flex-direction:column; gap: 10px; font-size: 12.5px; color: var(--sb-muted); line-height: 1.4;
  padding: {E['sm']}px 2px 0 2px; border-top: 1px solid var(--line); margin-top: {E['sm']}px; }}
.sb-estado-linea {{ display:flex; align-items:center; gap: 8px; font-size: 13px; color: var(--sb-txt); }}
.sb-estado-linea i {{ width: 8px; height: 8px; border-radius: 50%; display:inline-block; flex: 0 0 8px;
  box-shadow: 0 0 0 3px rgba(31,26,43,.06); }}
.sb-estado-linea b {{ font-weight: 600; }}
.sb-fila {{ display:flex; gap: 8px; align-items:flex-start; }}
.sb-fila svg {{ flex: 0 0 14px; margin-top: 1px; color: var(--sb-muted); }}
.sb-fila .mono {{ font-size: 11.5px; }}

/* ================================================================ tipografía */
.migas {{ display:none !important; align-items:center; gap: 6px; font-size: 12.5px; font-weight: 600; color: var(--pri);
  background: var(--pri-bg); border-radius: 999px; padding: 4px 12px 4px 9px; margin-bottom: {E['md']}px; }}
.migas svg {{ color: var(--pri); }}
.migas b {{ color: var(--ink-2); font-weight: 500; }}
.titulo-pagina {{ font-size: 32px; line-height: 1.12; font-weight: 600; letter-spacing: -.022em; color: var(--ink); margin: 0; }}
.subtitulo-pagina {{ font-size: {T.TAM['callout']}px; color: var(--ink-2); margin-top: {E['xs']}px; line-height: 1.5; }}
.subtitulo-pagina .num {{ color: var(--ink); font-weight: 500; }}
.card-cab {{ display:flex; align-items: flex-start; justify-content: space-between; gap: {E['md']}px; flex-wrap: wrap; }}
.card-titulo {{ font-size: {T.TAM['headline']}px; font-weight: 600; color: var(--ink); letter-spacing: -.01em; line-height: 1.3; }}
.card-nota {{ font-size: {T.TAM['footnote']}px; color: var(--muted); margin-top: {E['xxs']}px; line-height: 1.5; }}
.eyebrow {{ font-size: 13.5px; font-weight: 600; color: var(--pri); }}
.mono {{ font-family: var(--mono); font-size: .92em; }}
.num {{ font-feature-settings: "tnum", "lnum"; font-variant-numeric: tabular-nums; }}
.nota-datos {{ font-size: 12.5px; color: var(--muted); line-height: 1.5; max-width: 96ch; }}
.texto {{ font-size: 14px; color: var(--ink-2); line-height: 1.6; max-width: 72ch; }}
.texto p {{ margin: 0 0 8px 0; }}
.texto b {{ color: var(--ink); font-weight: 600; }}

/* ================================================================ tarjetas (st.container(key="card_…")) */
div[class*="st-key-card"], div[class*="st-key-filtros"] {{ background: var(--surface); border: 1px solid var(--line);
  border-radius: var(--r-card); box-shadow: var(--sombra); padding: 28px; gap: 20px !important; }}
div[class*="st-key-cardsm"] {{ padding: 20px {E['lg']}px; gap: {E['xs']}px !important; }}
div[class*="st-key-cardgris"] {{ background: var(--surface-2); box-shadow: none; }}
/* ---------- barra de filtros */
div[class*="st-key-filtros"] {{ padding: 20px 28px {E['lg']}px 28px; gap: {E['md']}px !important; }}
.filtros-cab {{ display:flex; align-items:center; gap: 10px; font-size: 14px; font-weight: 600; color: var(--ink); }}
.filtros-cab .ic {{ width: 30px; height: 30px; border-radius: 9px; display:inline-flex; align-items:center; justify-content:center;
  background: var(--pri-bg); color: var(--pri); flex: 0 0 30px; }}
.filtros-cab svg {{ color: var(--pri); }}
/* iconos de las etiquetas de filtro (:material/… en la etiqueta del widget), un color por filtro */
[data-testid="stWidgetLabel"] span[role="img"] {{ font-size: 18px !important; line-height: 1; color: var(--pri); margin-right: 5px;
  vertical-align: -4px !important; }}
.st-key-w_enf [data-testid="stWidgetLabel"] span[role="img"] {{ color: {T.ROSE_INK}; }}
div[class*="st-key-w_semana"] [data-testid="stWidgetLabel"] span[role="img"] {{ color: var(--pri); }}
.st-key-w_region [data-testid="stWidgetLabel"] span[role="img"] {{ color: var(--tur-ink); }}
.st-key-w_prov [data-testid="stWidgetLabel"] span[role="img"] {{ color: var(--amb-ink); }}
.st-key-w_periodo [data-testid="stWidgetLabel"] span[role="img"] {{ color: var(--lav-ink); }}
.ico-filtro {{ display:inline-flex; color: var(--lav-ink); margin-right: 6px; vertical-align: -3px; font-style: normal; }}
.filtros-cab span.det {{ font-weight: 400; color: var(--muted); }}
div[class*="st-key-filtros"] [data-testid="stHorizontalBlock"] {{ gap: {E['md']}px; }}
.sep-v {{ width: 1px; height: 64px; background: var(--line); margin: 0 auto; }}

/* ================================================================ controles: alturas iguales, foco visible */
[data-testid="stWidgetLabel"] p {{ font-size: 13px !important; color: var(--ink-2) !important; font-weight: 500 !important; }}
[data-baseweb="select"] > div {{ min-height: var(--h-ctl); border-radius: var(--r-ctl) !important; border-color: var(--line-strong) !important;
  background: var(--surface) !important; font-size: 14px; }}
[data-baseweb="select"] > div:hover {{ border-color: var(--pri-suave) !important; }}
[data-baseweb="select"] > div:focus-within {{ border-color: var(--celeste) !important; box-shadow: 0 0 0 3px rgba(142,125,190,.22); }}
/* control segmentado (enfermedad, capas): pista celeste pálida y selección blanca con texto celeste profundo */
[data-testid="stButtonGroup"] > div {{ background: var(--pri-bg); border-radius: 12px; padding: 3px; gap: 2px; display: inline-flex; flex-wrap: nowrap; }}
[data-testid="stButtonGroup"] button {{ border: none !important; background: transparent !important; border-radius: 9px !important;
  min-height: {T.ALTO_CONTROL - 6}px; padding: 0 14px !important; color: var(--ink-2) !important; box-shadow: none !important; }}
[data-testid="stButtonGroup"] button p {{ font-size: 13.5px; font-weight: 500; white-space: nowrap; }}
[data-testid="stButtonGroup"] button:hover {{ background: rgba(255,255,255,.7) !important; color: var(--pri-osc) !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] {{ background: var(--surface) !important; color: var(--pri-osc) !important;
  box-shadow: 0 1px 2px rgba(31,26,43,.08), 0 2px 8px rgba(142,125,190,.25) !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] p {{ color: var(--pri-osc) !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] p {{ font-weight: 600; }}
[data-testid="stButtonGroup"] button:focus-visible {{ outline: 2px solid var(--foco) !important; outline-offset: 1px; }}
/* deslizador */
[data-testid="stSlider"] [role="slider"] {{ background: var(--surface) !important; border: 2px solid var(--celeste);
  box-shadow: 0 1px 3px rgba(0,0,0,.15); width: 18px; height: 18px; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{ color: var(--ink-2) !important;
  font-family: var(--ui) !important; font-size: 12.5px !important; }}
/* pestañas: texto + subrayado, claramente distintas de los filtros */
/* Subpestañas: navegación entre secciones (distinta del control segmentado de filtros y de las capas del mapa) */
[data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap: 4px; }}
[data-testid="stTabs"] [role="tab"] {{ padding: 9px 14px 11px; border-radius: 10px 10px 0 0; transition: background .15s ease, color .15s ease; }}
[data-testid="stTabs"] [role="tab"] p {{ font-size: 15px; font-weight: 500; color: var(--ink-2); }}
[data-testid="stTabs"] [role="tab"] [data-testid="stIconMaterial"] {{ color: var(--muted); font-size: 19px; }}
[data-testid="stTabs"] [role="tab"]:hover {{ background: var(--surface-2); }}
[data-testid="stTabs"] [role="tab"]:hover p {{ color: var(--ink); }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background: var(--lav-bg); }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color: var(--lav-ink); font-weight: 600; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] [data-testid="stIconMaterial"] {{ color: var(--lav-ink); }}
[data-testid="stTabs"] [role="tab"]:focus-visible {{ outline: 2px solid var(--pri); outline-offset: 2px; }}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{ background: var(--lav-ink) !important; height: 3px; border-radius: 2px; }}
[data-testid="stTabs"] [data-baseweb="tab-border"] {{ background: var(--line) !important; }}
[data-testid="stTabs"] [data-baseweb="tab-panel"] {{ padding-top: {E['lg']}px; }}
/* multiselección */
[data-testid="stMultiSelect"] [data-tag] {{ background: #EBEBEF !important; border-radius: 8px !important; }}
/* menús, tooltips, tablas y avisos nativos: mismas esquinas redondeadas que el resto */
[data-baseweb="popover"] > div, [data-baseweb="popover"] ul, [data-baseweb="menu"] {{ border-radius: 12px !important; }}
[data-baseweb="popover"] li {{ border-radius: 8px; }}
[data-testid="stTooltipContent"], [data-baseweb="tooltip"] > div {{ border-radius: 10px !important; }}
[data-testid="stDataFrame"], [data-testid="stDataFrameResizable"] {{ border-radius: 12px; overflow: hidden; }}
[data-testid="stAlert"] > div, [data-testid="stAlertContainer"] {{ border-radius: 12px !important; }}
[data-testid="stMultiSelect"] [data-tag] span, [data-testid="stMultiSelect"] [data-tag] svg {{ color: var(--ink) !important; fill: var(--ink) !important; }}
/* desplegables (detalle técnico) */
[data-testid="stExpander"] details {{ border: 1px solid var(--line) !important; border-radius: 12px !important; background: var(--surface);
  overflow: hidden; }}
[data-testid="stExpander"] summary {{ padding: 12px 16px; }}
[data-testid="stExpander"] summary p {{ font-size: 13.5px; font-weight: 500; color: var(--ink); }}
[data-testid="stExpander"] summary:hover {{ background: var(--hover); }}

/* ================================================================ botones: primario, secundario, terciario e icono */
.stButton button, .stDownloadButton button {{ border-radius: var(--r-ctl) !important; min-height: 40px; padding: 0 18px !important;
  transition: background-color .12s ease, border-color .12s ease, transform .06s ease; box-shadow: none; }}
.stButton button p, .stDownloadButton button p {{ font-size: 13.5px !important; font-weight: 500 !important; }}
button[data-testid="stBaseButton-primary"] {{ background: var(--pri-fill) !important; border: 1px solid var(--pri-suave) !important;
  color: var(--pri-osc) !important; box-shadow: 0 2px 8px rgba(142,125,190,.18) !important; }}
button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"] {{
  color: var(--pri-osc) !important; font-weight: 600 !important; }}
button[data-testid="stBaseButton-primary"]:hover {{ background: var(--pri-suave) !important; border-color: var(--celeste) !important; }}
button[data-testid="stBaseButton-primary"]:active {{ background: var(--pri-suave) !important; transform: scale(.98); }}
button[data-testid="stBaseButton-secondary"] {{ background: var(--surface) !important; border: 1px solid var(--line-strong) !important; color: var(--ink) !important; }}
button[data-testid="stBaseButton-secondary"]:hover {{ background: var(--pri-bg) !important; border-color: var(--pri-suave) !important; color: var(--pri-osc) !important; }}
button[data-testid="stBaseButton-secondary"]:active {{ background: var(--pri-suave) !important; transform: scale(.98); }}
button[data-testid="stBaseButton-secondary"] [data-testid="stIconMaterial"] {{ color: var(--pri); }}
button[data-testid="stBaseButton-tertiary"] {{ color: var(--ink) !important; padding: 0 10px !important; min-height: 32px; }}
button[data-testid="stBaseButton-tertiary"] p {{ text-decoration: underline; text-decoration-color: var(--line-strong); text-underline-offset: 3px; }}
button[data-testid="stBaseButton-tertiary"]:hover {{ background: var(--hover) !important; }}
button[data-testid="stBaseButton-tertiary"]:hover p {{ text-decoration-color: var(--ink); }}
button[data-testid="stBaseButton-tertiary"]:active {{ background: var(--press) !important; }}
.stButton button:focus-visible, .stDownloadButton button:focus-visible {{ outline: 2px solid var(--foco) !important; outline-offset: 2px; }}
.stButton button:disabled, .stDownloadButton button:disabled {{ opacity: .4; transform: none; }}
/* botón de icono (key empieza por «ico_»): cuadrado 36 × 36 */
div[class*="st-key-ico_"] button {{ width: 36px; min-width: 36px; height: 36px; min-height: 36px; padding: 0 !important; }}
div[class*="st-key-ico_"] button p {{ display:none; }}

/* ================================================================ procedencia, avisos, leyendas */
.origen {{ display:inline-flex; align-items:center; gap: 6px; font-size: 12px; font-weight: 500; white-space: nowrap; color: var(--ink-2);
  background: var(--surface-2); border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px 3px 8px; }}
.origen svg {{ flex: 0 0 14px; }}
.origen .det {{ color: var(--muted); font-weight: 400; }}
.aviso-fuente {{ display:flex; gap: 10px; align-items:flex-start; background: var(--apricot-bg); color: var(--apricot-ink);
  border: 1px solid #F1DDC2; border-radius: 12px; padding: 14px 18px; font-size: 13.5px; line-height: 1.5; }}
.aviso-fuente b {{ font-weight: 600; }}
.aviso-fuente.kafka {{ background: var(--lav-bg); color: var(--lav-ink); border-color: #E2DCF1; }}
.aviso-fuente svg {{ flex: 0 0 16px; margin-top: 2px; }}
/* leyenda: cada elemento es una caja propia con muestra de color */
.leyenda {{ display:flex; gap: {E['xs']}px; flex-wrap: wrap; align-items:center; }}
.ley-item {{ display:inline-flex; align-items:center; gap: 8px; padding: 6px 12px 6px 7px; background: var(--surface-2);
  border: 1px solid var(--line); border-radius: 10px; font-size: 13px; color: var(--ink-2); line-height: 1.2; white-space: nowrap; }}
.ley-item b {{ color: var(--ink); font-weight: 600; margin-left: 2px; }}
.sw {{ width: 18px; height: 18px; flex: 0 0 18px; border-radius: 5px; display:inline-flex; align-items:center; justify-content:center;
  font-style: normal; font-size: 10px; line-height: 1; color: #fff; }}
.sw.redondo {{ border-radius: 50%; width: 14px; height: 14px; flex-basis: 14px; margin: 0 2px; }}
.sw.hueco {{ background: transparent; box-shadow: inset 0 0 0 1.8px currentColor; }}
.ley-nota {{ font-size: 12.5px; color: var(--muted); margin-left: 6px; }}
.delta {{ display:inline-flex; align-items:center; gap: 3px; font-size: 13px; }}
.delta svg {{ flex: 0 0 14px; }}
.delta b {{ font-weight: 600; }}
.ley-mapa {{ display:flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 13px; color: var(--ink-2); }}
.ley-mapa .grupo {{ display:inline-flex; align-items:center; gap: 8px; padding: 6px 12px 6px 8px; background: var(--surface-2);
  border: 1px solid var(--line); border-radius: 10px; }}
.ley-mapa .escala {{ display:inline-flex; border-radius: 5px; overflow: hidden; }}
.ley-mapa .escala i {{ width: 30px; height: 12px; display:inline-block; }}
.ley-mapa .escala-etq {{ display:flex; justify-content: space-between; font-size: 11px; color: var(--muted); margin-top: 2px; }}
.ley-mapa .caja {{ width: 18px; height: 18px; display:inline-block; box-shadow: inset 0 0 0 1px var(--line-strong); border-radius: 5px; }}

/* ================================================================ indicadores */
.kpi-etq {{ display:flex; align-items:center; gap: 8px; font-size: 13px; font-weight: 500; color: var(--ink-2); }}
.kpi-etq svg {{ flex: 0 0 18px; }}
.kpi-val {{ font-size: {T.TAM['cifra']}px; line-height: 1.05; font-weight: 600; color: var(--ink); margin: {E['md']}px 0 {E['xs']}px 0; letter-spacing: -.025em; }}
.kpi-val small {{ font-size: 15px; color: var(--muted); font-weight: 500; letter-spacing: 0; margin-left: 4px; }}
.kpi-val.texto {{ font-size: 26px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kpi-det {{ font-size: 13px; color: var(--ink-2); min-height: 1.4em; }}
.kpi-vis {{ margin-top: 20px; display:flex; align-items:flex-end; justify-content: space-between; gap: {E['sm']}px; flex-wrap: wrap; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > div[class*="st-key-card"]:only-child {{ flex: 1 1 auto; }}
div[class*="st-key-cardkpi"] {{ min-height: 212px; gap: 0 !important; padding: {E['lg']}px; }}
svg.mini {{ display:block; overflow: visible; }}
.spark {{ display:inline-flex; flex-direction: column; align-items:flex-end; gap: 4px; }}
.spark small {{ font-size: 11px; color: var(--muted); line-height: 1; }}
.bc {{ display:flex; flex-direction:column; gap: 6px; width: 100%; }}
.bc-fila {{ display:grid; grid-template-columns: 78px 1fr 52px; gap: 8px; align-items:center; font-size: 12px; color: var(--ink-2); }}
.bc-pista {{ height: 8px; background: #EFEFF2; border-radius: 4px; overflow: hidden; }}
.bc-pista i {{ display:block; height: 100%; border-radius: 4px; }}
.bc-val {{ text-align: right; color: var(--ink); font-weight: 500; }}

/* ================================================================ ranking (lista con barras, sin aspecto de hoja de cálculo) */
.ranking {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13.5px; }}
.ranking th {{ text-align: left; font-size: 12.5px; color: var(--muted); font-weight: 500; padding: 0 8px 10px 0; border-bottom: 1px solid var(--line); }}
.ranking td {{ padding: 11px 8px 11px 0; border-bottom: 1px solid #F0F0F3; vertical-align: middle; color: var(--ink-2); }}
.ranking td:first-child, .ranking th:first-child {{ padding-left: 10px; }}
.ranking td:last-child, .ranking th:last-child {{ padding-right: 10px; }}
.ranking tr:last-child td {{ border-bottom: none; }}
.ranking td.n {{ text-align: right; font-feature-settings: "tnum"; color: var(--ink); font-weight: 500; white-space: nowrap; }}
.ranking td.pos {{ color: var(--muted); width: 26px; font-feature-settings: "tnum"; }}
.ranking td.prov {{ color: var(--ink); font-weight: 500; }}
.ranking tr.sel td {{ background: #F5F5F7; }}
.ranking tr.sel td {{ border-bottom-color: transparent; }}
.ranking tr.sel td:first-child {{ border-radius: 10px 0 0 10px; }}
.ranking tr.sel td:last-child {{ border-radius: 0 10px 10px 0; }}
.ranking .barra {{ position: relative; height: 6px; border-radius: 3px; background: #ECE6E0; min-width: 60px; }}
.ranking .barra b {{ position: absolute; top: -3px; width: 1.5px; height: 12px; background: {T.CONTORNO}; border-radius: 1px; }}
/* escala de umbrales 0–100 % (bajo / medio / alto) con marcador de la probabilidad */
.bu {{ margin: 30px 4px 6px; }}
.bu-pista {{ position: relative; height: 12px; border-radius: 6px; background: var(--surface-2); }}
.bu-seg {{ position: absolute; top: 0; height: 100%; opacity: .9; }}
.bu-seg:first-child {{ border-radius: 6px 0 0 6px; }}
.bu-seg:last-of-type {{ border-radius: 0 6px 6px 0; }}
.bu-marca {{ position: absolute; top: -7px; width: 3px; height: 26px; margin-left: -1.5px; background: var(--ink); border-radius: 2px;
  box-shadow: 0 0 0 2px #fff; }}
.bu-marca b {{ position: absolute; bottom: 30px; left: 50%; transform: translateX(-50%); font-size: 15px; font-weight: 700;
  color: var(--ink); white-space: nowrap; font-feature-settings: "tnum"; }}
.bu-ejes {{ position: relative; height: 18px; margin-top: 6px; font-size: 12px; color: var(--ink-2); font-feature-settings: "tnum"; }}
.bu-ejes span {{ position: absolute; top: 0; white-space: nowrap; }}
.bu-corte {{ transform: translateX(-50%); }}
.bu-corte::before {{ content: ""; position: absolute; left: 50%; top: -8px; width: 1.5px; height: 7px; background: {T.CONTORNO}; }}
.bu-junta {{ transform: none !important; margin-left: -4px; }}
.bu-junta::before {{ left: 4px !important; }}
.bu-0 {{ left: 0; }} .bu-100 {{ right: 0; }}
.bu-compacta {{ margin: 24px 2px 2px; }}
.bu-compacta .bu-pista {{ height: 8px; }}
.bu-compacta .bu-marca {{ height: 20px; top: -6px; }}
.bu-compacta .bu-marca b {{ font-size: 13px; bottom: 23px; }}
/* ficha provincial: probabilidad protagonista, escala de umbrales y comparación entre enfermedades */
.ficha-prob {{ display: flex; align-items: center; gap: 14px; margin: 10px 0 2px; }}
.fp-num {{ font-size: 46px; font-weight: 700; line-height: 1; color: var(--ink); letter-spacing: -.02em; }}
.fp-num small {{ font-size: 20px; font-weight: 600; margin-left: 2px; color: var(--ink-2); }}
.fp-txt {{ display: flex; flex-direction: column; gap: 6px; align-items: flex-start; }}
.ficha-comp {{ margin: 14px 0 6px; padding-top: 12px; border-top: 1px solid var(--line); }}
.fc-tit {{ font-size: 12.5px; color: var(--ink-2); font-weight: 500; margin-bottom: 2px; }}
.fc-enf {{ padding: 4px 0 2px; opacity: .8; }}
.fc-enf.act {{ opacity: 1; }}
.fc-cab {{ display: flex; justify-content: space-between; align-items: center; font-size: 13px; color: var(--ink); }}
/* condiciones clave frente al promedio histórico (franja sin tarjetas) */
.cond-clave {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0; margin: 4px 0 18px; }}
.cc {{ padding: 4px 18px 6px; border-left: 1px solid var(--line); display: flex; flex-direction: column; gap: 6px; }}
.cc:first-child {{ border-left: 0; padding-left: 0; }}
.cc-etq {{ display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--ink-2); font-weight: 500; }}
.cc-etq svg {{ color: var(--muted); }}
.cc-val {{ font-size: 26px; font-weight: 600; color: var(--ink); line-height: 1.1; }}
.cc-val small {{ font-size: 13px; font-weight: 500; color: var(--ink-2); margin-left: 4px; }}
.cc-val.sd {{ font-size: 15px; font-weight: 500; color: var(--muted); font-style: italic; }}
.cc-barra {{ position: relative; height: 6px; border-radius: 3px; background: var(--surface-2); max-width: 220px; }}
.cc-barra i {{ display: block; height: 100%; border-radius: 3px; }}
.shap {{ display: flex; flex-direction: column; gap: 7px; margin: 6px 0 4px; max-width: 760px; }}
.sh-cab {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 13px; color: var(--ink-2);
          padding-bottom: 6px; border-bottom: 1px solid var(--line); margin-bottom: 2px; }}
.sh-cab b {{ color: var(--ink); font-size: 15px; font-weight: 600; margin-left: 4px; }}
.sh-ley {{ display: inline-flex; align-items: center; gap: 5px; font-size: 12.5px; }}
.sh-ley i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-left: 6px; }}
.sh-fila {{ display: grid; grid-template-columns: minmax(150px, 34%) 1fr 76px; align-items: center; gap: 12px; font-size: 13.5px; }}
.sh-etq {{ color: var(--ink); }}
.sh-pista {{ position: relative; height: 12px; }}
.sh-pista::before {{ content: ""; position: absolute; left: 50%; top: -3px; bottom: -3px; width: 1px; background: {T.CONTORNO}; }}
.sh-pista i {{ position: absolute; top: 0; height: 100%; border-radius: 3px; min-width: 2px; }}
.sh-val {{ text-align: right; color: var(--ink); font-weight: 600; }}
.sh-val small {{ color: var(--ink-2); font-weight: 400; }}
@media (max-width: 760px) {{ .sh-fila {{ grid-template-columns: 120px 1fr 64px; gap: 8px; }} }}
.cc-barra b {{ position: absolute; top: -4px; width: 2px; height: 14px; margin-left: -1px; background: var(--ink); border-radius: 1px; }}
.cc-dif {{ display: flex; align-items: center; gap: 4px; font-size: 12.5px; color: var(--ink-2); font-feature-settings: "tnum"; }}
.ctx-aviso {{ display: flex; gap: 8px; align-items: flex-start; margin-top: 12px; font-size: 12.5px; color: var(--ink-2); }}
.ctx-aviso svg {{ color: var(--lav-ink); flex: none; margin-top: 2px; }}
@media (max-width: 1100px) {{ .cond-clave {{ grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 14px; }}
  .cc:nth-child(3) {{ border-left: 0; padding-left: 0; }} }}
@media (max-width: 1180px) {{ [data-testid="stButtonGroup"] button {{ padding-left: 7px !important; padding-right: 7px !important; }}
  [data-testid="stButtonGroup"] button p {{ font-size: 13px !important; }} }}
.rank-esc {{ font-size: 12px; color: var(--muted); margin: 6px 10px 4px; }}
.rank-esc b {{ color: {T.CONTORNO}; font-weight: 700; }}
.st-key-kpis7 .kpi-ley > span, .kpi-ley > span {{ display: inline-flex !important; align-items: center; gap: 6px; }}
.ranking .barra i {{ display:block; height: 100%; border-radius: 3px; }}
.ranking th, .ranking td, .ranking tr, .ranking {{ border-left: none !important; border-right: none !important; border-top: none !important; }}
.ranking tr {{ background: transparent !important; }}

/* ================================================================ panel «Esta semana en Ecuador» */
.noticia-eti {{ display:inline-flex; align-self: flex-start; align-items:center; gap: 6px; font-size: 13px; font-weight: 600;
  padding: 5px 12px 5px 9px; border-radius: 999px; background: color-mix(in srgb, currentColor 9%, white); }}
.noticia-tit {{ font-size: 22px; font-weight: 600; letter-spacing: -.018em; color: var(--ink); line-height: 1.25; margin-top: {E['md']}px; }}
.noticia-tit.peq {{ font-size: 17px; letter-spacing: -.01em; }}
.noticia-cifra {{ font-size: 28px; font-weight: 600; letter-spacing: -.02em; color: var(--ink); line-height: 1.1; margin-top: {E['sm']}px; }}
.noticia-txt {{ font-size: 14px; color: var(--ink-2); line-height: 1.55; margin-top: {E['xs']}px; }}
.noticia-tiempo {{ font-size: 12.5px; color: var(--muted); margin-top: {E['md']}px; }}
.noticia-vis {{ margin-top: 20px; }}
.chips {{ display:flex; flex-wrap: wrap; gap: 8px; margin-top: {E['sm']}px; }}
.chips span {{ font-size: 13px; color: var(--ink); background: #F2F2F5; border-radius: 8px; padding: 5px 10px; }}

/* ================================================================ pronóstico */
.anillo-bloque {{ display:flex; gap: {E['lg']}px; align-items:center; }}
.anillo-bloque .txt > b {{ display:block; font-size: 17px; font-weight: 600; color: var(--ink); line-height: 1.35; }}
.anillo-bloque .txt p {{ font-size: 14px; color: var(--ink-2); margin: 6px 0 0 0; line-height: 1.5; }}
.cifras {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: {E['md']}px {E['lg']}px; padding-top: {E['md']}px;
  border-top: 1px solid var(--line); }}
.cifras .etq {{ font-size: 13px; color: var(--muted); }}
.cifras .val {{ font-size: 24px; font-weight: 600; color: var(--ink); letter-spacing: -.02em; margin-top: 4px; line-height: 1.15; }}
.cifras .val small {{ font-size: 13px; font-weight: 500; color: var(--muted); letter-spacing: 0; margin-left: 3px; }}
.cifras .sub {{ font-size: 12.5px; color: var(--muted); margin-top: 2px; }}
.unidades {{ display:grid; grid-template-columns: 150px 1fr; gap: {E['lg']}px; align-items: center; }}
.unidades .cifra {{ font-size: 40px; font-weight: 600; letter-spacing: -.03em; color: var(--ink); line-height: 1; }}
.unidades .cifra small {{ font-size: 15px; color: var(--muted); font-weight: 500; margin-left: 4px; letter-spacing: 0; }}
.unidades p {{ margin: 8px 0 0 0; font-size: 14px; color: var(--ink-2); line-height: 1.5; }}
.unidades .leyenda {{ margin-top: 10px; }}
svg.rejilla {{ display:block; }}
.cifra-cab {{ display:flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
.cifra-cab .grande {{ font-size: 28px; font-weight: 600; color: var(--ink); letter-spacing: -.02em; }}
.cifra-cab .peq {{ font-size: 13.5px; color: var(--ink-2); }}

/* ================================================================ ficha provincial */
.ficha {{ display: grid; grid-template-columns: auto 1fr; margin: 0; font-size: 14px; }}
.ficha dt {{ color: var(--ink-2); padding: 9px 16px 9px 0; border-top: 1px solid #F0F0F3; }}
.ficha dd {{ white-space: nowrap; margin: 0; padding: 9px 0; border-top: 1px solid #F0F0F3; color: var(--ink); font-weight: 500;
  font-feature-settings: "tnum"; text-align: right; }}
[data-testid="stExpander"] .ficha {{ grid-template-columns: minmax(120px, 34%) 1fr; }}
[data-testid="stExpander"] .ficha dd {{ white-space: normal; text-align: left; font-weight: 400; color: var(--ink-2); }}
.prov-region {{ font-size: 13.5px; color: var(--muted); font-weight: 500; }}
.prov-nombre {{ font-size: 26px; font-weight: 600; letter-spacing: -.02em; line-height: 1.15; color: var(--ink); margin-top: 4px; }}
.nivel-chip {{ display:inline-flex; align-items:center; gap: 6px; font-size: 13px; font-weight: 600; border-radius: 999px; padding: 4px 12px; margin-top: 8px; }}

/* ================================================================ fuentes y metodología */
.tabla {{ width: 100%; border-collapse: collapse; font-size: 13.5px; color: var(--ink-2); }}
.tabla th {{ text-align: left; font-size: 12px; color: var(--muted); font-weight: 500; padding: 0 12px 10px 0; border-bottom: 1px solid var(--line) !important; }}
.tabla td {{ padding: 12px 12px 12px 0; border-bottom: 1px solid #F0F0F3 !important; vertical-align: top; line-height: 1.45; }}
.tabla tr:last-child td {{ border-bottom: none !important; }}
.tabla td.n {{ text-align: right; font-feature-settings: "tnum"; }}
.tabla .principal {{ color: var(--ink); font-weight: 500; }}
.tabla .sec {{ display:block; color: var(--muted); font-size: 12.5px; margin-top: 2px; }}
.tabla a {{ color: var(--ink); text-decoration: underline; text-decoration-color: var(--line-strong); text-underline-offset: 3px;
  display:inline-flex; align-items:center; gap: 4px; white-space: nowrap; }}
.tabla a:hover {{ text-decoration-color: var(--ink); }}
.tabla, .tabla tr, .tabla th, .tabla td {{ border-left: none !important; border-right: none !important; border-top: none !important; background: transparent !important; }}
.tabla {{ border: none !important; }}
.pipeline {{ display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: 0; }}
.pipeline .etapa {{ position: relative; padding: 0 {E['md']}px 0 0; }}
.pipeline .nodo {{ display:flex; align-items:center; margin-bottom: {E['sm']}px; }}
.pipeline .nodo .ic {{ width: 44px; height: 44px; border-radius: 12px; background: #F2F2F5; display:flex; align-items:center;
  justify-content:center; color: var(--ink); flex: 0 0 44px; }}
.pipeline .nodo .linea {{ flex: 1; height: 0; border-top: 1.5px dashed var(--line-strong); margin-left: 8px; position: relative; }}
.pipeline .nodo .linea::after {{ content:""; position:absolute; right: -2px; top: -5px; border: 4.5px solid transparent; border-left: 6px solid var(--line-strong); }}
.pipeline .etapa:last-child .linea {{ display:none; }}
.pipeline .etapa.kafka .ic {{ background: var(--lav-bg); color: var(--lav-ink); }}
.pipeline b {{ display:block; font-size: 14px; color: var(--ink); font-weight: 600; }}
.pipeline span {{ display:block; font-size: 13px; color: var(--ink-2); line-height: 1.45; margin-top: 2px; }}
.pipeline .art {{ font-family: var(--mono); font-size: 11px; color: var(--muted); margin-top: 6px; }}
.cob {{ display:flex; flex-direction:column; gap: 12px; }}
.cob-fila {{ display:grid; grid-template-columns: 180px 1fr 128px; gap: 12px; align-items:center; font-size: 13.5px; }}
.cob-fila .nom {{ color: var(--ink); }}
.cob-barra {{ height: 10px; display:flex; border-radius: 5px; overflow: hidden; }}
.cob-barra .con {{ background: var(--sage-ink); }}
.cob-barra .sin {{ flex: 1; background: repeating-linear-gradient(135deg, {T.LINE_STRONG} 0 2px, #F7F7F9 2px 5px); }}
.cob-fila .val {{ font-feature-settings: "tnum"; color: var(--ink-2); font-size: 12.5px; text-align: right; }}
.cob-eje {{ display:grid; grid-template-columns: 180px 1fr 128px; gap: 12px; font-size: 11px; color: var(--muted); }}
.cob-eje div {{ display:flex; justify-content: space-between; }}
.lista {{ list-style:none; margin: 0; padding: 0; }}
.lista li {{ display:flex; gap: 12px; padding: 12px 0; border-top: 1px solid #F0F0F3; align-items:flex-start; }}
.lista li:first-child {{ border-top: none; padding-top: 0; }}
.lista li svg {{ flex: 0 0 18px; margin-top: 1px; color: var(--ink-2); }}
.lista b {{ display:block; font-weight: 600; font-size: 14px; color: var(--ink); }}
.lista span {{ display:block; font-size: 13px; color: var(--muted); margin-top: 2px; line-height: 1.45; }}
.feed .fila {{ display:grid; grid-template-columns: 64px 1fr auto; gap: 12px; padding: 9px 0; border-top: 1px solid #F0F0F3; font-size: 13px; }}
.feed .hora {{ color: var(--muted); font-feature-settings: "tnum"; }}
.vacio {{ color: var(--muted); font-size: 13.5px; padding: 8px 0; }}
.vacio-bloque {{ max-width: 640px; color: var(--ink-2); font-size: 14px; line-height: 1.55; }}
.vacio-bloque .vacio-titulo {{ font-size: 20px; font-weight: 600; color: var(--ink); margin-bottom: 6px; }}
.vacio-bloque ol {{ margin: 10px 0 0 0; padding-left: 20px; }}

/* ================================================================ piezas v4 */
.kpi {{ padding-bottom: 2px; }}
.kpi-etq i, .origen i {{ font-style: normal; display:inline-flex; }}
/* icono del KPI dentro de un chip tintado con su propio color */
.kpi-etq i {{ width: 34px; height: 34px; border-radius: 10px; align-items:center; justify-content:center; flex: 0 0 34px;
  background: color-mix(in srgb, currentColor 11%, white); }}
.kpi-etq {{ gap: 10px !important; }}
.origen i svg {{ display:block; }}
.seccion-pagina {{ margin-top: {E['xs']}px; padding-top: {E['xl']}px; border-top: 1px solid var(--line-strong); }}

/* ================================================================ pantalla de entrada (C.splash) */
[data-testid="stElementContainer"]:has(.splash) {{ position: absolute !important; height: 0 !important; }}
.splash {{ position: fixed; inset: 0; z-index: 1000000; display:flex; align-items:center; justify-content:center;
  background:
    radial-gradient(600px 480px at 12% 18%, rgba(90,163,148,.14), transparent 70%),
    radial-gradient(640px 520px at 88% 80%, rgba(242,176,120,.22), transparent 70%),
    radial-gradient(700px 520px at 80% 10%, rgba(142,125,190,.22), transparent 70%),
    linear-gradient(180deg, #FBF8F4 0%, #F4ECE3 100%);
  animation: splash-fuera .3s ease 15s forwards; }}  /* respaldo: inicio.py la retira al terminar la carga */
.splash.fuera {{ animation: splash-fuera .5s ease forwards; }}
.splash.fuera .splash-marca, .splash.fuera .splash-titulo, .splash.fuera .splash-eslogan {{ animation: none !important; }}
.splash.fuera .splash-msg {{ animation: splash-late 1.6s ease-in-out infinite; }}
.splash-centro {{ display:flex; flex-direction:column; align-items:center; text-align:center; padding: 24px; }}
.splash-marca {{ position: relative; width: 128px; height: 128px; margin-bottom: 36px;
  animation: splash-entra .6s cubic-bezier(.2,.8,.2,1) both; }}
.splash-anillo {{ position:absolute; inset: 0; width: 128px; height: 128px; animation: splash-gira 1.1s linear infinite; }}
.splash-logo {{ position:absolute; left: 50%; top: 50%; width: 72px; height: 72px; transform: translate(-50%,-50%);
  filter: drop-shadow(0 10px 22px rgba(142,125,190,.38)); }}
.splash-titulo {{ font-size: 40px; font-weight: 650; letter-spacing: -.03em; color: var(--ink); line-height: 1.1;
  animation: splash-sube .6s cubic-bezier(.2,.8,.2,1) .12s both; }}
.splash-eslogan {{ font-size: 16px; color: var(--ink-2); margin-top: 10px; animation: splash-sube .6s cubic-bezier(.2,.8,.2,1) .22s both; }}
.splash-msg {{ font-size: 13.5px; color: var(--muted); margin-top: 22px; max-width: 34ch; line-height: 1.5;
  animation: splash-sube .6s cubic-bezier(.2,.8,.2,1) .34s both, splash-late 1.6s ease-in-out .9s infinite; }}
@keyframes splash-gira {{ to {{ transform: rotate(360deg); }} }}
@keyframes splash-entra {{ from {{ opacity: 0; transform: scale(.86); }} to {{ opacity: 1; transform: none; }} }}
@keyframes splash-sube {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes splash-late {{ 50% {{ opacity: .55; }} }}
@keyframes splash-fuera {{ to {{ opacity: 0; visibility: hidden; pointer-events: none; }} }}
@media (prefers-reduced-motion: reduce) {{
  .splash-anillo, .splash-msg {{ animation: none; }}
  .splash.fuera {{ animation: splash-fuera .01s linear forwards; }}
}}
.seccion-pagina h2 {{ font-size: 24px; font-weight: 600; letter-spacing: -.02em; color: var(--ink); margin: 6px 0 0 0;
  padding: 0; line-height: 1.25; }}
.seccion-pagina .subtitulo-pagina {{ font-size: 14px; color: var(--muted); }}
h1.titulo-pagina {{ padding: 0 !important; }}
div[class*="st-key-reset_"] {{ align-items: flex-end; }}
div[class*="st-key-reset_"] button p {{ text-decoration: none !important; color: var(--ink-2); }}
.nivel {{ display:inline-flex; align-items:center; gap: 6px; font-weight: 500; white-space: nowrap; }}
.nivel i {{ font-style: normal; font-size: 11px; }}
.bv {{ display:flex; gap: {E['md']}px; align-items:flex-end; }}
.bv-col {{ display:flex; flex-direction:column; align-items:center; gap: 6px; min-width: 56px; }}
.bv-pista {{ width: 28px; display:flex; align-items:flex-end; }}
.bv-pista i {{ display:block; width: 100%; border-radius: 4px 4px 2px 2px; }}
.bv-val {{ font-size: 12.5px; font-weight: 600; color: var(--ink); }}
.bv-etq {{ font-size: 11.5px; color: var(--muted); white-space: nowrap; }}
.noticia {{ display:flex; flex-direction:column; }}
div[class*="st-key-cardnoticia"] {{ min-height: 100%; }}
.st-key-sb_fuente {{ margin-top: {E['xl']}px; }}
.leyenda, .ley-mapa {{ margin-top: {E['xxs']}px; }}
.vacio-panel {{ font-size: 13.5px; color: var(--muted); line-height: 1.5; }}

.filtro-info {{ display:flex; flex-direction:column; gap: 4px; padding-bottom: 6px; }}
.filtro-info span {{ font-size: 13px; color: var(--ink-2); font-weight: 500; display:inline-flex; align-items:center; }}
.filtro-info b {{ display:inline-flex; align-self:flex-start; font-size: 14px; color: var(--lav-ink); font-weight: 600; line-height: 1.3;
  background: var(--lav-bg); border-radius: 10px; padding: 9px 14px; }}
.kpi-nota {{ font-size: 11.5px; color: var(--muted); align-self: flex-end; }}
.mini-cab {{ margin-top: {E['md']}px; }}
.noticia-cifra small {{ font-size: 14px; color: var(--muted); font-weight: 500; letter-spacing: 0; margin-left: 4px; }}
.noticia .chips {{ margin-top: {E['xs']}px; }}
.noticia-vis svg.mini {{ margin-bottom: {E['xxs']}px; }}

.ficha-nivel {{ display:flex; align-items:center; gap: {E['sm']}px; flex-wrap: wrap; margin-top: {E['xs']}px; }}
.ficha-nivel .nivel-chip {{ margin-top: 0; }}
.ficha-nivel b {{ color: var(--ink); font-weight: 600; }}
.ficha-sub {{ margin-top: {E['sm']}px; }}
.card-titulo.peq {{ font-size: 15px; }}

/* pestañas (Streamlit ≥ 1.5x: react-aria) */
[data-testid="stTabs"] [role="tablist"] {{ gap: {E['lg']}px; border-bottom: 1px solid var(--line); }}
[data-testid="stTab"] {{ padding: 9px 14px 11px !important; border-radius: 10px 10px 0 0; transition: background .15s ease; }}
[data-testid="stTab"] p {{ font-size: 15px !important; font-weight: 500 !important; color: var(--ink-2) !important; }}
[data-testid="stTab"] [data-testid="stIconMaterial"] {{ color: var(--muted) !important; }}
[data-testid="stTab"]:hover {{ background: var(--surface-2); }}
[data-testid="stTab"]:hover p {{ color: var(--ink) !important; }}
[data-testid="stTab"][aria-selected="true"] {{ background: var(--lav-bg); }}
[data-testid="stTab"][aria-selected="true"] p, [data-testid="stTab"][aria-selected="true"] [data-testid="stIconMaterial"] {{ color: var(--lav-ink) !important; font-weight: 600 !important; }}
[data-testid="stTab"]:focus-visible {{ outline: 2px solid var(--pri); outline-offset: 2px; }}
[data-testid="stTab"] .react-aria-SelectionIndicator {{ background: var(--lav-ink) !important; height: 3px !important; border-radius: 2px; }}
[data-testid="stTabs"] [role="tabpanel"] {{ padding-top: {E['lg']}px; }}
/* tarjetas de una misma fila con la misma altura */
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child:has(> div[class*="st-key-card"]) {{
  flex: 1 1 auto; display: flex; flex-direction: column; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child > div[class*="st-key-card"] {{ flex: 1 1 auto; }}
.anillo-bloque .txt .tit {{ font-size: 17px; font-weight: 600; color: var(--ink); line-height: 1.35; }}

[data-testid="stPlotlyChart"] .main-svg {{ background: transparent !important; }}

.st-key-acciones_pagina {{ align-items: flex-end; }}
.st-key-acciones_pagina button {{ white-space: nowrap; }}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.sb-grupo) {{ min-height: 32px; }}

/* ================================================================ pantallas medianas (≤ 1200 px) */
@media (max-width: 1200px) {{
  .block-container {{ padding-left: 32px !important; padding-right: 32px !important; }}
  div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] div[class*="st-key-cardkpi"]) {{ flex-wrap: wrap; row-gap: {E['md']}px; }}
  div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] div[class*="st-key-cardkpi"]) > div[data-testid="stColumn"] {{
    flex: 1 1 calc(50% - 16px) !important; width: calc(50% - 16px) !important; min-width: calc(50% - 16px) !important; }}
  div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] div[class*="st-key-cardapila"]) {{ flex-wrap: wrap; row-gap: {E['lg']}px; }}
  div[data-testid="stHorizontalBlock"]:has(> div[data-testid="stColumn"] div[class*="st-key-cardapila"]) > div[data-testid="stColumn"] {{
    flex: 1 1 100% !important; width: 100% !important; min-width: 100% !important; }}
  div[class*="st-key-filtros"] [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap; row-gap: {E['sm']}px; }}
  div[class*="st-key-filtros"] [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{ flex: 1 1 calc(50% - 16px) !important;
    min-width: calc(50% - 16px) !important; }}
  div[class*="st-key-filtros"] [data-testid="stColumn"]:has(.sep-v) {{ display: none; }}
  .pipeline {{ grid-template-columns: repeat(3, minmax(0,1fr)); row-gap: {E['lg']}px; }}
  .pipeline .etapa:nth-child(3) .linea {{ display:none; }}
  .cob-fila, .cob-eje {{ grid-template-columns: 140px 1fr 110px; }}
  .kpi-val {{ font-size: 28px; }}
}}
.puntos-ley {{ display:block; font-size: 11.5px; color: var(--muted); margin-top: 4px; }}
.proposito {{ background: var(--surface, #fff); border: 1px solid var(--line, #E5E5EA); border-radius: 14px; padding: 18px 20px; margin: 4px 0 16px 0; }}
.prop-tit {{ font-size: 17px; font-weight: 600; color: var(--ink); letter-spacing: -.01em; }}
.prop-tiempo {{ display:flex; flex-wrap: wrap; gap: 6px 10px; font-size: 13.5px; color: var(--ink-2); margin-top: 6px; }}
.prop-tiempo b {{ color: var(--ink); font-weight: 600; }}
.prop-tiempo .sep {{ color: var(--muted); }}
.prop-items {{ display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }}
.prop-item {{ display:flex; gap: 10px; align-items:flex-start; }}
.prop-item i {{ font-style: normal; display:inline-flex; color: var(--ink-2); margin-top: 2px; }}
.prop-item > div > b {{ display:block; font-size: 13px; font-weight: 600; color: var(--ink); }}
.prop-item > div > span {{ display:block; font-size: 13px; color: var(--ink-2); line-height: 1.45; }}
@media (max-width: 1100px) {{ .prop-items {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.coinc {{ display:flex; flex-direction:column; }}
.coinc-fila {{ display:grid; grid-template-columns: 1fr 92px 92px; align-items:center; gap: 8px; padding: 7px 0; border-bottom: 1px solid var(--line, #E5E5EA); font-size: 13.5px; color: var(--ink); }}
.coinc-fila.cab {{ font-size: 12px; color: var(--muted); font-weight: 500; padding-top: 0; }}
.coinc-fila:last-child {{ border-bottom: 0; }}
.ctx {{ display:flex; flex-direction:column; }}
.ctx-fila {{ display:grid; grid-template-columns: minmax(180px, 1.3fr) minmax(110px, .8fr) minmax(200px, 1.6fr) 120px; align-items:center;
  gap: 12px; padding: 9px 0; border-bottom: 1px solid var(--line); font-size: 13.5px; color: var(--ink); }}
.ctx-fila.cab {{ font-size: 12px; color: var(--muted); font-weight: 500; padding-top: 0; }}
.ctx-fila:last-child {{ border-bottom: 0; }}
.ctx-val small {{ color: var(--muted); font-size: 12px; }}
.ctx-comp {{ color: var(--ink-2); }}
.ctx .muted {{ color: var(--muted); }}
.sb-mini {{ display:none; }}
.prop-glosa {{ margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line); font-size: 12.5px; color: var(--ink-2); line-height: 1.5; }}
.prop-glosa b {{ color: var(--ink); font-weight: 600; }}
.kpi-ley {{ display:flex; flex-wrap: wrap; align-items:center; gap: 6px 18px; font-size: 12.5px; color: var(--ink-2);
  margin: 14px 20px 0 20px; padding-top: 12px; border-top: 1px solid var(--line); }}
.kpi-ley .sep {{ width: 16px; }}
.kpi-ley svg {{ vertical-align: middle; display: inline-block !important; flex: none; }}
.kpi-sec {{ color: var(--muted); font-weight: 400; }}
div[class*="st-key-limite_"] {{ background: #FDF3E4; border-radius: 8px; padding: 8px 10px; gap: 2px !important; margin-top: 8px; }}
div[class*="st-key-limite_"] [data-testid="stPageLink"] a {{ padding: 0 !important; min-height: 0; margin-left: 0; }}
div[class*="st-key-limite_"] [data-testid="stPageLink"] p {{ font-size: 13px; font-weight: 600; color: #7A4A12; }}
.limite {{ display:flex; gap: 8px; align-items:flex-start; font-size: 13px; line-height: 1.4; color: #7A4A12;
  margin: 0; }}
.limite svg {{ flex: 0 0 15px; margin-top: 2px; color: #B26A12; }}
.limite b {{ font-weight: 600; }}
table.ranking tr.corte td {{ border-bottom: 1.5px solid var(--ink-2) !important; }}
table.ranking tr.top td.pos {{ color: var(--ink); font-weight: 700; }}
.apilada {{ margin-top: 6px; }}
.apilada-barra {{ display:flex; height: 14px; border-radius: 7px; overflow:hidden; gap: 2px; }}
.apilada-barra i {{ display:block; min-width: 6px; }}
.apilada-ley {{ display:flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 12px; font-size: 13px; color: var(--ink-2); }}
.apilada-ley span {{ display:inline-flex; align-items:center; gap: 6px; }}
.apilada-ley b {{ width: 10px; height: 10px; border-radius: 3px; display:inline-block; }}
.apilada-ley em {{ font-style: normal; font-weight: 600; color: var(--ink); }}
.coinc-cab {{ display:flex; align-items: baseline; gap: 8px; }}
.coinc-cab .num {{ font-size: 34px; font-weight: 600; letter-spacing: -.02em; color: var(--ink); }}
.coinc-cab span:last-child {{ font-size: 13.5px; color: var(--ink-2); }}
.coinc-nombres {{ font-size: 14px; color: var(--ink); margin-top: 4px; line-height: 1.45; }}
.cambio {{ display:flex; gap: 8px; align-items:flex-start; font-size: 14px; color: var(--ink); margin-top: 8px; }}
.cambio svg {{ flex: 0 0 15px; margin-top: 2px; }}
.cambio.sube svg {{ color: {T.RIESGO_INK['alto']}; }}
.cambio.baja svg {{ color: {T.RIESGO_INK['bajo']}; }}
.acerca {{ display:flex; flex-direction:column; gap: 10px; max-width: 420px; }}
.acerca-fila {{ display:grid; grid-template-columns: 18px 84px 1fr; gap: 8px; align-items: start; font-size: 13.5px; color: var(--ink-2); }}
.acerca-fila svg {{ margin-top: 2px; color: var(--ink-2); }}
.acerca-fila b {{ color: var(--ink); font-weight: 600; }}
.acerca-glosa {{ border-top: 1px solid var(--line); padding-top: 10px; font-size: 12.5px; color: var(--ink-2); line-height: 1.5; }}
.acerca-glosa b {{ color: var(--ink); font-weight: 600; }}
div[class*="st-key-cardkpis"] {{ padding: 18px 8px !important; }}
.kfr {{ display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)); }}
.kfr-c {{ padding: 0 20px; border-left: 1px solid var(--line); display:flex; flex-direction:column; gap: 4px; min-width: 0; }}
.kfr-c:first-child {{ border-left: 0; }}
.kfr-etq {{ display:flex; align-items:center; gap: 7px; font-size: 13px; font-weight: 500; color: var(--ink-2); }}
.kfr-etq svg {{ color: var(--c); flex: 0 0 16px; }}
.kfr-fila {{ display:flex; align-items:flex-end; justify-content: space-between; gap: 8px; }}
.kfr-val {{ font-size: 34px; line-height: 1.05; font-weight: 600; letter-spacing: -.025em; color: var(--ink); white-space: nowrap; }}
.kfr-val small {{ font-size: 14px; color: var(--muted); font-weight: 500; letter-spacing: 0; margin-left: 4px; }}
.kfr-det {{ font-size: 12.5px; color: var(--ink-2); min-height: 1.3em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kfr-pie {{ margin-top: 6px; min-height: 26px; font-size: 12px; }}
@media (max-width: 1100px) {{ .kfr {{ grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 18px; }}
  .kfr-c:nth-child(3) {{ border-left: 0; }} }}
.noticia-eti {{ background: none !important; padding: 0 !important; border-radius: 0 !important; font-weight: 500 !important; font-size: 13px !important; }}
div[class*="st-key-limite_"] [data-testid="stPageLink"] [data-testid="stIconMaterial"], div[class*="st-key-limite_"] [data-testid="stPageLink"] svg,
div[class*="st-key-limite_"] [data-testid="stPageLink"] img, div[class*="st-key-limite_"] [data-testid="stPageLink"] a::before {{ display:none !important; }}
/* v6 · densidad: el mapa y el ranking deben asomar en el primer viewport (1440×900) sin achicar fuentes */
.block-container {{ padding-top: 28px !important; }}
div[class*="st-key-filtros"] {{ padding: 14px 24px 16px 24px; gap: 6px !important; }}
.aviso-fuente {{ padding: 9px 16px; }}
div[class*="st-key-card_kpis"] {{ padding: 16px 8px 14px 8px !important; }}
.kpi-ley {{ margin-top: 10px; padding-top: 9px; }}
.kfr-pie {{ margin-top: 4px; }}
.st-key-acciones_pagina button p, div[class*="st-key-reset_"] button p {{ white-space: nowrap; }}
@media (max-width: 1320px) {{ .st-key-acciones_pagina button {{ padding-left: 7px !important; padding-right: 7px !important; }} }}
.kfr-val small {{ display:inline-block; max-width: 150px; overflow:hidden; text-overflow: ellipsis; vertical-align: baseline; }}
.kfr-fila .spark {{ flex: 0 0 auto; }}
/* ================================================================ v7 · identidad v3 sobre la estructura actual */
.cab7-ctx {{ font-size: 13px; font-weight: 500; color: var(--lav-ink); margin-bottom: 4px; }}
.cab7 .titulo-pagina {{ font-weight: 600; letter-spacing: -.03em; }}
.cab7 .subtitulo-pagina {{ margin-top: 2px; }}
.cab7-meta {{ display:flex; flex-wrap: wrap; align-items:center; gap: 4px 10px; margin-top: 8px; font-size: 13px;
  color: var(--muted); font-variant-numeric: tabular-nums; }}
.cab7-meta b {{ color: var(--ink); font-weight: 500; }}
.cab7-meta svg {{ vertical-align: -2px; color: var(--lav-ink); }}
.cab7-meta .div {{ width: 1px; height: 14px; background: var(--line-strong); }}
.st-key-acciones_pagina {{ margin-top: 2px; }}
/* KPI: cuatro tarjetas con fondo semántico (riesgo alto, medio, cambio, lluvia) */
.st-key-kpis7 .kfr {{ gap: 14px; }}
.st-key-kpis7 .kfr-c {{ border-left: 0; border-radius: 12px; padding: 16px 18px 14px 18px; }}
.st-key-kpis7 .kfr-c:nth-child(1) {{ background: #F8E9EC; }}
.st-key-kpis7 .kfr-c:nth-child(2) {{ background: #FBEBD8; }}
.st-key-kpis7 .kfr-c:nth-child(3) {{ background: {T.LAVENDER_BG}; }}
.st-key-kpis7 .kfr-c:nth-child(4) {{ background: {T.TURQUESA_BG}; }}
.st-key-kpis7 .kpi-ley {{ margin: 10px 2px 0 2px; padding-top: 0; border-top: 0; }}
/* menos contenedores: mapa, ranking y secciones van sobre el fondo, agrupados por espacio y divisores */
div[class*="st-key-cardapila_mapa"], div[class*="st-key-cardapila_ranking"], div[class*="st-key-card_conjunta"],
div[class*="st-key-card_noticia"] {{ background: transparent !important; border: 0 !important; box-shadow: none !important;
  padding: 0 !important; border-radius: 0 !important; }}
div[class*="st-key-card_conjunta"] {{ border-top: 1px solid var(--line-strong) !important; padding-top: 22px !important; }}
/* «Esta semana en Ecuador»: tarjetas con la misma forma y fondos suaves que los KPI de arriba (pedido de Pau, 14-dic) */
div.st-key-card_noticia_cambios, div.st-key-card_noticia_region, div.st-key-card_noticia_lluvia {{ border-radius: 12px !important;
  padding: 16px 18px !important; height: 100%; }}
div.st-key-card_noticia_cambios {{ background: {T.LAVENDER_BG} !important; }}
div.st-key-card_noticia_region {{ background: #F8E9EC !important; }}
div.st-key-card_noticia_lluvia {{ background: {T.TURQUESA_BG} !important; }}
div[class*="st-key-card_noticia"] .bc-pista {{ background: rgba(255,255,255,.75); }}
div[class*="st-key-card_noticia"] .noticia-tit.peq {{ margin-top: 10px; }}
div[class*="st-key-card_noticia"] .noticia-vis {{ margin-top: 16px; }}
@media (max-width: 1180px) {{
  div.st-key-card_noticia_cambios, div.st-key-card_noticia_region, div.st-key-card_noticia_lluvia {{ padding: 14px 14px !important; }}
  div[class*="st-key-card_noticia"] .bc-fila {{ grid-template-columns: 60px 1fr auto; gap: 6px; }} }}
div[class*="st-key-card_noticia"] .bc-val, div[class*="st-key-card_noticia"] .bc-fila > span:last-child {{ white-space: nowrap; }}
.st-key-acciones_pagina button {{ min-height: 34px !important; height: 34px; padding: 0 12px !important; }}
.st-key-acciones_pagina button p {{ font-size: 13.5px !important; }}
.st-key-acciones_pagina button[data-testid="stBaseButton-tertiary"] p {{ text-decoration: none !important; color: var(--ink-2); }}
.st-key-kpis7 .kfr-c {{ min-width: 0; overflow: hidden; }}
@media (max-width: 1360px) {{ .st-key-kpis7 .kfr-fila .spark {{ display: none; }} }}
/* barra lateral como tarjeta flotante (inspirada en Schaman, con la paleta de Vigía) */
[data-testid="stSidebar"] {{ background: var(--bg) !important; border-right: 0 !important; }}
[data-testid="stSidebarResizeHandle"] {{ display: none !important; }}
[data-testid="stSidebar"] > div:not([data-testid]) {{ background: transparent !important; border: 0 !important; box-shadow: none !important; }}
[data-testid="stSidebarContent"] {{ margin: 14px; width: calc(100% - 28px) !important; height: calc(100vh - 28px); background: var(--surface) !important;
  border: 1px solid var(--line); border-radius: 20px; box-shadow: 0 1px 2px rgba(31,26,43,.04), 0 10px 28px rgba(31,26,43,.05);
  overflow-y: auto; }}
.st-key-sb_cab {{ border-bottom-color: var(--line) !important; }}
.sb-sep {{ background: var(--line) !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: var(--bg); }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{ border-radius: 12px; }}
.st-key-sb_fuente {{ background: var(--surface-2) !important; border: 0 !important; }}
</style>
"""
    if compacta:
        base += f"""
<style>
.marca > div:not(.logo), [data-testid="stPageLink"] a span, [data-testid="stPageLink"] a p, .sb-grupo, .sb-estado .sb-fila,
.st-key-sb_fuente [data-testid="stWidgetLabel"], .st-key-sb_fuente [data-testid="stSelectbox"] {{ display:none !important; }}
.st-key-sb_cab {{ flex-direction: column !important; gap: {E['sm']}px; }}
.marca {{ padding: 0; justify-content:center; }}
[data-testid="stPageLink"] a {{ justify-content:center; padding: 0 !important; width: 44px; margin: 0 auto; }}
.sb-sep {{ margin: {E['sm']}px 8px; }}
.st-key-sb_fuente {{ padding: 8px; align-items:center; }}
.sb-tit, .sb-estado {{ display:none !important; }}
.sb-mini {{ display:flex; flex-direction:column; align-items:center; gap: 6px; cursor: help; }}
.sb-mini-ico {{ position: relative; display:inline-flex; color: var(--sb-txt); }}
.sb-mini-ico i {{ position:absolute; right: -3px; top: -2px; width: 8px; height: 8px; border-radius: 50%; border: 1.5px solid #fff; }}
.sb-mini-txt {{ font-size: 10.5px; line-height: 1.15; color: var(--sb-muted); text-align:center; max-width: 52px; word-break: normal; }}
.st-key-sb_fuente {{ width: 60px; margin-left: auto; margin-right: auto; padding: 10px 4px !important; }}
/* Plegada (pedido de Pau, 14-dic): columna de 48 px real, iconos centrados, 20 px y separados por 6 px */
[data-testid="stSidebarUserContent"] {{ padding: 18px 0 !important; width: 100% !important; margin: 0 !important; box-sizing: border-box; }}
[data-testid="stSidebarUserContent"] > div, [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"],
[data-testid="stSidebarUserContent"] [data-testid="stLayoutWrapper"] {{ width: 100% !important; min-width: 0 !important; }}
[data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {{ align-items: center; gap: 8px !important; }}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"] {{ width: 100% !important; display: flex; justify-content: center; }}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has(.sb-grupo) {{ min-height: 0 !important; }}
[data-testid="stSidebarUserContent"] [data-testid="stElementContainer"]:has([data-testid="stPageLink"]) {{ height: 44px !important;
  min-height: 44px !important; margin: 0 !important; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-sb_fuente) {{ display: flex !important; justify-content: center !important; }}
.st-key-sb_fuente {{ flex: 0 0 44px !important; max-width: 44px !important; min-height: 44px !important; }}
.st-key-sb_cab {{ align-items: center !important; gap: 10px !important; }}
.st-key-ico_sb_toggle {{ display: flex; justify-content: center; width: 100%; }}
.st-key-sb_cab > div:last-child {{ align-self: center !important; margin-top: 0 !important; }}
.st-key-ico_sb_toggle button {{ width: 44px !important; height: 44px !important; min-height: 44px !important; padding: 0 !important;
  border-radius: 12px !important; justify-content: center !important; }}
.st-key-ico_sb_toggle button:hover {{ background: var(--bg) !important; }}
.st-key-ico_sb_toggle button span {{ width: auto !important; min-width: 0 !important; gap: 0 !important; justify-content: center; }}
.st-key-ico_sb_toggle button [data-testid="stMarkdownContainer"] {{ display: none !important; }}
.st-key-ico_sb_toggle [data-testid="stIconMaterial"] {{ font-size: 21px !important; width: 21px; height: 21px; color: var(--sb-txt); font-variation-settings: "wght" 300; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] {{ width: 44px; }}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {{ width: 44px !important; height: 44px; min-height: 44px; margin: 0 auto; }}
.sb-sep {{ width: 28px; margin: 10px auto !important; }}
.st-key-sb_fuente {{ width: 44px !important; height: 44px; padding: 0 !important; margin-top: 18px !important; border-radius: 12px;
  display: flex !important; align-items: center !important; justify-content: center !important; }}
.st-key-sb_fuente [data-testid="stVerticalBlock"] {{ gap: 0 !important; }}
.sb-mini {{ gap: 0; }}
.sb-mini-txt {{ display: none; }}
.sb-mini-ico svg {{ width: 20px; height: 20px; }}
.sb-mini-ico i {{ right: -4px; top: -3px; width: 9px; height: 9px; }}
</style>
"""
    return base


def aplicar(compacta: bool = False, activa: str = "general"):
    st.markdown(css(compacta, activa), unsafe_allow_html=True)


def _plantilla() -> go.layout.Template:
    t = go.layout.Template()
    eje = dict(tickfont=dict(family=T.FUENTE_UI, color=T.INK_2, size=12), title=dict(font=dict(size=12, color=T.INK_MUTED)))
    t.layout = go.Layout(
        font=dict(family=T.FUENTE_UI, color=T.INK_2, size=12),
        separators=", ",  # coma decimal y espacio de miles (es-EC)
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor="white", bordercolor=T.LINE, font=dict(family=T.FUENTE_UI, color=T.INK, size=12.5)),
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font=dict(color=T.INK_2, size=12), title=None),
        xaxis=dict(showgrid=False, linecolor=T.LINE_STRONG, ticks="outside", tickcolor=T.LINE_STRONG, zeroline=False, **eje),
        yaxis=dict(gridcolor="#EDEDF0", linecolor="rgba(0,0,0,0)", zeroline=False, **eje),
        colorway=[T.PRIMARIO, T.ROSE_INK, T.TURQUESA, T.LAVENDER_INK, T.APRICOT_INK])
    return t


pio.templates["atlas"] = _plantilla()
pio.templates.default = "atlas"

CONFIG_PLOTLY = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
                 "toImageButtonOptions": {"format": "png", "scale": 2},
                 # Topojson servido localmente (static/topojson, sane-topojson 4.0.0, MIT): el mapa no depende de cdn.plot.ly
                 "topojsonURL": "/app/static/topojson/"}


def config_toml() -> str:
    return f"""# GENERADO por ui/tema.py desde ui/tokens.py. No editar a mano.
[theme]
base = "light"
primaryColor = "{T.PRIMARIO}"
backgroundColor = "{T.BG}"
secondaryBackgroundColor = "#FFFFFF"
textColor = "{T.INK}"
linkColor = "{T.INK}"
borderColor = "{T.LINE_STRONG}"
dataframeBorderColor = "#EFEFF2"
dataframeHeaderBackgroundColor = "#FFFFFF"
showWidgetBorder = true
baseRadius = "{T.RADIO['control']}px"
baseFontSize = 14
font = "IBM Plex Sans:{T.URL_UI}"
headingFont = "IBM Plex Sans:{T.URL_UI}"
codeFont = "IBM Plex Mono:{T.URL_MONO}"

[theme.sidebar]
backgroundColor = "{T.SIDEBAR}"
secondaryBackgroundColor = "#FFFFFF"
textColor = "{T.SIDEBAR_TXT}"
borderColor = "{T.LINE_STRONG}"

[server]
headless = true
enableStaticServing = true

[browser]
gatherUsageStats = false

[client]
toolbarMode = "minimal"
"""


if __name__ == "__main__":
    destino = Path(__file__).resolve().parents[1] / ".streamlit/config.toml"
    destino.write_text(config_toml(), encoding="utf-8")
    print("config.toml regenerado:", destino)
