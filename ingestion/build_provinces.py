"""Construye la dimensión provincial reproducible para el proyecto.

Descarga límites ADM1 de geoBoundaries, calcula área y centroide aproximados
desde la geometría WGS84 y los une con población del Censo 2022 de INEC.
No reemplaza una capa oficial de CONALI/IGM: la fuente y el método quedan
explícitos en las columnas de salida.
"""

from __future__ import annotations

import argparse
import json
import math
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

API_URL = "https://www.geoboundaries.org/api/current/gbOpen/ECU/ADM1/"
OUTPUT = Path("data/processed/dim_provincias.csv")
GEOMETRY_OUTPUT = Path("data/processed/provincias.geojson")

# INEC, Censo de Población y Vivienda 2022. Pichincha suma DMQ y resto.
POBLACION_2022 = {
    "azuay": 801_609, "bolivar": 199_078, "canar": 227_578, "carchi": 172_828,
    "cotopaxi": 470_210, "chimborazo": 471_933, "el oro": 714_592,
    "esmeraldas": 553_900, "guayas": 4_391_923, "imbabura": 469_879,
    "loja": 485_421, "los rios": 898_652, "manabi": 1_592_840,
    "morona santiago": 192_508, "napo": 131_675, "pastaza": 111_915,
    "pichincha": 3_089_473, "tungurahua": 563_532, "zamora chinchipe": 110_973,
    "galapagos": 28_583, "sucumbios": 199_014, "orellana": 182_166,
    "santo domingo de los tsachilas": 492_969, "santa elena": 385_735,
}

# Código DPA de dos dígitos, clave de unión con las gacetas del MSP.
DPA = {
    "azuay": "01", "bolivar": "02", "canar": "03", "carchi": "04", "cotopaxi": "05",
    "chimborazo": "06", "el oro": "07", "esmeraldas": "08", "guayas": "09", "imbabura": "10",
    "loja": "11", "los rios": "12", "manabi": "13", "morona santiago": "14", "napo": "15",
    "pastaza": "16", "pichincha": "17", "tungurahua": "18", "zamora chinchipe": "19",
    "galapagos": "20", "sucumbios": "21", "orellana": "22", "santo domingo de los tsachilas": "23",
    "santa elena": "24",
}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return " ".join(value.replace("-", " ").split())


def ring_area_centroid(ring: list[list[float]]) -> tuple[float, float, float]:
    """Área firmada y centroide planar para un anillo longitud/latitud."""
    area2 = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        cross = x1 * y2 - x2 * y1
        area2 += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(area2) < 1e-14:
        return 0.0, ring[0][0], ring[0][1]
    return area2 / 2, cx / (3 * area2), cy / (3 * area2)


def geometry_stats(geometry: dict) -> tuple[float, float, float]:
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    area_sum = lon_sum = lat_sum = 0.0
    for polygon in polygons:
        for index, ring in enumerate(polygon):
            area, lon, lat = ring_area_centroid(ring)
            weight = abs(area) if index == 0 else -abs(area)
            area_sum += weight
            lon_sum += lon * weight
            lat_sum += lat * weight
    if area_sum <= 0:
        raise ValueError("Geometría provincial sin área positiva")
    # Conversión equirectangular: suficiente para una dimensión de unión y trazable.
    km_per_degree = 111.32
    area_km2 = area_sum * km_per_degree**2 * math.cos(math.radians(lat_sum / area_sum))
    return abs(area_km2), lon_sum / area_sum, lat_sum / area_sum


def download_boundaries(session: requests.Session) -> tuple[dict, dict]:
    metadata = session.get(API_URL, timeout=60)
    metadata.raise_for_status()
    detail = metadata.json()
    geojson = session.get(detail["gjDownloadURL"], timeout=120)
    geojson.raise_for_status()
    return detail, geojson.json()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline-geojson", type=Path, help="GeoJSON ADM1 previamente descargado")
    args = parser.parse_args()
    with requests.Session() as session:
        if args.offline_geojson:
            boundaries = json.loads(args.offline_geojson.read_text(encoding="utf-8"))
            metadata = {"boundarySource": "archivo local", "gjDownloadURL": str(args.offline_geojson)}
        else:
            metadata, boundaries = download_boundaries(session)

    rows = []
    for feature in boundaries["features"]:
        name = feature["properties"].get("shapeName") or feature["properties"].get("ADM1_NAME")
        key = normalize(name)
        if key not in DPA or key not in POBLACION_2022:
            raise ValueError(f"Provincia sin mapeo DPA o población: {name!r}")
        area, longitude, latitude = geometry_stats(feature["geometry"])
        feature["properties"] = {"codigo_provincia": DPA[key], "provincia": name}
        rows.append({
            "codigo_provincia": DPA[key], "provincia": name, "poblacion_2022": POBLACION_2022[key],
            "superficie_geometria_km2": round(area, 2), "densidad_hab_km2": round(POBLACION_2022[key] / area, 2),
            "latitud_centroide": round(latitude, 6), "longitud_centroide": round(longitude, 6),
            "fuente_poblacion": "INEC, Censo de Población y Vivienda 2022",
            "fuente_geometria": "geoBoundaries gbOpen ECU ADM1",
            "metodo_superficie": "cálculo equirectangular desde geometría WGS84; no cifra oficial INEC/CONALI",
            "url_geometria": metadata.get("gjDownloadURL", ""),
            "fecha_consulta_utc": datetime.now(UTC).isoformat(),
        })
    result = pd.DataFrame(rows).sort_values("codigo_provincia")
    if len(result) != 24 or result["codigo_provincia"].duplicated().any():
        raise ValueError("Se esperaban exactamente 24 provincias ecuatorianas únicas")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False)
    GEOMETRY_OUTPUT.write_text(json.dumps(boundaries, ensure_ascii=False), encoding="utf-8")
    print(f"Dimensión: {OUTPUT} ({len(result)} provincias); geometría: {GEOMETRY_OUTPUT}")


if __name__ == "__main__":
    main()
