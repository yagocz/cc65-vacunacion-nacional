# -*- coding: utf-8 -*-
"""
Genera el Reporte de Participación del TB2 reutilizando el documento
oficial del curso como plantilla.

Se edita el .docx existente en lugar de construir uno nuevo, de modo que
la fuente, los colores, los bordes y la estructura de tablas se conservan
exactamente como en el formato entregado por el docente.

Uso:
    python scripts/generar_participacion_tb2.py
"""
import copy
import os
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph

RAIZ = Path(__file__).resolve().parents[1]
PLANTILLA = Path(r"C:\Users\Yago Caldas\Downloads\CC65-Participación-202620 .docx")
SALIDA = Path(os.environ.get(
    "PARTICIPACION_SALIDA",
    str(RAIZ / "CC65-Participación-202620-TB2.docx")))

# --------------------------------------------------------------------------
# Reparto de responsabilidades del entregable final: cuatro por integrante,
# equivalentes en carga, cada una correspondiente a una parte identificable
# del trabajo para que los tres puedan sustentarla en la exposición.
# --------------------------------------------------------------------------
RESPONSABILIDADES = {
    "Andre Angel Chipana Rios": [
        "Diseño de la experiencia de usuario de la interfaz: organización de los módulos en "
        "pestañas, jerarquía visual de los resultados y comportamiento adaptable a pantallas "
        "pequeñas.",
        "Construcción del panel de impacto social: selección de las cifras del padrón nacional "
        "que responden a la pregunta del caso y diseño de sus visualizaciones.",
        "Ejecución de la evaluación experimental sobre el sistema desplegado y verificación de "
        "que las cifras del informe coinciden con la medición.",
        "Redacción de las conclusiones y recomendaciones del informe final, y preparación del "
        "tramo correspondiente del video de presentación.",
    ],
    "Ernesto Yago Caldas Zapata": [
        "Desarrollo de la aplicación de página única en React: módulos de acceso, predicción, "
        "flujo en tiempo real y panel de administración, con el cliente de la API y la gestión "
        "del canal WebSocket con reconexión progresiva.",
        "Integración del frontend con la API mediante un proxy inverso en nginx, que elimina la "
        "necesidad de una política CORS permisiva y aplica las cabeceras de seguridad.",
        "Extensión del despliegue con Docker Compose para incluir el contenedor de la interfaz, "
        "con su construcción en dos etapas y su comprobación de salud.",
        "Gestión del repositorio con Git Flow, actualización del tablero Kanban y coordinación "
        "del informe final y del video.",
    ],
    "Ricardo Rafael Rivas Carrillo": [
        "Definición de las políticas de seguridad de la API: política de seguridad de contenido, "
        "cabeceras de protección y configuración del enrutamiento del canal WebSocket a través "
        "del proxy.",
        "Diseño de los casos de prueba de la evaluación experimental, incluidas las poblaciones "
        "sintéticas que cuantifican el efecto de cada factor de riesgo.",
        "Medición del procesamiento concurrente por lotes y análisis del comportamiento del "
        "coste por perfil al aumentar el tamaño del lote.",
        "Redacción de las secciones de frontend, integración y evaluación experimental del "
        "informe final.",
    ],
}

COMENTARIO = """Los tres integrantes cumplieron con las responsabilidades asignadas para el TB2 y cada uno tiene commits propios en el repositorio.

Con esta entrega el sistema queda completo en las cuatro partes que define la arquitectura de referencia del curso. Se desarrolló la interfaz web como una aplicación de página única en React, construida con Vite y desplegada en su propio contenedor, que consume la API coordinadora y muestra las predicciones en tiempo real a través del canal WebSocket.

Ernesto Yago Caldas Zapata desarrolló la aplicación en React con sus cuatro módulos y resolvió la integración con la API mediante un proxy inverso en nginx. Esta decisión merece mención porque resolvió a la vez un problema de arquitectura y uno de seguridad: al servir la interfaz y la API bajo un mismo origen, la política CORS abierta que se había usado durante la PC4 dejó de ser necesaria y el token de autenticación ya no viaja en peticiones entre orígenes distintos.

Ricardo Rivas definió las políticas de seguridad de la API y el enrutamiento del canal en tiempo real a través del proxy, que requiere reenviar las cabeceras de promoción de protocolo y ampliar el tiempo de espera de lectura más allá del intervalo entre latidos. También diseñó los casos de la evaluación experimental.

Andre Chipana diseñó la experiencia de usuario de la interfaz y construyó el panel de impacto social, además de ejecutar la evaluación experimental sobre el sistema desplegado.

La evaluación se hizo a través del proxy que sirve la interfaz y no directamente contra la API. Esta decisión eleva las cifras reportadas —el percentil 99 pasa de 5.39 a 26.24 milisegundos— pero es la medición correcta, porque es la que experimenta un usuario real. El requisito de responder en menos de 100 milisegundos se sigue cumpliendo con un margen de cuatro veces.

La pregunta de impacto social quedó respondida con datos: la población adolescente de departamentos distintos de Lima presenta una probabilidad de deserción 1.9 veces superior a la del grupo de menor riesgo, lo que permite dirigir la búsqueda activa donde más rinde.

Repositorio: https://github.com/yagocz/cc65-vacunacion-nacional
Tablero Kanban: https://github.com/users/yagocz/projects/1"""


def set_celda(celda, texto):
    """Reemplaza el texto conservando el formato del primer run."""
    parrafos = celda.paragraphs
    p = parrafos[0]
    if p.runs:
        p.runs[0].text = texto
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(texto)
    for extra in parrafos[1:]:
        extra._element.getparent().remove(extra._element)


def set_celda_multilinea(celda, texto):
    """Escribe un texto de varios párrafos conservando el formato base."""
    parrafos = celda.paragraphs
    base = parrafos[0]
    for extra in parrafos[1:]:
        extra._element.getparent().remove(extra._element)

    lineas = [l for l in texto.split("\n") if l.strip()]
    if base.runs:
        base.runs[0].text = lineas[0]
        for r in base.runs[1:]:
            r.text = ""
    else:
        base.add_run(lineas[0])

    for linea in lineas[1:]:
        nuevo = copy.deepcopy(base._element)
        base._element.addnext(nuevo)
        pn = Paragraph(nuevo, celda)
        if pn.runs:
            pn.runs[0].text = linea
            for r in pn.runs[1:]:
                r.text = ""
        base = pn


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if not PLANTILLA.exists():
        raise SystemExit(f"No se encuentra la plantilla: {PLANTILLA}")

    shutil.copy(PLANTILLA, SALIDA)
    doc = Document(str(SALIDA))

    # ---- Tabla 0: datos de la entrega ----
    t0 = doc.tables[0]
    set_celda(t0.rows[0].cells[1], "TB2")
    set_celda(t0.rows[1].cells[1], "Grupo 1 — CC65")
    set_celda(t0.rows[2].cells[1],
              "Clasificación y Seguimiento de la Vacunación Nacional: predicción de deserción "
              "en segundas y terceras dosis mediante Regresión Logística Distribuida en Go "
              "(Caso 7)")
    set_celda(t0.rows[3].cells[1], "Ernesto Yago Caldas Zapata")

    # ---- Tabla 1: comentario del team leader ----
    set_celda_multilinea(doc.tables[1].rows[1].cells[0], COMENTARIO)

    # ---- Tabla 2: responsabilidades ----
    t2 = doc.tables[2]
    orden = [
        ("1", "Andre Angel Chipana Rios"),
        ("2", "Ernesto Yago Caldas Zapata"),
        ("3", "Ricardo Rafael Rivas Carrillo"),
    ]
    fila = 2
    for nro, nombre in orden:
        for tarea in RESPONSABILIDADES[nombre]:
            if fila >= len(t2.rows):
                break
            r = t2.rows[fila]
            set_celda(r.cells[0], nro)
            set_celda(r.cells[1], nombre)
            set_celda(r.cells[2], tarea)
            set_celda(r.cells[3], "X")
            set_celda(r.cells[4], "")
            set_celda(r.cells[5], "")
            fila += 1

    doc.save(str(SALIDA))
    print(f"[ok] {SALIDA}")
    print(f"     {SALIDA.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
