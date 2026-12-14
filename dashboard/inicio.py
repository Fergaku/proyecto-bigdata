"""Punto de entrada del dashboard (app shell).

    cd dashboard && streamlit run inicio.py

- Barra lateral propia: marca, navegación agrupada (Monitoreo / Recursos) con iconos Lucide, botón para plegarla
  (solo iconos, con descripción emergente) y, abajo, la tarjeta de la fuente de las alertas con su estado real.
- Las alertas llegan SOLO por Kafka (tópico alertas-riesgo); la tarjeta de abajo muestra el estado real de la conexión.
  Enfermedad, semana, región, provincia y periodo los dibuja cada vista en su barra de filtros (ui/filtros.py), y sus
  valores se conservan al cambiar de vista.
- Pantalla de entrada (C.splash) solo en la primera carga de la sesión.
Las versiones anteriores (app.py de Diego y tablero.py) siguen disponibles sin cambios de uso.
"""
from pathlib import Path

import os
import time
import streamlit as st

import carga
from ui import componentes as C
from ui import tema
from ui import tokens as T

RAIZ = Path(__file__).resolve().parent
ss = st.session_state
st.set_page_config(page_title=T.TITULO_PESTANA, page_icon=str(RAIZ / "static/logo_icono.svg"),
                   layout="wide", initial_sidebar_state="expanded")
compacta = ss.get("sb_compacta", False)

# Nombres orientados a la tarea de la persona (heurística 2 de NN/g); el término técnico queda en el subtítulo de cada vista.
PAGINAS = {
    "general": st.Page("vistas/general.py", title="Panorama nacional", url_path="general", default=True),
    "territorial": st.Page("vistas/territorial.py", title="Explorar por provincia", url_path="territorial"),
    "analisis": st.Page("vistas/analisis.py", title="Historial epidemiológico", url_path="analisis"),
    "modelo": st.Page("vistas/modelo.py", title="Pronóstico de riesgo", url_path="modelo"),
    "datos": st.Page("vistas/datos.py", title="Fuentes y metodología", url_path="datos"),
}
AYUDA = {"general": "Situación de las 24 provincias en la semana elegida",
         "territorial": "Mapa por capas y ficha de cada provincia",
         "analisis": "Casos vs lluvia y estacionalidad observados, 2020–2026",
         "modelo": "Probabilidad por provincia y confiabilidad del modelo",
         "datos": "De dónde sale cada cifra y sus limitaciones"}
ss["paginas"] = PAGINAS
pg = st.navigation(list(PAGINAS.values()), position="hidden")
tema.aplicar(compacta, next((k for k, p in PAGINAS.items() if p.url_path == pg.url_path), "general"))
# Pantalla de entrada: solo en la primera carga de la sesión. Se retira cuando termina la inicialización real
# (alertas, consumidor de Kafka, histórico y la primera página dibujada), no con un temporizador.
splash = None
if not ss.get("splash_visto"):
    ss["splash_visto"] = True
    splash, t_splash = st.empty(), time.monotonic()
    with splash:
        C.splash()


def _plegar():
    ss["sb_compacta"] = not ss.get("sb_compacta", False)


with st.sidebar:
    with st.container(key="sb_cab"):
        C.marca()
        st.button("Plegar o desplegar la barra lateral", key="ico_sb_toggle", on_click=_plegar, type="tertiary",
                  icon=":material/left_panel_open:" if compacta else ":material/left_panel_close:",
                  help="Desplegar menú" if compacta else "Plegar menú")

    def enlace(clave: str):
        p = PAGINAS[clave]
        st.page_link(p, label=p.title, help=p.title if compacta else AYUDA[clave])

    C.html('<div class="sb-grupo">Monitoreo</div>')
    for clave in ("general", "territorial", "analisis", "modelo"):
        enlace(clave)
    C.html('<div class="sb-sep"></div><div class="sb-grupo">Recursos</div>')
    enlace("datos")

    tarjeta = st.container(key="sb_fuente")

fuente = "demo" if os.getenv("VIGIA_DEMO") == "1" else "kafka"  # Kafka; VIGIA_DEMO=1 solo para pruebas de interfaz
alertas = carga.alertas(fuente)
k = carga.consumidor()
k.revisado.wait(timeout=5)  # solo espera la primera vez, para no anunciar "conectado" sin saberlo
h = carga.historico()

with tarjeta:
    C.estado_fuente(fuente, alertas, k, h)

ss["ctx"] = {"fuente": fuente, "alertas": alertas, "historico": h, "error": k.error if k else None, "consumidor": k}
pg.run()
if splash is not None:
    # Se desvanece al terminar la carga, pero no antes de ~3 s para que su animación de entrada se vea completa
    # (decisión de Pau, 14-dic). El retraso lo aplica el navegador (CSS): el servidor no espera.
    with splash:
        C.splash(saliendo=True, retraso=max(0.0, 3.0 - (time.monotonic() - t_splash)))
