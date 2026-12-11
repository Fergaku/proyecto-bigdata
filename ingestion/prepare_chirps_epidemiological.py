"""Valida CHIRPS INEC por semana epidemiológica y genera rezagos sin cruzar huecos."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

CALENDAR = Path("data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
DEFAULT_INPUT = Path("data/raw/chirps/chirps_inec_se_epi_2020_2026.csv")
DEFAULT_COVERAGE = Path("data/raw/chirps/chirps_inec_cobertura_epi_2020_2026.csv")
DEFAULT_OUTPUT = Path("data/processed/climate/lluvia_semanal_epidemiologica_provincia_chirps_inec.csv")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--coverage', type=Path, default=DEFAULT_COVERAGE)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rainfall = pd.read_csv(args.input, dtype={'codigo_provincia': 'string'})
    coverage = pd.read_csv(args.coverage)
    calendar = pd.read_csv(CALENDAR, parse_dates=['fecha_inicio', 'fecha_fin'])
    required = {'codigo_provincia','provincia','fecha_inicio','fecha_fin_exclusiva','dias_chirps_disponibles','lluvia_acumulada_mm'}
    if missing := required - set(rainfall.columns):
        raise ValueError(f'Faltan columnas CHIRPS: {sorted(missing)}')
    rainfall.codigo_provincia = rainfall.codigo_provincia.str.zfill(2)
    rainfall.fecha_inicio = pd.to_datetime(rainfall.fecha_inicio)
    rainfall.fecha_fin_exclusiva = pd.to_datetime(rainfall.fecha_fin_exclusiva)
    # Earth Engine puede usar patrones de fecha distintos en cruces de año.
    # La fecha domingo es la evidencia temporal; la clave se toma del calendario MSP.
    for column in ['anio_epi', 'semana_epi']:
        if column in rainfall.columns:
            rainfall = rainfall.rename(columns={column: f'{column}_exportado'})
        if column in coverage.columns:
            coverage = coverage.rename(columns={column: f'{column}_exportado'})
    coverage.fecha_inicio = pd.to_datetime(coverage.fecha_inicio)
    expected = calendar[['anio_epi','semana_epi','fecha_inicio','fecha_fin']].copy()
    rainfall = rainfall.merge(expected, on='fecha_inicio', validate='many_to_one')
    coverage = coverage.merge(expected[['anio_epi','semana_epi','fecha_inicio']], on='fecha_inicio', validate='one_to_one')
    if not rainfall.fecha_fin_exclusiva.eq(rainfall.fecha_fin + pd.Timedelta(days=1)).all():
        raise ValueError('Hay intervalos CHIRPS que no corresponden al calendario epidemiológico')
    if rainfall.duplicated(['codigo_provincia','anio_epi','semana_epi']).any():
        raise ValueError('Hay claves DPA × semana epidemiológica duplicadas después de alinear fechas al calendario MSP')
    if not rainfall.dias_chirps_disponibles.eq(7).all() or rainfall.lluvia_acumulada_mm.isna().any() or (rainfall.lluvia_acumulada_mm < 0).any():
        raise ValueError('Hay lluvia no válida o semanas sin siete días CHIRPS')
    complete = coverage.loc[coverage.estado.eq('completa'), ['anio_epi','semana_epi']].drop_duplicates()
    if not rainfall[['anio_epi','semana_epi']].merge(complete, how='left', indicator=True)['_merge'].eq('both').all():
        raise ValueError('La tabla contiene semanas no aprobadas por cobertura CHIRPS')
    rainfall = rainfall.sort_values(['codigo_provincia','fecha_inicio']).copy()
    for lag in range(1, 5):
        previous_date = rainfall.groupby('codigo_provincia').fecha_inicio.shift(lag)
        values = rainfall.groupby('codigo_provincia').lluvia_acumulada_mm.shift(lag)
        rainfall[f'lluvia_lag_{lag}_semana_mm'] = values.where((rainfall.fecha_inicio - previous_date).dt.days.eq(7 * lag)).round(3)
    rainfall.lluvia_acumulada_mm = rainfall.lluvia_acumulada_mm.round(3)
    rainfall['fuente_procesada'] = 'CHIRPS v2 diario agregado en polígono INEC por semana epidemiológica; rezagos no cruzan huecos'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rainfall.to_csv(args.output, index=False)
    print(f'CHIRPS epidemiológico validado: {len(rainfall)} filas; {rainfall.codigo_provincia.nunique()} provincias')


if __name__ == '__main__':
    main()
