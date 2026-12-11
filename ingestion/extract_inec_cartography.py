"""Descarga, valida y normaliza la cartografía provincial oficial publicada por INEC.

La descarga original se conserva sin modificaciones. Las salidas normalizadas se
escriben en rutas nuevas y nunca reemplazan los artefactos geoBoundaries
existentes del proyecto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import requests
from matplotlib.patches import Polygon as PolygonPatch
from pyproj import Geod
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.validation import explain_validity

SERVICE_URL = "https://idgn.ecuadorencifras.gob.ec/server/rest/services/Hosted/DPA_2020/FeatureServer/0"
QUERY_URL = f"{SERVICE_URL}/query"
SOURCE_NAME = "INEC DPA_2020 / INEC_PRO_A"
SOURCE_VERSION = "DPA_2020 (nombre del servicio publicado por INEC)"
LICENSE_URL = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/Geografia_Estadistica/Micrositio_geoportal/assets/acuerdousopoliticasmgn.pdf"
RAW_DIR = Path("data/raw/cartography")
EXTRACTED_DIR = Path("data/extracted/cartography")
PROCESSED_DIR = Path("data/processed/cartography")
REPORT_DIR = Path("reports/cartography")
RAW_GEOJSON = RAW_DIR / "inec_dpa_2020_provincias_original.geojson"
RAW_METADATA = RAW_DIR / "inec_dpa_2020_capa_metadata.json"
CANONICAL_GEOJSON = EXTRACTED_DIR / "provincias_inec_dpa_2020_validado.geojson"
DIMENSION = PROCESSED_DIR / "dim_provincias_inec_dpa_2020.csv"
MANIFEST = EXTRACTED_DIR / "manifiesto_procedencia_inec_dpa_2020.json"
COMPARISON = REPORT_DIR / "comparacion_inec_vs_geoboundaries.csv"
VALIDATION = REPORT_DIR / "validacion_cartografia_inec_dpa_2020.md"
MAP = REPORT_DIR / "mapa_provincias_inec_dpa_2020.png"
GEOD = Geod(ellps="WGS84")
EXPECTED_CODES = {f"{number:02d}" for number in range(1, 25)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_if_missing(path: Path, url: str, params: dict[str, str], refresh: bool) -> None:
    if path.exists() and not refresh:
        return
    response = requests.get(url, params=params, timeout=300)
    response.raise_for_status()
    # El ArcGIS Server del INEC anuncia JSON como text/plain;charset=UTF-8.
    # Se valida el contenido, no solamente ese encabezado incorrectamente genérico.
    try:
        json.loads(response.content)
    except json.JSONDecodeError as error:
        raise ValueError(f"Respuesta JSON inválida desde INEC: {response.headers.get('content-type')}") from error
    path.write_bytes(response.content)


def ensure_source_files(refresh: bool) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    download_if_missing(RAW_METADATA, SERVICE_URL, {"f": "pjson"}, refresh)
    download_if_missing(
        RAW_GEOJSON,
        QUERY_URL,
        {
            "where": "1=1", "outFields": "*", "returnGeometry": "true",
            "outSR": "4326", "f": "geojson",
        },
        refresh,
    )


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def vertex_count(geometry: dict[str, Any]) -> int:
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    return sum(len(ring) for polygon in polygons for ring in polygon)


def geographic_metrics(geometry) -> tuple[float, float]:
    area_m2, perimeter_m = GEOD.geometry_area_perimeter(geometry)
    return abs(area_m2) / 1_000_000, perimeter_m / 1_000


def source_features(document: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if document.get("type") != "FeatureCollection":
        raise ValueError("El archivo original no es un FeatureCollection GeoJSON")
    accepted, excluded = [], []
    for feature in document.get("features", []):
        properties = feature.get("properties") or {}
        code = str(properties.get("provincia", "")).strip()
        if code in EXPECTED_CODES:
            accepted.append(feature)
        else:
            excluded.append({"fid": properties.get("fid"), "codigo_publicado": code, "nombre": properties.get("nom_pro")})
    return accepted, excluded


def validate_and_normalize(features: list[dict[str, Any]]) -> tuple[dict[str, Any], pd.DataFrame, list[str]]:
    rows: list[dict[str, Any]] = []
    canonical_features = []
    errors: list[str] = []
    seen: set[str] = set()
    for feature in features:
        properties = feature["properties"]
        code = str(properties["provincia"]).zfill(2)
        name = str(properties.get("nom_pro", "")).strip()
        geometry = shape(feature["geometry"])
        if code in seen:
            errors.append(f"Código DPA duplicado: {code}")
        seen.add(code)
        if not name:
            errors.append(f"Provincia sin nombre: {code}")
        if geometry.geom_type not in {"Polygon", "MultiPolygon"}:
            errors.append(f"Geometría no poligonal en {code}: {geometry.geom_type}")
        if geometry.is_empty:
            errors.append(f"Geometría vacía en {code}")
        if not geometry.is_valid:
            errors.append(f"Geometría inválida en {code}: {explain_validity(geometry)}")
        area_km2, perimeter_km = geographic_metrics(geometry)
        minx, miny, maxx, maxy = geometry.bounds
        if area_km2 <= 0:
            errors.append(f"Superficie no positiva en {code}")
        rows.append({
            "codigo_provincia": code,
            "provincia": name.title(),
            "nombre_publicado_inec": name,
            "tipo_geometria": geometry.geom_type,
            "superficie_geodesica_calculada_km2": round(area_km2, 3),
            "perimetro_geodesico_calculado_km": round(perimeter_km, 3),
            "vertices": vertex_count(feature["geometry"]),
            "bbox_min_lon": round(minx, 8), "bbox_min_lat": round(miny, 8),
            "bbox_max_lon": round(maxx, 8), "bbox_max_lat": round(maxy, 8),
            "geometria_valida": bool(geometry.is_valid),
            "crs": "EPSG:4326",
            "fuente_geometria": SOURCE_NAME,
            "version_fuente": SOURCE_VERSION,
            "metodo_superficie": "Área geodésica WGS84 calculada con pyproj; no es una cifra oficial publicada por INEC",
        })
        canonical_features.append({
            "type": "Feature",
            "properties": {"codigo_provincia": code, "provincia": name.title(), "nombre_publicado_inec": name, "fid_origen": properties.get("fid")},
            "geometry": mapping(geometry),
        })
    missing = EXPECTED_CODES - seen
    if missing:
        errors.append(f"Faltan códigos DPA esperados: {', '.join(sorted(missing))}")
    if len(features) != 24:
        errors.append(f"Se esperaban 24 provincias; se recibieron {len(features)}")
    return {"type": "FeatureCollection", "features": canonical_features}, pd.DataFrame(rows).sort_values("codigo_provincia"), errors


def geodesic_area(geometry) -> float:
    return abs(GEOD.geometry_area_perimeter(geometry)[0]) / 1_000_000


def compare_geoboundaries(canonical: dict[str, Any]) -> pd.DataFrame:
    previous_path = Path("data/processed/provincias.geojson")
    if not previous_path.exists():
        return pd.DataFrame(columns=["codigo_provincia", "estado_comparacion"])
    previous = read_json(previous_path)
    old_by_code = {str(feature["properties"].get("codigo_provincia", "")).zfill(2): shape(feature["geometry"]) for feature in previous.get("features", [])}
    rows = []
    for feature in canonical["features"]:
        code = feature["properties"]["codigo_provincia"]
        official = shape(feature["geometry"])
        old = old_by_code.get(code)
        if old is None:
            rows.append({"codigo_provincia": code, "provincia": feature["properties"]["provincia"], "estado_comparacion": "ausente_en_geoboundaries"})
            continue
        official_area = geodesic_area(official)
        old_area = geodesic_area(old)
        union = official.union(old)
        intersection = official.intersection(old)
        union_area = geodesic_area(union)
        intersection_area = geodesic_area(intersection)
        rows.append({
            "codigo_provincia": code, "provincia": feature["properties"]["provincia"], "estado_comparacion": "comparada",
            "superficie_inec_km2": round(official_area, 3), "superficie_geoboundaries_km2": round(old_area, 3),
            "diferencia_superficie_km2": round(official_area - old_area, 3),
            "diferencia_superficie_pct_sobre_inec": round((old_area - official_area) / official_area * 100, 3),
            "interseccion_km2": round(intersection_area, 3), "union_km2": round(union_area, 3),
            "jaccard_area": round(intersection_area / union_area, 6) if union_area else None,
        })
    return pd.DataFrame(rows).sort_values("codigo_provincia")


def draw_geometry(axis, geometry, color: str = "#1f77b4") -> None:
    polygons = list(geometry.geoms) if isinstance(geometry, MultiPolygon) else [geometry]
    for polygon in polygons:
        axis.add_patch(PolygonPatch(list(polygon.exterior.coords), closed=True, facecolor=color, edgecolor="white", linewidth=0.35, alpha=0.88))
        for interior in polygon.interiors:
            axis.add_patch(PolygonPatch(list(interior.coords), closed=True, facecolor="white", edgecolor="white", linewidth=0.2))


def create_map(canonical: dict[str, Any]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    # Galápagos está alejado del territorio continental; se usa un recuadro
    # separado para mantener un mapa legible sin alterar ninguna geometría.
    figure, axis = plt.subplots(figsize=(11, 8))
    inset = figure.add_axes((0.09, 0.11, 0.25, 0.25))
    galapagos = None
    for feature in canonical["features"]:
        geometry = shape(feature["geometry"])
        target = inset if feature["properties"]["codigo_provincia"] == "20" else axis
        if target is inset:
            galapagos = geometry
        draw_geometry(target, geometry)
        point = geometry.representative_point()
        target.text(point.x, point.y, feature["properties"]["codigo_provincia"], ha="center", va="center", fontsize=6, color="#14213d")
    axis.set_aspect("equal")
    axis.set_xlim(-82, -74.5)
    axis.set_ylim(-5.6, 2.1)
    axis.set_title("Provincias del Ecuador — INEC DPA_2020", fontweight="bold")
    axis.set_xlabel("Longitud (EPSG:4326)")
    axis.set_ylabel("Latitud (EPSG:4326)")
    axis.grid(alpha=0.18)
    inset.set_aspect("equal")
    if galapagos is not None:
        minx, miny, maxx, maxy = galapagos.bounds
        padding_x, padding_y = (maxx - minx) * 0.08, (maxy - miny) * 0.08
        inset.set_xlim(minx - padding_x, maxx + padding_x)
        inset.set_ylim(miny - padding_y, maxy + padding_y)
    inset.set_title("Galápagos (20)", fontsize=8)
    inset.set_xlabel("Long.", fontsize=7)
    inset.set_ylabel("Lat.", fontsize=7)
    inset.tick_params(labelsize=6)
    inset.grid(alpha=0.18)
    figure.text(0.5, 0.02, "Códigos DPA oficiales publicados por INEC. Superficies no representadas a escala equivalente.", ha="center", fontsize=8)
    figure.subplots_adjust(left=0.08, right=0.96, top=0.92, bottom=0.1)
    figure.savefig(MAP, dpi=180)
    plt.close(figure)


def write_report(metadata: dict[str, Any], excluded: list[dict[str, Any]], dimensions: pd.DataFrame, errors: list[str], comparison: pd.DataFrame) -> None:
    validation_status = "APROBADA" if not errors else "RECHAZADA"
    compared = comparison.loc[comparison.get("estado_comparacion", pd.Series(dtype=str)) == "comparada"]
    comparison_note = "Sin cartografía geoBoundaries local para comparar."
    if not compared.empty:
        comparison_note = f"{len(compared)} provincias comparadas; Jaccard de área mínimo={compared['jaccard_area'].min():.6f}, máximo={compared['jaccard_area'].max():.6f}."
    text = f"""# Validación de cartografía provincial INEC DPA_2020

## Resultado

- Estado: **{validation_status}**.
- Provincias aceptadas: {len(dimensions)}.
- Códigos DPA esperados y encontrados: 01–24.
- Geometrías válidas según GEOS/Shapely: {int(dimensions['geometria_valida'].sum())}/{len(dimensions)}.
- Geometrías fuente excluidas del producto provincial: `{json.dumps(excluded, ensure_ascii=False)}`.
- CRS de la descarga GeoJSON oficial: EPSG:4326. El servicio describe su capa nativa como EPSG:{metadata.get('extent', {}).get('spatialReference', {}).get('latestWkid', 'desconocido')}.

## Procedencia

- Institución: INEC.
- Servicio: `{SERVICE_URL}`.
- Capa: `{metadata.get('name')}`.
- Versión/referencia: {SOURCE_VERSION}. El campo `anio` de las entidades está vacío; no se infiere una fecha más precisa.
- Política de uso: [Políticas del Marco Geoestadístico Nacional]({LICENSE_URL}). La fuente no declara una licencia abierta tipo CC; debe citarse al INEC y respetar dichas políticas.

## Transformaciones

1. Se conserva la respuesta GeoJSON directa del FeatureServer en `data/raw/cartography/` sin alterarla.
2. Se seleccionan únicamente entidades cuyo atributo oficial `provincia` es un código DPA de dos dígitos 01–24.
3. No se simplifican ni editan coordenadas. El GeoJSON validado renombra atributos para el contrato del proyecto.
4. Se calculan superficie y perímetro geodésicos WGS84 únicamente como controles técnicos; no sustituyen una superficie oficial.

## Comparación con geoBoundaries

{comparison_note}

La comparación usa intersección/unión de áreas geodésicas; una diferencia no prueba por sí sola un error, pues las fuentes pueden tener fecha, escala o criterios de borde distintos.

## Errores

{chr(10).join('- ' + error for error in errors) if errors else '- Ninguno.'}
"""
    VALIDATION.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Vuelve a descargar los originales oficiales; puede reemplazar solo los archivos de esta actividad.")
    args = parser.parse_args()
    ensure_source_files(args.refresh)
    metadata, original = read_json(RAW_METADATA), read_json(RAW_GEOJSON)
    accepted, excluded = source_features(original)
    canonical, dimensions, errors = validate_and_normalize(accepted)
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    CANONICAL_GEOJSON.write_text(json.dumps(canonical, ensure_ascii=False), encoding="utf-8")
    dimensions.to_csv(DIMENSION, index=False)
    comparison = compare_geoboundaries(canonical)
    comparison.to_csv(COMPARISON, index=False)
    create_map(canonical)
    manifest = {
        "institucion": "Instituto Nacional de Estadística y Censos (INEC)", "fuente": SOURCE_NAME,
        "version_referencia": SOURCE_VERSION, "url_capa": SERVICE_URL, "url_consulta_original": QUERY_URL,
        "parametros_consulta": {"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": "4326", "f": "geojson"},
        "fecha_descarga_utc": datetime.now(UTC).isoformat(), "crs_descarga": "EPSG:4326",
        "crs_nativo_reportado_por_servicio": metadata.get("extent", {}).get("spatialReference", {}),
        "licencia_y_uso": "Políticas de uso y distribución del Marco Geoestadístico Nacional del INEC; no se declara licencia abierta en la capa.",
        "url_politica_uso": LICENSE_URL, "archivo_original": str(RAW_GEOJSON), "sha256_original": sha256(RAW_GEOJSON),
        "archivo_metadata_original": str(RAW_METADATA), "sha256_metadata": sha256(RAW_METADATA),
        "entidades_publicadas": len(original.get("features", [])), "provincias_aceptadas": len(dimensions), "entidades_excluidas": excluded,
        "salidas": [str(CANONICAL_GEOJSON), str(DIMENSION), str(COMPARISON), str(VALIDATION), str(MAP)],
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(metadata, excluded, dimensions, errors, comparison)
    if errors:
        raise SystemExit("Validación fallida; revise el reporte antes de usar la cartografía.")
    print(f"Cartografía validada: {len(dimensions)} provincias. Original: {RAW_GEOJSON}")


if __name__ == "__main__":
    main()
