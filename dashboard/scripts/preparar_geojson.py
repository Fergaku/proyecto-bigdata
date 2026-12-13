"""Convierte el shapefile de provincias (HDX / INEC) en data/geo/ecuador_provincias.geojson.

Uso (desde la carpeta dashboard/, con `pip install geopandas`):
    python scripts/preparar_geojson.py RUTA/ecu_admbnda_adm1_xxx.shp
    python scripts/preparar_geojson.py RUTA/archivo.shp --listar      # ver columnas
En HDX hay varios shapefiles (pais, provincias, cantones, parroquias): usa el de PROVINCIAS (24 filas).
"""
import argparse
import sys
from pathlib import Path

import geopandas as gpd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from provincias import NOMBRE_A_COD, PROVINCIAS, normalizar  # noqa: E402

COLS_COD = ["DPA_PROVIN", "ADM1_PCODE", "COD_PROV", "PROV_COD", "CODIGO", "COD_PROVIN"]
COLS_NOM = ["DPA_DESPRO", "ADM1_ES", "ADM1_EN", "PROVINCIA", "NOMBRE", "NAME_1", "NOM_PROV"]


def buscar(columnas, candidatas):
    mapa = {c.upper(): c for c in columnas}
    for cand in candidatas:
        if cand in mapa:
            return mapa[cand]
    return None


def codigo_dpa(valor):
    v = str(valor).strip().upper()
    v = v[2:] if v.startswith("EC") else v
    v = v.zfill(2) if v.isdigit() else v
    return v if v in PROVINCIAS else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("shapefile")
    ap.add_argument("--salida", default="data/geo/ecuador_provincias.geojson")
    ap.add_argument("--tolerancia", type=float, default=0.005, help="simplificacion en grados (~500 m)")
    ap.add_argument("--listar", action="store_true")
    args = ap.parse_args()

    gdf = gpd.read_file(args.shapefile)
    if args.listar:
        print(gdf.drop(columns="geometry").head(30).to_string())
        return
    col_cod, col_nom = buscar(gdf.columns, COLS_COD), buscar(gdf.columns, COLS_NOM)
    print(f"Filas: {len(gdf)} | columna de codigo: {col_cod} | columna de nombre: {col_nom}")

    codigos = []
    for _, fila in gdf.iterrows():
        cod = codigo_dpa(fila[col_cod]) if col_cod else None
        if cod is None and col_nom:
            cod = NOMBRE_A_COD.get(normalizar(fila[col_nom]))
        codigos.append(cod)
    gdf["codigo"] = codigos
    sin = gdf[gdf.codigo.isna()]
    if len(sin):
        print("No se pudo asignar codigo a", len(sin), "filas. Usa --listar y revisa las columnas.")
        sys.exit(1)

    gdf = gdf.to_crs(4326)
    gdf = gdf.dissolve(by="codigo", as_index=False)          # une poligonos del mismo codigo
    gdf["nombre"] = gdf.codigo.map(lambda c: PROVINCIAS[c][0])
    gdf["geometry"] = gdf.geometry.simplify(args.tolerancia, preserve_topology=True)
    faltan = sorted(set(PROVINCIAS) - set(gdf.codigo))
    if faltan:
        print("Aviso: faltan provincias:", faltan)
    salida = Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    gdf[["codigo", "nombre", "geometry"]].to_file(salida, driver="GeoJSON")
    print(f"OK: {len(gdf)} provincias -> {salida} ({salida.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
