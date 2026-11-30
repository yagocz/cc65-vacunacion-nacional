# -*- coding: utf-8 -*-
"""
Genera el informe final del TB2 en formato Word.

El enunciado indica que el informe final debe contener los entregables
anteriores con sus correcciones. Este script parte del generador de la
PC4 —que a su vez ya incluye la PC3— y añade las secciones propias de
esta entrega: el desarrollo del frontend, su integración con la API y
las políticas de seguridad, la evaluación experimental y el apartado del
video de presentación.

Uso:
    python scripts/generar_informe_tb2.py
"""
import io
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"
BASE = RAIZ / "scripts" / "generar_informe_pc4.py"
SALIDA = Path(os.environ.get(
    "INFORME_SALIDA",
    str(RAIZ / "1ACC0065_TB2_202620_Informe_U202412543.docx")))

REPO = "https://github.com/yagocz/cc65-vacunacion-nacional"
KANBAN = "https://github.com/users/yagocz/projects/1"
# Enlace del video y sección del curso. Se pasan por variables de entorno
# para regenerar el informe sin editar el script:
#   VIDEO_URL=https://youtu.be/xxxx SECCION=CC6A python scripts/generar_informe_tb2.py
VIDEO = os.environ.get("VIDEO_URL", "https://youtu.be/9jR9oCrsEso")
SECCION = os.environ.get("SECCION", "8646")

EV = json.loads((DOCS / "evaluacion_tb2.json").read_text(encoding="utf-8"))
LAT_TB2 = EV["latencia"]
LOTES = EV["lotes"]
IMPACTO = EV["impacto"]


# ---------------------------------------------------------------------
# Secciones nuevas del TB2.
#
# Se inyectan como código fuente dentro de main() del generador de la
# PC4, justo antes de las conclusiones, de modo que se reutilizan las
# funciones de formato (h, parr, tabla, figura) sin duplicarlas.
# ---------------------------------------------------------------------

def bloque_tb2():
    peor = max(IMPACTO, key=IMPACTO.get)
    mejor = min(IMPACTO, key=IMPACTO.get)
    brecha = IMPACTO[peor] / IMPACTO[mejor]
    filas_impacto = "".join(
        f'        ["{k}", "{v * 100:.1f}%"],\n' for k, v in IMPACTO.items()
    )
    filas_lotes = "".join(
        f'        ["{n}", "{d["total_ms"]:.2f} ms", "{d["por_perfil_ms"]:.3f} ms"],\n'
        for n, d in sorted(LOTES.items(), key=lambda x: int(x[0]))
    )
    mejora = (LOTES["10"]["por_perfil_ms"] / LOTES["1000"]["por_perfil_ms"]
              if "10" in LOTES and "1000" in LOTES else 0)

    return f'''
    # ================= SECCIONES PROPIAS DEL TB2 =================

    h(doc, "12. DESARROLLO DEL FRONTEND WEB", 1)
    parr(doc,
        "La cuarta parte de la arquitectura es la interfaz con la que el usuario final "
        "consulta el sistema. Se implementó como una aplicación de página única con React 18 "
        "y se construye con Vite, de modo que el resultado es un conjunto de archivos "
        "estáticos que cualquier servidor web puede publicar sin necesidad de un entorno de "
        "ejecución de JavaScript en el servidor.")
    parr(doc,
        "La elección de una aplicación de página única no es decorativa. El sistema expone "
        "predicciones que llegan por un canal WebSocket en cuanto se producen, y una página "
        "que se recarga entera en cada navegación perdería esa conexión. Al mantener el "
        "estado en el cliente, el canal permanece abierto mientras el usuario recorre las "
        "distintas vistas.")

    h(doc, "12.1 Módulos de la interfaz", 2)
    tabla(doc, ["Módulo", "Responsabilidad", "Endpoint que consume"], [
        ["Acceso", "Inicio de sesión y custodia del token JWT", "POST /api/login"],
        ["Predicción", "Formulario del perfil y resultado del modelo", "POST /api/predecir"],
        ["Flujo en vivo", "Predicciones difundidas en tiempo real", "WS /ws (con JWT)"],
        ["Entrenamiento y simulación",
         "Curva de pérdida del clúster, speedup y simulación de una población configurada en la UI",
         "GET /api/entrenamiento, POST /api/predecir/lote"],
        ["Panel", "Latencia, caché, CPU, memoria, nodos del clúster, componentes y logs",
         "GET /api/metricas"],
        ["Impacto social", "Respuesta a la pregunta del caso", "datos del entrenamiento"],
    ], [1.5, 3.0, 1.7])

    parr(doc,
        "El módulo de acceso conserva el token en el almacenamiento local del navegador junto "
        "con su instante de vencimiento. Comprobar la caducidad antes de usarlo evita que la "
        "primera petición de una sesión reanudada falle con un 401 y devuelva al usuario a la "
        "pantalla de acceso sin explicación.")
    parr(doc,
        "El canal WebSocket se gestiona en el componente raíz y no en cada vista. Esta "
        "decisión tiene una consecuencia visible: las predicciones que genera otro usuario "
        "aparecen en el flujo aunque quien mira la pantalla no haya hecho nada, que es "
        "precisamente lo que demuestra que la difusión funciona. Cuando la conexión se "
        "pierde, se reintenta con una espera creciente hasta un máximo de quince segundos, de "
        "modo que un reinicio de la API no deja el panel mudo de forma permanente. Al abrir el "
        "canal, el cliente presenta su token JWT como subprotocolo, porque el navegador no "
        "permite añadir cabeceras a un WebSocket (véase la sección 13).")

    figura(doc, "16_spa_acceso.png",
           "Figura 10. Pantalla de acceso con autenticación contra la API.")
    doc.add_page_break()

    figura(doc, "17_spa_prediccion.png",
           "Figura 11. Consulta de predicción y flujo de resultados en tiempo real.")
    parr(doc,
        "La captura muestra el perfil de un adolescente de quince años en Cusco con un "
        "intervalo corto entre dosis: el modelo le asigna una probabilidad de deserción de "
        "0.877 y lo clasifica en riesgo alto, con la recomendación de contacto telefónico "
        "prioritario. La línea inferior indica que la respuesta se resolvió desde la caché de "
        "Redis en 0.26 milisegundos.")
    doc.add_page_break()

    h(doc, "12.2 Entrenamiento y simulación", 2)
    parr(doc,
        "El enunciado pide un módulo de visualización de resultados de entrenamiento y "
        "simulación, y la rúbrica exige que el aplicativo se configure con parámetros "
        "ingresados desde la interfaz. Esta vista cubre ambas cosas. La parte superior muestra "
        "el resultado del entrenamiento distribuido —los cuatro nodos del clúster, las "
        "trescientas rondas, la curva de pérdida y el speedup medido frente al ideal— a partir "
        "del endpoint GET /api/entrenamiento.")
    parr(doc,
        "La parte inferior es un simulador. El usuario define una población —tamaño de hasta "
        "diez mil perfiles, departamento o mezcla nacional, rango de edades, intervalo entre "
        "dosis, fabricante y proporción en grupo priorizado— y la interfaz genera los perfiles "
        "y los envía al endpoint de lote, que los evalúa en paralelo con una goroutine por "
        "perfil. El resultado responde la pregunta operativa de una campaña: cuál es la "
        "deserción media esperada, cuántas personas desertarían y cuántas deben priorizarse por "
        "estar en riesgo alto. Sobre diez corridas de dos mil perfiles, la mediana fue de "
        "7.54 milisegundos —3.8 microsegundos por perfil— con un rango de 4.25 a 22.86 "
        "milisegundos: la dispersión procede de la recolección de basura de Go y de la "
        "contención con las demás peticiones, no del tamaño del lote.")
    figura(doc, "21_spa_entrenamiento.png",
           "Figura 12. Resultados del entrenamiento distribuido y simulación de una población "
           "configurada desde la interfaz.")
    doc.add_page_break()

    h(doc, "12.3 Panel de administración", 2)
    parr(doc,
        "El panel reúne las métricas del clúster que el enunciado pide exponer: latencia del "
        "servicio con sus percentiles, uso de CPU, memoria y goroutines del proceso de la API, "
        "número de nodos del clúster con la duración y la pérdida del último entrenamiento, "
        "clientes conectados en tiempo real, estado de cada componente del despliegue y los "
        "últimos cincuenta eventos del servicio (inicios de sesión, tokens rechazados, "
        "predicciones, lotes y conexiones WebSocket).")
    parr(doc,
        "Los percentiles no se calculan en el navegador sino en el propio servicio, que "
        "mantiene la ventana de peticiones atendidas. El uso de CPU lo mide una goroutine que "
        "cada dos segundos lee /proc/self/stat dentro del contenedor, y los eventos se guardan en "
        "un búfer circular protegido con un mutex, porque lo escriben varias goroutines a la "
        "vez. Los logs solo se entregan al rol administrador: pueden revelar la actividad de "
        "otros usuarios, y el rol analista no los necesita.")
    figura(doc, "18_spa_panel.png",
           "Figura 13. Panel de administración capturado bajo carga (lotes sucesivos de 10,000 "
           "perfiles): latencia, caché, CPU, memoria, nodos del clúster, componentes y logs.")
    doc.add_page_break()

    h(doc, "13. INTEGRACIÓN CON LA API Y POLÍTICAS DE SEGURIDAD", 1)
    parr(doc,
        "La integración entre el frontend y la API coordinadora se resolvió con un servidor "
        "nginx que cumple dos funciones a la vez: publica los archivos estáticos de la "
        "aplicación y actúa como proxy inverso hacia la API por la red interna de Docker.")
    parr(doc,
        "La consecuencia de esta decisión es que el navegador ve un único origen. Durante la "
        "PC4 la API respondía con una cabecera Access-Control-Allow-Origin abierta a "
        "cualquier origen, lo que resulta aceptable para probar con herramientas de línea de "
        "comandos pero no para un despliegue real: cualquier página de terceros podría emitir "
        "peticiones autenticadas si lograra hacerse con el token. Al servir la interfaz y la "
        "API bajo el mismo origen, el token no viaja nunca en una petición entre orígenes "
        "distintos y la política permisiva deja de ser necesaria. En consecuencia, la API ya no "
        "emite Access-Control-Allow-Origin: *; solo habilita CORS para un origen concreto si se "
        "define la variable CORS_ORIGEN, y el secreto de firma de los JWT puede fijarse con "
        "JWT_SECRETO sin modificar el código.")
    parr(doc,
        "El canal WebSocket también quedó protegido. En la PC4 cualquier cliente podía "
        "conectarse a /ws y recibir las predicciones difundidas, lo que contradecía la "
        "restricción de que solo los usuarios autenticados consulten el modelo. Como el "
        "navegador no permite añadir la cabecera Authorization a un WebSocket, el cliente "
        "presenta el token como subprotocolo (Sec-WebSocket-Protocol: jwt, <token>); la API "
        "valida la firma y la vigencia antes de promover la conexión, responde 401 si no es "
        "válido y confirma el subprotocolo jwt según el RFC 6455. Llevar el token en el "
        "subprotocolo, y no en la URL, evita que quede escrito en los registros de acceso del "
        "proxy.")
    parr(doc,
        "Por último, se redujo la superficie expuesta en el anfitrión. La interfaz web es el único "
        "servicio publicado hacia la red; la API, MongoDB y Redis solo escuchan en 127.0.0.1, "
        "suficiente para las pruebas con Postman y la inspección local, pero inaccesibles desde "
        "otra máquina.")
    tabla(doc, ["Control", "PC4", "TB2"], [
        ["CORS de la API", "Access-Control-Allow-Origin: *", "sin CORS (mismo origen) o un origen explícito"],
        ["Canal /ws", "abierto, sin autenticación", "JWT obligatorio vía subprotocolo"],
        ["Puertos de API, MongoDB y Redis", "abiertos en todas las interfaces", "solo 127.0.0.1"],
        ["Logs del servicio", "no expuestos", "solo para el rol administrador"],
    ], [2.0, 2.0, 2.2])

    h(doc, "13.1 Cabeceras de seguridad aplicadas", 2)
    tabla(doc, ["Cabecera", "Valor", "Qué previene"], [
        ["Content-Security-Policy", "default-src 'self'", "Inyección de recursos externos"],
        ["X-Frame-Options", "DENY", "Secuestro de clics en un marco"],
        ["X-Content-Type-Options", "nosniff", "Interpretación errónea del tipo MIME"],
        ["Referrer-Policy", "strict-origin-when-cross-origin", "Fuga de rutas internas"],
        ["server_tokens", "off", "Divulgación de la versión del servidor"],
    ], [2.0, 2.3, 1.9])

    parr(doc,
        "La política de seguridad de contenido restringe el origen de los scripts al propio "
        "servidor. Esto obligó a que la aplicación no cargue ninguna biblioteca desde una red "
        "de distribución externa: React y la biblioteca de gráficos se empaquetan en la "
        "compilación y se sirven desde el mismo contenedor. Es una restricción que conviene "
        "asumir desde el principio, porque relajarla más tarde suele terminar en una política "
        "que admite 'unsafe-inline' y deja de proteger. La única excepción es la ruta /swagger: "
        "Swagger UI se carga desde unpkg.com y arranca con un script en línea, por lo que esa "
        "ruta declara su propia política, limitada a ese origen. Sin ella, la documentación "
        "servida a través del proxy quedaba en blanco porque el navegador bloqueaba sus scripts.")

    h(doc, "13.2 Enrutamiento del canal WebSocket", 2)
    parr(doc,
        "El proxy requiere una configuración específica para el canal en tiempo real: la "
        "promoción de la conexión HTTP exige reenviar las cabeceras Upgrade y Connection, y "
        "el tiempo de espera de lectura debe superar el intervalo entre latidos. Con los "
        "valores por omisión de nginx la conexión se cerraría cada sesenta segundos y el "
        "cliente entraría en un ciclo de reconexión permanente. Se fijó una hora de "
        "tolerancia, con holgura sobre los quince segundos que separan dos latidos "
        "consecutivos.")
    tabla(doc, ["Ruta", "Destino", "Tratamiento"], [
        ["/", "archivos estáticos", "try_files con regreso a index.html"],
        ["/assets/", "archivos estáticos", "caché de un año, nombres con huella"],
        ["/api/", "api:8080", "proxy HTTP, espera de 30 s"],
        ["/ws", "api:8080", "promoción de protocolo, espera de 3600 s"],
        ["/swagger", "api:8080", "documentación OpenAPI, con CSP propia para Swagger UI"],
    ], [1.3, 1.8, 3.1])
    doc.add_page_break()

    h(doc, "14. EVALUACIÓN EXPERIMENTAL", 1)
    parr(doc,
        "La evaluación se ejecutó contra el sistema desplegado y a través del proxy que sirve "
        "la interfaz, es decir, por el mismo camino que recorre un usuario real. Medir "
        "directamente contra la API habría dado cifras mejores, pero no representaría la "
        "experiencia efectiva: el salto adicional del proxy forma parte del sistema que se "
        "entrega. El script scripts/evaluacion_experimental.py reproduce la medición completa "
        "y deja su salida en docs/salida_evaluacion_tb2.txt.")

    h(doc, "14.1 Latencia del servicio", 2)
    tabla(doc, ["Métrica", "Valor"], [
        ["Solicitudes medidas", "{LAT_TB2['n']}"],
        ["Media", "{LAT_TB2['media']:.2f} ms"],
        ["Mediana", "{LAT_TB2['mediana']:.2f} ms"],
        ["Percentil 95", "{LAT_TB2['p95']:.2f} ms"],
        ["Percentil 99", "{LAT_TB2['p99']:.2f} ms"],
        ["Máximo observado", "{LAT_TB2['max']:.2f} ms"],
    ], [2.6, 2.0])
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("El percentil 99 es de {LAT_TB2['p99']:.2f} ms, aproximadamente "
                  "{100 / LAT_TB2['p99']:.0f} veces inferior al umbral de 100 ms que "
                  "establece el enunciado. El requisito se cumple incluso atravesando el "
                  "proxy y en el peor caso observado.")
    r.bold = True
    r.font.size = Pt(12)

    h(doc, "14.2 Procesamiento concurrente por lotes", 2)
    parr(doc,
        "El endpoint de lote reparte las solicitudes entre goroutines y espera a todas con un "
        "grupo de sincronización. La medición permite observar el efecto del paralelismo con "
        "claridad: el coste por perfil disminuye a medida que crece el lote.")
    tabla(doc, ["Perfiles en el lote", "Tiempo total", "Coste por perfil"], [
{filas_lotes}    ], [1.9, 1.7, 1.8])
    parr(doc,
        "El coste por perfil baja {mejora:.1f} veces entre el lote de diez y el de mil. Dos "
        "factores lo explican: el viaje de red se amortiza entre más elementos, y el cálculo "
        "se reparte entre los núcleos disponibles en lugar de ejecutarse en secuencia. Es la "
        "misma idea que sostiene el entrenamiento distribuido, aplicada ahora a la inferencia.")

    h(doc, "14.3 Verificación funcional", 2)
    tabla(doc, ["Comprobación", "Resultado esperado", "Obtenido"], [
        ["Interfaz servida", "HTTP 200", "HTTP {EV['spa']['codigo']}"],
        ["Predicción sin token", "HTTP 401", "HTTP {EV['acceso']['sin_token']}"],
        ["Credenciales incorrectas", "HTTP 401", "HTTP {EV['acceso']['credenciales_malas']}"],
        ["Credenciales válidas", "HTTP 200 con token", "HTTP {EV['acceso']['login']}"],
        ["Edad fuera de rango", "HTTP 400", "HTTP 400"],
        ["Caché: primera consulta", "resuelve en el modelo", "desde_cache = false"],
        ["Caché: segunda consulta", "resuelve en Redis", "desde_cache = true"],
    ], [2.2, 2.2, 1.8])
    parr(doc,
        "Las dos comprobaciones de caché consultan un perfil generado al azar en cada "
        "ejecución, por la razón metodológica explicada en la sección 10.")

    figura(doc, "14_evaluacion_tb2.png",
           "Figura 14. Evaluación experimental sobre el sistema desplegado.")
    doc.add_page_break()

    h(doc, "14.4 Respuesta a la pregunta de impacto social", 2)
    parr(doc,
        "La pregunta que el proyecto se comprometió a responder desde el primer entregable "
        "es: ¿qué perfiles de población tienen mayor probabilidad de abandonar el esquema de "
        "vacunación antes de completar la tercera dosis, y si residen en Lima o en el resto del "
        "país, de modo que el Ministerio de Salud pueda focalizar las campañas de seguimiento?")
    parr(doc,
        "Para responderla con el sistema en funcionamiento se construyeron cinco poblaciones "
        "de ciento veinte perfiles cada una, que difieren únicamente en los factores que el "
        "modelo identifica como determinantes, y se consultó la probabilidad media de cada "
        "grupo a través de la API.")
    tabla(doc, ["Grupo poblacional", "Probabilidad media de deserción"], [
{filas_impacto}    ], [3.6, 2.4])
    parr(doc,
        "El grupo de mayor riesgo es el de menores de dieciocho años fuera de Lima, con una "
        "probabilidad {brecha:.1f} veces la del grupo de menor riesgo. El hallazgo es "
        "accionable: si los recursos de seguimiento alcanzan para contactar a una fracción de "
        "la población, conviene dirigirlos primero a la población adolescente de los "
        "departamentos distintos de Lima.")
    parr(doc,
        "Conviene señalar el límite de esta conclusión. El modelo recupera el 57.1 % de los "
        "casos de deserción, de modo que cerca de cuatro de cada diez personas que "
        "efectivamente abandonan no serían señaladas. El sistema sirve para priorizar cuando "
        "los recursos son menores que la población objetivo, no para sustituir una estrategia "
        "de cobertura universal.")
    parr(doc,
        "Hay un segundo límite, de alcance geográfico. El modelo distingue la residencia en "
        "Lima de la residencia en el resto del país, pero no entre departamentos: todos los "
        "departamentos distintos de Lima comparten el mismo coeficiente. Por eso la respuesta se "
        "formula en esos términos y no como un ranking departamental; obtenerlo exige añadir "
        "variables por departamento o región natural al vector de características (véase "
        "Recomendaciones). La vista de simulación de la interfaz (sección 12.2) permite repetir "
        "este análisis con cualquier población definida por el usuario.")
    figura(doc, "15_impacto_social.png",
           "Figura 15. Medición del impacto social sobre el sistema en funcionamiento.")
    doc.add_page_break()

    figura(doc, "19_spa_impacto.png",
           "Figura 16. Panel de impacto social de la interfaz, con las cifras del padrón.")
    doc.add_page_break()

    h(doc, "15. VIDEO DE PRESENTACIÓN", 1)
    parr(doc,
        "El video de presentación recorre la solución de extremo a extremo con la "
        "participación de los tres integrantes, dentro del máximo de seis minutos que "
        "fija el enunciado. Su guion sigue el recorrido natural del sistema: el problema "
        "y el dataset, la carga concurrente y el entrenamiento distribuido, la API y las "
        "bases de datos, la interfaz en funcionamiento y la respuesta a la pregunta de "
        "impacto social. Las tres demostraciones se hacen sobre el sistema en ejecución, "
        "no sobre capturas, y cada integrante interviene en más de un tramo para que su "
        "participación quede acreditada. El guion completo, con el texto de cada tramo, "
        "está versionado en docs/GUION_VIDEO_TB2.md, y la presentación de apoyo de doce "
        "diapositivas en docs/presentacion/CC65_TB2_Presentacion.pptx.")
    tabla(doc, ["Tramo", "Contenido", "Responsable"], [
        ["0:00 – 1:00", "Problema, dataset, pregunta de impacto y arquitectura", "Ricardo Rivas"],
        ["1:00 – 1:20", "Parte A: carga concurrente de 93.6 M registros", "Ricardo Rivas"],
        ["1:20 – 1:50", "Parte B: entrenamiento distribuido en cuatro nodos", "Yago Caldas"],
        ["1:50 – 2:20", "Parte C: API, bases de datos y Docker Compose", "Yago Caldas"],
        ["2:20 – 2:45", "Parte D en vivo: predicción y flujo por WebSocket", "Yago Caldas"],
        ["2:45 – 3:10", "Parte D en vivo: entrenamiento y simulador de poblaciones", "Andre Chipana"],
        ["3:10 – 3:30", "Parte D en vivo: panel del clúster y seguridad", "Andre Chipana"],
        ["3:30 – 3:50", "Impacto social y límites del modelo", "Andre Chipana"],
        ["3:50 – 4:05", "Gestión: Git Flow y tablero Kanban", "Ricardo Rivas"],
        ["4:05 – 4:25", "Conclusiones", "Los tres integrantes"],
    ], [1.3, 3.5, 1.4])
    parr(doc, "Enlace al video: {VIDEO}", cursiva=True)
    doc.add_page_break()
'''


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fuente = BASE.read_text(encoding="utf-8")

    # ---- 1. Salida y textos propios del TB2 ----
    fuente = fuente.replace(
        '"1ACC0065_PC4_202620_Informe_U202412543.docx"',
        '"1ACC0065_TB2_202620_Informe_U202412543.docx"')
    fuente = fuente.replace('cen("Entregable 2 — PC4", 14, True, 0)',
                            'cen("Entregable 3 — TB2 (Trabajo Final)", 14, True, 0)')

    # ---- 2. Renumerar las secciones finales para dejar sitio a las nuevas ----
    # 12→16 conclusiones, 13→17 recomendaciones, 15→18 bibliografía, 14→19 anexos.
    # El enunciado ordena la bibliografía antes de los anexos; el bloque se
    # reubica más abajo (paso 9).
    for viejo, nuevo in (
        ('"12. CONCLUSIONES"', '"16. CONCLUSIONES"'),
        ('"13. RECOMENDACIONES"', '"17. RECOMENDACIONES"'),
        ('"14. ANEXOS"', '"19. ANEXOS"'),
        ('"15. BIBLIOGRAFÍA"', '"18. BIBLIOGRAFÍA"'),
    ):
        if viejo not in fuente:
            raise SystemExit(f"No se encontró la sección {viejo} en el generador base")
        fuente = fuente.replace(viejo, nuevo)

    # ---- 3. Insertar las secciones del TB2 antes de las conclusiones ----
    ancla = '    h(doc, "16. CONCLUSIONES", 1)'
    if ancla not in fuente:
        raise SystemExit("No se encontró el punto de inserción de las secciones del TB2")
    fuente = fuente.replace(ancla, bloque_tb2() + "\n" + ancla, 1)

    # ---- 4. Ampliar el índice ----
    viejo_idx = ('        "12. Conclusiones", "13. Recomendaciones", '
                 '"14. Anexos", "15. Bibliografía",')
    nuevo_idx = '''        "12. Desarrollo del frontend web",
        "   12.1 Módulos de la interfaz",
        "   12.2 Entrenamiento y simulación",
        "   12.3 Panel de administración",
        "13. Integración con la API y políticas de seguridad",
        "   13.1 Cabeceras de seguridad aplicadas",
        "   13.2 Enrutamiento del canal WebSocket",
        "14. Evaluación experimental",
        "   14.1 Latencia del servicio",
        "   14.2 Procesamiento concurrente por lotes",
        "   14.3 Verificación funcional",
        "   14.4 Respuesta a la pregunta de impacto social",
        "15. Video de presentación",
        "16. Conclusiones", "17. Recomendaciones",
        "18. Bibliografía", "19. Anexos",'''
    if viejo_idx not in fuente:
        raise SystemExit("No se encontró la lista del índice")
    fuente = fuente.replace(viejo_idx, nuevo_idx, 1)

    # ---- 5. Ajustar las menciones a la PC4 en los textos heredados ----
    fuente = fuente.replace(
        '"5. DESARROLLO — ENTREGABLE 1 (PC3) CON CORRECCIONES"',
        '"5. DESARROLLO — ENTREGABLES 1 Y 2 (PC3 Y PC4) CON CORRECCIONES"')
    fuente = fuente.replace(
        '"5. Desarrollo — Entregable 1 (PC3) con correcciones"',
        '"5. Desarrollo — Entregables 1 y 2 (PC3 y PC4) con correcciones"')
    fuente = fuente.replace("Objetivos específicos de la PC4",
                            "Objetivos específicos del trabajo final")

    # ---- 6. Reescribir el resumen para el entregable final ----
    viejo_res = (
        '        "Este informe documenta el segundo entregable (PC4) del Trabajo Final del curso CC65. "\n'
        '        "Conforme indica el enunciado, incorpora los puntos del entregable anterior con sus "\n'
        '        "correcciones y añade los componentes desarrollados en esta etapa: la distribución del "\n'
        '        "cómputo en un clúster de nodos, la API coordinadora REST y WebSocket, la implementación "\n'
        '        "de los dos niveles de almacenamiento y el despliegue contenerizado del sistema completo.")'
    )
    nuevo_res = (
        '        "Este informe documenta el entregable final (TB2) del Trabajo Final del curso CC65 y, "\n'
        '        "conforme indica el enunciado, incorpora los dos entregables anteriores con sus "\n'
        '        "correcciones. El sistema queda completo en sus cuatro partes: el cargador concurrente, "\n'
        '        "el motor de entrenamiento distribuido, la API coordinadora REST y WebSocket con sus dos "\n'
        '        "niveles de almacenamiento, y la interfaz web que expone las predicciones en tiempo real "\n'
        '        "y comunica el impacto social de la solución.")'
    )
    if viejo_res not in fuente:
        raise SystemExit("No se encontró el primer párrafo del resumen")
    fuente = fuente.replace(viejo_res, nuevo_res, 1)

    # Tercer párrafo del resumen: cifras medidas en esta entrega.
    viejo_lat = (
        '        "El requisito de latencia que establece el enunciado —responder en menos de 100 "\n'
        '        f"milisegundos— se cumple con holgura: sobre {LAT[\'solicitudes\']} solicitudes consecutivas "\n'
        '        f"al servicio contenerizado, la latencia media fue de {LAT[\'media\']} ms y el percentil 99 "\n'
        '        f"de {LAT[\'p99\']} ms, aproximadamente dieciocho veces por debajo del umbral exigido.")'
    )
    nuevo_lat = (
        '        "El requisito de latencia que establece el enunciado —responder en menos de 100 "\n'
        f'        "milisegundos— se cumple con holgura. Medido a través del proxy que sirve la interfaz, "\n'
        f'        "es decir por el mismo camino que recorre un usuario real, sobre {LAT_TB2["n"]} solicitudes "\n'
        f'        "la latencia media fue de {LAT_TB2["media"]:.2f} ms y el percentil 99 de {LAT_TB2["p99"]:.2f} ms, "\n'
        f'        "unas {100 / LAT_TB2["p99"]:.0f} veces por debajo del umbral exigido.")\n'
        '    parr(doc,\n'
        '        "La evaluación experimental responde con datos la pregunta de impacto social planteada "\n'
        f'        "desde el primer entregable: la población adolescente fuera de Lima presenta una "\n'
        f'        "probabilidad de deserción {max(IMPACTO.values()) / min(IMPACTO.values()):.1f} veces superior a la del grupo de menor "\n'
        '        "riesgo, lo que permite dirigir la búsqueda activa donde más rinde.")'
    )
    if viejo_lat not in fuente:
        raise SystemExit("No se encontró el párrafo de latencia del resumen")
    fuente = fuente.replace(viejo_lat, nuevo_lat, 1)

    # ---- 6b. Conclusiones propias del entregable final ----
    ancla_c = '    h(doc, "16. CONCLUSIONES", 1)\n'
    extra_c = ancla_c + f'''    parr(doc,
        "El sistema quedó completo en las cuatro partes que define la arquitectura de "
        "referencia, desplegado con un solo comando y verificado de extremo a extremo: desde "
        "la carga concurrente de 93.6 millones de registros hasta la interfaz que un usuario "
        "final consulta en el navegador.")
    parr(doc,
        "Servir la interfaz y la API bajo un mismo origen resolvió a la vez un problema de "
        "integración y uno de seguridad. La política CORS abierta que la PC4 necesitaba para "
        "probar con herramientas externas dejó de ser necesaria, y el token de autenticación "
        "ya no viaja en peticiones entre orígenes distintos. La decisión de arquitectura y la "
        "decisión de seguridad resultaron ser la misma.")
    parr(doc,
        "El procesamiento por lotes muestra el beneficio del paralelismo con claridad: el "
        "coste por perfil cae {LOTES['10']['por_perfil_ms'] / LOTES['1000']['por_perfil_ms']:.1f} veces entre un lote de diez y uno de mil "
        "elementos. Es la misma idea que sostiene el entrenamiento distribuido, aplicada "
        "ahora al momento de la inferencia.")
    parr(doc,
        "La medición a través del proxy elevó el percentil 99 respecto de la medición directa "
        "contra la API, de 5.39 a {LAT_TB2['p99']:.2f} milisegundos. Reportar la cifra más alta es lo "
        "correcto: es la que experimenta el usuario, y sigue cumpliendo el requisito con un "
        "margen de {100 / LAT_TB2['p99']:.0f} veces.")
'''
    fuente = fuente.replace(ancla_c, extra_c, 1)

    # ---- 7. Añadir el enlace del video a los anexos ----
    fuente = re.sub(
        r'(h\(doc, "19\. ANEXOS", 1\)\n)',
        r'\1    parr(doc, "Video de presentación: ' + VIDEO + '")\n',
        fuente, count=1)

    # ---- 7b. Tablero Kanban y ramas al cierre del TB2 ----
    fuente = fuente.replace(
        '"06_tablero_kanban.png",\n'
        '           "Figura 9. Tablero Kanban con el seguimiento de las tareas del proyecto."',
        '"20_kanban_tb2.png",\n'
        '           "Figura 9. Tablero Kanban al cierre del TB2: catorce tareas completadas."')

    fuente = fuente.replace(
        '"El tablero Kanban de GitHub Projects registra doce tareas que cubren los tres "\n'
        '        "entregables. Al cierre de la PC4 figuran diez en la columna Done y dos en Todo, "\n'
        '        "correspondientes al frontend y la evaluación experimental del TB2.")',
        '"El tablero Kanban de GitHub Projects registra quince tareas que cubren los tres "\n'
        '        "entregables. Al cierre del TB2 figuran catorce en la columna Done; la única "\n'
        '        "pendiente es la grabación del video de presentación, que el equipo realiza "\n'
        '        "una vez congelado el código.")')

    # La tabla debe coincidir con las ramas que existen en el repositorio.
    fuente = fuente.replace(
        '["feature/informe-gaps", "Informe y evidencias", "PC3"],',
        '["feature/informe-pc3", "Informe y evidencias", "PC3"],')
    fuente = fuente.replace(
        '["feature/postman", "Colección de pruebas de la API", "PC4"],',
        '["feature/informe-pc4", "Informe y reporte de participación", "PC4"],\n'
        '        ["feature/postman", "Colección de pruebas de la API", "PC4"],\n'
        '        ["feature/evidencias-postman-kanban", "Evidencias de Postman y Kanban", "PC4"],\n'
        '        ["feature/frontend-spa", "Interfaz React, nginx, evaluación experimental", "TB2"],\n'
        '        ["feature/ajustes-finales-tb2", "Panel con CPU/nodos/logs, simulación, WS con JWT", "TB2"],')

    # ---- 7c. Corregir las cifras heredadas de la PC4 ----
    # Textos que la entrega anterior dejó escritos y que el TB2 contradice.

    # 4.2 — el tablero ya tiene quince tareas y catorce cerradas.
    viejo_42 = ('"El seguimiento se gestiona en un tablero Kanban público de GitHub Projects con doce "\n'
                '        "tareas, de las cuales diez se encuentran completadas al cierre de esta entrega.")')
    nuevo_42 = ('"El seguimiento se gestiona en un tablero Kanban público de GitHub Projects con quince "\n'
                '        "tareas, de las cuales catorce se encuentran completadas al cierre de esta entrega; "\n'
                '        "la restante es la grabación del video de presentación.")')
    if viejo_42 not in fuente:
        raise SystemExit("No se encontró el texto del Kanban en la sección 4.2")
    fuente = fuente.replace(viejo_42, nuevo_42, 1)

    # 4.3 — con el frontend ya son cuatro contenedores, y la latencia que
    # importa es la que mide el usuario a través del proxy.
    viejo_43 = ('"El servicio completo —API, base de datos y caché— se ejecuta en tres contenedores sobre "\n'
                '        "un equipo de escritorio, y atiende solicitudes con una latencia media de "\n'
                '        f"{LAT[\'media\']} milisegundos. Una institución pública puede desplegarlo sin adquirir "\n'
                '        "infraestructura especializada, lo que reduce la barrera de adopción.")')
    nuevo_43 = ('"El servicio completo —interfaz web, API, base de datos y caché— se ejecuta en cuatro "\n'
                '        "contenedores sobre un equipo de escritorio, y atiende las solicitudes del usuario "\n'
                f'        "final con una latencia media de {LAT_TB2["media"]:.2f} milisegundos medida a través del "\n'
                '        "proxy. Una institución pública puede desplegarlo sin adquirir infraestructura "\n'
                '        "especializada, lo que reduce la barrera de adopción.")')
    if viejo_43 not in fuente:
        raise SystemExit("No se encontró el texto de impacto económico en la sección 4.3")
    fuente = fuente.replace(viejo_43, nuevo_43, 1)

    # 17 — la recomendación apuntaba al TB2, que es esta misma entrega.
    viejo_rec = ('"Medir la latencia bajo carga concurrente antes del TB2. Las cifras actuales provienen de "\n'
                 '        "solicitudes secuenciales; un escenario con decenas de clientes simultáneos podría revelar "\n'
                 '        "contención que la prueba actual no expone.",')
    nuevo_rec = ('"Medir la latencia bajo carga concurrente en un entorno de producción, con una herramienta "\n'
                 '        "de pruebas de estrés como k6 o Locust. Las cifras de este informe provienen de "\n'
                 '        "solicitudes secuenciales y de lotes agrupados; un escenario con decenas de clientes "\n'
                 '        "simultáneos y sostenidos podría revelar contención que las pruebas actuales no exponen.",')
    if viejo_rec not in fuente:
        raise SystemExit("No se encontró la recomendación sobre carga concurrente")
    fuente = fuente.replace(viejo_rec, nuevo_rec, 1)

    # 18 — la tabla de evidencias y los comandos de reproducción.
    fuente = fuente.replace(
        '["capturas/", "Doce capturas de terminal de todas las etapas"],',
        '["salida_evaluacion_tb2.txt", "Evaluación experimental del sistema desplegado"],\n'
        '        ["evaluacion_tb2.json", "Resultados de la evaluación en formato legible por máquina"],\n'
        '        ["postman/", "Colección de doce solicitudes con aserciones de latencia"],\n'
        '        ["salida_gitflow.txt", "Historial de ramas y fusiones (git log --graph)"],\n'
        f'        ["capturas/", "{len(list((DOCS / "capturas").glob("*.png")))} capturas: terminal, interfaz web, Kanban y Git Flow"],')

    fuente = fuente.replace(
        'r = p.add_run("docker compose up -d --build\\n"\n'
        '                  "bash scripts/pruebas_api.sh http://localhost:8090\\n"\n'
        '                  "python scripts/prueba_websocket.py localhost 8090")',
        'r = p.add_run("docker compose up -d --build\\n"\n'
        '                  "# interfaz en http://localhost:3100  ·  API en http://localhost:8090\\n"\n'
        '                  "python scripts/evaluacion_experimental.py http://localhost:3100\\n"\n'
        '                  "python scripts/ejecutar_postman.py http://localhost:8090\\n"\n'
        '                  "bash scripts/pruebas_api.sh http://localhost:8090")')

    # Figura 11 — la latencia que muestra la captura.
    fuente = fuente.replace(
        '"Redis en 0.26 milisegundos.")',
        '"Redis en 0.44 milisegundos.")')

    # ---- 7d. Evitar que las conclusiones de la PC4 repitan lo ya dicho ----
    # Los párrafos nuevos del TB2 ya cubren la latencia y el diseño diferido;
    # se conservan de la PC4 solo los que aportan algo distinto.
    viejo_concl = ('        f"El requisito de latencia se cumple con un margen amplio. Sobre {LAT[\'solicitudes\']} "\n'
                   '        f"solicitudes al servicio contenerizado, el percentil 99 fue de {LAT[\'p99\']} milisegundos "\n'
                   '        "frente al umbral de 100 que fija el enunciado. El margen no proviene de una optimización "\n'
                   '        "sofisticada sino de dos decisiones de diseño simples: mantener el modelo en memoria y "\n'
                   '        "diferir la persistencia a una goroutine posterior a la respuesta.",\n\n')
    if viejo_concl not in fuente:
        raise SystemExit("No se encontró la primera conclusión heredada")
    fuente = fuente.replace(viejo_concl, "", 1)

    viejo_concl2 = ('        "La separación entre la respuesta y los efectos secundarios es lo que permite cumplir el "\n'
                    '        "presupuesto de latencia. Escribir en MongoDB, actualizar la caché y difundir por "\n'
                    '        "WebSocket ocurre después de que el cliente ya recibió su respuesta. Si esas operaciones "\n'
                    '        "fueran síncronas, la latencia quedaría sujeta a la de la base de datos.",\n\n')
    nuevo_concl2 = ('        "La separación entre la respuesta y los efectos secundarios sostiene el presupuesto de "\n'
                    '        "latencia. Escribir en MongoDB, actualizar la caché y difundir por WebSocket ocurre "\n'
                    '        "después de que el cliente recibió su respuesta; si esas operaciones fueran síncronas, "\n'
                    '        "la latencia quedaría sujeta a la de la base de datos.",\n\n')
    if viejo_concl2 not in fuente:
        raise SystemExit("No se encontró la conclusión sobre efectos diferidos")
    fuente = fuente.replace(viejo_concl2, nuevo_concl2, 1)

    # ---- 7e. Correcciones de la revisión final del TB2 ----
    # Cada sustitución corrige una inconsistencia detectada al contrastar el
    # informe con el enunciado. Si el texto base cambia, se aborta en lugar
    # de generar un informe con la corrección omitida en silencio.
    def parchar(viejo, nuevo, que):
        nonlocal fuente
        if viejo not in fuente:
            raise SystemExit(f"No se encontró el texto a corregir: {que}")
        fuente = fuente.replace(viejo, nuevo, 1)

    # Carátula: título del documento y sección.
    parchar('cen("INFORME DE EVALUACIÓN DE DESEMPEÑO", 14, True, 12)',
            'cen("INFORME DEL TRABAJO FINAL", 14, True, 12)', "título de la carátula")
    parchar('cen("Sección: ……", 14, False, 12)',
            f'cen("Sección: {SECCION}", 14, False, 12)', "sección de la carátula")

    # 2 — el 27.06 % se calcula sobre las personas con trayectoria observable,
    # no sobre el padrón completo (8,339,819 / 30,968,883 sería 26.93 %).
    parchar(
        '"El análisis de los datos confirma la magnitud del fenómeno. De las 30,968,883 personas "\n'
        '        "registradas en el padrón nacional, 8,339,819 —el 27.06 %— no alcanzaron la tercera dosis "\n'
        '        "dentro de la ventana de observación pese a haber iniciado su esquema.")',
        '"El análisis de los datos confirma la magnitud del fenómeno. El padrón nacional registra "\n'
        '        "30,968,883 personas; tras excluir 152,534 por censura a la derecha —su ventana de "\n'
        '        "observación no alcanzaba para la tercera dosis—, quedan 30,816,349, de las cuales "\n'
        '        "8,339,819 —el 27.06 %— no completaron la tercera dosis pese a haber iniciado su esquema.")',
        "porcentaje de deserción de la sección 2")

    # 2 — el modelo distingue Lima del resto del país, no departamentos.
    parchar(
        '"de vacunación antes de completar la tercera dosis, y en qué departamentos se "\n'
        '                  "concentran, de modo que el Ministerio de Salud pueda focalizar las campañas de "\n'
        '                  "seguimiento donde el abandono es más probable?")',
        '"de vacunación antes de completar la tercera dosis, y si residen en Lima o en el resto "\n'
        '                  "del país, de modo que el Ministerio de Salud pueda focalizar las campañas de "\n'
        '                  "seguimiento donde el abandono es más probable?")',
        "pregunta de impacto social")

    # 3 — objetivos específicos propios del TB2.
    parchar(
        '"Documentar las evidencias de funcionamiento con datos de prueba y capturas de pantalla.",\n',
        '"Documentar las evidencias de funcionamiento con datos de prueba y capturas de pantalla.",\n'
        '        "Desarrollar una interfaz web SPA en React que permita consultar predicciones, "\n'
        '        "visualizar el entrenamiento, simular poblaciones con parámetros definidos por el "\n'
        '        "usuario y supervisar el clúster desde un panel de administración.",\n'
        '        "Integrar el frontend con la API coordinadora bajo un único origen, aplicando "\n'
        '        "políticas de seguridad: cabeceras HTTP, JWT también en el canal WebSocket y "\n'
        '        "reducción de los puertos expuestos.",\n'
        '        "Evaluar experimentalmente el sistema desplegado y responder con datos la pregunta "\n'
        '        "de impacto social.",\n',
        "objetivos específicos")

    # 3 — coherente con la aclaración de la sección 7.
    parchar('"milisegundos y actúe como coordinadora del clúster.",',
            '"milisegundos y actúe como punto de coordinación del sistema y de sus métricas.",',
            "objetivo de la API")

    # 5 — introducción heredada que hablaba de la PC4.
    parchar(
        '"El enunciado establece que el informe de la PC4 debe contener el entregable anterior con "\n'
        '        "sus correcciones. Esta sección resume los componentes desarrollados en la PC3, cuyas "',
        '"El enunciado establece que el informe final debe contener los entregables anteriores con "\n'
        '        "sus correcciones. Esta sección resume los componentes desarrollados en la PC3; las "\n'
        '        "secciones 6 a 11 corresponden a la PC4, ya corregida. Las cifras de la PC3 "',
        "introducción de la sección 5")

    # 7 — la coordinación TCP la hace el proceso coordinador, no la API.
    parchar(
        '"La API cumple la doble función que describe el enunciado: expone el modelo entrenado como "\n'
        '        "servicio web y actúa como coordinadora del clúster. Está escrita en Go sobre la "\n'
        '        "biblioteca estándar, sin frameworks externos.")',
        '"La API expone el modelo entrenado como servicio web y es el punto de coordinación del "\n'
        '        "sistema: concentra la autenticación, la persistencia, la caché, la difusión en tiempo "\n'
        '        "real y las métricas del clúster. La orquestación TCP del entrenamiento la ejecuta un "\n'
        '        "proceso coordinador separado (sección 6), porque el entrenamiento es un trabajo por "\n'
        '        "lotes y no debe competir por CPU con un servicio que ha de responder en menos de 100 "\n'
        '        "ms; la API publica sus resultados mediante GET /api/entrenamiento. Está escrita en Go "\n'
        '        "sobre la biblioteca estándar, sin frameworks externos.")',
        "introducción de la sección 7")

    # 7.1 — /ws exige JWT y existe /api/entrenamiento.
    parchar('["GET", "/api/metricas", "Métricas de latencia, caché y modelo", "Sí"],\n'
            '        ["GET", "/ws", "Canal WebSocket en tiempo real", "No"],',
            '["GET", "/api/metricas", "Métricas de latencia, caché, CPU, nodos y logs", "Sí"],\n'
            '        ["GET", "/api/entrenamiento", "Curva de pérdida, métricas y speedup", "Sí"],\n'
            '        ["GET", "/ws", "Canal WebSocket en tiempo real", "Sí"],',
            "tabla de endpoints")

    # 7.5 — autenticación del canal.
    parchar(
        '"La especificación admite dos esquemas de URI: ws:// para conexiones sin cifrar, que es el "',
        '"Desde el TB2 el canal exige el mismo JWT que los endpoints REST, presentado como "\n'
        '        "subprotocolo en el handshake; el detalle se describe en la sección 13. "\n'
        '        "La especificación admite dos esquemas de URI: ws:// para conexiones sin cifrar, que es el "',
        "autenticación del WebSocket en 7.5")

    # 8.2 — referencia a un entregable que ya es este.
    parchar(
        '"sobre esos registros ilustra el tipo de consulta que el panel administrativo del frontend "\n'
        '        "consumirá en el siguiente entregable:")',
        '"sobre esos registros ilustra el tipo de consulta que habilita el índice idx_geo_riesgo:")',
        "texto de la sección 8.2")

    # 9 — servicios reales del docker-compose del TB2.
    parchar(
        '["api", "construida localmente", "8090 → 8080", "Coordinadora REST/WebSocket"],\n'
        '        ["mongodb", "mongo:7", "27017", "Almacenamiento persistente"],\n'
        '        ["redis", "redis:7-alpine", "6380 → 6379", "Caché de predicciones"],\n'
        '        ["coordinador", "construida localmente", "interno 9000", "Master del clúster (perfil)"],\n'
        '        ["nodo1..3", "construida localmente", "interno", "Nodos de cómputo (perfil)"],',
        '["web", "nginx (construida localmente)", "3100 → 80", "SPA y proxy inverso"],\n'
        '        ["api", "construida localmente", "127.0.0.1:8090 → 8080", "Coordinadora REST/WebSocket"],\n'
        '        ["mongodb", "mongo:7", "127.0.0.1:27017", "Almacenamiento persistente"],\n'
        '        ["redis", "redis:7-alpine", "127.0.0.1:6380 → 6379", "Caché de predicciones"],\n'
        '        ["coordinador", "construida localmente", "interno 9000", "Master del clúster (perfil)"],\n'
        '        ["nodo1..4", "construida localmente", "interno", "Nodos de cómputo (perfil)"],',
        "tabla de servicios de Docker Compose")
    parchar(
        '"exponer ese tráfico al anfitrión: solo la API publica puertos hacia el exterior.")',
        '"exponer ese tráfico al anfitrión. El perfil declara el coordinador y cuatro nodos con la "\n'
        '        "misma configuración de la ejecución reportada en la sección 6 (300 rondas, tasa de "\n'
        '        "aprendizaje 2.0, tres hilos por nodo). Hacia la red solo se publica la interfaz web; la "\n'
        '        "API, MongoDB y Redis escuchan únicamente en 127.0.0.1.")',
        "texto de puertos de la sección 9")
    parchar(
        '"Figura 7. Servicios desplegados con Docker Compose y direcciones de la red interna.")',
        '"Figura 7. Los cuatro servicios del despliegue en estado healthy, los servicios "\n'
        '           "declarados (incluido el perfil de entrenamiento con cuatro nodos) y las direcciones "\n'
        '           "de la red interna.")',
        "leyenda de la figura 7")

    # 10 — la tabla resume el script de once pruebas; Postman tiene doce.
    parchar(
        '"depende de una herramienta gráfica y puede repetirse en una canalización automatizada.")',
        '"depende de una herramienta gráfica y puede repetirse en una canalización automatizada. "\n'
        '        "La tabla siguiente resume las once comprobaciones de ese script.")',
        "introducción de la tabla de pruebas")
    parchar(
        '"Las solicitudes séptima y octava merecen una precisión metodológica. Están destinadas a "',
        '"La prueba de caché (fila 7) merece una precisión metodológica. Está destinada a "',
        "referencia a las pruebas de caché")

    # 11 — Git Flow descrito tal como ocurrió, con su evidencia.
    parchar(
        '"El desarrollo sigue Git Flow. Las ramas de esta entrega se integraron a la rama principal "\n'
        '        "mediante confirmaciones de fusión sin avance rápido, de modo que el grafo del historial "\n'
        '        "conserva visible la estructura de ramas.")',
        '"El desarrollo se organizó en ramas de funcionalidad feature/* integradas mediante "\n'
        '        "confirmaciones de fusión sin avance rápido, de modo que el grafo del historial conserva "\n'
        '        "visible la estructura de ramas (figura 10). En la PC3 las ramas se integraban en "\n'
        '        "develop; durante la PC4 y el inicio del TB2 se fusionaron directamente en main y "\n'
        '        "develop quedó rezagada. Al cierre del TB2 se restableció el flujo de Git Flow: develop "\n'
        '        "se sincronizó con main, la rama feature/ajustes-finales-tb2 se creó desde develop y "\n'
        '        "se integra en develop, que a su vez se fusiona en main como versión de entrega.")',
        "descripción de Git Flow")
    parchar(
        '"Figura 9. Tablero Kanban al cierre del TB2: catorce tareas completadas.")',
        '"Figura 9. Tablero Kanban al cierre del TB2: catorce tareas completadas.")\n'
        '    doc.add_page_break()\n'
        '    figura(doc, "23_gitflow.png",\n'
        '           "Figura 10. Historial de versiones: ramas feature/* fusionadas sin avance rápido.")',
        "figura del historial de Git")

    # 12+ — las figuras de la interfaz se desplazan una posición por la de Git.
    for n in range(16, 9, -1):
        fuente = fuente.replace(f'"Figura {n}. ', f'"Figura {n + 1}. ')
    # La figura 10 del historial se renumeró a 11 en el bucle; se restituye.
    fuente = fuente.replace('"Figura 11. Historial de versiones', '"Figura 10. Historial de versiones')

    # 16 — conclusión propia de la interfaz y la seguridad del TB2.
    parchar(
        '    parr(doc,\n'
        '        "Servir la interfaz y la API bajo un mismo origen resolvió a la vez un problema de "',
        '    parr(doc,\n'
        '        "La interfaz cubre los módulos que pide el enunciado —acceso, predicción, resultados "\n'
        '        "de entrenamiento y simulación, panel de administración con CPU, nodos, latencia y "\n'
        '        "logs, e impacto social— y permite configurar la simulación con parámetros "\n'
        '        "ingresados por el usuario, que la API evalúa en paralelo con una goroutine por "\n'
        '        "perfil.")\n'
        '    parr(doc,\n'
        '        "Servir la interfaz y la API bajo un mismo origen resolvió a la vez un problema de "',
        "conclusión de la interfaz")

    # 17 — recomendación sobre el alcance geográfico del modelo.
    parchar(
        '"Incorporar pruebas automatizadas sobre los clientes de MongoDB y Redis. Ambos "',
        '"Añadir variables por departamento o región natural al vector de características. El "\n'
        '        "modelo actual solo distingue Lima del resto del país, lo que impide ordenar los "\n'
        '        "departamentos por riesgo de deserción, que es la información que necesitaría una "\n'
        '        "dirección regional de salud.",\n\n'
        '        "Incorporar pruebas automatizadas sobre los clientes de MongoDB y Redis. Ambos "',
        "recomendación geográfica")

    # 19 — anexos: video, participación y Swagger tras el proxy.
    parchar('["Documentación Swagger", "http://localhost:8090/swagger (con el stack desplegado)"],',
            '["Documentación Swagger", "http://localhost:3100/swagger (a través de la interfaz)"],',
            "enlace de Swagger en anexos")
    parchar('["Video de presentación", "Pendiente (entregable TB2)"],',
            f'["Video de presentación", "{VIDEO}"],\n'
            '        ["Reporte de participación", "CC65-Participación-202620-TB2.docx (entregado junto al informe y versionado en el repositorio)"],',
            "fila del video en anexos")

    # 18 — bibliografía en orden alfabético (APA 7), con URL y las fuentes de la interfaz.
    ini_b = fuente.index('    for b in [\n        "Fette, I.')
    fin_b = fuente.index('    ]:\n        p = doc.add_paragraph(b)', ini_b)
    referencias = [
        "Donovan, A. A. A., & Kernighan, B. W. (2015). The Go programming language. "
        "Addison-Wesley Professional.",
        "Fette, I., & Melnikov, A. (2011). The WebSocket protocol (RFC 6455). Internet "
        "Engineering Task Force. https://www.rfc-editor.org/rfc/rfc6455",
        "Jones, M., Bradley, J., & Sakimura, N. (2015). JSON Web Token (JWT) (RFC 7519). Internet "
        "Engineering Task Force. https://www.rfc-editor.org/rfc/rfc7519",
        "Li, M., Andersen, D. G., Park, J. W., Smola, A. J., Ahmed, A., Josifovski, V., Long, J., "
        "Shekita, E. J., & Su, B. Y. (2014). Scaling distributed machine learning with the "
        "parameter server. En 11th USENIX Symposium on Operating Systems Design and "
        "Implementation (OSDI 14) (pp. 583–598). USENIX Association. "
        "https://www.usenix.org/conference/osdi14/technical-sessions/presentation/li_mu",
        "Meta Platforms, Inc. (2024). React: The library for web and native user interfaces "
        "(versión 18). https://react.dev/",
        "Ministerio de Salud del Perú. (2025). Vacunación contra COVID-19 – Ministerio de Salud – "
        "MINSA [Conjunto de datos]. Plataforma Nacional de Datos Abiertos. "
        "https://www.datosabiertos.gob.pe/dataset/vacunación-contra-covid-19-ministerio-de-salud-minsa",
        "MongoDB, Inc. (2024). MongoDB wire protocol. "
        "https://www.mongodb.com/docs/manual/reference/mongodb-wire-protocol/",
        "NGINX. (2024). WebSocket proxying. https://nginx.org/en/docs/http/websocket.html",
        "OWASP Foundation. (2024). HTTP security response headers cheat sheet. "
        "https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html",
        "Redis Ltd. (2024). Redis serialization protocol specification. "
        "https://redis.io/docs/latest/develop/reference/protocol-spec/",
        "VoidZero Inc. (2024). Vite: Next generation frontend tooling. https://vite.dev/",
    ]
    fuente = (fuente[:ini_b] + "    for b in [\n"
              + "".join(f"        {r!r},\n" for r in referencias)
              + fuente[fin_b:])

    # ---- 9. Orden del enunciado: resumen antes del índice, bibliografía antes de anexos ----
    i_idx = fuente.index("    # ---------------- ÍNDICE ----------------")
    i_res = fuente.index("    # ---------------- 1. RESUMEN ----------------")
    i_pro = fuente.index("    # ---------------- 2. PROBLEMA ----------------")
    fuente = (fuente[:i_idx] + fuente[i_res:i_pro] + fuente[i_idx:i_res] + fuente[i_pro:])

    i_anx = fuente.index("    # ---------------- 14. ANEXOS ----------------")
    i_bib = fuente.index("    # ---------------- 15. BIBLIOGRAFÍA ----------------")
    i_fin = fuente.index("    doc.save(SALIDA)")
    bloque_bib = fuente[i_bib:i_fin].rstrip("\n") + "\n    doc.add_page_break()\n\n"
    fuente = fuente[:i_anx] + bloque_bib + fuente[i_anx:i_bib] + "\n" + fuente[i_fin:]

    # ---- 8. Ejecutar el generador transformado ----
    tmp = RAIZ / "scripts" / "_informe_tb2_generado.py"
    io.open(tmp, "w", encoding="utf-8").write(fuente)
    os.environ["INFORME_SALIDA"] = str(SALIDA)
    try:
        import runpy
        runpy.run_path(str(tmp), run_name="__main__")
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
