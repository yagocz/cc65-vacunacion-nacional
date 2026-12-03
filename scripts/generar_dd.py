# -*- coding: utf-8 -*-
"""Genera el informe de evaluación de desempeño (DD) del curso CC65.

Parte de la plantilla oficial del curso y sustituye únicamente los textos
guía de cada sección, de modo que la carátula, la página de CONTENIDO, el
índice y el formato del documento se conservan tal como los entrega el
docente.

Uso:
    python scripts/generar_dd.py
"""

import copy
import os
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLA = (RAIZ / "docs" / "plantillas" /
             "1ACC0065_DD_2026-20_Informe_plantilla.docx")

CODIGO = os.environ.get("CODIGO", "U202412543")
ALUMNO = os.environ.get("ALUMNO", "Ernesto Yago Caldas Zapata")
SECCION = os.environ.get("SECCION", "8646")
REPO = "https://github.com/yagocz/cc65-vacunacion-nacional"
VIDEO = "https://youtu.be/9jR9oCrsEso"

SALIDA = Path(os.environ.get(
    "DD_SALIDA",
    str(RAIZ / f"1ACC0065_DD_2026-20_Informe_{CODIGO}.docx")))

FUENTE = "Times New Roman"
# El cuerpo de la plantilla usa 12 pt; 11 permite entrar en las cinco
# páginas que fija el enunciado sin tocar la carátula ni el índice.
TAM = 11

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# --------------------------------------------------------------------------
# Utilidades sobre la plantilla
# --------------------------------------------------------------------------

def buscar(doc, inicio, desde_el_final=False):
    """Devuelve el párrafo cuyo texto empieza por `inicio`.

    Varios títulos ("Recomendaciones", "Anexos", "Bibliografía") aparecen
    dos veces: en la página de CONTENIDO y como encabezado de su sección.
    Con `desde_el_final` se toma el segundo, que es el del cuerpo.
    """
    objetivo = inicio.lower()
    parrafos = doc.paragraphs
    if desde_el_final:
        parrafos = reversed(parrafos)
    for p in parrafos:
        if p.text.strip().lower().startswith(objetivo):
            return p
    raise KeyError(inicio)


def dar_formato(p, tam=TAM, negrita=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                espacio_antes=0, espacio_despues=4, interlineado=1.1):
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(espacio_antes)
    pf.space_after = Pt(espacio_despues)
    pf.line_spacing = interlineado
    for r in p.runs:
        r.font.name = FUENTE
        r.font.size = Pt(tam)
        r.bold = negrita
        r.italic = False
    return p


def escribir(p, texto, **kw):
    """Reemplaza el contenido de un párrafo existente de la plantilla."""
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    if texto:
        p.add_run(texto)
    return dar_formato(p, **kw)


def insertar_despues(p, texto="", **kw):
    """Crea un párrafo nuevo justo después de `p`, heredando su estilo."""
    nuevo = copy.deepcopy(p._element)
    for r in nuevo.findall(W + "r"):
        nuevo.remove(r)
    p._element.addnext(nuevo)
    np = Paragraph(nuevo, p._parent)
    if texto:
        np.add_run(texto)
    return dar_formato(np, **kw)


def bloque(p, parrafos, **kw):
    """Escribe el primer párrafo sobre `p` y encadena los siguientes."""
    actual = escribir(p, parrafos[0], **kw)
    for t in parrafos[1:]:
        actual = insertar_despues(actual, t, **kw)
    return actual


def subtitulo(p, texto):
    return insertar_despues(p, texto, negrita=True,
                            align=WD_ALIGN_PARAGRAPH.LEFT,
                            espacio_antes=5, espacio_despues=3)


def bordes(t):
    """Dibuja la cuadrícula: la plantilla no trae el estilo Table Grid."""
    pr = t._tbl.tblPr
    marco = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + lado)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "808080")
        marco.append(e)
    pr.append(marco)


def tabla_despues(doc, p, cabecera, filas, anchos, tam=8.5):
    """Inserta una tabla justo después del párrafo `p`."""
    t = doc.add_table(rows=1, cols=len(cabecera))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordes(t)
    for i, c in enumerate(cabecera):
        cel = t.rows[0].cells[i]
        cel.text = ""
        q = cel.paragraphs[0]
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_after = Pt(1)
        q.paragraph_format.line_spacing = 1.0
        r = q.add_run(c)
        r.font.name, r.font.size, r.bold = FUENTE, Pt(tam), True
    for fila in filas:
        cs = t.add_row().cells
        for i, v in enumerate(fila):
            cs[i].text = ""
            q = cs[i].paragraphs[0]
            q.alignment = (WD_ALIGN_PARAGRAPH.LEFT if i == len(fila) - 1
                           else WD_ALIGN_PARAGRAPH.CENTER)
            q.paragraph_format.space_after = Pt(1)
            q.paragraph_format.line_spacing = 1.0
            r = q.add_run(str(v))
            r.font.name, r.font.size = FUENTE, Pt(tam)
    for fila in t.rows:
        for i, a in enumerate(anchos):
            fila.cells[i].width = Cm(a)
    p._element.addnext(t._element)
    return t


# --------------------------------------------------------------------------
# Contenido
# --------------------------------------------------------------------------

RESUMEN = [
    "Entre 2021 y 2025 el Estado peruano aplicó 93 675 827 dosis contra la "
    "COVID-19, pero el 27 % de quienes iniciaron su esquema nunca recibió la "
    "tercera dosis. Esa brecha se concentra en grupos que el Estado no puede "
    "identificar de antemano, de modo que la recuperación de esquemas "
    "incompletos se aplica de forma homogénea sobre millones de personas con "
    "recursos limitados. A partir del padrón abierto del MINSA —9.91 GB y "
    "93.6 millones de registros— el trabajo final reconstruye la trayectoria "
    "de vacunación de cada persona y entrena una regresión logística sobre un "
    "clúster distribuido de cuatro nodos, que estima la probabilidad de "
    "abandono y permite ordenar la población por riesgo.",

    "Este informe no repite la descripción técnica, que consta en el informe "
    "del TB2, sino que documenta cómo ese desarrollo exigió reconocer "
    "responsabilidades éticas y profesionales y emitir juicios informados "
    "sobre las consecuencias de las decisiones de diseño. Se sostiene que un "
    "sistema que clasifica personas por riesgo y orienta la asignación de "
    "recursos públicos de salud no es un artefacto neutro, y que varias de "
    "las decisiones más relevantes del proyecto fueron éticas antes que "
    "técnicas.",
]

OBJETIVO = [
    "El proyecto aporta a esta competencia porque su dominio la vuelve "
    "inevitable: un sistema que ordena a la población por probabilidad de "
    "deserción produce, como salida directa, una lista de personas a las que "
    "el Estado atenderá primero y, por omisión, de personas a las que "
    "atenderá después. Quien construye esa lista participa de una decisión "
    "pública sobre asignación de recursos sanitarios. Las tres secciones "
    "siguientes documentan cómo se reconoció esa responsabilidad durante el "
    "desarrollo, qué juicios se emitieron y con qué evidencia se sostienen.",
]

ETICA_INTRO = [
    "La profesión informática no cuenta con un colegio único que imponga un "
    "código deontológico; sus referentes son el Código de Ética y Conducta "
    "Profesional de la ACM y el Código de Ética del IEEE, marco de las "
    "decisiones que siguen. Dos de sus imperativos resultaron aplicables: "
    "contribuir al bienestar de la sociedad evitando el daño a otros, y "
    "respetar la propiedad intelectual y la intimidad de las personas.",
]

ETICA_PI = [
    "El dataset se publica bajo la Open Data Commons Attribution License, que "
    "permite el uso pero exige atribuir la fuente: el informe y el "
    "repositorio identifican al MINSA como titular, declaran la licencia y "
    "registran la fecha de corte. El archivo original no se versiona, sino "
    "que se reconstruye mediante un script que apunta a la fuente oficial, lo "
    "que evita redistribuir una copia desacoplada del origen. La misma "
    "consideración rige para el software: el curso exige resolver la "
    "concurrencia con la biblioteca estándar de Go, de modo que los clientes "
    "de MongoDB y Redis se implementaron sobre sus protocolos de red y nada "
    "en el repositorio es código ajeno presentado como propio. Las fuentes "
    "están citadas y el historial permite rastrear la autoría de cada línea.",
]

ETICA_JUICIO = [
    "El punto de mayor tensión ética no fue técnico. El padrón contiene datos "
    "de salud de personas identificables —documento de identidad, fecha de "
    "nacimiento, sexo, distrito e historial de dosis—, sensibles en el "
    "sentido de la Ley 29733; que el archivo sea público no autoriza "
    "cualquier uso, porque la licencia habilita el tratamiento pero no "
    "suprime el deber de cuidado sobre la intimidad que el código de la ACM "
    "impone. El riesgo concreto era que, una vez entrenado el modelo, "
    "resultaba trivial aplicarlo al padrón completo y emitir una lista "
    "nominal con la probabilidad individual de deserción de cada persona: de "
    "hecho, el entregable más vistoso posible.",

    "Se decidió no construirla. El sistema opera sobre perfiles —edad, ámbito "
    "geográfico, intervalo entre dosis, fabricante, grupo priorizado— y no "
    "sobre identidades: no almacena ni expone el documento de identidad de "
    "nadie, y las predicciones que persiste corresponden a perfiles "
    "consultados, no a ciudadanos identificados. La razón es que un fichero "
    "que asocie el nombre de una persona a una predicción sobre su conducta "
    "sanitaria supone un riesgo desproporcionado frente al beneficio "
    "académico de exhibirlo, y su filtración causaría un daño que el proyecto "
    "no podría reparar. De ese juicio se derivaron medidas verificables: la "
    "API exige un token JWT y devuelve 401 ante peticiones sin credencial "
    "válida; el WebSocket exige el mismo token, transportado en el "
    "subprotocolo para que no quede en los logs del proxy; el rol de analista "
    "no accede a los registros de operación; y la API, MongoDB y Redis se "
    "publican solo en la interfaz de loopback.",
]

RESP_INTRO = [
    "El perfil profesional de Ciencias de la Computación supone llevar un "
    "sistema desde la formulación del problema hasta una solución que "
    "funcione y pueda ser auditada por terceros. El curso evaluó esa "
    "capacidad en tres entregas encadenadas, donde cada una condicionaba la "
    "siguiente, y las tres se completaron dentro de plazo.",
]

RESP_TABLA = (
    ["Entrega", "Alcance comprometido", "Resultado verificable"],
    [["PC3", "Caso, limpieza, modelo distribuido y paralelización",
      "93.6 M registros en 7.8 s; 30.8 M muestras; pérdida de 0.69 a 0.33"],
     ["PC4", "Clúster, API REST/WebSocket, MongoDB y Redis",
      "Cuatro nodos sobre TCP; clientes sobre la biblioteca estándar"],
     ["TB2", "Interfaz web, seguridad y evaluación experimental",
      "SPA con predicción, simulador y panel; p99 de 27.17 ms (límite 100)"]],
    [1.6, 5.2, 8.2])

RESP_ESTANDARES = [
    "La IEEE Computer Society y la ACM sostienen el cuerpo de estándares y "
    "literatura revisada que permite que un sistema sea interoperable y "
    "auditable en lugar de depender de convenciones privadas, y el proyecto "
    "lo aprovechó: el WebSocket sigue la RFC 6455, la autenticación la RFC "
    "7519 y la arquitectura de entrenamiento reproduce el patrón parameter "
    "server de Li et al. Adherirse a un estándar publicado en lugar de "
    "improvisar es una decisión profesional: permite que el trabajo sea "
    "revisado y mantenido por alguien distinto de su autor. Sobre el "
    "cumplimiento de los planes, el equipo trabajó con Git Flow y un tablero "
    "Kanban público: el historial registra 56 commits en ramas integradas en "
    "develop y en main mediante merges sin avance rápido, de modo que es "
    "posible reconstruir qué se hizo, cuándo y por quién, y verificar la "
    "autoría y el cumplimiento de los compromisos individuales.",
]

RESP_NEGOCIACION = [
    "El compromiso inicial contemplaba entrenar sobre la totalidad de las "
    "30.8 millones de muestras en cada ronda. Durante el desarrollo se "
    "verificó que ese plan ponía en riesgo la entrega: el tiempo de "
    "entrenamiento en el hardware disponible era incompatible con el "
    "calendario, y sostenerlo implicaba incumplir la fecha o recortar la "
    "interfaz y la evaluación comprometidas para el TB2. La respuesta fue "
    "plantear la situación al equipo y acordar una reducción explícita del "
    "alcance en lugar de ocultar la dificultad: entrenar sobre una muestra "
    "representativa con 300 rondas sobre cuatro nodos, documentar la decisión "
    "y sostener a cambio los demás compromisos. El criterio fue que un "
    "alcance menor declarado con honestidad es preferible a uno mayor "
    "declarado pero no alcanzado, porque lo segundo compromete la veracidad "
    "de todo el informe. El resultado se reporta con su límite: speedup de "
    "nueve veces con doce workers, por debajo del ideal lineal, y el informe "
    "explica esa brecha en lugar de omitirla.",
]

IMPACTO_INTRO = [
    "Un juicio sobre impacto que no se apoya en mediciones es una opinión. La "
    "evaluación sobre 200 peticiones arroja una mediana de 4.29 ms y un "
    "percentil 99 de 27.17 ms, frente al límite de 100 ms del enunciado. La "
    "medición se tomó a través del proxy, que es el camino del usuario real, "
    "y no contra la API directamente, que habría arrojado 5.39 ms: una cifra "
    "más favorable pero menos representativa. Elegir la medición menos "
    "halagadora porque describe la experiencia real es, en sí mismo, un "
    "juicio profesional. En buenas prácticas globales, el ámbito de los "
    "sistemas de información en salud tiene convenciones adoptadas de forma "
    "deliberada: autenticación con estándares abiertos, privilegio mínimo por "
    "rol, exposición restringida a loopback, documentación Swagger auditable "
    "y despliegue reproducible con Docker Compose, condición para verificar "
    "de forma independiente las cifras que este informe afirma.",
]

IMPACTO_TABLA = (
    ["Factor medido", "Resultado", "Relevancia del juicio"],
    [["Latencia p99 (a través del proxy)", "27.17 ms",
      "Uso en línea por personal de salud"],
     ["Procesamiento del padrón completo", "9.91 GB en 7.8 s",
      "Reprocesar el padrón ante datos nuevos"],
     ["Evaluación de 2 000 perfiles", "7.54 ms",
      "Simular poblaciones antes de comprometer recursos"],
     ["Capacidad de detección del modelo", "57 % de los casos",
      "Límite: prioriza, no sustituye la cobertura universal"]],
    [5.2, 3.0, 6.8])

IMPACTO_SOCIAL = [
    "El impacto positivo buscado es dirigir el seguimiento primero hacia "
    "quienes tienen mayor probabilidad de abandonar su esquema: los menores "
    "de 18 años fuera de Lima presentan 71.8 % de probabilidad de deserción "
    "frente a 37.2 % de los adultos de 30 a 50 años en Lima —1.9 veces más—, "
    "lo que traduce una intuición sobre inequidad territorial en un criterio "
    "operativo de priorización. El juicio informado exige examinar también el "
    "impacto negativo: el modelo aprende de datos históricos que reflejan las "
    "desigualdades de acceso ya existentes, de modo que existe el riesgo real "
    "de que reproduzca un sesgo en lugar de corregirlo, y podría leerse como "
    "si una población mal atendida fuera responsable de su propio abandono. "
    "La lectura correcta es la inversa: señala dónde falló el sistema de "
    "salud, no dónde fallaron las personas. A ello se suma el límite de "
    "capacidad —detecta el 57 % de los casos—, por lo que la conclusión es "
    "acotada: sirve para ordenar el esfuerzo cuando los recursos no alcanzan "
    "para todos, no para sustituir una política de cobertura universal. "
    "Declarar ese límite reduce el atractivo del resultado, pero omitirlo "
    "habría faltado al deber de proporcionar evaluaciones completas que el "
    "código de la ACM establece.",
]

IMPACTO_ECO = [
    "El costo de construcción es bajo porque la solución se apoya en software "
    "libre y en la biblioteca estándar del lenguaje, sin licencias ni "
    "dependencias comerciales. El beneficio no proviene del ahorro en "
    "infraestructura sino de la eficiencia en la asignación del gasto "
    "sanitario: una campaña que contacte indistintamente a millones de "
    "personas tiene un costo por persona recuperada muy superior al de una "
    "dirigida a los grupos de mayor riesgo, y dado que el modelo diferencia "
    "perfiles de 71.8 % frente a 37.2 %, priorizar al primero prácticamente "
    "duplica el rendimiento de cada contacto. El simulador hace operativo ese "
    "análisis al estimar, sobre una población de hasta diez mil perfiles, "
    "cuántas personas caerían en riesgo alto antes de comprometer "
    "presupuesto: así contribuye una herramienta de ingeniería a una decisión "
    "económica pública, no tomándola sino cuantificando sus alternativas.",

    "El impacto ambiental del software es principalmente energético, y aquí "
    "el componente dominante es el entrenamiento. Procesar 9.91 GB en 7.8 "
    "segundos mediante workers concurrentes, en lugar de un recorrido "
    "secuencial, reduce en la misma proporción el tiempo de CPU y con él la "
    "energía empleada, y la caché en Redis opera igual al evitar recálculos. "
    "Corresponde reconocer la limitación: no se midió el consumo real en "
    "vatios, de modo que es una inferencia a partir del tiempo de cómputo y "
    "no una medición directa. Señalarlo es parte del criterio aplicado en "
    "todo el informe: distinguir lo medido de lo inferido.",
]

CONCLUSIONES = [
    "El dominio del proyecto hizo inevitable el ejercicio de la competencia: "
    "qué datos tratar, qué salidas producir y qué límites declarar fueron "
    "decisiones éticas con consecuencias sobre personas reales.",
    "No generar una lista nominal con la probabilidad individual de deserción "
    "fue la decisión de mayor contenido ético del proyecto: era trivial y "
    "habría resultado más vistosa, pero el riesgo para la intimidad de "
    "ciudadanos identificables era desproporcionado frente al beneficio de "
    "exhibirla.",
    "Declarar los límites de la solución la fortalece en lugar de "
    "debilitarla. Reportar la latencia a través del proxy y no la cifra más "
    "favorable, y declarar que el modelo detecta el 57 % de los casos, hace "
    "que las conclusiones sean verificables.",
    "La responsabilidad profesional se demuestra con evidencia: el historial "
    "del repositorio, el Kanban y la evaluación automatizada permiten "
    "verificar de forma independiente lo que este informe sostiene.",
    "Renegociar el alcance ante un riesgo real de incumplimiento resultó "
    "preferible a sostener un compromiso inviable, porque permitió cumplir el "
    "resto sin poner en riesgo la entrega ni la veracidad del informe.",
]

RECOMENDACIONES = [
    "Someter el modelo a una auditoría de sesgo antes de cualquier uso real: "
    "este informe identifica el riesgo de que reproduzca desigualdades "
    "históricas, pero no lo cuantifica por departamento.",
    "Medir el consumo energético de forma directa en lugar de inferirlo del "
    "tiempo de cómputo, para sostener la afirmación ambiental con el mismo "
    "rigor que las demás mediciones.",
    "Incorporar variables por departamento al vector de características: el "
    "modelo solo distingue Lima del resto del país, lo que impide ordenar los "
    "departamentos por riesgo.",
    "Acompañar cualquier despliegue real de un documento que explique a los "
    "usuarios qué significa y qué no significa una predicción, porque el "
    "riesgo principal está en su interpretación.",
]

ANEXOS_TABLA = (
    ["Anexo", "Contenido", "Ubicación"],
    [["A", "Repositorio con el historial de commits y ramas", REPO],
     ["B", "Video de presentación del trabajo final", VIDEO],
     ["C", "Tablero Kanban", "https://github.com/users/yagocz/projects/1"],
     ["D", "Informe del trabajo final (TB2)",
      "1ACC0065_TB2_202620_Informe_U202412543.docx"],
     ["E", "Evaluación experimental automatizada", "docs/evaluacion_tb2.json"],
     ["F", "Reporte de participación del equipo",
      "CC65-Participación-202620-TB2.docx"]],
    [1.3, 6.5, 7.2])

BIBLIOGRAFIA = [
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
]

INDICE = [
    ("Resumen", 2),
    ("Objetivo del estudiante (Student Outcome)", 2),
    ("Demuestra ética profesional en el ejercicio de la ingeniería de "
     "software", 2),
    ("Demuestra Responsabilidad profesional para el logro de los objetivos", 3),
    ("Emite juicios considerando el impacto de las soluciones de ingeniería "
     "de software", 4),
    ("Conclusiones", 5),
    ("Recomendaciones", 5),
    ("Anexos", 5),
    ("Bibliografía", 5),
]


# --------------------------------------------------------------------------

def main():
    if not PLANTILLA.exists():
        raise SystemExit("No se encuentra la plantilla: %s" % PLANTILLA)
    doc = Document(str(PLANTILLA))

    # --- Carátula: solo los datos del alumno, sin tocar el diseño ---
    p = buscar(doc, "Sección:")
    p.runs[0].text = f"Sección: {SECCION}"
    for r in p.runs[1:]:
        r.text = ""

    p = buscar(doc, "Código nombres y apellidos")
    r = p.runs[0]
    r.text = f"{CODIGO} — {ALUMNO}"
    r.font.name, r.font.size = FUENTE, Pt(14)
    for extra in p.runs[1:]:
        extra.text = ""

    # --- Índice: se conserva el encabezado y se numeran las secciones ---
    p = buscar(doc, "(incluir # de página)")
    actual = escribir(p, "", espacio_despues=2)
    for texto, pag in INDICE:
        relleno = "  " + "." * max(3, 72 - len(texto)) + "  "
        actual = insertar_despues(
            actual, "%s%s%d" % (texto, relleno, pag), tam=10.5,
            align=WD_ALIGN_PARAGRAPH.LEFT, espacio_despues=2,
            interlineado=1.0)

    # --- Resumen ---
    bloque(buscar(doc, "Describa el contexto"), RESUMEN)

    # --- Objetivo del estudiante ---
    escribir(buscar(doc, "Describa cómo ha logrado"), OBJETIVO[0])
    sobrante = buscar(doc, "Explicar de qué manera")
    sobrante._element.getparent().remove(sobrante._element)

    # --- 4.c1 Ética profesional ---
    p = buscar(doc, "Debe realizar una explicación de los resultados "
                    "obtenidos y como")
    ultimo = bloque(p, ETICA_INTRO)
    ultimo = subtitulo(ultimo,
                       "Respeto por los derechos de propiedad intelectual")
    for t in ETICA_PI:
        ultimo = insertar_despues(ultimo, t)
    ultimo = subtitulo(ultimo, "Juicio sobre una situación donde el código "
                               "de ética podía verse vulnerado")
    for t in ETICA_JUICIO:
        ultimo = insertar_despues(ultimo, t)

    # --- 4.c2 Responsabilidad profesional ---
    # Quedan dos párrafos guía idénticos; se resuelven de arriba abajo.
    p = buscar(doc, "Debe realizar una explicación de los resultados "
                    "obtenidos en cada uno")
    ultimo = bloque(p, RESP_INTRO)
    tabla_despues(doc, ultimo, *RESP_TABLA)
    ultimo = insertar_despues(ultimo, "", espacio_despues=0)
    for t in RESP_ESTANDARES:
        ultimo = insertar_despues(ultimo, t, espacio_antes=4)
    ultimo = subtitulo(ultimo, "Negociación del alcance ante un riesgo de "
                               "incumplimiento")
    for t in RESP_NEGOCIACION:
        ultimo = insertar_despues(ultimo, t)

    # --- 4.c3 Impacto ---
    p = buscar(doc, "Debe realizar una explicación de los resultados "
                    "obtenidos en cada uno")
    ultimo = bloque(p, IMPACTO_INTRO)
    tabla_despues(doc, ultimo, *IMPACTO_TABLA)
    ultimo = insertar_despues(ultimo, "", espacio_despues=0)
    ultimo = subtitulo(ultimo, "Impacto social")
    for t in IMPACTO_SOCIAL:
        ultimo = insertar_despues(ultimo, t)
    ultimo = subtitulo(ultimo, "Impacto económico y ambiental")
    for t in IMPACTO_ECO:
        ultimo = insertar_despues(ultimo, t)

    # --- Conclusiones ---
    p = buscar(doc, "Enumere las conclusiones", desde_el_final=True)
    ultimo = escribir(p, "1. " + CONCLUSIONES[0])
    for i, t in enumerate(CONCLUSIONES[1:], 2):
        ultimo = insertar_despues(ultimo, "%d. %s" % (i, t))

    # --- Recomendaciones ---
    ultimo = buscar(doc, "RECOMENDACIONES", desde_el_final=True)
    for t in RECOMENDACIONES:
        ultimo = insertar_despues(ultimo, "•  " + t)

    # --- Anexos ---
    tabla_despues(doc, buscar(doc, "ANEXOS", desde_el_final=True), *ANEXOS_TABLA)

    # --- Bibliografía ---
    ultimo = buscar(doc, "BIBLIOGRAFÍA", desde_el_final=True)
    for b in BIBLIOGRAFIA:
        ultimo = insertar_despues(ultimo, b, tam=9.5, espacio_despues=2,
                                  interlineado=1.0)
        ultimo.paragraph_format.left_indent = Cm(1)
        ultimo.paragraph_format.first_line_indent = Cm(-1)

    doc.save(SALIDA)
    print("[ok] %s" % SALIDA)
    print("     %.1f KB" % (SALIDA.stat().st_size / 1024))


if __name__ == "__main__":
    main()
