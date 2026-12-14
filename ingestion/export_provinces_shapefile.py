"""Convierte la geometría provincial GeoJSON en un Shapefile ZIP para Earth Engine."""

from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path

import shapefile

INPUT = Path("data/processed/provincias.geojson")
OUTPUT = Path("data/processed/provincias_earth_engine.zip")
WGS84_PRJ = 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AXIS["Longitude",EAST],AXIS["Latitude",NORTH],AUTHORITY["EPSG","4326"]]'


def main() -> None:
    document = json.loads(INPUT.read_text(encoding="utf-8"))
    features = document["features"]
    if len(features) != 24:
        raise ValueError(f"Se esperaban 24 provincias, se recibieron {len(features)}")
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary) / "provincias"
        with shapefile.Writer(str(base), shapeType=shapefile.POLYGON) as writer:
            writer.field("codigo_dpa", "C", size=2)
            writer.field("provincia", "C", size=80)
            for feature in features:
                props = feature["properties"]
                writer.shape(feature["geometry"])
                writer.record(props["codigo_provincia"], props["provincia"])
        base.with_suffix(".prj").write_text(WGS84_PRJ, encoding="ascii")
        with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for suffix in (".shp", ".shx", ".dbf", ".prj"):
                archive.write(base.with_suffix(suffix), arcname=f"provincias{suffix}")
    with zipfile.ZipFile(OUTPUT) as archive:
        expected = {"provincias.shp", "provincias.shx", "provincias.dbf", "provincias.prj"}
        if set(archive.namelist()) != expected:
            raise ValueError("El ZIP no contiene los componentes Shapefile esperados")
    print(f"Shapefile Earth Engine: {OUTPUT} ({len(features)} provincias)")


if __name__ == "__main__":
    main()
