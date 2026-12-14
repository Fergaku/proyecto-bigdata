"""Genera data/geo/ecuador_provincias.geojson (liviano) a partir de la cartografía validada del repo.

Entrada: data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson
         (INEC DPA_2020, 24 provincias, ~85 MB; procedencia en manifiesto_procedencia_inec_dpa_2020.json)
Salida:  dashboard/data/geo/ecuador_provincias.geojson con propiedades `codigo` y `nombre`.

La simplificación (Douglas-Peucker, preservando topología) solo sirve para dibujar: no se usa
para calcular áreas ni densidades (esas salen del archivo validado).

Uso, desde la raíz del repo:
    python dashboard/scripts/simplificar_geojson_inec.py [--tolerancia 0.005]
"""
import argparse
import json
from pathlib import Path

from shapely.geometry import mapping, shape

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson"
SALIDA = RAIZ / "dashboard/data/geo/ecuador_provincias.geojson"


def redondear(coords, nd):
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [redondear(c, nd) for c in coords]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default=str(ENTRADA))
    ap.add_argument("--salida", default=str(SALIDA))
    ap.add_argument("--tolerancia", type=float, default=0.005, help="grados (0,005 ≈ 550 m)")
    ap.add_argument("--decimales", type=int, default=4, help="4 decimales ≈ 11 m")
    args = ap.parse_args()

    origen = json.loads(Path(args.entrada).read_text(encoding="utf-8"))
    salida = []
    for f in origen["features"]:
        geom = shape(f["geometry"])
        simple = geom.simplify(args.tolerancia, preserve_topology=True)
        if not simple.is_valid:
            simple = simple.buffer(0)
        g = mapping(simple)
        g = {"type": g["type"], "coordinates": redondear(g["coordinates"], args.decimales)}
        p = f["properties"]
        salida.append({"type": "Feature", "properties": {"codigo": p["codigo_provincia"], "nombre": p["provincia"]},
                       "geometry": g})
        print(f'{p["codigo_provincia"]} {p["provincia"]:<32} área conservada {simple.area / geom.area:6.1%}')
    codigos = sorted(x["properties"]["codigo"] for x in salida)
    assert codigos == [f"{i:02d}" for i in range(1, 25)], codigos
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps({"type": "FeatureCollection", "features": salida},
                                            ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"OK: {len(salida)} provincias -> {args.salida} ({Path(args.salida).stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
