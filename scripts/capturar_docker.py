"""
Genera la evidencia del despliegue con Docker Compose para el informe.

Ejecuta `docker compose ps`, lista los servicios declarados (incluidos los
del perfil de entrenamiento) y las direcciones de la red interna, guarda la
salida en docs/salida_docker.txt y la renderiza en
docs/capturas/09_docker_compose.png.

Requiere el stack levantado (docker compose up -d) y Pillow.

Uso:
    python scripts/capturar_docker.py
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from terminal_png import RAIZ, TEXTO, VERDE, renderizar  # noqa: E402


def cmd(*args):
    return subprocess.run(list(args), cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def main():
    sep = "-" * 62
    lineas = ["$ docker compose ps"]
    ps = cmd("docker", "compose", "ps", "--format",
             "table {{.Name}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}")
    # Solo IPv4: la variante [::] duplica cada puerto sin aportar.
    for l in ps.splitlines():
        lineas.append(", ".join(p for p in l.split(", ") if not p.startswith("[::]")).rstrip())

    lineas += ["", sep, "$ docker compose --profile entrenamiento config --services"]
    lineas += cmd("docker", "compose", "--profile", "entrenamiento", "config", "--services").split()

    lineas += ["", sep, "Red interna del clúster (clusterml):"]
    red = json.loads(cmd("docker", "network", "inspect", "cc65-vacunacion_clusterml"))[0]
    for c in sorted(red["Containers"].values(), key=lambda c: c["Name"]):
        lineas.append(f"  {c['Name']:<14} {c['IPv4Address']}")

    (RAIZ / "docs" / "salida_docker.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    renderizar(lineas, "09_docker_compose.png", "Despliegue con Docker Compose",
               lambda l: VERDE if "(healthy)" in l else TEXTO)


if __name__ == "__main__":
    main()
