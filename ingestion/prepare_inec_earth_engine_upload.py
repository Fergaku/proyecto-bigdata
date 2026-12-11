"""Valida y documenta el GeoJSON INEC que se cargará manualmente a Earth Engine."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from shapely.geometry import shape

GEOJSON = Path("data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson")
MANIFEST = Path("data/extracted/cartography/manifiesto_carga_earth_engine_inec_dpa_2020.json")
EXPECTED = {f"{value:02d}" for value in range(1, 25)}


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
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps({
        "institucion": "INEC", "producto": "DPA_2020", "archivo_carga": str(GEOJSON),
        "sha256": digest(GEOJSON), "crs": "EPSG:4326", "provincias": 24,
        "campos_requeridos": ["codigo_provincia", "provincia"],
        "accion_manual": "Subir este GeoJSON como Table asset nuevo en Earth Engine; no sustituir el asset geoBoundaries existente.",
        "identificador_asset": "PENDIENTE_DE_COMPLETAR_TRAS_LA_CARGA_MANUAL",
        "generado_utc": datetime.now(UTC).isoformat(),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"GeoJSON INEC listo para carga manual: {GEOJSON} (24 provincias)")


if __name__ == "__main__":
    main()
