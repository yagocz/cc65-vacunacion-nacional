# -*- coding: utf-8 -*-
"""
Captura las pantallas de la interfaz SPA para el informe del TB2.

Recorre la aplicación como lo haría un usuario: inicia sesión, genera una
predicción, revisa el panel de métricas y el de impacto social. Las
imágenes se guardan en docs/capturas/.

Requiere Playwright:
    pip install playwright && playwright install chromium

Uso:
    python scripts/capturar_spa.py [base_url]
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
CAPS = RAIZ / "docs" / "capturas"

USUARIO = "admin"
CLAVE = "minsa2026"
VENTANA = {"width": 1440, "height": 900}


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3100"
    CAPS.mkdir(parents=True, exist_ok=True)
    sys.stdout.reconfigure(encoding="utf-8")

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page(viewport=VENTANA, device_scale_factor=2)

        # ---- 1. Pantalla de acceso ----
        pagina.goto(base, wait_until="networkidle")
        pagina.screenshot(path=str(CAPS / "16_spa_acceso.png"))
        print("[ok] 16_spa_acceso.png")

        # ---- 2. Inicio de sesión ----
        pagina.fill("#usuario", USUARIO)
        pagina.fill("#contrasena", CLAVE)
        pagina.click("button[type=submit]")
        pagina.wait_for_selector(".cabecera", timeout=10000)
        pagina.wait_for_timeout(1200)

        # ---- 3. Predicción con un perfil de riesgo alto ----
        pagina.click("text=Adolescente rural, intervalo corto")
        pagina.wait_for_selector(".resultado", timeout=10000)
        pagina.wait_for_timeout(900)

        # Generar algunas más para que el flujo en vivo tenga contenido
        for _ in range(3):
            pagina.click("text=Adulto mayor urbano, seguimiento sostenido")
            pagina.wait_for_timeout(500)
            pagina.click("text=Adolescente rural, intervalo corto")
            pagina.wait_for_timeout(500)

        pagina.wait_for_timeout(800)
        pagina.screenshot(path=str(CAPS / "17_spa_prediccion.png"), full_page=True)
        print("[ok] 17_spa_prediccion.png")

        # ---- 4. Entrenamiento distribuido y simulación configurada en la UI ----
        pagina.click("text=Entrenamiento y simulación")
        pagina.wait_for_selector("text=Ejecutar simulación", timeout=10000)
        pagina.click("text=Ejecutar simulación")
        pagina.wait_for_selector("text=desertores esperados", timeout=10000)
        pagina.wait_for_timeout(1500)
        pagina.screenshot(path=str(CAPS / "21_spa_entrenamiento.png"), full_page=True)
        print("[ok] 21_spa_entrenamiento.png")

        # ---- 5. Panel de administración (CPU, nodos, latencia y logs) ----
        pagina.click("text=Panel")
        pagina.wait_for_selector(".indicador-valor", timeout=10000)
        pagina.wait_for_timeout(2000)  # dar tiempo a que rendericen las gráficas
        pagina.screenshot(path=str(CAPS / "18_spa_panel.png"), full_page=True)
        print("[ok] 18_spa_panel.png")

        # ---- 6. Impacto social ----
        pagina.click("text=Impacto social")
        pagina.wait_for_selector(".impacto-pregunta", timeout=10000)
        pagina.wait_for_timeout(2000)
        pagina.screenshot(path=str(CAPS / "19_spa_impacto.png"), full_page=True)
        print("[ok] 19_spa_impacto.png")

        navegador.close()

    print()
    print("Capturas guardadas en docs/capturas/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
