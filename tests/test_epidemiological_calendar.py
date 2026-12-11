"""Pruebas del calendario epidemiológico (ejecutar: python -m unittest discover -s tests)."""

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))

from build_epidemiological_calendar import epidemiological_key, validate, weeks_for_years  # noqa: E402


class EpidemiologicalKeyTest(unittest.TestCase):
    def test_anclas_msp_y_cdc(self):
        casos = {
            date(2013, 3, 3): (2013, 10),
            date(2019, 12, 29): (2020, 1),
            date(2020, 12, 27): (2020, 53),
            date(2025, 12, 28): (2025, 53),  # gaceta MSP 2025-SE53, corte 03/01/2026
            date(2026, 1, 4): (2026, 1),     # gaceta MSP 2026-SE01, corte 10/01/2026
            date(2026, 12, 27): (2026, 52),
        }
        for sunday, expected in casos.items():
            with self.subTest(sunday=sunday):
                self.assertEqual(epidemiological_key(sunday), expected)

    def test_rechaza_fechas_que_no_son_domingo(self):
        with self.assertRaises(ValueError):
            epidemiological_key(date(2026, 1, 5))


class CalendarTest(unittest.TestCase):
    def setUp(self):
        self.rows = weeks_for_years(2020, 2026)

    def test_valida_sin_errores(self):
        self.assertEqual(validate(self.rows), [])

    def test_semanas_por_anio(self):
        counts = {}
        for row in self.rows:
            counts[row["anio_epi"]] = counts.get(row["anio_epi"], 0) + 1
        self.assertEqual(counts, {2020: 53, 2021: 52, 2022: 52, 2023: 52, 2024: 52, 2025: 53, 2026: 52})

    def test_continuidad_domingo_a_sabado(self):
        for previous, current in zip(self.rows, self.rows[1:]):
            self.assertEqual(date.fromisoformat(current["fecha_inicio"]),
                             date.fromisoformat(previous["fecha_fin"]) + timedelta(days=1))


if __name__ == "__main__":
    unittest.main()
