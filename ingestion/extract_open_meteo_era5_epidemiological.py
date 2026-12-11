"""Extrae temperatura y humedad ERA5 de Open-Meteo por provincia y semana epidemiológica.

La consulta es puntual: usa un punto representativo de cada polígono provincial
INEC. No reemplaza el extractor ni el CSV heredados basados en geoBoundaries e
ISO. Conserva las observaciones diarias directas bajo data/raw/ y solo publica
semanas epidemiológicas con siete días y ambas variables presentes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
from shapely.geometry import shape

API_URL = "https://archive-api.open-meteo.com/v1/archive"
MODEL = "era5"
TIMEZONE = "America/Guayaquil"
VARIABLES = "temperature_2m_mean,relative_humidity_2m_mean"
GEOJSON = Path("data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson")
CALENDAR = Path("data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
DEFAULT_OUTPUT = Path("data/processed/climate/clima_semanal_epidemiologica_provincia_open_meteo_era5.csv")
DEFAULT_COVERAGE = Path("data/extracted/climate/cobertura_open_meteo_era5_provincia_epi.csv")
DEFAULT_RAW = Path("data/raw/open_meteo/open_meteo_era5_diario_2020_2026.csv")
DEFAULT_MANIFEST = Path("data/extracted/climate/manifiesto_open_meteo_era5_provincia_epi.json")
DEFAULT_REPORT = Path("reports/climate/validacion_open_meteo_era5_provincia_epi.md")
EXPECTED_CODES = {f"{number:02d}" for number in range(1, 25)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def provinces() -> pd.DataFrame:
    if not GEOJSON.exists():
        raise FileNotFoundError(f"Falta {GEOJSON}. Ejecute primero extract_inec_cartography.py.")
    collection = json.loads(GEOJSON.read_text(encoding="utf-8"))
    rows: list[dict[str, object]] = []
    for feature in collection.get("features", []):
        properties = feature["properties"]
        code = str(properties["codigo_provincia"]).zfill(2)
        geometry = shape(feature["geometry"])
        if not geometry.is_valid:
            raise ValueError(f"Geometría INEC inválida para {code}")
        point = geometry.representative_point()
        rows.append({
            "codigo_provincia": code,
            "provincia": properties["provincia"],
            "latitud_solicitada": point.y,
            "longitud_solicitada": point.x,
        })
    result = pd.DataFrame(rows).sort_values("codigo_provincia")
    if set(result["codigo_provincia"]) != EXPECTED_CODES or result["codigo_provincia"].duplicated().any():
        raise ValueError("El GeoJSON INEC no contiene exactamente los DPA provinciales 01–24")
    return result


def calendar(start_year: int, end_year: int) -> pd.DataFrame:
    if not CALENDAR.exists():
        raise FileNotFoundError(f"Falta {CALENDAR}. Ejecute primero build_epidemiological_calendar.py.")
    result = pd.read_csv(CALENDAR, parse_dates=["fecha_inicio", "fecha_fin"])
    result = result.loc[result["anio_epi"].between(start_year, end_year)].copy()
    if result.empty:
        raise ValueError("El período solicitado no existe en el calendario epidemiológico")
    return result.sort_values(["anio_epi", "semana_epi"])


def fetch_daily(session: requests.Session, province: pd.Series, start: date, end: date) -> pd.DataFrame:
    params = {
        "latitude": province.latitud_solicitada,
        "longitude": province.longitud_solicitada,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": VARIABLES,
        "timezone": TIMEZONE,
        "models": MODEL,
        "cell_selection": "land",
    }
    for attempt in range(5):
        response = session.get(API_URL, params=params, timeout=120)
        if response.status_code != 429:
            response.raise_for_status()
            break
        delay = float(response.headers.get("Retry-After", 10 * (attempt + 1)))
        print(f"Open-Meteo limitó {province.provincia}; reintento {attempt + 1}/5 en {delay:.0f}s")
        time.sleep(delay)
    else:
        response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise RuntimeError(payload.get("reason", "Open-Meteo devolvió un error"))
    daily = pd.DataFrame(payload.get("daily", {}))
    required = {"time", "temperature_2m_mean", "relative_humidity_2m_mean"}
    if not required.issubset(daily.columns):
        raise ValueError(f"Respuesta incompleta de Open-Meteo para {province.provincia}: {sorted(daily.columns)}")
    daily = daily.rename(columns={"time": "fecha"})
    daily["fecha"] = pd.to_datetime(daily["fecha"])
    daily["codigo_provincia"] = province.codigo_provincia
    daily["provincia"] = province.provincia
    daily["latitud_solicitada"] = province.latitud_solicitada
    daily["longitud_solicitada"] = province.longitud_solicitada
    daily["latitud_celda_era5"] = payload.get("latitude")
    daily["longitud_celda_era5"] = payload.get("longitude")
    daily["elevacion_celda_m"] = payload.get("elevation")
    daily["modelo"] = MODEL
    daily["zona_horaria"] = payload.get("timezone")
    daily["url_api"] = response.url
    return daily


def aggregate(daily: pd.DataFrame, epi_calendar: pd.DataFrame, selected_codes: set[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    dates = []
    for row in epi_calendar.itertuples(index=False):
        for current in pd.date_range(row.fecha_inicio, row.fecha_fin, freq="D"):
            dates.append({"fecha": current, "anio_epi": row.anio_epi, "semana_epi": row.semana_epi})
    calendar_days = pd.DataFrame(dates)
    observed = daily.merge(calendar_days, on="fecha", how="inner", validate="many_to_one")
    aggregation = observed.groupby(["codigo_provincia", "provincia", "anio_epi", "semana_epi"], as_index=False).agg(
        temperatura_media_c=("temperature_2m_mean", "mean"),
        humedad_relativa_media_pct=("relative_humidity_2m_mean", "mean"),
        dias_observados=("fecha", "nunique"),
        dias_temperatura_no_nula=("temperature_2m_mean", lambda values: int(values.notna().sum())),
        dias_humedad_no_nula=("relative_humidity_2m_mean", lambda values: int(values.notna().sum())),
        latitud_solicitada=("latitud_solicitada", "first"),
        longitud_solicitada=("longitud_solicitada", "first"),
        latitud_celda_era5=("latitud_celda_era5", "first"),
        longitud_celda_era5=("longitud_celda_era5", "first"),
        elevacion_celda_m=("elevacion_celda_m", "first"),
        zona_horaria=("zona_horaria", "first"),
    )
    expected = epi_calendar[["anio_epi", "semana_epi"]].merge(
        pd.DataFrame({"codigo_provincia": sorted(selected_codes)}), how="cross"
    )
    coverage = expected.merge(
        aggregation[["codigo_provincia", "anio_epi", "semana_epi", "dias_observados", "dias_temperatura_no_nula", "dias_humedad_no_nula"]],
        on=["codigo_provincia", "anio_epi", "semana_epi"], how="left", validate="one_to_one",
    )
    coverage["estado"] = "completa"
    incomplete = (
        coverage["dias_observados"].fillna(0).ne(7)
        | coverage["dias_temperatura_no_nula"].fillna(0).ne(7)
        | coverage["dias_humedad_no_nula"].fillna(0).ne(7)
    )
    coverage.loc[incomplete, "estado"] = "incompleta_o_ausente"
    complete_keys = coverage.loc[coverage["estado"].eq("completa"), ["codigo_provincia", "anio_epi", "semana_epi"]]
    weekly = aggregation.merge(complete_keys, on=["codigo_provincia", "anio_epi", "semana_epi"], validate="one_to_one")
    weekly["temperatura_media_c"] = weekly["temperatura_media_c"].round(2)
    weekly["humedad_relativa_media_pct"] = weekly["humedad_relativa_media_pct"].round(2)
    weekly["modelo"] = MODEL
    weekly["fuente"] = "Open-Meteo Historical Weather API, ERA5"
    weekly["metodo_espacial"] = "consulta puntual en punto representativo de polígono INEC; no es promedio provincial"
    return weekly.sort_values(["anio_epi", "semana_epi", "codigo_provincia"]), coverage.sort_values(["anio_epi", "semana_epi", "codigo_provincia"])


def validate(weekly: pd.DataFrame, coverage: pd.DataFrame, selected_codes: set[str]) -> list[str]:
    errors: list[str] = []
    if weekly.duplicated(["codigo_provincia", "anio_epi", "semana_epi"]).any():
        errors.append("Hay claves provincia × semana epidemiológica duplicadas")
    if not set(weekly["codigo_provincia"]).issubset(selected_codes):
        errors.append("Hay códigos provinciales fuera de la cartografía INEC")
    if weekly[["temperatura_media_c", "humedad_relativa_media_pct"]].isna().any().any():
        errors.append("Hay variables climáticas nulas en semanas publicadas")
    if not weekly["dias_observados"].eq(7).all():
        errors.append("Hay semanas publicadas sin siete días observados")
    if not weekly["dias_temperatura_no_nula"].eq(7).all() or not weekly["dias_humedad_no_nula"].eq(7).all():
        errors.append("Hay semanas publicadas con valores diarios nulos")
    if not weekly["modelo"].eq(MODEL).all():
        errors.append("Hay semanas publicadas sin modelo ERA5 explícito")
    if coverage.duplicated(["codigo_provincia", "anio_epi", "semana_epi"]).any():
        errors.append("Hay cobertura provincial-semanal duplicada")
    return errors


def write_report(report: Path, weekly: pd.DataFrame, coverage: pd.DataFrame, errors: list[str], args: argparse.Namespace) -> None:
    status = "APROBADA" if not errors else "RECHAZADA"
    counts = coverage.groupby("estado").size().to_dict()
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        f"""# Validación de clima Open-Meteo ERA5 por semana epidemiológica

- Estado: **{status}**.
- Modelo solicitado explícitamente: `{MODEL}`.
- Provincias consultadas: {args.limit or 24}.
- Semanas completas publicadas: {len(weekly)}.
- Cobertura completa: {counts.get('completa', 0)}; incompleta o ausente: {counts.get('incompleta_o_ausente', 0)}; fuera de fecha de corte: {counts.get('fuera_fecha_corte', 0)}.
- Convención temporal: semana epidemiológica ecuatoriana domingo–sábado, unida desde `dim_calendario_epidemiologico_2020_2026.csv`.

## Alcance espacial

Cada consulta usa un punto representativo de la geometría provincial oficial INEC. Open-Meteo puede devolver una celda ERA5 distinta del punto solicitado; ambas coordenadas se conservan. El resultado no es un promedio areal de provincia.

## Fuente y limitaciones

- Endpoint: `{API_URL}`.
- Variables: `{VARIABLES}`.
- Zona horaria: `{TIMEZONE}`.
- Documentación: <https://open-meteo.com/en/docs/historical-weather-api>.
- ERA5 es un reanálisis. No sustituye mediciones de estación ni la lluvia CHIRPS del proyecto.

## Errores

{chr(10).join('- ' + error for error in errors) if errors else '- Ninguno.'}
""",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-epi-year", type=int, default=2020)
    parser.add_argument("--end-epi-year", type=int, default=2026)
    parser.add_argument("--as-of-date", type=date.fromisoformat, default=date.today() - timedelta(days=6), help="Fecha máxima disponible; ERA5 suele tener rezago.")
    parser.add_argument("--limit", type=int, help="Limita provincias para una prueba controlada.")
    parser.add_argument("--pause-seconds", type=float, default=1.0)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--coverage-output", type=Path, default=DEFAULT_COVERAGE)
    parser.add_argument("--raw-output", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--manifest-output", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--report-output", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--from-raw", type=Path, help="Reagrega un CSV diario ya descargado, sin consultar la API (p. ej., tras corregir el calendario).")
    args = parser.parse_args()
    if args.start_epi_year > args.end_epi_year:
        raise ValueError("--start-epi-year debe ser menor o igual que --end-epi-year")
    epi_calendar = calendar(args.start_epi_year, args.end_epi_year)
    eligible_calendar = epi_calendar.loc[epi_calendar["fecha_fin"].dt.date <= args.as_of_date].copy()
    if eligible_calendar.empty:
        raise ValueError("No hay semanas epidemiológicas completas antes de --as-of-date")
    province_frame = provinces()
    if args.limit:
        province_frame = province_frame.head(args.limit)
    start = eligible_calendar["fecha_inicio"].min().date()
    end = eligible_calendar["fecha_fin"].max().date()
    previous_manifest: dict[str, object] = {}
    if args.from_raw:
        daily = pd.read_csv(args.from_raw, dtype={"codigo_provincia": str}, parse_dates=["fecha"])
        daily = daily.loc[daily["codigo_provincia"].isin(set(province_frame["codigo_provincia"]))]
        if args.manifest_output.exists():
            previous_manifest = json.loads(args.manifest_output.read_text(encoding="utf-8"))
    else:
        with requests.Session() as session:
            daily_frames = []
            for index, province in enumerate(province_frame.itertuples(index=False), start=1):
                daily_frames.append(fetch_daily(session, province, start, end))
                if index < len(province_frame):
                    time.sleep(args.pause_seconds)
        daily = pd.concat(daily_frames, ignore_index=True)
    selected_codes = set(province_frame["codigo_provincia"])
    weekly, coverage = aggregate(daily, eligible_calendar, selected_codes)
    unavailable_calendar = epi_calendar.loc[epi_calendar["fecha_fin"].dt.date > args.as_of_date, ["anio_epi", "semana_epi"]]
    if not unavailable_calendar.empty:
        unavailable = unavailable_calendar.merge(
            pd.DataFrame({"codigo_provincia": sorted(selected_codes)}), how="cross"
        )
        unavailable["dias_observados"] = pd.NA
        unavailable["dias_temperatura_no_nula"] = pd.NA
        unavailable["dias_humedad_no_nula"] = pd.NA
        unavailable["estado"] = "fuera_fecha_corte"
        coverage = pd.concat([coverage, unavailable], ignore_index=True).sort_values(
            ["anio_epi", "semana_epi", "codigo_provincia"]
        )
    errors = validate(weekly, coverage, selected_codes)
    for destination in (args.output, args.coverage_output, args.raw_output, args.manifest_output, args.report_output):
        destination.parent.mkdir(parents=True, exist_ok=True)
    if not args.from_raw:
        daily.to_csv(args.raw_output, index=False)
    weekly.to_csv(args.output, index=False)
    coverage.to_csv(args.coverage_output, index=False)
    write_report(args.report_output, weekly, coverage, errors, args)
    manifest = {
        "fuente": "Open-Meteo Historical Weather API", "url_documentacion": "https://open-meteo.com/en/docs/historical-weather-api",
        "endpoint": API_URL, "modelo": MODEL, "variables_diarias": VARIABLES, "zona_horaria": TIMEZONE,
        "metodo_espacial": "punto representativo de geometría INEC; consulta puntual, no promedio provincial",
        "fecha_consulta_utc": previous_manifest.get("fecha_consulta_utc") if args.from_raw else datetime.now(UTC).isoformat(),
        "fecha_corte": args.as_of_date.isoformat(),
        "periodo_solicitado": [args.start_epi_year, args.end_epi_year],
        "periodo_consultado": previous_manifest.get("periodo_consultado") if args.from_raw else [start.isoformat(), end.isoformat()],
        "modo": "reagregacion_desde_crudo" if args.from_raw else "consulta_api",
        "reagregado_utc": datetime.now(UTC).isoformat() if args.from_raw else None,
        "entradas": [{"archivo": str(GEOJSON), "sha256": sha256(GEOJSON)}, {"archivo": str(CALENDAR), "sha256": sha256(CALENDAR)}],
        "salidas": [{"archivo": str(args.raw_output), "sha256": sha256(args.raw_output)}, {"archivo": str(args.output), "sha256": sha256(args.output)}, {"archivo": str(args.coverage_output), "sha256": sha256(args.coverage_output)}],
        "licencia_y_uso": "Consultar condiciones vigentes de Open-Meteo; la documentación expone modalidades de uso no comercial, comercial y autoalojado.",
        "validacion": "aprobada" if not errors else "rechazada", "errores": errors,
    }
    args.manifest_output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if errors:
        raise SystemExit("Extracción rechazada; revise el reporte")
    print(f"Open-Meteo ERA5 validado: {len(weekly)} semanas provinciales completas")


if __name__ == "__main__":
    main()
