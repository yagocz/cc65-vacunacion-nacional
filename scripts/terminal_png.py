"""
Renderiza líneas de texto como una captura de terminal en PNG con Pillow.

Misma paleta que generar_capturas.py, pero sin depender de matplotlib.
Lo usan capturar_gitflow.py y capturar_docker.py.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
CAPS = RAIZ / "docs" / "capturas"

FONDO = "#11161c"
TEXTO = "#d6deeb"
TITULO = "#7fdbca"
ACENTO = "#ffcb6b"
VERDE = "#a3e635"

FUENTES = [
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/Library/Fonts/Menlo.ttc",
]


def fuente(tam):
    for f in FUENTES:
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def renderizar(lineas, salida, titulo, color_linea=None, tam=26):
    """Guarda `lineas` como PNG en docs/capturas/<salida>.

    color_linea(linea) -> color opcional para resaltar líneas concretas.
    """
    color_linea = color_linea or (lambda l: TEXTO)
    f = fuente(tam)
    fb = fuente(tam + 2)
    alto_linea = int(tam * 1.35)
    ancho = int(max([f.getlength(l) for l in lineas] + [fb.getlength(titulo)])) + 80
    alto = alto_linea * (len(lineas) + 2) + 60

    img = Image.new("RGB", (ancho, alto), FONDO)
    d = ImageDraw.Draw(img)
    d.text((40, 30), titulo, fill=TITULO, font=fb)
    y = 30 + alto_linea * 2
    for l in lineas:
        d.text((40, y), l, fill=TITULO if l.startswith("$ ") else color_linea(l), font=f)
        y += alto_linea

    CAPS.mkdir(parents=True, exist_ok=True)
    img.save(CAPS / salida)
    print(f"[ok] capturas/{salida} ({len(lineas)} líneas)")
