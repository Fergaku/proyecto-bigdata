"""Pruebas de las reglas de encabezado del extractor de leptospirosis.

Los encabezados vienen de gacetas reales del MSP (ver docstring del extractor)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
try:
    from extract_leptospirosis import clasificar_encabezado, construir_serie, semana_de_titulo
except ModuleNotFoundError as e:  # pdfplumber/pandas ausentes
    raise unittest.SkipTest(str(e))


def celdas(*etiquetas):
    return [{"x0": 100 + 50 * i, "x1": 130 + 50 * i, "texto": t} for i, t in enumerate(etiquetas)]


class Encabezados(unittest.TestCase):
    def test_anterior_semana_total(self):  # 2025 SE20
        semana, cols, nota = clasificar_encabezado(celdas("SE01-19", "SE20", "Total"), [], 2025, None)
        self.assertEqual(semana, 20)
        self.assertEqual(set(cols), {"anterior", "semanal", "acumulado"})
        self.assertEqual(nota, "")

    def test_etiqueta_anterior_erronea_2026(self):  # 2026 SE10: 'SE01-52 | SE10 | Total'
        semana, cols, nota = clasificar_encabezado(celdas("SE01-52", "SE10", "Total"), [], 2026, 10)
        self.assertEqual(semana, 10)
        self.assertIn("inconsistente", nota)

    def test_guion_bajo(self):  # 2026 SE40: 'SE_40'
        semana, _, _ = clasificar_encabezado(celdas("SE01-39", "SE_40", "Total"), [], 2026, 40)
        self.assertEqual(semana, 40)

    def test_solo_acumulado_2020(self):  # 'SE1aSE30'
        semana, cols, _ = clasificar_encabezado(celdas("SE1aSE30"), [], 2020, 30)
        self.assertEqual((semana, set(cols)), (30, {"acumulado"}))

    def test_rango_y_total_repetido(self):  # 2021 SE42: 'SE1a42 | Total' (mismos valores)
        semana, cols, _ = clasificar_encabezado(celdas("SE1a42", "Total"), [], 2021, 42)
        self.assertEqual((semana, set(cols)), (42, {"acumulado"}))

    def test_rango_hasta_n_menos_1(self):  # 2022 SE30: 'SE01-29 | Total', título SE30
        semana, cols, _ = clasificar_encabezado(celdas("SE01-29", "Total"), [], 2022, 30)
        self.assertEqual((semana, set(cols)), (30, {"anterior", "acumulado"}))

    def test_tabla_con_dos_anios(self):  # 2025 SE01: columnas de 2024 y 2025
        anios = [(2024, 150.0), (2025, 215.0)]
        cs = [{"x0": 110, "x1": 140, "texto": "SE02-52"}, {"x0": 165, "x1": 185, "texto": "SE01"},
              {"x0": 210, "x1": 230, "texto": "SE01"}, {"x0": 255, "x1": 285, "texto": "general"}]
        semana, cols, _ = clasificar_encabezado(cs, anios, 2025, 1)
        self.assertEqual((semana, set(cols)), (1, {"acumulado"}))

    def test_semana_de_titulo(self):
        self.assertEqual(semana_de_titulo("CasosdeLEPTOSPIROSIS,porprovinciaSE01a14,año2020"), 14)
        self.assertEqual(semana_de_titulo("Leptospirosis.Ecuador,SE30/2022"), 30)
        self.assertEqual(semana_de_titulo("porProvinciaSE402026"), 40)


class Serie(unittest.TestCase):
    def gaceta(self, semana, acumulados):
        return {"anio": 2026, "semana": semana, "pagina": 1, "era": "A270-A279", "tiene_semanal": False,
                "registros": {p: {"acumulado": v} for p, v in acumulados.items()},
                "total": {"acumulado": sum(acumulados.values())}, "archivo": f"SE{semana}.pdf", "url": ""}

    def test_diferencias_y_anomalia(self):
        g = [self.gaceta(1, {"Guayas": 2}), self.gaceta(2, {"Guayas": 5}),
             self.gaceta(3, {"Guayas": 1}),  # Total baja y luego se recupera: anómala
             self.gaceta(5, {"Guayas": 9})]
        s = construir_serie(g)
        gy = s[s.provincia == "Guayas"].set_index("semana")
        self.assertEqual(gy.loc[1, "casos"], 2)
        self.assertEqual(gy.loc[2, "casos"], 3)
        self.assertEqual(gy.loc[3, "metodo"], "gaceta_anomala_excluida")
        self.assertEqual((gy.loc[5, "casos"], gy.loc[5, "semanas_cubiertas"]), (4, 3))
        self.assertEqual(gy.loc[5, "metodo"], "diferencia_multisemana")
        # Provincia ausente de una tabla validada = 0
        self.assertEqual(s[(s.provincia == "Manabí") & (s.semana == 2)]["casos"].iloc[0], 0)


if __name__ == "__main__":
    unittest.main()
