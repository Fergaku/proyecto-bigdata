import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
try:
    from download_leptospirosis import semana_desde_texto, semana_desde_url
except ModuleNotFoundError as e:  # requests/bs4 ausentes
    raise unittest.SkipTest(str(e))


class SemanaCandidata(unittest.TestCase):
    def test_texto(self):
        self.assertEqual(semana_desde_texto("Gaceta Zoonóticas SE – 20 – 2025"), 20)
        self.assertEqual(semana_desde_texto("Gacetas Enfermedades Zoonóticas SE-53-2020"), 53)
        self.assertEqual(semana_desde_texto("Gaceta Zoonóticas SE – 05- 2023"), 5)
        self.assertIsNone(semana_desde_texto("Click Aquí"))
        self.assertIsNone(semana_desde_texto("2023"))

    def test_url(self):
        casos = {
            "Eventos_Zoo_DNVE-SE-01-20_2025-1.pdf": 20,
            "Eventos_Zoo_DNVE-SE-01_2025.pdf": 1,
            "Eventos_Zoo_DNVE-SE-48_2026_v2025.3_v2026.1.pdf": 48,
            "GACETA-ZOONOTICAS-SEM-25.pdf": 25,
            "Leptospira-SE-24-1.pdf": 24,
            "Zoonoticas-SE_30.pdf": 30,
            "ZOONOTICAS-14_GACETA_2020.pdf": 14,
            "Eventos_zoo_DNVE_SE23.pdf": 23,
            "Gaceta-Leptospira-SE-101.pdf": None,  # ambiguo: se resuelve con el PDF
            "Eventos_Zoo_DNVE-SE-333_2026_v2025.3.pdf": None,
        }
        for nombre, esperado in casos.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(semana_desde_url(nombre), esperado)


if __name__ == "__main__":
    unittest.main()
