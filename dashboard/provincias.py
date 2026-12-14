"""Catalogo de las 24 provincias del Ecuador (codigo DPA del INEC).

Los centroides son aproximados y solo sirven para el mapa de respaldo
cuando no existe el GeoJSON de limites provinciales.
"""
import unicodedata

# codigo: (nombre, latitud, longitud, region)
PROVINCIAS = {
    "01": ("Azuay", -2.95, -79.20, "sierra"),
    "02": ("Bolívar", -1.75, -79.05, "sierra"),
    "03": ("Cañar", -2.55, -79.10, "sierra"),
    "04": ("Carchi", 0.80, -77.95, "sierra"),
    "05": ("Cotopaxi", -0.75, -78.70, "sierra"),
    "06": ("Chimborazo", -1.75, -78.75, "sierra"),
    "07": ("El Oro", -3.30, -79.70, "costa"),
    "08": ("Esmeraldas", 0.85, -79.40, "costa"),
    "09": ("Guayas", -2.20, -79.90, "costa"),
    "10": ("Imbabura", 0.40, -78.20, "sierra"),
    "11": ("Loja", -4.10, -79.60, "sierra"),
    "12": ("Los Ríos", -1.35, -79.50, "costa"),
    "13": ("Manabí", -1.00, -80.20, "costa"),
    "14": ("Morona Santiago", -2.50, -78.00, "amazonia"),
    "15": ("Napo", -0.90, -77.80, "amazonia"),
    "16": ("Pastaza", -1.70, -77.80, "amazonia"),
    "17": ("Pichincha", -0.20, -78.60, "sierra"),
    "18": ("Tungurahua", -1.25, -78.55, "sierra"),
    "19": ("Zamora Chinchipe", -4.00, -78.70, "amazonia"),
    "20": ("Galápagos", -0.65, -90.40, "insular"),
    "21": ("Sucumbíos", 0.10, -76.60, "amazonia"),
    "22": ("Orellana", -0.60, -76.90, "amazonia"),
    "23": ("Santo Domingo de los Tsáchilas", -0.30, -79.20, "costa"),
    "24": ("Santa Elena", -2.30, -80.50, "costa"),
}


def normalizar(texto):
    """Mayusculas, sin tildes y sin espacios repetidos (para unir por nombre)."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(t.upper().split())


NOMBRE_A_COD = {normalizar(v[0]): k for k, v in PROVINCIAS.items()}
NOMBRE_A_COD.update({
    "SANTO DOMINGO": "23",
    "SANTO DOMINGO DE LOS TSACHILAS": "23",
    "ZAMORA": "19",
    "MORONA": "14",
})
