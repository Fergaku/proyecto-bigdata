"""Filtros contextuales: cada vista dibuja SOLO los filtros que la afectan.

Los valores viven en claves propias de session_state (v_enf, v_semana, v_region, prov_sel, v_periodo), así se
conservan al pasar de una vista a otra aunque el widget de esa vista no exista en la siguiente.
Streamlit descarta el estado de un widget que deja de dibujarse; por eso el valor se vuelve a sembrar en la
clave del widget en cada ejecución y on_change lo copia de vuelta.
"""
from __future__ import annotations

import streamlit as st

import carga
from provincias import PROVINCIAS
from ui import tokens as T

ss = st.session_state


def persistente(clave_widget: str, clave_valor: str, inicial):
    if clave_valor not in ss:
        ss[clave_valor] = inicial
    ss[clave_widget] = ss[clave_valor]

    def copiar():
        if ss[clave_widget] is not None:  # un segmented_control deseleccionado conserva el último valor
            ss[clave_valor] = ss[clave_widget]
    return copiar


def enfermedad(col) -> str:
    cb = persistente("w_enf", "v_enf", "Dengue")
    v = col.segmented_control(":material/coronavirus: Enfermedad", ["Dengue", "Leptospirosis"], key="w_enf", selection_mode="single",
                              on_change=cb)
    return (v or ss["v_enf"]).lower()


def semanas_disponibles(alertas, enf: str) -> list[int]:
    return sorted(alertas.loc[alertas.enfermedad == enf, "semana_key"].unique().tolist())


def semana_inicial(h, semanas: list[int]) -> int:
    """Última semana con alertas que además tiene dengue observado (las más recientes pueden no tener gaceta aún)."""
    if h is None:
        return semanas[-1]
    observadas = set(h.loc[h.dengue_tasa_semana.notna(), "semana_key"])
    return max((k for k in semanas if k in observadas), default=semanas[-1])


def semana(col, alertas, enf: str, etiqueta: str = ":material/calendar_month: Semana consultada") -> tuple[int | None, list[int]]:
    semanas = semanas_disponibles(alertas, enf)
    if not semanas:
        col.selectbox(etiqueta, ["Sin alertas"], disabled=True, key="w_semana_vacia")
        return None, []
    h = ss.get("ctx", {}).get("historico")
    if ss.get("v_semana") not in semanas:
        ss["v_semana"] = semana_inicial(h, semanas)
    cb = persistente("w_semana", "v_semana", ss["v_semana"])
    v = col.selectbox(etiqueta, semanas[::-1], key="w_semana", format_func=lambda k: carga.semana_legible(h, k), on_change=cb,
                      help="Semana epidemiológica (domingo a sábado, calendario del MSP) en la que se emitió el pronóstico. "
                           "El pronóstico cubre las semanas 2, 3 y 4 posteriores.")
    return v, semanas


def region(col) -> str:
    cb = persistente("w_region", "v_region", "todas")
    return col.selectbox(":material/explore: Región", ["todas"] + T.ORDEN_REGIONES, key="w_region", on_change=cb,
                         format_func=lambda r: "Todas" if r == "todas" else T.REGION_NOMBRE[r])


def provincias_de(reg: str) -> list[str]:
    return sorted([c for c in PROVINCIAS if reg == "todas" or PROVINCIAS[c][3] == reg], key=lambda c: PROVINCIAS[c][0])


def provincia(col, opciones: list[str], por_defecto: str) -> str:
    if ss.get("prov_sel") not in opciones:
        ss["prov_sel"] = por_defecto
    cb = persistente("w_prov", "prov_sel", por_defecto)
    return col.selectbox(":material/location_on: Provincia", opciones, key="w_prov", on_change=cb, format_func=lambda c: PROVINCIAS[c][0])


def periodo(col, anios: list[int]) -> tuple[int, int]:
    inicial = (anios[0], anios[-1])
    if tuple(ss.get("v_periodo", ())) and not set(ss["v_periodo"]) <= set(anios):
        ss["v_periodo"] = inicial
    cb = persistente("w_periodo", "v_periodo", inicial)
    # value= indica que es un rango: sin él, al mover el control Streamlit devuelve un solo año.
    return tuple(col.select_slider(":material/date_range: Periodo", options=anios, value=inicial, key="w_periodo", on_change=cb))
