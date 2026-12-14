"""Design tokens: ÚNICO lugar donde se definen colores, tipografía, espacios, radios y sombras.

v7 (14-dic-2026): vuelve la identidad de la v3 (decisión de Pau): fondo neutro cálido, barra lateral crema,
acentos lavanda, lluvia en verde salvia, IBM Plex Sans + Plex Mono. Antes, v6: paleta «celeste». Celeste claro para la interfaz, turquesa para la lluvia, lavanda para lo
predicho, barra lateral celeste pálido. La paleta de riesgo es semántica e independiente y no cambia.
"""

# ------------------------------------------------------------------ marca del producto (único lugar donde se nombra)
PRODUCTO = "Vigía"
ESLOGAN = "Alerta temprana de brotes"
TITULO_PESTANA = f"{PRODUCTO} · alerta temprana de dengue y leptospirosis"

# ------------------------------------------------------------------ base (v6: «celeste»)
# Fondo blanco azulado, superficies blancas, texto azul noche. El color de interfaz es un CELESTE claro: rellenos
# suaves (celeste 100–200) con texto celeste profundo para que el contraste siga siendo legible. La TURQUESA es la
# lluvia; la lavanda, lo que predice el modelo.
BG = "#FAF7F3"              # fondo de la aplicación (bajo un velo celeste)
SURFACE = "#FFFFFF"         # tarjetas y paneles
SURFACE_2 = "#F5F0EA"       # superficie hundida (barras de filtros, pistas, leyendas)
INK = "#1F1A2B"             # texto principal (16:1 sobre blanco)
INK_2 = "#4A4458"           # texto secundario (8,4:1)
INK_MUTED = "#6B6578"       # notas, ejes, etiquetas (5,1:1 sobre blanco)
LINE = "#EAE3DC"            # bordes de tarjeta y separadores
LINE_STRONG = "#D6CDC6"     # bordes de controles
CONTORNO = "#857C92"        # contorno de marcas vacías / sin dato (≥3,3:1 sobre todos los fondos pastel, WCAG 1.4.11)
FILL_HOVER = "rgba(31,26,43,.04)"
FILL_PRESS = "rgba(31,26,43,.08)"

# color de interfaz: celeste
CELESTE = "#8E7DBE"         # celeste vivo (logo, anillo de carga, detalles gráficos; no para texto)
PRIMARIO = "#5B4A9B"        # celeste profundo para texto e iconos (5,3:1 sobre blanco)
PRIMARIO_OSC = "#47397D"
PRIMARIO_BG = "#EFEBF7"     # celeste 50: pistas y chips
PRIMARIO_SUAVE = "#D9D1EE"  # celeste 200: bordes activos y hover
PRIMARIO_FILL = "#E6E0F3"   # celeste 100: relleno de botón principal
TURQUESA = "#5AA394"
TURQUESA_INK = "#2F6B61"
TURQUESA_BG = "#E7F1EE"
AMBAR_INK = "#A15C07"
AMBAR_BG = "#FDF0DC"
FOCO = PRIMARIO             # anillo de foco (teclado)

# barra lateral clara (celeste muy pálido)
SIDEBAR = "#F6EFE7"
SIDEBAR_2 = "#F2E9DF"
SIDEBAR_TXT = "#2A2436"
SIDEBAR_MUTED = "#6B6578"

# ------------------------------------------------------------------ marca (identidad y datos)
ROSE = "#D88C9A"
APRICOT = "#F2D0A9"
CREAM = "#F1E3D3"
SAGE = "#99C1B9"
LAVENDER = "#8E7DBE"
# variantes tonales para texto y marcas finas sobre blanco
ROSE_INK = "#A8566A"
APRICOT_INK = "#7A4A12"
APRICOT_BG = "#FBF1E4"
SAGE_INK = "#3C6A61"
LAVENDER_INK = "#5B4A9B"
LAVENDER_BG = "#F1EEF8"

# ------------------------------------------------------------------ riesgo (semántica independiente, validada)
RIESGO = {"bajo": "#3BAA8C", "medio": "#E39D50", "alto": "#A3305A", "sin dato": "#D8D8DE"}
RIESGO_INK = {"bajo": "#1E6B57", "medio": "#8F5A1A", "alto": "#A3305A", "sin dato": INK_MUTED}
RIESGO_FORMA = {"bajo": "●", "medio": "◆", "alto": "▲", "sin dato": "○"}
NIVELES = ["bajo", "medio", "alto"]

# ------------------------------------------------------------------ regiones (orden fijo de apilado validado)
REGION = {"costa": "#D0798A", "sierra": "#7B67C0", "insular": "#D9A04E", "amazonia": "#2E9C86"}
REGION_NOMBRE = {"costa": "Costa", "sierra": "Sierra", "amazonia": "Amazonía", "insular": "Insular"}
ORDEN_REGIONES = ["costa", "sierra", "insular", "amazonia"]

# ------------------------------------------------------------------ incidencia (secuencial, un tono)
SECUENCIAL = ["#F3F0F9", "#D9D1EE", "#B5A6DD", "#8E7DBE", "#66559F", "#3F3170"]

# ------------------------------------------------------------------ tipografía: UNA familia sans (Geist) en toda la app
FUENTE_UI = "'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif"
FUENTE_MONO = "'IBM Plex Mono', ui-monospace, 'SF Mono', Menlo, monospace"  # cifras pequeñas, ejes y etiquetas de datos
_GF = "https://fonts.googleapis.com/css2?family="
URL_UI = _GF + "IBM+Plex+Sans:wght@400;500;600;700&display=swap"
URL_MONO = _GF + "IBM+Plex+Mono:wght@400;500&display=swap"
TAM = {"caption": 12, "footnote": 13, "body": 14, "callout": 15, "headline": 17, "title3": 20, "title2": 22, "title1": 28,
       "cifra": 32}

# ------------------------------------------------------------------ espacio (escala de 4), radios, sombras
ESP = {"xxs": 4, "xs": 8, "sm": 12, "md": 16, "lg": 24, "xl": 32, "xxl": 48}
SEPARACION = 28             # entre bloques de primer nivel de una página
RADIO = {"control": 10, "tarjeta": 12, "pequeno": 8}
ALTO_CONTROL = 40
SOMBRA = "none"
SOMBRA_ELEVADA = "0 4px 16px rgba(0,0,0,.08)"
