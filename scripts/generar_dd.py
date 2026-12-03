# -*- coding: utf-8 -*-
"""Genera el informe de evaluación de desempeño (DD) del curso CC65.

El documento sigue la estructura de la plantilla oficial
1ACC0065_DD_2026-20_Informe_UXXXXXXXX.docx y responde a los tres criterios
del ABET Student Outcome 4 con las evidencias del trabajo final.

Uso:
    python scripts/generar_dd.py
"""

import os
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parent.parent
CAPTURAS = RAIZ / "docs" / "capturas"

CODIGO = os.environ.get("CODIGO", "U202412543")
ALUMNO = os.environ.get("ALUMNO", "Ernesto Yago Caldas Zapata")
SECCION = os.environ.get("SECCION", "8646")
REPO = "https://github.com/yagocz/cc65-vacunacion-nacional"
VIDEO = "https://youtu.be/9jR9oCrsEso"

SALIDA = Path(os.environ.get(
    "DD_SALIDA",
    str(RAIZ / f"1ACC0065_DD_2026-20_Informe_{CODIGO}.docx")))

FUENTE = "Times New Roman"


# --------------------------------------------------------------------------
# Utilidades de formato
# --------------------------------------------------------------------------

def preparar(doc):
    """Aplica a la plantilla los márgenes y la fuente del documento oficial."""
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin = s.bottom_margin = Cm(2.5)
    s.left_margin = s.right_margin = Cm(3)

    normal = doc.styles["Normal"]
    normal.font.name = FUENTE
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    pf = normal.paragraph_format
    pf.space_after = Pt(5)
    pf.line_spacing = 1.08


def parrafo(doc, texto="", tam=11, negrita=False, align=None,
            espacio_antes=0, espacio_despues=5, cursiva=False,
            sangria=False, interlineado=1.08):
    p = doc.add_paragraph()
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_before = Pt(espacio_antes)
    pf.space_after = Pt(espacio_despues)
    pf.line_spacing = interlineado
    if sangria:
        pf.first_line_indent = Cm(1)
    if texto:
        r = p.add_run(texto)
        r.font.name = FUENTE
        r.font.size = Pt(tam)
        r.bold = negrita
        r.italic = cursiva
    return p


def titulo(doc, texto, nivel=1):
    """Título de sección en versalita simulada: mayúsculas y negrita."""
    tam = 12 if nivel == 1 else 11
    p = parrafo(doc, texto, tam=tam, negrita=True,
                align=WD_ALIGN_PARAGRAPH.LEFT,
                espacio_antes=10 if nivel == 1 else 8, espacio_despues=5)
    return p


def vineta(doc, texto, negrita_hasta=None):
    """Párrafo con viñeta. `negrita_hasta` resalta el inicio de la línea."""
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.08
    if negrita_hasta:
        r = p.add_run(negrita_hasta)
        r.font.name, r.font.size, r.bold = FUENTE, Pt(11), True
    r = p.add_run(texto)
    r.font.name, r.font.size = FUENTE, Pt(11)
    return p


def tabla(doc, cabecera, filas, anchos=None, tam=9.5):
    t = doc.add_table(rows=1, cols=len(cabecera))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(cabecera):
        cel = t.rows[0].cells[i]
        cel.text = ""
        p = cel.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(c)
        r.font.name, r.font.size, r.bold = FUENTE, Pt(tam), True
    for fila in filas:
        cs = t.add_row().cells
        for i, v in enumerate(fila):
            cs[i].text = ""
            p = cs[i].paragraphs[0]
            p.alignment = (WD_ALIGN_PARAGRAPH.LEFT if i == len(fila) - 1
                           else WD_ALIGN_PARAGRAPH.CENTER)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(v))
            r.font.name, r.font.size = FUENTE, Pt(tam)
    if anchos:
        for fila in t.rows:
            for i, a in enumerate(anchos):
                fila.cells[i].width = Cm(a)
    return t


def figura(doc, archivo, pie, ancho=14.0):
    ruta = CAPTURAS / archivo
    if not ruta.exists():
        print("   [aviso] falta la captura %s" % archivo)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(ruta), width=Cm(ancho))
    c = parrafo(doc, pie, tam=9, align=WD_ALIGN_PARAGRAPH.CENTER,
                espacio_despues=10, cursiva=True)
    for r in c.runs:
        r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)


# --------------------------------------------------------------------------
# Carátula e índice
# --------------------------------------------------------------------------

def caratula(doc):
    C = WD_ALIGN_PARAGRAPH.CENTER
    logo = RAIZ / "docs" / "logo_upc.png"
    if logo.exists():
        p = doc.add_paragraph()
        p.alignment = C
        p.paragraph_format.space_after = Pt(6)
        p.add_run().add_picture(str(logo), width=Cm(3.4))

    parrafo(doc, "INFORME DE EVALUACIÓN DE DESEMPEÑO", tam=13, negrita=True,
            align=C, espacio_antes=4, espacio_despues=6)
    parrafo(doc, "CC65 Programación Concurrente y Distribuida — "
                 "Carrera de Ciencias de la Computación", tam=11,
            align=C, espacio_despues=4)
    parrafo(doc, f"Sección: {SECCION}  ·  Docente: Ms. Carlos Jara García",
            tam=11, align=C, espacio_despues=4)
    parrafo(doc, f"Alumno: {CODIGO} — {ALUMNO}", tam=11, align=C,
            espacio_despues=4)
    parrafo(doc, "2026-20", tam=11, align=C, espacio_despues=10)


def indice(doc):
    titulo(doc, "ÍNDICE")
    entradas = [
        ("Resumen", 2),
        ("Objetivo del estudiante (Student Outcome)", 2),
        ("Demuestra ética profesional en el ejercicio de la ingeniería de software", 2),
        ("Demuestra responsabilidad profesional para el logro de los objetivos", 3),
        ("Emite juicios considerando el impacto de las soluciones de ingeniería de "
         "software en el contexto global, impacto social, ambiental y económico", 4),
        ("Conclusiones", 5),
        ("Recomendaciones", 6),
        ("Anexos", 6),
        ("Bibliografía", 6),
    ]
    for texto, pag in entradas:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(texto)
        r.font.name, r.font.size = FUENTE, Pt(10.5)
        r = p.add_run("  " + "." * max(4, 74 - len(texto)) + "  %d" % pag)
        r.font.name, r.font.size = FUENTE, Pt(10.5)


# --------------------------------------------------------------------------
# Cuerpo
# --------------------------------------------------------------------------

def resumen(doc):
    titulo(doc, "RESUMEN")
    parrafo(doc,
        "Entre 2021 y 2025 el Estado peruano aplicó 93 675 827 dosis contra la "
        "COVID-19, pero el 27 % de quienes iniciaron su esquema nunca recibió la "
        "tercera dosis. Esa brecha se concentra en grupos que el Estado no puede "
        "identificar de antemano, de modo que la recuperación de esquemas "
        "incompletos se aplica de forma homogénea sobre millones de personas con "
        "recursos limitados. A partir del padrón abierto del MINSA —9.91 GB y 93.6 "
        "millones de registros— el trabajo final reconstruye la trayectoria de cada "
        "persona y entrena una regresión logística sobre un clúster distribuido de "
        "cuatro nodos, que estima la probabilidad de abandono y permite ordenar la "
        "población por riesgo.")
    parrafo(doc,
        "Este informe no repite la descripción técnica, que consta en el informe del "
        "TB2, sino que documenta cómo ese desarrollo exigió reconocer "
        "responsabilidades éticas y profesionales y emitir juicios informados sobre "
        "las consecuencias de las decisiones de diseño. Se sostiene que un sistema "
        "que clasifica personas por riesgo y orienta la asignación de recursos "
        "públicos de salud no es un artefacto neutro, y que varias de las decisiones "
        "más relevantes del proyecto fueron éticas antes que técnicas.")


def objetivo(doc):
    titulo(doc, "OBJETIVO DEL ESTUDIANTE")
    p = parrafo(doc, "", espacio_despues=5)
    r = p.add_run("ABET – EAC – Student Outcome 4: ")
    r.font.name, r.font.size, r.bold = FUENTE, Pt(11), True
    r = p.add_run(
        "«La capacidad de reconocer responsabilidades éticas y profesionales en "
        "situaciones de ingeniería y hacer juicios informados, que deben considerar "
        "el impacto de las soluciones de ingeniería en contextos globales, "
        "económicos, ambientales y sociales».")
    r.font.name, r.font.size = FUENTE, Pt(11)

    parrafo(doc,
        "El proyecto aporta a esta competencia porque su dominio la vuelve "
        "inevitable: un sistema que ordena a la población por probabilidad de "
        "deserción produce, como salida directa, una lista de personas a las que el "
        "Estado atenderá primero y, por omisión, de personas a las que atenderá "
        "después. Quien construye esa lista participa de una decisión pública sobre "
        "asignación de recursos sanitarios. Las tres secciones siguientes documentan "
        "cómo se reconoció esa responsabilidad, qué juicios se emitieron y con qué "
        "evidencia se sostienen.")


def etica(doc):
    titulo(doc, "DEMUESTRA ÉTICA PROFESIONAL EN EL EJERCICIO DE LA INGENIERÍA "
                "DE SOFTWARE")
    parrafo(doc,
        "La profesión informática no cuenta con un colegio único que imponga un código "
        "deontológico; sus referentes son el Código de Ética y Conducta Profesional "
        "de la ACM y el Código de Ética del IEEE, marco de las decisiones que siguen. "
        "Dos de sus imperativos resultaron aplicables: contribuir al bienestar de la "
        "sociedad evitando el daño a otros, y respetar la propiedad intelectual y la "
        "intimidad.")

    parrafo(doc, "Respeto por los derechos de propiedad intelectual", negrita=True,
            espacio_antes=6, espacio_despues=3)
    parrafo(doc,
        "El dataset se publica bajo la Open Data Commons Attribution License, que "
        "permite el uso pero exige atribuir la fuente: el informe y el repositorio "
        "identifican al MINSA como titular, declaran la licencia y registran la "
        "fecha de corte. El archivo original no se versiona, sino que se reconstruye "
        "mediante un script que apunta a la fuente oficial, lo que evita "
        "redistribuir una copia desacoplada del origen. La misma consideración rige "
        "para el software: el curso exige resolver la concurrencia con la biblioteca "
        "estándar de Go, de modo que los clientes de MongoDB y Redis se "
        "implementaron sobre sus protocolos de red y nada en el repositorio es "
        "código ajeno presentado como propio. Las fuentes están citadas y el "
        "historial permite rastrear la autoría de cada línea.")

    parrafo(doc, "Juicio sobre una situación donde el código de ética podía "
                 "verse vulnerado", negrita=True, espacio_antes=6, espacio_despues=3)
    parrafo(doc,
        "El punto de mayor tensión ética no fue técnico. El padrón contiene datos de "
        "salud de personas identificables —documento de identidad, fecha de "
        "nacimiento, sexo, distrito e historial de dosis—, sensibles en el sentido "
        "de la Ley 29733; que el archivo sea público no autoriza cualquier uso, "
        "porque la licencia habilita el tratamiento pero no suprime el deber de "
        "cuidado sobre la intimidad que el código de la ACM impone. El riesgo "
        "concreto era que, una vez entrenado el modelo, resultaba trivial aplicarlo "
        "al padrón completo y emitir una lista nominal con la probabilidad "
        "individual de deserción de cada persona: de hecho, el entregable más "
        "vistoso posible.")
    parrafo(doc,
        "Se decidió no construirla. El sistema opera sobre perfiles —edad, ámbito "
        "geográfico, intervalo entre dosis, fabricante, grupo priorizado— y no sobre "
        "identidades: no almacena ni expone el documento de identidad de nadie, y "
        "las predicciones que persiste corresponden a perfiles consultados, no a "
        "ciudadanos identificados. La razón es que un fichero que asocie el nombre "
        "de una persona a una predicción sobre su conducta sanitaria supone un "
        "riesgo desproporcionado frente al beneficio académico de exhibirlo, y su "
        "filtración causaría un daño que el proyecto no podría reparar. De ese "
        "juicio se derivaron medidas verificables: la API exige un token JWT y "
        "devuelve 401 ante peticiones sin credencial válida; el WebSocket exige el "
        "mismo token, transportado en el subprotocolo para que no quede en los logs "
        "del proxy; el rol de analista no accede a los registros de operación; y la "
        "API, MongoDB y Redis se publican solo en loopback.")


def responsabilidad(doc):
    titulo(doc, "DEMUESTRA RESPONSABILIDAD PROFESIONAL PARA EL LOGRO DE LOS "
                "OBJETIVOS")
    parrafo(doc,
        "El perfil profesional de Ciencias de la Computación supone llevar un "
        "sistema desde la formulación del problema hasta una solución que funcione y "
        "pueda ser auditada por terceros. El curso evaluó esa capacidad en tres "
        "entregas encadenadas, donde cada una condicionaba la siguiente, y las tres "
        "se completaron dentro de plazo.")

    tabla(doc,
        ["Entrega", "Alcance comprometido", "Resultado verificable"],
        [["PC3", "Caso, limpieza, modelo distribuido y paralelización",
          "93.6 M registros en 7.8 s; 30.8 M muestras; pérdida de 0.69 a 0.33"],
         ["PC4", "Clúster, API REST/WebSocket, MongoDB y Redis",
          "Cuatro nodos sobre TCP; clientes sobre la biblioteca estándar"],
         ["TB2", "Interfaz web, seguridad y evaluación experimental",
          "SPA con predicción, simulador y panel; p99 de 27.17 ms (límite 100)"]],
        anchos=[1.6, 5.2, 8.2], tam=8.5)

    parrafo(doc,
        "La IEEE Computer Society y la ACM sostienen el cuerpo de estándares y "
        "literatura revisada que permite que un sistema sea interoperable y auditable "
        "en lugar de depender de convenciones privadas, y el proyecto lo aprovechó: "
        "el WebSocket sigue la RFC 6455, la autenticación la RFC 7519 y la "
        "arquitectura de entrenamiento reproduce el patrón parameter server de Li et "
        "al. Adherirse a un estándar publicado en lugar de improvisar es una decisión "
        "profesional: permite que el trabajo sea revisado y mantenido por alguien "
        "distinto de su autor. Sobre el cumplimiento de los planes, el equipo trabajó "
        "con Git Flow y Kanban público: el historial registra 56 commits en ramas "
        "integradas en develop y en main mediante merges sin avance rápido, de modo "
        "que es posible reconstruir qué se hizo, cuándo y por quién, y verificar la "
        "autoría y el cumplimiento de los compromisos individuales.",
        espacio_antes=5)

    parrafo(doc, "Negociación del alcance ante un riesgo de incumplimiento",
            negrita=True, espacio_antes=6, espacio_despues=3)
    parrafo(doc,
        "El compromiso inicial contemplaba entrenar sobre la totalidad de las 30.8 "
        "millones de muestras en cada ronda. Durante el desarrollo se verificó que "
        "ese plan ponía en riesgo la entrega: el tiempo de entrenamiento en el "
        "hardware disponible era incompatible con el calendario, y sostenerlo "
        "implicaba incumplir la fecha o recortar la interfaz y la evaluación "
        "comprometidas para el TB2. La respuesta fue plantear la situación al equipo "
        "y acordar una reducción explícita del alcance en lugar de ocultar la "
        "dificultad: entrenar sobre una muestra representativa con 300 rondas sobre "
        "cuatro nodos, documentar la decisión y sostener a cambio los demás "
        "compromisos. El criterio fue que un alcance menor declarado con honestidad "
        "es preferible a uno mayor declarado pero no alcanzado, porque lo segundo "
        "compromete la veracidad de todo el informe. El resultado se reporta con su "
        "límite: speedup de nueve veces con doce workers, por debajo del ideal "
        "lineal, y el informe explica esa brecha en lugar de omitirla.")


def impacto(doc):
    titulo(doc, "EMITE JUICIOS CONSIDERANDO EL IMPACTO DE LAS SOLUCIONES DE "
                "INGENIERÍA DE SOFTWARE EN EL CONTEXTO GLOBAL, IMPACTO SOCIAL, "
                "AMBIENTAL Y ECONÓMICO")

    parrafo(doc,
        "Un juicio sobre impacto que no se apoya en mediciones es una opinión. La "
        "evaluación sobre 200 peticiones arroja una mediana de 4.29 ms y un "
        "percentil 99 de 27.17 ms, frente al límite de 100 ms del enunciado. La "
        "medición se tomó a través del proxy, que es el camino del usuario real, y "
        "no contra la API directamente, que habría arrojado 5.39 ms: una cifra más "
        "favorable pero menos representativa. Elegir la medición menos halagadora "
        "porque describe la experiencia real es, en sí mismo, un juicio profesional. "
        "En buenas prácticas globales, el ámbito de los sistemas de información en "
        "salud tiene convenciones adoptadas de forma deliberada: autenticación con "
        "estándares abiertos, privilegio mínimo por rol, exposición restringida a "
        "loopback, documentación Swagger auditable y despliegue reproducible con "
        "Docker Compose, condición para verificar de forma independiente las cifras "
        "que este informe afirma.")

    tabla(doc,
        ["Factor medido", "Resultado", "Relevancia del juicio"],
        [["Latencia p99 (a través del proxy)", "27.17 ms",
          "Uso en línea por personal de salud"],
         ["Procesamiento del padrón completo", "9.91 GB en 7.8 s",
          "Reprocesar el padrón ante datos nuevos"],
         ["Evaluación de 2 000 perfiles", "7.54 ms",
          "Simular poblaciones antes de comprometer recursos"],
         ["Capacidad de detección del modelo", "57 % de los casos",
          "Límite: prioriza, no sustituye la cobertura universal"]],
        anchos=[5.2, 3.0, 6.8], tam=8.5)

    parrafo(doc, "Impacto social", negrita=True, espacio_antes=6,
            espacio_despues=3)
    parrafo(doc,
        "El impacto positivo buscado es dirigir el seguimiento primero hacia quienes "
        "tienen mayor probabilidad de abandonar su esquema: los menores de 18 años "
        "fuera de Lima presentan 71.8 % de probabilidad de deserción frente a 37.2 % "
        "de los adultos de 30 a 50 años en Lima —1.9 veces más—, lo que traduce una "
        "intuición sobre inequidad territorial en un criterio operativo de "
        "priorización. El juicio informado exige examinar también el impacto "
        "negativo: el modelo aprende de datos históricos que reflejan las "
        "desigualdades de acceso ya existentes, de modo que existe el riesgo real de "
        "que reproduzca un sesgo en lugar de corregirlo, y podría leerse como si una "
        "población mal atendida fuera responsable de su propio abandono. La lectura "
        "correcta es la inversa: señala dónde falló el sistema de salud, no dónde "
        "fallaron las personas. A ello se suma el límite de capacidad —detecta el "
        "57 % de los casos—, por lo que la conclusión es acotada: sirve para ordenar "
        "el esfuerzo cuando los recursos no alcanzan para todos, no para sustituir "
        "una política de cobertura universal. Declarar ese límite reduce el "
        "atractivo del resultado, pero omitirlo habría faltado al deber de "
        "proporcionar evaluaciones completas que el código de la ACM establece.")

    parrafo(doc, "Impacto económico y ambiental", negrita=True, espacio_antes=6,
            espacio_despues=3)
    parrafo(doc,
        "El costo de construcción es bajo porque la solución se apoya en software "
        "libre y en la biblioteca estándar del lenguaje, sin licencias ni "
        "dependencias comerciales. El beneficio no proviene del ahorro en "
        "infraestructura sino de la eficiencia en la asignación del gasto sanitario: "
        "una campaña que contacte indistintamente a millones de personas tiene un "
        "costo por persona recuperada muy superior al de una dirigida a los grupos "
        "de mayor riesgo, y dado que el modelo diferencia perfiles de 71.8 % frente "
        "a 37.2 %, priorizar al primero prácticamente duplica el rendimiento de cada "
        "contacto. El simulador hace operativo ese análisis al estimar, sobre una "
        "población de hasta diez mil perfiles, cuántas personas caerían en riesgo "
        "alto antes de comprometer presupuesto: así contribuye una herramienta de "
        "ingeniería a una decisión económica pública, no tomándola sino "
        "cuantificando sus alternativas.")
    parrafo(doc,
        "El impacto ambiental del software es principalmente energético, y aquí el "
        "componente dominante es el entrenamiento. Procesar 9.91 GB en 7.8 segundos "
        "mediante workers concurrentes, en lugar de un recorrido secuencial, reduce "
        "en la misma proporción el tiempo de CPU y con él la energía empleada, y la "
        "caché en Redis opera igual al evitar recálculos. Corresponde reconocer la "
        "limitación: no se midió el consumo real en vatios, de modo que es una "
        "inferencia a partir del tiempo de cómputo y no una medición directa. "
        "Señalarlo es parte del criterio aplicado en todo el informe: distinguir lo "
        "medido de lo inferido.")


def conclusiones(doc):
    titulo(doc, "CONCLUSIONES")
    for i, t in enumerate([
        "El dominio del proyecto hizo inevitable el ejercicio de la competencia: qué "
        "datos tratar, qué salidas producir y qué límites declarar fueron decisiones "
        "éticas con consecuencias sobre personas reales.",
        "No generar una lista nominal con la probabilidad individual de deserción "
        "fue la decisión de mayor contenido ético del proyecto: era trivial y habría "
        "resultado más vistosa, pero el riesgo para la intimidad de ciudadanos "
        "identificables era desproporcionado frente al beneficio de exhibirla.",
        "Declarar los límites de la solución la fortalece en lugar de debilitarla. "
        "Reportar la latencia a través del proxy y no la cifra más favorable, y "
        "declarar que el modelo detecta el 57 % de los casos, hace que las "
        "conclusiones sean verificables.",
        "La responsabilidad profesional se demuestra con evidencia: el historial del "
        "repositorio, el Kanban y la evaluación automatizada permiten verificar de "
        "forma independiente lo que este informe sostiene.",
        "Renegociar el alcance ante un riesgo real de incumplimiento resultó "
        "preferible a sostener un compromiso inviable, porque permitió cumplir el "
        "resto sin poner en riesgo la entrega ni la veracidad del informe.",
    ], 1):
        p = parrafo(doc, "", espacio_despues=4)
        r = p.add_run("%d. " % i)
        r.font.name, r.font.size, r.bold = FUENTE, Pt(11), True
        r = p.add_run(t)
        r.font.name, r.font.size = FUENTE, Pt(11)


def recomendaciones(doc):
    titulo(doc, "RECOMENDACIONES")
    for t in [
        "Someter el modelo a una auditoría de sesgo antes de cualquier uso real: "
        "este informe identifica el riesgo de que reproduzca desigualdades "
        "históricas, pero no lo cuantifica por departamento.",
        "Medir el consumo energético de forma directa en lugar de inferirlo del "
        "tiempo de cómputo, para sostener la afirmación ambiental con el mismo rigor "
        "que las demás mediciones.",
        "Incorporar variables por departamento al vector de características: el "
        "modelo solo distingue Lima del resto del país, lo que impide ordenar los "
        "departamentos por riesgo.",
        "Acompañar cualquier despliegue real de un documento que explique a los "
        "usuarios qué significa y qué no significa una predicción, porque el riesgo "
        "principal está en su interpretación.",
    ]:
        vineta(doc, t)


def anexos(doc):
    titulo(doc, "ANEXOS")
    tabla(doc,
        ["Anexo", "Contenido", "Ubicación"],
        [["A", "Repositorio con el historial de commits y ramas", REPO],
         ["B", "Video de presentación del trabajo final", VIDEO],
         ["C", "Tablero Kanban", "https://github.com/users/yagocz/projects/1"],
         ["D", "Informe del trabajo final (TB2)",
          "1ACC0065_TB2_202620_Informe_U202412543.docx"],
         ["E", "Evaluación experimental automatizada",
          "docs/evaluacion_tb2.json"],
         ["F", "Reporte de participación del equipo",
          "CC65-Participación-202620-TB2.docx"]],
        anchos=[1.3, 6.5, 7.2], tam=8.5)


def bibliografia(doc):
    titulo(doc, "BIBLIOGRAFÍA")
    for b in [
        "Association for Computing Machinery. (2018). ACM code of ethics and "
        "professional conduct. https://www.acm.org/code-of-ethics",
        "Congreso de la República del Perú. (2011). Ley 29733, Ley de Protección "
        "de Datos Personales. Diario Oficial El Peruano.",
        "Fette, I., & Melnikov, A. (2011). The WebSocket protocol (RFC 6455). "
        "Internet Engineering Task Force.",
        "Institute of Electrical and Electronics Engineers. (2020). IEEE code of "
        "ethics. https://www.ieee.org/about/corporate/governance/p7-8.html",
        "Jones, M., Bradley, J., & Sakimura, N. (2015). JSON Web Token (JWT) "
        "(RFC 7519). Internet Engineering Task Force.",
        "Li, M., Andersen, D. G., Park, J. W., Smola, A. J., Ahmed, A., "
        "Josifovski, V., Long, J., Shekita, E. J., & Su, B. Y. (2014). Scaling "
        "distributed machine learning with the parameter server. En 11th USENIX "
        "Symposium on OSDI (pp. 583-598). USENIX Association.",
        "Ministerio de Salud del Perú. (2025). Vacunación contra COVID-19 "
        "[Conjunto de datos]. Plataforma Nacional de Datos Abiertos.",
    ]:
        p = parrafo(doc, b, tam=9, espacio_despues=2)
        p.paragraph_format.left_indent = Cm(1)
        p.paragraph_format.first_line_indent = Cm(-1)


# --------------------------------------------------------------------------

def main():
    doc = Document()
    preparar(doc)

    caratula(doc)
    resumen(doc)
    objetivo(doc)
    etica(doc)
    responsabilidad(doc)
    impacto(doc)
    conclusiones(doc)
    recomendaciones(doc)
    anexos(doc)
    bibliografia(doc)

    doc.save(SALIDA)
    print("[ok] %s" % SALIDA)
    print("     %.1f KB" % (SALIDA.stat().st_size / 1024))


if __name__ == "__main__":
    main()
