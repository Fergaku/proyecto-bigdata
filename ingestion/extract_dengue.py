
import pdfplumber
import pandas as pd
import re
from pathlib import Path

CARPETA_RAW = Path("data/raw/dengue")
CARPETA_SALIDA = Path("data/extracted")

NOMBRES_PROVINCIAS = {
    "MANABI": "Manabí",
    "LOS RIOS": "Los Ríos",
    "MORONA SANTIA..": "Morona Santiago",
    "SUCUMBIOS": "Sucumbíos",
    "ZAMORA CHINCHI..": "Zamora Chinchipe",
    "BOLIVAR": "Bolívar",
    "GALAPAGOS": "Galápagos",
    "SANTO DOMINGO": "Santo Domingo de los Tsáchilas"
}


def normalizar_provincia(nombre):
    nombre = nombre.strip().upper()
    return NOMBRES_PROVINCIAS.get(
        nombre, nombre.title()
    )


def convertir_numero(texto):
    if not texto.strip():
        return 0

    return int(texto.replace(".", "").strip())


def extraer_gaceta(ruta):

    # Obtener año y semana desde el nombre del PDF
    coincidencia = re.fullmatch(
        r"(\d{4})_SE(\d{1,2})",
        ruta.stem
    )

    if not coincidencia:
        raise ValueError("Nombre de archivo no válido")

    anio, semana = map(int, coincidencia.groups())

    registros = []
    total_reportado = None
    encabezado_encontrado = False

    with pdfplumber.open(ruta) as pdf:

        pagina = pdf.pages[1]

        ancho = pagina.width
        alto = pagina.height

        # Recortar únicamente la región de la tabla
        region = pagina.crop((
            ancho * 0.05,
            alto * 0.42,
            ancho * 0.456,
            alto * 0.745
        ))

        palabras = region.extract_words()

        # Agrupar palabras que pertenecen a una misma fila
        filas = []

        for palabra in sorted(
            palabras, key=lambda p: p["top"]
        ):
            if not filas or abs(
                palabra["top"] - filas[-1][0]["top"]
            ) > alto * 0.0025:

                filas.append([palabra])

            else:
                filas[-1].append(palabra)

        for fila in filas:

            columnas = [[], [], [], []]

            # Clasificar palabras según su posición
            for palabra in sorted(
                fila, key=lambda p: p["x0"]
            ):
                x = (
                    palabra["x0"] + palabra["x1"]
                ) / (2 * ancho)

                if x < 0.145:
                    columna = 0
                elif x < 0.25:
                    columna = 1
                elif x < 0.352:
                    columna = 2
                else:
                    columna = 3

                columnas[columna].append(palabra["text"])

            nombre, anterior, actual, acumulado = [
                " ".join(columna)
                for columna in columnas
            ]

            # Detectar encabezado
            if nombre.upper() == "PROVINCIA":
                if re.sub(r"\s+", "", actual).upper() not in {
                    f"SE{semana}", f"SE{semana:02d}"
                }:
                    raise ValueError("Semana del encabezado incorrecta")

                encabezado_encontrado = True
                continue

            if not encabezado_encontrado:
                continue

            # Detectar total nacional
            if nombre.upper() == "TOTAL":
                total_reportado = convertir_numero(actual)
                break

            if not nombre:
                continue

            casos = convertir_numero(actual)
            casos_anteriores = convertir_numero(anterior)
            casos_acumulados = convertir_numero(acumulado)

            # Validación por provincia
            if casos_anteriores + casos != casos_acumulados:
                raise ValueError(
                    f"Totales incorrectos en {nombre}"
                )

            registros.append({
                "anio": anio,
                "semana": semana,
                "provincia": normalizar_provincia(nombre),
                "enfermedad": "dengue",
                "casos": casos,
                "fuente": ruta.name
            })

    df = pd.DataFrame(registros)

    # Validar resultados
    if not encabezado_encontrado or total_reportado is None:
        raise ValueError("Tabla incompleta o no encontrada")

    if len(df) != 24 or df["provincia"].nunique() != 24:
        raise ValueError("Se esperaban 24 provincias distintas")

    if df["casos"].sum() != total_reportado:
        raise ValueError("Los totales nacionales no coinciden")

    print(f"\nArchivo: {ruta.name}")
    print(f"Provincias: {len(df)}")
    print(f"Casos extraídos: {df['casos'].sum()}")
    print(f"Casos MSP: {total_reportado}")
    print("Validación exitosa")

    return df


def main():

    datasets = []
    errores = []

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

    # Recorrer todos los PDF descargados
    for ruta in sorted(CARPETA_RAW.glob("*.pdf")):

        try:
            df = extraer_gaceta(ruta)
            datasets.append(df)

        except Exception as error:
            errores.append({
                "archivo": ruta.name,
                "error": str(error)
            })

            print(f"ERROR en {ruta.name}: {error}")

    # Unir los datasets válidos
    if datasets:

        resultado = pd.concat(
            datasets,
            ignore_index=True
        )

        resultado.to_csv(
            CARPETA_SALIDA / "dengue_historico.csv",
            index=False
        )

        print(f"\nRegistros totales: {len(resultado)}")
        print("Dataset histórico generado.")

    # Registrar los documentos que no pudieron procesarse
    pd.DataFrame(
        errores,
        columns=["archivo", "error"]
    ).to_csv(
        CARPETA_SALIDA / "errores_dengue.csv",
        index=False
    )


if __name__ == "__main__":
    main()
