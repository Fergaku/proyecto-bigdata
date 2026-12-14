"""Genera la rejilla de puntos del mapa (estilo "mapa de puntos") a partir del GeoJSON de provincias.

Cada punto es un centro de celda de una rejilla regular que cae dentro de una provincia.
Galápagos se desplaza hacia el este para que entre en el encuadre (se indica en el mapa).
Salida: dashboard/data/geo/puntos_provincias.json  -> {"codigo": [[lon, lat], ...], ...}

Uso, desde la raíz del repo:  python dashboard/scripts/generar_puntos_mapa.py [--paso 0.11]
"""
import argparse
import json
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.geometry import shape

RAIZ = Path(__file__).resolve().parents[2]
GEO = RAIZ / "dashboard/data/geo/ecuador_provincias.geojson"
SALIDA = RAIZ / "dashboard/data/geo/puntos_provincias.json"
DESPLAZAMIENTO_GALAPAGOS = 8.6  # grados hacia el este (solo para dibujar)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paso", type=float, default=0.11, help="separación de la rejilla en grados")
    args = ap.parse_args()
    gj = json.loads(GEO.read_text(encoding="utf-8"))
    puntos = {}
    for f in gj["features"]:
        cod = f["properties"]["codigo"]
        g = shape(f["geometry"])
        paso = args.paso * 0.8 if cod == "20" else args.paso  # islas pequeñas: rejilla más fina
        x0, y0, x1, y1 = g.bounds
        xs, ys = np.meshgrid(np.arange(x0 - x0 % paso, x1, paso) + paso / 2, np.arange(y0 - y0 % paso, y1, paso) + paso / 2)
        xs, ys = xs.ravel(), ys.ravel()
        dentro = contains_xy(g, xs, ys)
        if not dentro.any():  # provincia más pequeña que una celda: su punto representativo
            p = g.representative_point()
            xs, ys, dentro = np.array([p.x]), np.array([p.y]), np.array([True])
        dx = DESPLAZAMIENTO_GALAPAGOS if cod == "20" else 0.0
        puntos[cod] = [[round(float(x) + dx, 3), round(float(y), 3)] for x, y in zip(xs[dentro], ys[dentro])]
        print(cod, f["properties"]["nombre"], len(puntos[cod]))
    SALIDA.write_text(json.dumps(puntos, separators=(",", ":")), encoding="utf-8")
    print("OK", sum(map(len, puntos.values())), "puntos ->", SALIDA)


if __name__ == "__main__":
    main()
