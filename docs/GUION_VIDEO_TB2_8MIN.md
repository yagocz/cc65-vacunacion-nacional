# Guion del video de presentación — TB2 (versión extendida de 8 minutos)

**Duración objetivo: 7:40 a 8:00.** Es la versión larga del guion de
`docs/GUION_VIDEO_TB2.md` y usa la misma presentación
(`docs/presentacion/CC65_TB2_Presentacion.pptx`, 12 diapositivas). La diferencia
está en las demostraciones en vivo, que son más largas (Docker, Swagger, el
simulador y la seguridad), y en que cada parte técnica se explica con más
detalle.

> **Ojo con la rúbrica:** el enunciado pide un video de **6 minutos como
> máximo**. Esta versión sirve para una exposición en clase o para tener
> material de sobra al editar. Para la entrega, recorten hasta 6:00 siguiendo
> la sección «Cómo recortar a 6 minutos» del final.

| # | Tramo | Diapositivas | Quién | Tiempo |
|---|---|---|---|---|
| 1 | Presentación y problema | 1 – 2 | Ricardo Rivas | 0:00 – 0:45 |
| 2 | Pregunta de impacto y arquitectura | 3 | Ricardo Rivas | 0:45 – 1:30 |
| 3 | Parte A: carga concurrente y etiquetado | 4 | Ricardo Rivas | 1:30 – 2:15 |
| 4 | Parte B: entrenamiento distribuido | 5 | Yago Caldas | 2:15 – 3:15 |
| 5 | Parte C: API, bases de datos y Docker (en vivo) | 6 → terminal y Swagger | Yago Caldas | 3:15 – 4:00 |
| 6 | Demo: predicción en tiempo real | 7 → pestaña 1 | Yago Caldas | 4:00 – 4:40 |
| 7 | Demo: entrenamiento y simulación | 8 → «Entrenamiento y simulación» | Andre Chipana | 4:40 – 5:30 |
| 8 | Demo: panel de administración | 9 → «Panel» | Andre Chipana | 5:30 – 6:05 |
| 9 | Demo: seguridad | 9 → sesión de `analista` | Ricardo Rivas | 6:05 – 6:35 |
| 10 | Evaluación experimental e impacto social | 10 | Andre Chipana | 6:35 – 7:20 |
| 11 | Gestión: Git Flow y Kanban | 11 → GitHub | Yago Caldas | 7:20 – 7:40 |
| 12 | Conclusiones | 12 | Los tres | 7:40 – 8:00 |

Cada uno habla unos 2:20 a 2:50 en total. A 150 palabras por minuto, el texto
de abajo suma unas 1,150 palabras habladas.

## Antes de grabar

```powershell
cd "C:\Users\ricardo.rivas\Downloads\02. Anexos\cc65-vacunacion-nacional"
```

```powershell
docker compose up -d --build
```

```powershell
docker compose ps
```

Esperen a que los cuatro servicios estén en **(healthy)**. Dejen la terminal
abierta con letra grande (Ctrl + rueda del ratón), porque el tramo 5 la muestra.

Pestañas del navegador, a pantalla completa y en 1080p:

| Pestaña | URL |
|---|---|
| 1 | http://localhost:3100 — pantalla de acceso, sin iniciar sesión |
| 2 | http://localhost:3100/swagger |
| 3 | https://github.com/yagocz/cc65-vacunacion-nacional/network |
| 4 | https://github.com/users/yagocz/projects/1 |

Credenciales: `admin` / `minsa2026` y `analista` / `vacunas2026`.

Para que el panel tenga datos, hagan antes cinco o seis predicciones y una
simulación. Las diapositivas 7, 8 y 9 tienen capturas de respaldo: si una demo
falla, sigan con la captura y no corten la grabación.

---

## Tramo 1 · Ricardo — 0:00 a 0:45
**Diapositivas 1 y 2**

> Hola, somos Ricardo Rivas, Yago Caldas y Andre Chipana, y este es nuestro
> trabajo final de Programación Concurrente y Distribuida, sección 8646: el
> caso siete, seguimiento de la vacunación nacional.
>
> *(diapositiva 2)* Entre 2021 y 2025 el Perú aplicó más de noventa y tres
> millones de dosis contra la COVID-19. Pero vacunar no es solo poner la
> primera dosis: el 27 % de las personas que empezaron su esquema no llegó a la
> tercera. Cada persona que abandona es alguien que el sistema de salud tiene
> que volver a buscar, y esa búsqueda cuesta tiempo y personal.

## Tramo 2 · Ricardo — 0:45 a 1:30
**Diapositiva 3**

> Por eso nuestra pregunta de impacto social es: ¿qué perfiles tienen mayor
> probabilidad de abandonar el esquema, y si residen en Lima o en el resto del
> país, para que el MINSA focalice su seguimiento?
>
> Para responderla construimos un sistema de cuatro partes en cadena. La parte
> A es un cargador concurrente que lee el padrón nacional. La parte B, un
> clúster que entrena el modelo de forma distribuida por TCP. La parte C, una
> API en Go con MongoDB y Redis que sirve las predicciones. Y la parte D, una
> interfaz web en React. Todo el procesamiento está escrito en Go, solo con la
> biblioteca estándar, y se levanta con Docker Compose.

## Tramo 3 · Ricardo — 1:30 a 2:15
**Diapositiva 4**

> Empecemos por los datos. El archivo del MINSA pesa 9.9 gigas y tiene 93.6
> millones de registros, uno por dosis. Leerlo de forma secuencial sería
> lento, así que el cargador lo divide en bloques y reparte cada bloque a un
> worker. Los workers son goroutines que se comunican por channels: uno
> produce bloques, varios los procesan en paralelo y otro reúne los
> resultados. Así el archivo completo se lee en 7.8 segundos, unos 1,300 megas
> por segundo, sin descartar ninguna fila.
>
> Después, el etiquetado reconstruye la trayectoria de cada persona: qué dosis
> recibió, con qué intervalo y de qué fabricante. Si empezó el esquema y no lo
> terminó, la marcamos como desertora. El resultado son 30.8 millones de
> muestras para entrenar.

## Tramo 4 · Yago — 2:15 a 3:15
**Diapositiva 5**

> Con esas muestras entrenamos una regresión logística distribuida. La
> topología es en estrella: un coordinador y cuatro nodos, que se comunican
> por TCP con un protocolo binario propio.
>
> Cada ronda funciona así: el coordinador envía los pesos actuales a los
> cuatro nodos; cada nodo calcula el gradiente sobre su fragmento de los
> datos y lo devuelve; el coordinador promedia los gradientes y actualiza el
> modelo. Repetimos eso trescientas rondas.
>
> Dentro de cada nodo también hay concurrencia: varias goroutines recorren el
> fragmento y cada una acumula su gradiente en memoria privada. Solo tocan el
> mutex una vez por ronda, al sumar su parte, así que no hay condiciones de
> carrera y casi no hay contención.
>
> En el gráfico se ve el resultado: la pérdida baja de 0.69 a 0.33, y con doce
> workers el cálculo del gradiente es nueve veces más rápido que con uno.

## Tramo 5 · Yago — 3:15 a 4:00 (en vivo)
**Diapositiva 6 → terminal → pestaña 2 (Swagger)**

> El modelo entrenado lo sirve una API en Go. *(cambiar a la terminal)* Aquí
> está todo desplegado con Docker Compose: la web con nginx, la API, MongoDB y
> Redis, los cuatro en estado *healthy*. El clúster de entrenamiento está en un
> perfil aparte, así que solo se levanta cuando queremos reentrenar.
>
> *(pestaña 2)* La API está documentada con Swagger y protegida con JWT. El
> modelo vive en memoria: cada predicción es un producto escalar de quince
> términos. Guardar en MongoDB, cachear en Redis y avisar por WebSocket ocurre
> después de responder, para no frenar al usuario. Por eso, a través del
> proxy, el percentil 99 está alrededor de 27 milisegundos: cuatro veces por
> debajo del límite de 100.

**Acción:** `docker compose ps` ya ejecutado en pantalla → cambiar a Swagger y
desplegar `POST /api/predecir`.

## Tramo 6 · Yago — 4:00 a 4:40 (en vivo)
**Diapositiva 7 → pestaña 1**

> Ahora veamos la interfaz. Inicio sesión como administrador; la API me
> devuelve un token JWT. En Predicción cargo el perfil de un adolescente de
> Cusco con un intervalo corto entre dosis… y el modelo responde 87.7 % de
> probabilidad de deserción: riesgo alto, con contacto telefónico y visita
> domiciliaria como recomendación.
>
> Fíjense abajo: el flujo en vivo recibió esta misma predicción por
> WebSocket en el mismo instante. Si otra persona estuviera conectada, la
> vería aparecer también.

**Acción:** iniciar sesión → «Adolescente rural, intervalo corto» → predecir →
señalar el flujo en vivo.

## Tramo 7 · Andre — 4:40 a 5:30 (en vivo)
**Diapositiva 8 → pestaña «Entrenamiento y simulación»**

> En esta vista mostramos lo que hizo el clúster: cuatro nodos, trescientas
> rondas, 30.8 millones de muestras y la pérdida final de 0.33. Al lado, el
> speedup medido frente al ideal: con doce workers el cálculo es nueve
> veces más rápido.
>
> Abajo está el simulador. Configuro una población de dos mil personas, de 12
> a 80 años, con mezcla nacional, y la ejecuto. La API evalúa los dos mil
> perfiles en paralelo, con una goroutine por perfil, en unos pocos
> milisegundos. Me dice la deserción media, cuántas personas desertarían y
> cuántas habría que priorizar. Si cambio la edad máxima a 17… la deserción
> media sube: los adolescentes son el grupo más difícil de retener.

**Acción:** ejecutar con los valores por defecto → cambiar la edad máxima a 17 →
ejecutar otra vez y comparar.

## Tramo 8 · Andre — 5:30 a 6:05 (en vivo)
**Diapositiva 9 → pestaña «Panel»**

> El panel de administración resume la salud del sistema: latencia media y
> percentiles, aciertos de la caché, uso de CPU de la API, memoria, los nodos
> del clúster y la duración del último entrenamiento. También muestra el
> estado de MongoDB y Redis y, al final, los logs del servicio: inicios de
> sesión, predicciones, lotes y conexiones del WebSocket, en el orden en que
> ocurrieron.

**Acción:** bajar despacio hasta la tabla de logs.

## Tramo 9 · Ricardo — 6:05 a 6:35 (en vivo)
**Diapositiva 9 → cerrar sesión → entrar como `analista`**

> Sobre la seguridad: esos logs solo los ve el administrador. Si entro como
> analista, el panel ya no los muestra. El WebSocket exige el mismo JWT que la
> API, y lo envía en el subprotocolo para que el token no quede en la URL ni en
> los logs del proxy. Además, la API ya no acepta peticiones de cualquier
> origen, y la API y las bases de datos solo escuchan dentro de la máquina:
> desde fuera solo se llega a la interfaz web.

**Acción:** cerrar sesión → `analista` / `vacunas2026` → abrir Panel y mostrar
que no aparece la tabla de logs.

## Tramo 10 · Andre — 6:35 a 7:20
**Diapositiva 10**

> Medimos el sistema desplegado de punta a punta, a través del proxy, como lo
> usaría una persona real. En doscientas solicitudes la mediana fue de 4
> milisegundos, y al agrupar perfiles en lotes el costo por perfil baja casi
> treinta veces.
>
> ¿Y la respuesta a nuestra pregunta? Los menores de 18 años fuera de Lima
> tienen 72 % de probabilidad de desertar: 1.9 veces más que los adultos de 30
> a 50 en Lima, que son el grupo de menor riesgo. Y tanto en menores como en
> adultos, vivir fuera de Lima aumenta el riesgo. Con recursos limitados, el
> seguimiento debe empezar por los adolescentes de provincias.
>
> El límite es que el modelo detecta el 57 % de los casos: sirve para
> priorizar a quién llamar primero, no para reemplazar una cobertura
> universal.

## Tramo 11 · Yago — 7:20 a 7:40
**Diapositiva 11 → pestañas 3 y 4**

> El trabajo lo organizamos con Git Flow: cada parte se desarrolló en una
> rama feature, se integró en develop y, al cerrar cada entrega, develop pasó
> a main. El avance lo seguimos en un tablero Kanban de GitHub con quince
> tareas repartidas entre los tres.

**Acción:** mostrar el gráfico de ramas (pestaña 3) y luego el tablero (pestaña 4).

## Tramo 12 · Los tres — 7:40 a 8:00
**Diapositiva 12**

> **Yago:** Construimos un sistema concurrente y distribuido de punta a punta,
> en Go puro.
>
> **Andre:** Que procesa 93 millones de registros en segundos, responde en
> milisegundos y se despliega con un solo comando.
>
> **Ricardo:** Y que responde una pregunta real: a quién buscar primero para
> que complete su vacunación. Gracias.

---

## Cómo recortar a 6 minutos

Si hay que entregar dentro del límite de la rúbrica, recorten en este orden
hasta llegar a 6:00:

1. Tramo 5: quitar la parte de la terminal y quedarse solo con Swagger (−20 s).
2. Tramo 3: quitar el párrafo del etiquetado (−20 s).
3. Tramo 7: no repetir la simulación con edad máxima 17 (−15 s).
4. Tramo 10: quitar el primer párrafo de la evaluación (−20 s).
5. Tramo 4: quitar el párrafo de las goroutines dentro del nodo (−20 s).
6. Tramo 2: resumir la arquitectura en una frase (−15 s).
7. Tramo 1: quitar la última frase (−10 s).

Con estos recortes el video queda en unas 6:00.

## Checklist de la rúbrica

| Criterio | Dónde se ve en el video |
|---|---|
| Planteamiento: problema, dataset, arquitectura | Tramos 1 y 2 |
| Más de 1 M de registros, carga concurrente | Tramo 3 |
| Entrenamiento paralelo y distribuido, puertos, canales | Tramo 4 |
| Docker, API, métricas de rendimiento | Tramos 5 y 10 |
| UI con framework, menú, parámetros, tiempo real | Tramos 6 a 9 (en vivo) |
| Impacto social | Tramo 10 |
| Git Flow y Kanban | Tramo 11 |
| End to end, participan los tres | Todo el video |
