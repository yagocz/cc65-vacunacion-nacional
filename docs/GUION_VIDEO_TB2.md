# Guion del video de presentación — TB2

**Duración objetivo: 4:00 a 4:30.** Participan los tres integrantes (requisito
de la rúbrica: sin el video se afectan los demás ítems). Cada uno habla en dos
tramos para que se note la participación de todos.

La presentación de apoyo es `docs/presentacion/CC65_TB2_Presentacion.pptx`.
Cada diapositiva tiene en sus notas el texto de su tramo.

| Tramo | Diapositivas | Quién | Tiempo |
|---|---|---|---|
| 1. Problema, dataset y arquitectura | 1 – 3 | Ricardo Rivas | 0:00 – 1:00 |
| 2. Carga concurrente | 4 | Ricardo Rivas | 1:00 – 1:20 |
| 3. Entrenamiento distribuido | 5 | Yago Caldas | 1:20 – 1:50 |
| 4. API, bases de datos y Docker | 6 | Yago Caldas | 1:50 – 2:20 |
| 5. Demo: predicción en tiempo real | 7 (en vivo) | Yago Caldas | 2:20 – 2:45 |
| 6. Demo: entrenamiento y simulación | 8 (en vivo) | Andre Chipana | 2:45 – 3:10 |
| 7. Demo: panel y seguridad | 9 (en vivo) | Andre Chipana | 3:10 – 3:30 |
| 8. Impacto social | 10 | Andre Chipana | 3:30 – 3:50 |
| 9. Gestión: Git Flow y Kanban | 11 | Ricardo Rivas | 3:50 – 4:05 |
| 10. Conclusiones | 12 | Los tres | 4:05 – 4:25 |

Unas 150 palabras por minuto: cada tramo de 25 segundos son unas 60
palabras. Si se pasan de tiempo, recorten primero el tramo 4.

## Antes de grabar

```powershell
docker compose up -d --build
docker compose ps        # los cuatro servicios en (healthy)
```

Pestañas listas en el navegador, a pantalla completa y 1080p:

| Pestaña | URL |
|---|---|
| 1 | http://localhost:3100 — pantalla de acceso, sin iniciar sesión |
| 2 | http://localhost:3100/swagger |
| 3 | https://github.com/yagocz/cc65-vacunacion-nacional |
| 4 | https://github.com/users/yagocz/projects/1 |

Credenciales de prueba: `admin` / `minsa2026`.

Para que el panel tenga datos, hagan antes cinco o seis predicciones y una
simulación. Las diapositivas 7, 8 y 9 tienen capturas de respaldo; si la demo
en vivo falla, sigan con la captura y no paren la grabación.

---

## Tramo 1 · Ricardo — 0:00 a 1:00
**Diapositivas 1, 2 y 3**

> Hola, somos Ricardo Rivas, Yago Caldas y Andre Chipana, y este es nuestro
> trabajo final de Programación Concurrente y Distribuida: el caso siete,
> seguimiento de la vacunación nacional.
>
> *(diapositiva 2)* Entre 2021 y 2025 el Perú aplicó más de noventa y tres
> millones de dosis contra la COVID-19, pero el 27 % de las personas que
> empezaron su esquema no llegó a la tercera dosis. Nuestra pregunta de
> impacto social es: ¿qué perfiles tienen mayor probabilidad de abandonar el
> esquema, y si residen en Lima o en el resto del país, para que el MINSA
> focalice su seguimiento?
>
> *(diapositiva 3)* La solución tiene cuatro partes en cadena: un cargador
> concurrente, un clúster de entrenamiento distribuido por TCP, una API en Go
> con MongoDB y Redis, y una interfaz web en React. Todo está en Go puro y se
> despliega con Docker Compose.

## Tramo 2 · Ricardo — 1:00 a 1:20
**Diapositiva 4**

> El cargador lee el archivo del MINSA de 9.9 gigas, con 93.6 millones de
> registros. Lo divide en bloques y cada bloque lo procesa un worker con
> goroutines y channels. Tarda 7.8 segundos, unos 1,300 megas por segundo, y
> no descarta ninguna fila. Después reconstruimos la trayectoria de cada
> persona: 30.8 millones de muestras para entrenar.

## Tramo 3 · Yago — 1:20 a 1:50
**Diapositiva 5**

> El modelo es una regresión logística distribuida, con topología en estrella:
> un coordinador y cuatro nodos que hablan por TCP con un protocolo binario
> propio. En cada ronda, el coordinador envía los pesos, cada nodo calcula el
> gradiente sobre su fragmento y el coordinador los promedia. Dentro de cada
> nodo, varias goroutines acumulan en memoria privada y solo bloquean el mutex
> una vez por ronda, así que no hay condiciones de carrera. En trescientas
> rondas, la pérdida baja de 0.69 a 0.33, y con doce workers el cálculo es
> nueve veces más rápido.

## Tramo 4 · Yago — 1:50 a 2:20
**Diapositiva 6**

> La API está en Go, documentada con Swagger y protegida con JWT. El modelo
> vive en memoria y cada predicción es un producto escalar de quince términos;
> la escritura en MongoDB, la caché en Redis y el WebSocket ocurren después de
> responder. Por eso, a través del proxy, el percentil 99 es de 26
> milisegundos, casi cuatro veces por debajo del límite de 100. Docker Compose
> levanta la web, la API, MongoDB, Redis y, con un perfil, el clúster de
> cuatro nodos.

## Tramo 5 · Yago — 2:20 a 2:45 (demo en vivo)
**Diapositiva 7 → pestaña 1**

> Veamos la interfaz. Inicio sesión con JWT… y en Predicción cargo el perfil
> de un adolescente de Cusco con intervalo corto entre dosis. El modelo da
> 87.7 % de probabilidad de deserción, riesgo alto, y recomienda contacto
> telefónico y visita domiciliaria. Abajo, el flujo en vivo recibe la
> predicción por WebSocket en ese mismo instante.

**Acción:** iniciar sesión → «Adolescente rural, intervalo corto» → mostrar el
flujo en vivo.

## Tramo 6 · Andre — 2:45 a 3:10 (demo en vivo)
**Diapositiva 8 → pestaña «Entrenamiento y simulación»**

> En esta vista se ve el resultado del clúster: cuatro nodos, la curva de
> pérdida y el speedup frente al ideal. Abajo está el simulador: configuro una
> población de dos mil personas, de 12 a 80 años y con mezcla nacional, y la
> ejecuto. La API la evalúa en paralelo, con una goroutine por perfil, en
> unos cinco milisegundos: alrededor de 50 % de deserción media y más de cien
> personas que priorizar.

**Acción:** cambiar algún parámetro (por ejemplo, edad máxima 17) y pulsar
«Ejecutar simulación».

## Tramo 7 · Andre — 3:10 a 3:30 (demo en vivo)
**Diapositiva 9 → pestaña «Panel»**

> El panel de administración muestra las métricas del clúster: latencia,
> uso de CPU, memoria, nodos, el estado de MongoDB y Redis, y los logs del
> servicio. En seguridad, la web y la API comparten origen a través de nginx;
> el WebSocket también exige JWT, y la API y las bases de datos no se exponen
> fuera de la máquina.

## Tramo 8 · Andre — 3:30 a 3:50
**Diapositiva 10**

> ¿Y la respuesta a nuestra pregunta? Los menores de 18 años fuera de Lima
> tienen 72 % de probabilidad de desertar: 1.9 veces más que el grupo de menor
> riesgo. Con recursos limitados, el seguimiento debe empezar por los
> adolescentes de provincias. El límite es que el modelo detecta el 57 % de los
> casos: sirve para priorizar, no para reemplazar una cobertura universal.

## Tramo 9 · Ricardo — 3:50 a 4:05
**Diapositiva 11**

> Trabajamos con Git Flow: ramas feature integradas en develop y develop en
> main, y llevamos el seguimiento en un tablero Kanban de GitHub con quince
> tareas.

## Tramo 10 · Los tres — 4:05 a 4:25
**Diapositiva 12**

> **Yago:** Construimos un sistema concurrente y distribuido de punta a punta,
> en Go puro.
>
> **Andre:** Que responde en milisegundos y se despliega con un solo comando.
>
> **Ricardo:** Y que responde una pregunta real: a quién buscar primero para
> que complete su vacunación. Gracias.

---

## Checklist de la rúbrica

| Criterio | Dónde se ve en el video |
|---|---|
| Planteamiento: problema, dataset, arquitectura | Diapositivas 2 y 3 |
| >1M registros, carga concurrente | Diapositiva 4 |
| Entrenamiento paralelo y distribuido, puertos, canales | Diapositiva 5 |
| Docker, API, métricas de rendimiento | Diapositiva 6 |
| UI con framework, menú, parámetros, tiempo real | Diapositivas 7 a 9 (demo en vivo) |
| Impacto social | Diapositiva 10 |
| Git Flow y Kanban | Diapositiva 11 |
| End to end, participan los tres | Todo el video |
