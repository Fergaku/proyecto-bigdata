"""Carga cacheada de todas las fuentes del dashboard (sin transformar los datos del pipeline).

- Alertas: tópico Kafka `alertas-riesgo` (fuentes.AlertasKafka) o demo sintético (fuentes.generar_demo).
- Histórico observado: data/processed/modelado/provincia_semana.csv.
- Métricas del modelo: reports/modelos/metricas*.json (el más reciente).
- Geometría: dashboard/data/geo/ecuador_provincias.geojson (INEC DPA 2020 simplificado).
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

import fuentes
from provincias import PROVINCIAS

RAIZ = Path(__file__).resolve().parent
REPO = RAIZ.parent
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:29092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "alertas-riesgo")
HISTORICO_PATH = Path(os.getenv("HISTORICO_PATH", REPO / "data/processed/modelado/provincia_semana.csv"))
METRICAS_DIR = Path(os.getenv("METRICAS_DIR", REPO / "reports/modelos"))
GEOJSON_PATH = RAIZ / "data/geo/ecuador_provincias.geojson"
DESPLAZAMIENTO_GALAPAGOS = 7.8  # grados al este, solo para dibujar (recuadro «reubicada» en el mapa)
_CORRECCION_PUNTOS = DESPLAZAMIENTO_GALAPAGOS - 8.6  # puntos_provincias.json se generó con 8,6°
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


@st.cache_resource
def consumidor() -> fuentes.AlertasKafka:
    return fuentes.AlertasKafka(KAFKA_BOOTSTRAP, KAFKA_TOPIC)


@st.cache_data
def _demo() -> pd.DataFrame:
    return fuentes.generar_demo()


def alertas(fuente: str) -> pd.DataFrame:
    return consumidor().dataframe() if fuente == "kafka" else _demo()


@st.cache_data
def _historico(ruta: str, mtime: float) -> pd.DataFrame:
    cols = ["codigo_provincia", "anio_epi", "semana_epi", "fecha_inicio", "fecha_fin", "poblacion_inec",
            "dengue_tasa_semana", "dengue_casos", "lepto_casos_semana", "lluvia_mm", "dengue_fuente_tasa", "lepto_definicion"]
    h = pd.read_csv(ruta, usecols=cols, dtype={"codigo_provincia": str}, parse_dates=["fecha_inicio", "fecha_fin"])
    h["codigo_provincia"] = h.codigo_provincia.str.zfill(2)
    h["region"] = h.codigo_provincia.map(lambda c: PROVINCIAS[c][3])
    h["semana_key"] = h.anio_epi * 100 + h.semana_epi
    # Casos de dengue: reportados por el MSP hasta 2025-SE20; desde 2025-SE21 el MSP publica solo la tasa, así que
    # los casos se ESTIMAN como tasa × población / 100 000 y se marcan como estimados.
    publicada = h.dengue_fuente_tasa.eq("tasa publicada MSP")
    h["dengue_casos_mapa"] = h.dengue_casos.where(~publicada, h.dengue_tasa_semana * h.poblacion_inec / 1e5)
    h["dengue_casos_estimado"] = publicada & h.dengue_tasa_semana.notna()
    h["lepto_tasa_semana"] = h.lepto_casos_semana / h.poblacion_inec * 1e5  # derivada (casos / población INEC)
    return h.sort_values(["codigo_provincia", "fecha_inicio"])


def historico() -> pd.DataFrame | None:
    if not HISTORICO_PATH.exists():
        return None
    return _historico(str(HISTORICO_PATH), HISTORICO_PATH.stat().st_mtime)


@st.cache_data
def puntos() -> dict:
    """Rejilla de puntos por provincia (scripts/generar_puntos_mapa.py), Galápagos ya reubicada."""
    ruta = RAIZ / "data/geo/puntos_provincias.json"
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    d["20"] = [[x + _CORRECCION_PUNTOS, y] for x, y in d.get("20", [])]
    return d


@st.cache_data
def anclas() -> dict[str, tuple[float, float]]:
    """Punto representativo de cada provincia para símbolos y rótulos: el punto de su rejilla más cercano al centro
    de la rejilla (cae siempre dentro de la provincia). NO es la ubicación de casos: los datos son provinciales."""
    out = {}
    for c, pts in puntos().items():
        if pts:
            mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            out[c] = tuple(min(pts, key=lambda p: (p[0] - mx) ** 2 + (p[1] - my) ** 2))
    return out


@st.cache_data
def manifiesto() -> dict | None:
    ruta = HISTORICO_PATH.parent / "manifiesto_provincia_semana.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


@st.cache_data
def metricas() -> tuple[dict | None, str]:
    archivos = sorted(METRICAS_DIR.glob("metricas*.json")) if METRICAS_DIR.exists() else []
    if not archivos:
        return None, ""
    return json.loads(archivos[-1].read_text(encoding="utf-8")), archivos[-1].name


@st.cache_data
def geojson() -> dict:
    """GeoJSON de provincias con Galápagos desplazada hacia el este para que entre en el encuadre."""
    gj = json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))
    gj = copy.deepcopy(gj)

    def mover(c):
        if isinstance(c[0], (int, float)):
            return [c[0] + DESPLAZAMIENTO_GALAPAGOS, c[1]]
        return [mover(x) for x in c]

    def area(anillo):  # área con signo (fórmula del trapecio): > 0 = antihorario
        return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]))

    def d3(poligono):
        """Plotly geo (d3-geo) espera el anillo exterior en sentido horario y los huecos antihorario;
        si llega al revés, d3 pinta 'todo el mundo menos la provincia'."""
        out = []
        for i, anillo in enumerate(poligono):
            horario = area(anillo) < 0
            out.append(anillo if horario == (i == 0) else anillo[::-1])
        return out

    for f in gj["features"]:
        g = f["geometry"]
        if f["properties"]["codigo"] == "20":
            g["coordinates"] = mover(g["coordinates"])
        if g["type"] == "Polygon":
            g["coordinates"] = d3(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            g["coordinates"] = [d3(p) for p in g["coordinates"]]
    return gj


def fechas_semana(h: pd.DataFrame | None, key: int) -> str:
    if h is not None:
        f = h.loc[h.semana_key == key, ["fecha_inicio", "fecha_fin"]].head(1)
        if len(f):
            a, b = f.iloc[0]
            return f"{a.day} {MESES[a.month - 1]} – {b.day} {MESES[b.month - 1]} {b.year}"
    return ""


def etiqueta_semana(key: int) -> str:
    return f"SE{key % 100:02d} · {key // 100}"


def num(x: float, dec: int = 1) -> str:
    """Formato es-EC: coma decimal, punto de miles."""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def horizonte(h: pd.DataFrame | None, key: int) -> str:
    """Semanas que cubre la predicción emitida en `key` (t+2 a t+4), con el calendario real (incluye SE53)."""
    if h is not None:
        claves = sorted(h.semana_key.unique())
        if key in claves:
            i = claves.index(key)
            if i + 4 < len(claves):
                a, b = claves[i + 2], claves[i + 4]
                return (f"SE{a % 100:02d} a SE{b % 100:02d} de {b // 100}" if a // 100 == b // 100
                        else f"SE{a % 100:02d} de {a // 100} a SE{b % 100:02d} de {b // 100}")
    return "las semanas t+2 a t+4"
