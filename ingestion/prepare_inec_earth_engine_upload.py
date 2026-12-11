"""Genera un Shapefile ZIP INEC compatible con la carga de tablas de Earth Engine."""

from __future__ import annotations

import hashlib
import json
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from shapely.geometry import shape
import shapefile

GEOJSON = Path("data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson")
MANIFEST = Path("data/extracted/cartography/manifiesto_carga_earth_engine_inec_dpa_2020.json")
OUTPUT = Path("data/extracted/cartography/provincias_inec_dpa_2020_earth_engine.zip")
EXPECTED = {f"{value:02d}" for value in range(1, 25)}
WGS84_PRJ = 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4326"]]'


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def main() -> None:
    if not GEOJSON.exists():
        raise FileNotFoundError(f"Falta {GEOJSON}; ejecute extract_inec_cartography.py.")
    collection = json.loads(GEOJSON.read_text(encoding="utf-8"))
    features = collection.get("features", [])
    codes = {str(item["properties"].get("codigo_provincia", "")).zfill(2) for item in features}
    if len(features) != 24 or codes != EXPECTED:
        raise ValueError("El GeoJSON para Earth Engine debe contener exactamente los DPA 01–24")
    if any(not shape(item["geometry"]).is_valid for item in features):
        raise ValueError("Hay geometrías INEC inválidas; no cargar a Earth Engine")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary) / "provincias_inec_dpa_2020"
        with shapefile.Writer(str(base), shapeType=shapefile.POLYGON) as writer:
            # DBF admite diez caracteres de nombre: Earth Engine lo renombra luego.
            writer.field("codigo_dpa", "C", size=2)
            writer.field("provincia", "C", size=80)
            for item in features:
                writer.shape(item["geometry"])
                props = item["properties"]
                writer.record(str(props["codigo_provincia"]).zfill(2), props["provincia"])
        base.with_suffix(".prj").write_text(WGS84_PRJ, encoding="ascii")
        with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for suffix in (".shp", ".shx", ".dbf", ".prj"):
                archive.write(base.with_suffix(suffix), arcname=base.with_suffix(suffix).name)
    with zipfile.ZipFile(OUTPUT) as archive:
        expected = {f"provincias_inec_dpa_2020{suffix}" for suffix in (".shp", ".shx", ".dbf", ".prj")}
        if set(archive.namelist()) != expected:
            raise ValueError("El ZIP no contiene los cuatro componentes Shapefile requeridos")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({
        "institucion": "INEC", "producto": "DPA_2020", "archivo_origen": str(GEOJSON),
        "sha256_origen": digest(GEOJSON), "archivo_carga": str(OUTPUT), "sha256_carga": digest(OUTPUT),
        "crs": "EPSG:4326", "provincias": 24,
        "campos_shapefile": ["codigo_dpa", "provincia"],
        "accion_manual": "Subir este ZIP Shapefile como Table asset nuevo en Earth Engine; no sustituir el asset geoBoundaries existente.",
        "identificador_asset": "PENDIENTE_DE_COMPLETAR_TRAS_LA_CARGA_MANUAL",
        "generado_utc": datetime.now(UTC).isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Shapefile INEC listo para carga manual: {OUTPUT} (24 provincias)")


if __name__ == "__main__":
    main()
