"""
Genera la evidencia del historial de versiones (Git Flow) para el informe.

La rúbrica pide anexar el historial de versionamiento del código fuente y
evidenciar Git Flow. Este script ejecuta `git log --graph` sobre todas las
ramas, guarda la salida en docs/salida_gitflow.txt y la renderiza como
captura de terminal en docs/capturas/23_gitflow.png.

Requiere Pillow (pip install pillow).

Uso:
    python scripts/capturar_gitflow.py
"""
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
CAPS = DOCS / "capturas"

# Misma paleta que las demás capturas de terminal (generar_capturas.py).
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


def color_linea(linea):
    if "Merge" in linea:
        return VERDE
    if "develop" in linea or "feature/" in linea:
        return ACENTO
    if "main" in linea:
        return TITULO
    return TEXTO


def main():
    salida = subprocess.run(
        ["git", "log", "--graph", "--all", "--date=short",
         "--format=%h %ad %d %s", "-n", "45"],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    # Sin la referencia remota HEAD, que solo añade ruido a la captura.
    lineas = [l.replace("origin/HEAD -> ", "").rstrip()[:120] for l in salida.splitlines()]
    (DOCS / "salida_gitflow.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    tam = 26
    f = fuente(tam)
    fb = fuente(tam + 2)
    alto_linea = int(tam * 1.35)
    cab = ["$ git log --graph --all --date=short --format='%h %ad %d %s'", ""]
    todas = cab + lineas
    ancho = int(max(f.getlength(l) for l in todas)) + 80
    alto = alto_linea * (len(todas) + 2) + 60

    img = Image.new("RGB", (ancho, alto), FONDO)
    d = ImageDraw.Draw(img)
    d.text((40, 30), "Historial de versiones — ramas feature/*, develop y main", fill=TITULO, font=fb)
    y = 30 + alto_linea * 2
    for i, l in enumerate(todas):
        d.text((40, y), l, fill=TITULO if i == 0 else color_linea(l), font=f)
        y += alto_linea

    CAPS.mkdir(parents=True, exist_ok=True)
    img.save(CAPS / "23_gitflow.png")
    print(f"[ok] capturas/23_gitflow.png ({len(lineas)} líneas)")


if __name__ == "__main__":
    main()
