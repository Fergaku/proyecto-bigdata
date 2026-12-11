"""Construye y valida el calendario de semanas epidemiológicas del Ecuador.

El MSP define la semana epidemiológica de domingo a sábado. La numeración se
calcula aplicando la semana ISO al lunes equivalente (fecha + un día), lo que
conserva la regla internacional de la primera semana epidemiológica y evita
usar semanas ISO de lunes a domingo como si fueran intervalos epidemiológicos.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

OUTPUT = Path("data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
MANIFEST = Path("data/extracted/calendar/manifiesto_calendario_epidemiologico_2020_2026.json")
REPORT = Path("reports/calendar/validacion_calendario_epidemiologico_2020_2026.md")
MSP_DEFINITION_URL = "https://www.salud.gob.ec/wp-content/uploads/2021/06/INFOGRAFIA-NACIONALCOVID19-COE-NACIONAL-08h00-15062021.pdf"
MSP_ANCHOR_URL = "https://www.salud.gob.ec/boletin-epidemiologico-no-10-de-la-situacion-de-dengue-en-el-ecuador-2013/"


def epidemiological_key(sunday: date) -> tuple[int, int]:
    """Retorna año y semana epidemiológicos para una fecha de inicio domingo."""
    if sunday.weekday() != 6:
        raise ValueError("La fecha de inicio epidemiológica debe ser domingo")
    equivalent_monday = sunday + timedelta(days=1)
    iso = equivalent_monday.isocalendar()
    return int(iso.year), int(iso.week)


def weeks_for_years(start_year: int, end_year: int) -> list[dict[str, object]]:
    if end_year < start_year:
        raise ValueError("El año final debe ser mayor o igual al inicial")
    cursor = date(start_year, 1, 1)
    cursor -= timedelta(days=(cursor.weekday() + 1) % 7)  # domingo de esa semana
    rows: list[dict[str, object]] = []
    while True:
        year, week = epidemiological_key(cursor)
        if year > end_year:
            break
        if year >= start_year:
            end = cursor + timedelta(days=6)
            rows.append({
                "anio_epi": year,
                "semana_epi": week,
                "fecha_inicio": cursor.isoformat(),
                "fecha_fin": end.isoformat(),
                "dias": 7,
                "convencion": "MSP Ecuador: domingo a sábado; numeración epidemiológica internacional",
                "fuente_definicion": MSP_DEFINITION_URL,
            })
        cursor += timedelta(days=7)
    return rows


def validate(rows: list[dict[str, object]]) -> list[str]:
    errors: list[str] = []
    seen: set[tuple[int, int]] = set()
    previous_end: date | None = None
    for row in rows:
        key = (int(row["anio_epi"]), int(row["semana_epi"]))
        start = date.fromisoformat(str(row["fecha_inicio"]))
        end = date.fromisoformat(str(row["fecha_fin"]))
        if key in seen:
            errors.append(f"Clave duplicada: {key}")
        seen.add(key)
        if start.weekday() != 6 or end.weekday() != 5:
            errors.append(f"Intervalo no domingo-sábado: {key}")
        if (end - start).days != 6 or int(row["dias"]) != 7:
            errors.append(f"Duración distinta de siete días: {key}")
        if previous_end is not None and start != previous_end + timedelta(days=1):
            errors.append(f"Hueco o superposición antes de {key}")
        if epidemiological_key(start) != key:
            errors.append(f"Numeración inconsistente: {key}")
        previous_end = end
    # Ancla declarada por el MSP: dengue SE 10 de 2013 = 3–9 de marzo de 2013.
    if epidemiological_key(date(2013, 3, 3)) != (2013, 10):
        errors.append("Falló ancla MSP: 2013-03-03 debería ser SE 10 de 2013")
    return errors


def write_outputs(rows: list[dict[str, object]], errors: list[str], start_year: int, end_year: int) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with OUTPUT.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[int, int] = {}
    for row in rows:
        counts[int(row["anio_epi"])] = counts.get(int(row["anio_epi"]), 0) + 1
    manifest = {
        "descripcion": "Dimensión temporal generada a partir de la definición publicada por el MSP; no es un dataset epidemiológico.",
        "fuente_institucional": "Ministerio de Salud Pública del Ecuador",
        "fuente_definicion_url": MSP_DEFINITION_URL,
        "ancla_verificacion_url": MSP_ANCHOR_URL,
        "periodo": {"inicio": start_year, "fin": end_year},
        "regla": "Domingo a sábado; año y número obtenidos de la semana ISO del lunes equivalente (inicio + 1 día).",
        "ancla_verificacion": {"fecha_inicio": "2013-03-03", "anio_epi": 2013, "semana_epi": 10},
        "filas": len(rows), "semanas_por_anio": counts,
        "validacion": "aprobada" if not errors else "rechazada", "errores": errors,
        "generado_utc": datetime.now(UTC).isoformat(),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    table = "\n".join(f"| {year} | {count} |" for year, count in counts.items())
    report = f"""# Validación del calendario epidemiológico ecuatoriano

## Regla aplicada

El MSP define una semana epidemiológica de **domingo a sábado**. Para numerarla se usa el año y número ISO del lunes equivalente; esta es una transformación de etiqueta, no una equivalencia de intervalos ISO lunes-domingo.

## Resultado

- Período: {start_year}–{end_year}.
- Filas: {len(rows)}.
- Validación: **{'APROBADA' if not errors else 'RECHAZADA'}**.
- Ancla verificada: SE 10 de 2013 = 2013-03-03 a 2013-03-09, como publica el boletín de dengue MSP.

| Año epidemiológico | Semanas |
| --- | ---: |
{table}

## Alcance

Este calendario es la dimensión temporal canónica para nuevas extracciones. No corrige ni reagrupa los CSV existentes: CHIRPS y Open-Meteo actuales permanecen en semanas ISO hasta una actividad posterior, que deberá recalcularlos desde observaciones diarias.

## Fuente

- Definición MSP: {MSP_DEFINITION_URL}
- Ancla dengue MSP: {MSP_ANCHOR_URL}

## Errores

""" + ("\n".join(f"- {error}" for error in errors) if errors else "- Ninguno.\n")
    REPORT.write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2026)
    args = parser.parse_args()
    rows = weeks_for_years(args.start_year, args.end_year)
    errors = validate(rows)
    write_outputs(rows, errors, args.start_year, args.end_year)
    if errors:
        raise SystemExit("Calendario rechazado; revise el reporte de validación")
    print(f"Calendario epidemiológico validado: {len(rows)} semanas ({args.start_year}–{args.end_year})")


if __name__ == "__main__":
    main()
