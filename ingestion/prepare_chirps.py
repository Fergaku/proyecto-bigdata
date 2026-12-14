"""Valida una exportación de CHIRPS por provincia y genera rezagos 1–4."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

DEFAULT_INPUT = Path("data/raw/chirps/chirps_provincial_semanal_2020_2026.csv")
DEFAULT_OUTPUT = Path("data/processed/lluvia_semanal_provincia.csv")
KEY = ["codigo_provincia", "anio", "semana"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rainfall = pd.read_csv(args.input, dtype={"codigo_provincia": "string"})
    required = {"codigo_provincia", "provincia", "fecha_inicio", "fecha_fin_exclusiva", "lluvia_acumulada_mm"}
    missing = required - set(rainfall.columns)
    if missing:
        raise ValueError(f"Faltan columnas CHIRPS: {sorted(missing)}")
    rainfall["codigo_provincia"] = rainfall["codigo_provincia"].str.zfill(2)
    rainfall["fecha_inicio"] = pd.to_datetime(rainfall["fecha_inicio"], errors="raise")
    rainfall["fecha_fin_exclusiva"] = pd.to_datetime(rainfall["fecha_fin_exclusiva"], errors="raise")
    if not ((rainfall["fecha_fin_exclusiva"] - rainfall["fecha_inicio"]).dt.days == 7).all():
        raise ValueError("CHIRPS contiene intervalos que no duran siete días")
    # La fecha semanal es la fuente temporal autoritativa. Earth Engine puede
    # etiquetar el lunes del cambio de año con el año calendario; se recompone
    # la clave ISO para que no haya semanas duplicadas al unir con dengue.
    iso = rainfall["fecha_inicio"].dt.isocalendar()
    rainfall["anio"] = iso.year.astype(int)
    rainfall["semana"] = iso.week.astype(int)
    rainfall["lluvia_acumulada_mm"] = pd.to_numeric(rainfall["lluvia_acumulada_mm"], errors="raise")
    if rainfall[KEY].duplicated().any():
        raise ValueError("Hay claves provincia × año × semana duplicadas en CHIRPS")
    if rainfall["lluvia_acumulada_mm"].isna().any() or (rainfall["lluvia_acumulada_mm"] < 0).any():
        raise ValueError("CHIRPS contiene lluvia nula o negativa")
    rainfall = rainfall.sort_values(KEY).copy()
    for lag in range(1, 5):
        rainfall[f"lluvia_lag_{lag}_semana_mm"] = rainfall.groupby("codigo_provincia")["lluvia_acumulada_mm"].shift(lag).round(3)
    rainfall["lluvia_acumulada_mm"] = rainfall["lluvia_acumulada_mm"].round(3)
    rainfall["fecha_inicio"] = rainfall["fecha_inicio"].dt.date.astype(str)
    rainfall["fecha_fin_exclusiva"] = rainfall["fecha_fin_exclusiva"].dt.date.astype(str)
    rainfall = rainfall.drop(columns=[column for column in ["system:index", ".geo"] if column in rainfall.columns])
    rainfall["fuente_procesada"] = "CHIRPS v2 diario agregado en Google Earth Engine; rezagos calculados localmente"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rainfall.to_csv(args.output, index=False)
    print(f"Lluvia semanal: {args.output} ({len(rainfall)} filas; {rainfall.codigo_provincia.nunique()} provincias)")


if __name__ == "__main__":
    main()
