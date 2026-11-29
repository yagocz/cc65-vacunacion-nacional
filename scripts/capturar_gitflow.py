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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from terminal_png import ACENTO, RAIZ, TEXTO, TITULO, VERDE, renderizar  # noqa: E402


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
    (RAIZ / "docs" / "salida_gitflow.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    renderizar(
        ["$ git log --graph --all --date=short --format='%h %ad %d %s'", ""] + lineas,
        "23_gitflow.png",
        "Historial de versiones — ramas feature/*, develop y main",
        color_linea,
    )


if __name__ == "__main__":
    main()
