# Guion del video de presentación — TB2

**Duración máxima: 6 minutos.** Participan los tres integrantes (es requisito
de la rúbrica: si falta alguno, se pierde el punto del video y afecta a los
demás ítems).

## Antes de grabar

```bash
cd C:\Users\Yago Caldas\pc3-vacunacion
docker compose up -d
```

Esperar a que los cuatro servicios estén `healthy`:

```bash
docker compose ps
```

Pestañas abiertas y listas en el navegador:

| Pestaña | URL |
|---|---|
| 1 | http://localhost:3100 (en la pantalla de acceso, sin loguear) |
| 2 | http://localhost:8090/swagger |
| 3 | https://github.com/yagocz/cc65-vacunacion-nacional |
| 4 | https://github.com/users/yagocz/projects/1 |

Credenciales: `admin` / `minsa2026`

Conviene tener una terminal abierta en la carpeta del proyecto, y grabar a
1080p con el navegador a pantalla completa.

---

## Tramo 1 · Ricardo Rivas — 0:00 a 0:45
### Problema, dataset y pregunta de impacto social

**Se ve:** la pestaña 3 (GitHub) y después el README.

> Buenas. Somos el grupo 1 de Programación Concurrente y Distribuida y
> presentamos el caso 7: clasificación y seguimiento de la vacunación
> nacional.
>
> El problema es concreto. El Registro Nacional de Vacunación del MINSA tiene
> 93 millones 675 mil registros de dosis aplicadas, casi diez gigabytes. Dentro
> de esos datos hay personas que empezaron su esquema de vacunación y no lo
> terminaron, pero el padrón no lo dice: hay que reconstruir la trayectoria de
> cada persona para descubrirlo.
>
> La pregunta que nos comprometimos a responder desde el primer entregable es:
> ¿qué personas tienen mayor probabilidad de abandonar su esquema, para
> dirigirles la búsqueda activa antes de que lo abandonen? Si el MINSA solo
> puede contactar a una fracción de la población, conviene saber a cuál.

---

## Tramo 2 · Ricardo Rivas — 0:45 a 1:45
### Carga concurrente y etiquetado (Partes A y B)

**Se ve:** el código en `go/cargador/main.go`, luego `docs/salida_cargador.txt`
y `docs/salida_etiquetado.txt`.

> La Parte A es el cargador concurrente. En lugar de leer el archivo línea por
> línea, lo partimos en bloques alineados a salto de línea y repartimos los
> bloques entre doce workers mediante un patrón fan-out / fan-in sobre canales
> de Go. Cada worker devuelve un resultado parcial y el proceso principal los
> consolida.
>
> Resultado medido: 93.6 millones de registros en 7.8 segundos, a 1,301
> megabytes por segundo, con cero filas malformadas.
>
> Ese cero tiene historia. La primera versión partía cada línea por punto y
> coma y descartaba silenciosamente 17,105 filas. Eran justo los pacientes con
> comorbilidades cardíacas, porque su campo de grupo de riesgo trae punto y
> coma dentro de comillas. El parser ahora respeta las comillas.
>
> El etiquetado reconstruye la trayectoria de 30 millones 968 mil personas.
> Marcamos como deserción a quien no llegó a la tercera dosis, y excluimos a
> quienes todavía están dentro del plazo de 180 días: eso es censura a la
> derecha, el tratamiento estándar en análisis de supervivencia. La tasa de
> deserción resultante es 27.06 %.

---

## Tramo 3 · Yago Caldas — 1:45 a 3:00
### Clúster distribuido, API y bases de datos (Partes B y C)

**Se ve:** `docker compose ps` en la terminal, después la pestaña 2 (Swagger).

> La Parte B es el entrenamiento distribuido. Usamos regresión logística con el
> patrón Parameter Server: un coordinador y cuatro nodos que se comunican por
> TCP con un protocolo binario propio, de cinco bytes de cabecera. Cada nodo
> calcula el gradiente sobre su partición y lo envía; el coordinador los agrega
> y devuelve los pesos actualizados. Trescientas rondas, exactitud 0.848 y F1
> de 0.671.
>
> La topología es en estrella y no es por comodidad: en descenso de gradiente
> distribuido los nodos no necesitan hablar entre sí, así que una malla
> añadiría enlaces sin aportar nada.
>
> La Parte C es la API coordinadora, en Go sobre la biblioteca estándar.
> Autenticación con JWT firmado con HMAC-SHA256, canal WebSocket conforme al
> RFC 6455 y documentación OpenAPI, que es lo que están viendo.
>
> Las dos bases de datos también están escritas sobre la biblioteca estándar:
> implementamos el protocolo OP_MSG de MongoDB y el protocolo RESP de Redis en
> lugar de usar los SDK oficiales, porque el curso restringe a la stdlib.
>
> Todo el sistema levanta con un solo comando: cuatro contenedores, interfaz,
> API, MongoDB y Redis.

---

## Tramo 4 · Yago Caldas — 3:00 a 4:30
### La interfaz en funcionamiento (Parte D)

**Se ve:** pestaña 1. Loguearse en vivo y hacer la demo completa.

> Esta es la Parte D, la interfaz. Es una aplicación de página única en React,
> construida con Vite y servida por nginx.
>
> *(Loguearse con admin / minsa2026.)*
>
> Entro con el usuario administrador. La API devuelve un token JWT y a partir
> de aquí todas las consultas van firmadas.
>
> *(Pulsar el perfil de referencia "Adolescente rural, intervalo corto".)*
>
> Consulto el perfil de un adolescente de quince años en Cusco con intervalo
> corto entre dosis. El modelo le asigna 87.7 % de probabilidad de deserción,
> riesgo alto, y una recomendación concreta: contacto telefónico prioritario y
> visita domiciliaria.
>
> *(Pulsar "Adulto mayor urbano, seguimiento sostenido".)*
>
> El mismo sistema con un adulto mayor en Lima con seguimiento sostenido baja a
> riesgo bajo. Abajo, en el flujo en tiempo real, van apareciendo las
> predicciones conforme ocurren: llegan por WebSocket, y aparecerían igual si
> las generara otro usuario en otra máquina.
>
> *(Ir a la pestaña "Panel".)*
>
> El panel de administración muestra las métricas del servicio: latencia con
> sus percentiles, calidad del modelo y el estado de cada componente del
> despliegue.
>
> Un detalle de seguridad que vale la pena mencionar: nginx sirve la interfaz y
> además hace de proxy hacia la API. El navegador ve un solo origen, así que la
> política CORS abierta que usábamos en la entrega anterior dejó de ser
> necesaria y el token nunca viaja entre orígenes distintos.

---

## Tramo 5 · Andre Chipana — 4:30 a 5:30
### Evaluación experimental e impacto social

**Se ve:** la pestaña "Impacto social" de la interfaz, y luego
`docs/salida_evaluacion_tb2.txt` o la terminal ejecutando la evaluación.

> Medimos el sistema desplegado, y lo hicimos a través del proxy que sirve la
> interfaz, no directamente contra la API. Esa decisión sube las cifras que
> reportamos —el percentil 99 pasa de 5.39 a 26.24 milisegundos— pero es la
> medición correcta, porque es la que experimenta un usuario real. El requisito
> del enunciado es responder en menos de 100 milisegundos, así que se cumple
> con un margen de cuatro veces.
>
> El procesamiento por lotes muestra el paralelismo con claridad: el coste por
> perfil cae 20.5 veces entre un lote de diez y uno de mil, porque el trabajo
> se reparte entre goroutines.
>
> Y esta es la respuesta a la pregunta del inicio. Construimos cinco
> poblaciones de ciento veinte perfiles que difieren solo en los factores que
> el modelo identifica como determinantes. La población adolescente fuera de
> Lima tiene 71.8 % de probabilidad de deserción, frente a 37.2 % de los
> adultos en Lima: una brecha de 1.9 veces.
>
> La conclusión es accionable. Si los recursos de seguimiento alcanzan para una
> fracción de la población, conviene dirigirlos primero a los adolescentes de
> departamentos distintos de Lima.

---

## Tramo 6 · Andre Chipana — 5:30 a 6:00
### Conclusiones y límites

**Se ve:** pestaña 4 (tablero Kanban), después pestaña 3 con el grafo de
commits (`Insights → Network`).

> Para cerrar, un límite que conviene declarar: el modelo recupera el 57 % de
> los casos reales de deserción. Cerca de cuatro de cada diez personas que
> efectivamente abandonan no serían señaladas. El sistema sirve para priorizar
> cuando los recursos son menores que la población objetivo, no para sustituir
> una estrategia de cobertura universal.
>
> El trabajo siguió Git Flow con ramas de funcionalidad y fusiones sin avance
> rápido, de modo que el historial conserva la estructura. El tablero Kanban
> registra quince tareas, catorce completadas.
>
> Todo el sistema está en Go sobre la biblioteca estándar, contenerizado y
> desplegable con un solo comando. Gracias.

---

## Lista de verificación antes de subir

- [ ] Duración **igual o menor a 6:00**
- [ ] Aparecen y hablan **los tres integrantes**
- [ ] Se ve el sistema **funcionando en vivo**, no solo capturas
- [ ] Se menciona el **impacto social** con cifras
- [ ] Se ve el **repositorio** y el **tablero Kanban**
- [ ] Audio claro, sin ruido de fondo
- [ ] Video **público o accesible** con el enlace (no restringido)

## Después de subirlo

Reemplazar el marcador del enlace y regenerar el informe:

1. Editar `scripts/generar_informe_tb2.py`, constante `VIDEO` (línea ~32):
   ```python
   VIDEO = "https://youtu.be/EL_ID_REAL"
   ```
2. Regenerar:
   ```bash
   python scripts/generar_informe_tb2.py
   ```
3. Rehacer el ZIP:
   ```bash
   ZIP_NOMBRE=1ACC0065_TB2_U202412543.zip python scripts/armar_zip_pc4.py
   ```
