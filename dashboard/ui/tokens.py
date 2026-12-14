"""Design tokens: ÚNICO lugar donde se definen colores, tipografía, espacios, radios y sombras.

v6 (13-dic-2026): paleta «celeste». Celeste claro para la interfaz, turquesa para la lluvia, lavanda para lo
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
BG = "#F4F9FC"              # fondo de la aplicación (bajo un velo celeste)
SURFACE = "#FFFFFF"         # tarjetas y paneles
SURFACE_2 = "#F5FAFD"       # superficie hundida (barras de filtros, pistas, leyendas)
INK = "#10222F"             # texto principal (16:1 sobre blanco)
INK_2 = "#3B5162"           # texto secundario (8,4:1)
INK_MUTED = "#5E7282"       # notas, ejes, etiquetas (5,1:1 sobre blanco)
LINE = "#E0EBF2"            # bordes de tarjeta y separadores
LINE_STRONG = "#C8D8E3"     # bordes de controles
FILL_HOVER = "rgba(16,34,47,.04)"
FILL_PRESS = "rgba(16,34,47,.08)"

# color de interfaz: celeste
CELESTE = "#4FB8E6"         # celeste vivo (logo, anillo de carga, detalles gráficos; no para texto)
PRIMARIO = "#0B72A2"        # celeste profundo para texto e iconos (5,3:1 sobre blanco)
PRIMARIO_OSC = "#095A80"
PRIMARIO_BG = "#E8F6FD"     # celeste 50: pistas y chips
PRIMARIO_SUAVE = "#BDE4F6"  # celeste 200: bordes activos y hover
PRIMARIO_FILL = "#D3EEFB"   # celeste 100: relleno de botón principal
TURQUESA = "#1AA6AF"
TURQUESA_INK = "#0A6E78"
TURQUESA_BG = "#E1F5F5"
AMBAR_INK = "#A15C07"
AMBAR_BG = "#FDF0DC"
FOCO = PRIMARIO             # anillo de foco (teclado)

# barra lateral clara (celeste muy pálido)
SIDEBAR = "#EEF8FD"
SIDEBAR_2 = "#E3F2FA"
SIDEBAR_TXT = "#17324A"
SIDEBAR_MUTED = "#587286"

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
SOMBRA = "0 1px 2px rgba(16,34,47,.04), 0 2px 8px rgba(11,114,162,.04)"
SOMBRA_ELEVADA = "0 4px 16px rgba(0,0,0,.08)"
