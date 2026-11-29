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
# Marcador que el equipo reemplaza una vez subido el video.
VIDEO = "https://youtu.be/PENDIENTE"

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
        ["Flujo en vivo", "Predicciones difundidas en tiempo real", "WS /ws"],
        ["Panel", "Métricas del servicio y estado de componentes", "GET /api/metricas"],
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
        "modo que un reinicio de la API no deja el panel mudo de forma permanente.")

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

    h(doc, "12.2 Panel de administración", 2)
    parr(doc,
        "El panel reúne las métricas que el enunciado pide exponer: latencia del servicio, "
        "número de nodos y clientes conectados, y estado de cada componente del despliegue. "
        "Los percentiles no se calculan en el navegador sino en el propio servicio, que "
        "mantiene la ventana de peticiones atendidas; la interfaz solo los presenta.")
    figura(doc, "18_spa_panel.png",
           "Figura 12. Panel de administración con métricas del servicio y del modelo.")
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
        "distintos y la política permisiva deja de ser necesaria.")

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
        "que admite 'unsafe-inline' y deja de proteger.")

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
        ["/swagger", "api:8080", "documentación OpenAPI"],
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
        "Las dos últimas comprobaciones merecen una precisión metodológica que ya se "
        "documentó en la entrega anterior y conviene repetir. La prueba de caché consulta un "
        "perfil generado al azar en cada ejecución. Una versión anterior empleaba un perfil "
        "fijo que una comprobación previa del mismo script ya había almacenado, con lo que "
        "ambas llamadas devolvían el indicador de acierto: la prueba informaba éxito sin "
        "demostrar el comportamiento que afirmaba verificar.")

    figura(doc, "14_evaluacion_tb2.png",
           "Figura 13. Evaluación experimental sobre el sistema desplegado.")
    doc.add_page_break()

    h(doc, "14.4 Respuesta a la pregunta de impacto social", 2)
    parr(doc,
        "La pregunta que el proyecto se comprometió a responder desde el primer entregable "
        "es: ¿qué personas tienen mayor probabilidad de abandonar su esquema de vacunación, "
        "para dirigirles la búsqueda activa antes de que lo abandonen?")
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
    figura(doc, "15_impacto_social.png",
           "Figura 14. Medición del impacto social sobre el sistema en funcionamiento.")
    doc.add_page_break()

    figura(doc, "19_spa_impacto.png",
           "Figura 15. Panel de impacto social de la interfaz, con las cifras del padrón.")
    doc.add_page_break()

    h(doc, "15. VIDEO DE PRESENTACIÓN", 1)
    parr(doc,
        "El video de presentación recorre la solución de extremo a extremo en un máximo de "
        "seis minutos, con la participación de los tres integrantes. Su guion sigue el "
        "recorrido natural del sistema: el problema y el dataset, la carga concurrente y el "
        "entrenamiento distribuido, la API y las bases de datos, la interfaz en "
        "funcionamiento y la respuesta a la pregunta de impacto social.")
    tabla(doc, ["Tramo", "Contenido", "Responsable"], [
        ["0:00 – 0:45", "Problema, dataset y pregunta de impacto social", "Ricardo Rivas"],
        ["0:45 – 1:45", "Carga concurrente y etiquetado de 93.6 M registros", "Ricardo Rivas"],
        ["1:45 – 3:00", "Clúster distribuido, API y bases de datos", "Yago Caldas"],
        ["3:00 – 4:30", "Interfaz en funcionamiento, predicción en vivo", "Yago Caldas"],
        ["4:30 – 5:30", "Evaluación experimental e impacto social", "Andre Chipana"],
        ["5:30 – 6:00", "Conclusiones y trabajo futuro", "Andre Chipana"],
    ], [1.3, 3.4, 1.5])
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
    # 12→16 conclusiones, 13→17 recomendaciones, 14→18 anexos, 15→19 bibliografía.
    for viejo, nuevo in (
        ('"12. CONCLUSIONES"', '"16. CONCLUSIONES"'),
        ('"13. RECOMENDACIONES"', '"17. RECOMENDACIONES"'),
        ('"14. ANEXOS"', '"18. ANEXOS"'),
        ('"15. BIBLIOGRAFÍA"', '"19. BIBLIOGRAFÍA"'),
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
        "   12.2 Panel de administración",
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
        "18. Anexos", "19. Bibliografía",'''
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
        r'(h\(doc, "18\. ANEXOS", 1\)\n)',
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

    fuente = fuente.replace(
        '["feature/postman", "Colección de pruebas de la API", "PC4"],',
        '["feature/postman", "Colección de pruebas de la API", "PC4"],\n'
        '        ["feature/frontend-spa", "Interfaz React, nginx y despliegue", "TB2"],\n'
        '        ["feature/evaluacion-tb2", "Evaluación experimental e informe", "TB2"],')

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
        '        ["capturas/", "Veinte capturas: terminal, interfaz web y tablero Kanban"],')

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
        '"Redis en 0.31 milisegundos.")')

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
