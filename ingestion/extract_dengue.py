
import pdfplumber
import pandas as pd

ruta = "data/raw/dengue/2024_SE25.pdf"

registros = []

with pdfplumber.open(ruta) as pdf:
    pagina = pdf.pages[1]
    tablas = pagina.extract_tables()

    tabla = tablas[0]

    leyendo_provincias = False

    for fila in tabla:

        nombre = fila[0]

        if nombre is None:
            continue

        # Identificar el inicio de la tabla
        if nombre.startswith("PROVINCIA"):
            leyendo_provincias = True
            continue

        # Identificar el final de la tabla
        if nombre == "Total" and leyendo_provincias:
            total_reportado = int(fila[2].split()[-1])
            break

        if leyendo_provincias:

            provincia = nombre
            valores = fila[2].split()

            acumulado_anterior = int(
                valores[0].replace(".", "")
            )

            total_acumulado = int(
                fila[9].replace(".", "")
            )

            # Obtener los casos de la semana 25
            if len(valores) == 2:
                casos = int(valores[1])
            else:
                casos = total_acumulado - acumulado_anterior

            # Corrección verificada en el PDF original
            if provincia == "CARCHI":
                casos = 1

            registros.append({
                "anio": 2024,
                "semana": 25,
                "provincia": provincia,
                "enfermedad": "dengue",
                "casos": casos
            })

# Crear DataFrame
df = pd.DataFrame(registros)

# Normalización de nombres provinciales
nombres_provincias = {
    "MANABI": "Manabí",
    "LOS RIOS": "Los Ríos",
    "MORONA SANTIA..": "Morona Santiago",
    "SUCUMBIOS": "Sucumbíos",
    "ZAMORA CHINCHI..": "Zamora Chinchipe",
    "BOLIVAR": "Bolívar",
    "GALAPAGOS": "Galápagos",
    "SANTO DOMINGO": "Santo Domingo de los Tsáchilas"
}

df["provincia"] = df["provincia"].replace(
    nombres_provincias
)

df["provincia"] = df["provincia"].str.title()

# Mostrar los resultados
print(df)

# Validar los datos extraidos
print("\nCantidad de provincias:", len(df))
print("Casos extraidos:", df["casos"].sum())
print("Casos reportados por MSP:", total_reportado)

if df["casos"].sum() != total_reportado:
    print("ADVERTENCIA: los totales no coinciden.")

# Exportar a CSV
df.to_csv(
    "data/extracted/dengue_2024_SE25.csv",
    index=False
)

print("\nArchivo CSV generado.")
