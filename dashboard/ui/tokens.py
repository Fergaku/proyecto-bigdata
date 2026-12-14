"""Design tokens: ÚNICO lugar donde se definen colores, tipografía, espacios, radios y sombras.

v5 (13-dic-2026): paleta «lluvia y trópico». Cobalto para la interfaz, turquesa para la lluvia, lavanda para lo
predicho, barra lateral azul marino. La paleta de riesgo es semántica e independiente y no cambia.
"""

# ------------------------------------------------------------------ marca del producto (único lugar donde se nombra)
PRODUCTO = "Vigía"
ESLOGAN = "Alerta temprana de brotes"
TITULO_PESTANA = f"{PRODUCTO} · alerta temprana de dengue y leptospirosis"

# ------------------------------------------------------------------ base (v5: «lluvia y trópico»)
# Fondo frío con un velo de color, superficies blancas, texto azul marino. El color de interfaz es el COBALTO
# (botones, controles, foco, navegación); la TURQUESA es la lluvia; la lavanda, lo que predice el modelo.
BG = "#F2F5FA"              # fondo de la aplicación (bajo un degradado suave cobalto/turquesa)
SURFACE = "#FFFFFF"         # tarjetas y paneles
SURFACE_2 = "#F6F8FC"       # superficie hundida (barras de filtros, pistas, leyendas)
INK = "#0F1B2D"             # texto principal (17:1 sobre blanco)
INK_2 = "#3A4658"           # texto secundario (9,6:1)
INK_MUTED = "#5F6B7E"       # notas, ejes, etiquetas (5,6:1 sobre blanco)
LINE = "#E2E7EF"            # bordes de tarjeta y separadores
LINE_STRONG = "#CBD3DF"     # bordes de controles
FILL_HOVER = "rgba(15,27,45,.04)"
FILL_PRESS = "rgba(15,27,45,.08)"

# color de interfaz
PRIMARIO = "#1F56C4"        # cobalto (6,3:1 sobre blanco)
PRIMARIO_OSC = "#163F94"
PRIMARIO_BG = "#EAF1FD"
PRIMARIO_SUAVE = "#C3D5F6"
TURQUESA = "#0E9AA7"
TURQUESA_INK = "#0A6E78"
TURQUESA_BG = "#E1F4F5"
AMBAR_INK = "#A15C07"
AMBAR_BG = "#FDF0DC"
FOCO = PRIMARIO             # anillo de foco (teclado)

# barra lateral oscura (azul marino)
SIDEBAR = "#0E2544"
SIDEBAR_2 = "#0A1B33"
SIDEBAR_TXT = "#E8EEF8"
SIDEBAR_MUTED = "#93A4BE"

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
FUENTE_UI = "'Geist', -apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', system-ui, sans-serif"
FUENTE_MONO = "'Geist Mono', ui-monospace, 'SF Mono', Menlo, monospace"  # solo rutas y nombres de archivo
_GF = "https://fonts.googleapis.com/css2?family="
URL_UI = _GF + "Geist:wght@400;500;600;700&display=swap"
URL_MONO = _GF + "Geist+Mono:wght@400;500&display=swap"
TAM = {"caption": 12, "footnote": 13, "body": 14, "callout": 15, "headline": 17, "title3": 20, "title2": 22, "title1": 28,
       "cifra": 32}

# ------------------------------------------------------------------ espacio (escala de 4), radios, sombras
ESP = {"xxs": 4, "xs": 8, "sm": 12, "md": 16, "lg": 24, "xl": 32, "xxl": 48}
SEPARACION = 28             # entre bloques de primer nivel de una página
RADIO = {"control": 10, "tarjeta": 16, "pequeno": 8}
ALTO_CONTROL = 40
SOMBRA = "0 1px 2px rgba(15,27,45,.05), 0 2px 6px rgba(15,27,45,.03)"
SOMBRA_ELEVADA = "0 4px 16px rgba(0,0,0,.08)"
