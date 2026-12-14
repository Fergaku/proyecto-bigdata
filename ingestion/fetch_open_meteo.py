"""Descarga y agrega clima histórico Open-Meteo por provincia y semana ISO."""

from __future__ import annotations

import argparse
import time
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd
import requests

DIMENSION = Path("data/processed/dim_provincias.csv")
OUTPUT = Path("data/processed/clima_semanal_provincia.csv")
API_URL = "https://archive-api.open-meteo.com/v1/archive"
VARIABLES = "temperature_2m_mean,relative_humidity_2m_mean"


def fetch_daily(session: requests.Session, row: pd.Series, start: str, end: str) -> pd.DataFrame:
    params = {
        "latitude": row.latitud_centroide, "longitude": row.longitud_centroide,
        "start_date": start, "end_date": end, "daily": VARIABLES, "timezone": "America/Guayaquil",
    }
    for attempt in range(5):
        response = session.get(API_URL, params=params, timeout=120)
        if response.status_code != 429:
            response.raise_for_status()
            break
        retry_after = response.headers.get("Retry-After")
        delay = float(retry_after) if retry_after and retry_after.isdigit() else 10 * (attempt + 1)
        print(f"Open-Meteo limitó {row.provincia}; reintento {attempt + 1}/5 en {delay:.0f}s")
        time.sleep(delay)
    else:
        response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise RuntimeError(payload["reason"])
    daily = pd.DataFrame(payload["daily"])
    daily["fecha"] = pd.to_datetime(daily["time"])
    daily["codigo_provincia"] = row.codigo_provincia
    daily["provincia"] = row.provincia
    daily["latitud_centroide"] = row.latitud_centroide
    daily["longitud_centroide"] = row.longitud_centroide
    return daily.drop(columns="time")


def aggregate_weekly(daily: pd.DataFrame) -> pd.DataFrame:
    iso = daily["fecha"].dt.isocalendar()
    daily["anio"] = iso.year.astype(int)
    daily["semana"] = iso.week.astype(int)
    weekly = daily.groupby(["codigo_provincia", "provincia", "anio", "semana"], as_index=False).agg(
        temperatura_media_c=("temperature_2m_mean", "mean"),
        humedad_relativa_media_pct=("relative_humidity_2m_mean", "mean"),
        dias_observados=("fecha", "count"),
        latitud_centroide=("latitud_centroide", "first"),
        longitud_centroide=("longitud_centroide", "first"),
    )
    # No publicar semanas parciales como si fueran comparables a una semana epidemiológica.
    weekly = weekly.loc[weekly["dias_observados"] == 7].copy()
    weekly["temperatura_media_c"] = weekly["temperatura_media_c"].round(2)
    weekly["humedad_relativa_media_pct"] = weekly["humedad_relativa_media_pct"].round(2)
    weekly["fuente"] = "Open-Meteo Historical Weather API (ERA5/ERA5-Land)"
    weekly["fecha_consulta_utc"] = datetime.now(UTC).isoformat()
    return weekly.sort_values(["anio", "semana", "codigo_provincia"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="2020-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--limit", type=int, help="Limita provincias, útil para una prueba pequeña")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="CSV de salida (por defecto, dataset canónico)")
    parser.add_argument("--pause-seconds", type=float, default=2.0, help="Pausa entre provincias para respetar la API")
    args = parser.parse_args()
    if args.start > args.end:
        raise ValueError("--start debe ser anterior o igual a --end")
    provinces = pd.read_csv(DIMENSION, dtype={"codigo_provincia": "string"})
    provinces["codigo_provincia"] = provinces["codigo_provincia"].str.zfill(2)
    provinces = provinces.sort_values("codigo_provincia")
    if args.limit:
        provinces = provinces.head(args.limit)
    with requests.Session() as session:
        daily = []
        for index, row in enumerate(provinces.itertuples(index=False), start=1):
            daily.append(fetch_daily(session, row, args.start, args.end))
            if index < len(provinces):
                time.sleep(args.pause_seconds)
    weather = aggregate_weekly(pd.concat(daily, ignore_index=True))
    if weather.duplicated(["codigo_provincia", "anio", "semana"]).any():
        raise ValueError("Clave climática duplicada")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(args.output, index=False)
    print(f"Clima semanal: {args.output} ({len(weather)} filas, {len(provinces)} provincias)")


if __name__ == "__main__":
    main()
