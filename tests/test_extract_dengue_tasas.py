import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))

import extract_dengue_tasas as t  # noqa: E402


class PruebasTasasDengue(unittest.TestCase):
    def test_numero_con_miles_y_coma(self):
        self.assertEqual(t.a_float("2.069,10"), 2069.10)
        self.assertEqual(t.a_float("7,4"), 7.4)

    def test_etiquetas_de_semana(self):
        self.assertEqual(t.etiqueta_se("SE-18"), (18, 18))
        self.assertEqual(t.etiqueta_se("SE1-17"), (1, 17))

    def test_semana_del_archivo_y_duplicados(self):
        r39 = {"Napo": {"tasa_acumulada": 540.48}}
        gacetas = [
            {"anio": 2026, "archivo": "2026_SE39.pdf", "semana": 39, "registros": r39},
            {"anio": 2026, "archivo": "2026_SE40.pdf", "semana": 39, "registros": dict(r39)},  # copia exacta
            {"anio": 2026, "archivo": "2026_SE45.pdf", "semana": 44, "registros": {"Napo": {"tasa_acumulada": 803.71}}},
        ]
        salida = t.asignar_semanas(gacetas)
        self.assertEqual([g["archivo"] for g in salida], ["2026_SE39.pdf", "2026_SE45.pdf"])
        self.assertEqual(salida[1]["semana"], 45)            # encabezado con errata: se usa el archivo
        self.assertEqual(salida[1]["semana_encabezado"], 44)  # se conserva para trazabilidad
        self.assertEqual(gacetas[1]["duplicado_de"], "2026_SE39.pdf")


if __name__ == "__main__":
    unittest.main()
