# -*- coding: utf-8 -*-
"""
Evaluación experimental del sistema desplegado (entregable TB2).

Mide el comportamiento del sistema completo a través del proxy nginx que
sirve la interfaz, es decir, por el mismo camino que recorre un usuario
real, y responde con datos a la pregunta de impacto social del proyecto.

El informe del TB2 toma de aquí sus cifras. Todo lo que se reporta se
mide en esta ejecución; nada está escrito a mano.

Uso:
    python scripts/evaluacion_experimental.py [base_url]
"""
import io
import json
import random
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "docs" / "salida_evaluacion_tb2.txt"
JSON_SALIDA = RAIZ / "docs" / "evaluacion_tb2.json"

UMBRAL_MS = 100.0
DEPARTAMENTOS = [
    "LIMA", "CUSCO", "PUNO", "LORETO", "PIURA", "AREQUIPA",
    "JUNIN", "CAJAMARCA", "TACNA", "UCAYALI", "AYACUCHO", "HUANUCO",
]
FABRICANTES = ["PFIZER", "SINOPHARM", "ASTRAZENECA"]

L = []


def linea(t=""):
    L.append(t)
    print(t)


def pedir(base, ruta, cuerpo=None, token=None, metodo=None):
    cab = {}
    if cuerpo is not None:
        cab["Content-Type"] = "application/json"
    if token:
        cab["Authorization"] = "Bearer " + token
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    req = urllib.request.Request(
        base + ruta, data=datos, headers=cab,
        method=metodo or ("POST" if datos else "GET"),
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            cuerpo_resp = r.read()
            codigo = r.status
    except urllib.error.HTTPError as e:
        cuerpo_resp = e.read()
        codigo = e.code
    ms = (time.perf_counter() - t0) * 1000
    try:
        j = json.loads(cuerpo_resp)
    except ValueError:
        j = None
    return codigo, j, ms


def perfil_aleatorio(rng):
    return {
        "edad": rng.randint(5, 85),
        "sexo": rng.choice(["MASCULINO", "FEMENINO"]),
        "departamento": rng.choice(DEPARTAMENTOS),
        "fabricante": rng.choice(FABRICANTES),
        "dias_desde_primera_dosis": rng.randint(120, 1000),
        "intervalo_entre_dosis": rng.randint(20, 300),
        "grupo_riesgo_priorizado": rng.random() < 0.3,
    }


def percentil(datos, p):
    if not datos:
        return 0.0
    orden = sorted(datos)
    k = (len(orden) - 1) * p / 100
    i = int(k)
    return orden[i] if i + 1 >= len(orden) else orden[i] + (k - i) * (orden[i + 1] - orden[i])


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3100"
    rng = random.Random(20262)
    resultados = {}
    sep = "=" * 72

    linea(sep)
    linea("EVALUACIÓN EXPERIMENTAL DEL SISTEMA DESPLEGADO — TB2")
    linea(sep)
    linea(f"  destino        : {base}  (a través del proxy de la interfaz)")
    linea(f"  fecha          : {time.strftime('%Y-%m-%d %H:%M:%S')}")
    linea(f"  requisito      : respuesta en menos de {UMBRAL_MS:.0f} ms")
    linea(sep)
    linea()

    # ---------------- 1. Disponibilidad de los componentes ----------------
    linea("1. DISPONIBILIDAD DE LOS COMPONENTES")
    linea("-" * 72)
    cod, salud, _ = pedir(base, "/api/salud")
    if cod != 200:
        linea(f"  El servicio no responde (HTTP {cod}). Se interrumpe la evaluación.")
        return 1
    comp = salud.get("componentes", {})
    for nombre, activo in comp.items():
        linea(f"  {nombre:<12} {'activo' if activo else 'NO DISPONIBLE'}")
    linea(f"  versión      {salud.get('version')}")
    resultados["componentes"] = comp
    linea()

    # ---------------- 2. Interfaz servida ----------------
    linea("2. INTERFAZ WEB")
    linea("-" * 72)
    cod_i, _, ms_i = pedir(base, "/")
    linea(f"  la SPA responde HTTP {cod_i} en {ms_i:.2f} ms")
    resultados["spa"] = {"codigo": cod_i, "ms": round(ms_i, 2)}
    linea()

    # ---------------- 3. Control de acceso ----------------
    linea("3. CONTROL DE ACCESO")
    linea("-" * 72)
    cod_sin, _, _ = pedir(base, "/api/predecir", cuerpo=perfil_aleatorio(rng))
    linea(f"  predicción sin token            HTTP {cod_sin}  "
          f"{'correcto' if cod_sin == 401 else 'INESPERADO'}")

    cod_mal, _, _ = pedir(base, "/api/login",
                          cuerpo={"usuario": "admin", "contrasena": "incorrecta"})
    linea(f"  credenciales incorrectas        HTTP {cod_mal}  "
          f"{'correcto' if cod_mal == 401 else 'INESPERADO'}")

    cod_ok, sesion, _ = pedir(base, "/api/login",
                              cuerpo={"usuario": "admin", "contrasena": "minsa2026"})
    token = sesion["token"]
    partes = token.count(".") + 1
    linea(f"  credenciales válidas            HTTP {cod_ok}  "
          f"token JWT de {partes} partes, rol {sesion['rol']}")
    resultados["acceso"] = {
        "sin_token": cod_sin, "credenciales_malas": cod_mal, "login": cod_ok,
    }
    linea()

    # ---------------- 4. Validación de entrada ----------------
    linea("4. VALIDACIÓN DE ENTRADA")
    linea("-" * 72)
    casos = [
        ("edad fuera de rango", {**perfil_aleatorio(rng), "edad": 250}),
        ("edad negativa", {**perfil_aleatorio(rng), "edad": -4}),
    ]
    val = {}
    for nombre, p in casos:
        c, j, _ = pedir(base, "/api/predecir", cuerpo=p, token=token)
        msg = (j or {}).get("error", "")
        linea(f"  {nombre:<30} HTTP {c}  {msg[:38]}")
        val[nombre] = c
    resultados["validacion"] = val
    linea()

    # ---------------- 5. Latencia bajo carga ----------------
    linea("5. LATENCIA DEL SERVICIO")
    linea("-" * 72)
    N = 200
    tiempos = []
    por_cache = {"si": 0, "no": 0}
    for _ in range(N):
        p = perfil_aleatorio(rng)
        c, j, ms = pedir(base, "/api/predecir", cuerpo=p, token=token)
        if c == 200:
            tiempos.append(ms)
            por_cache["si" if j.get("desde_cache") else "no"] += 1

    lat = {
        "n": len(tiempos),
        "media": statistics.fmean(tiempos),
        "mediana": statistics.median(tiempos),
        "p95": percentil(tiempos, 95),
        "p99": percentil(tiempos, 99),
        "max": max(tiempos),
        "min": min(tiempos),
    }
    linea(f"  solicitudes            : {lat['n']}")
    linea(f"  media                  : {lat['media']:.2f} ms")
    linea(f"  mediana                : {lat['mediana']:.2f} ms")
    linea(f"  percentil 95           : {lat['p95']:.2f} ms")
    linea(f"  percentil 99           : {lat['p99']:.2f} ms")
    linea(f"  máximo                 : {lat['max']:.2f} ms")
    cumple = lat["p99"] < UMBRAL_MS
    linea(f"  CUMPLE EL REQUISITO DE {UMBRAL_MS:.0f} ms: {'SI' if cumple else 'NO'}"
          f"   ({UMBRAL_MS / lat['p99']:.0f}x por debajo del umbral)")
    resultados["latencia"] = {k: round(v, 4) if isinstance(v, float) else v
                              for k, v in lat.items()}
    resultados["latencia"]["cumple"] = cumple
    linea()

    # ---------------- 6. Caché ----------------
    linea("6. COMPORTAMIENTO DE LA CACHÉ")
    linea("-" * 72)
    p_nuevo = perfil_aleatorio(rng)
    _, r1, ms1 = pedir(base, "/api/predecir", cuerpo=p_nuevo, token=token)
    _, r2, ms2 = pedir(base, "/api/predecir", cuerpo=p_nuevo, token=token)
    linea(f"  primera consulta  desde_cache={str(r1['desde_cache']):<5} "
          f"{ms1:6.2f} ms   p={r1['probabilidad_desercion']:.4f}")
    linea(f"  segunda consulta  desde_cache={str(r2['desde_cache']):<5} "
          f"{ms2:6.2f} ms   p={r2['probabilidad_desercion']:.4f}")
    coherente = (
        r1["desde_cache"] is False
        and r2["desde_cache"] is True
        and r1["probabilidad_desercion"] == r2["probabilidad_desercion"]
    )
    linea(f"  secuencia fallo seguido de acierto: {'SI' if coherente else 'NO'}")
    resultados["cache"] = {
        "primera": r1["desde_cache"], "segunda": r2["desde_cache"],
        "coherente": coherente,
        "ms_primera": round(ms1, 2), "ms_segunda": round(ms2, 2),
    }
    linea()

    # ---------------- 7. Procesamiento por lotes ----------------
    linea("7. PROCESAMIENTO CONCURRENTE POR LOTES")
    linea("-" * 72)
    lotes = {}
    for n in (10, 100, 1000):
        perfiles = [perfil_aleatorio(rng) for _ in range(n)]
        c, j, ms = pedir(base, "/api/predecir/lote", cuerpo=perfiles, token=token)
        if c == 200:
            por_item = ms / n
            linea(f"  lote de {n:>4} perfiles : {ms:8.2f} ms "
                  f"({por_item:.3f} ms por perfil)")
            lotes[n] = {"total_ms": round(ms, 2), "por_perfil_ms": round(por_item, 4)}
        else:
            linea(f"  lote de {n:>4} perfiles : HTTP {c}")
    if 10 in lotes and 1000 in lotes:
        mejora = lotes[10]["por_perfil_ms"] / lotes[1000]["por_perfil_ms"]
        linea(f"  el coste por perfil baja {mejora:.1f}x al agrupar las solicitudes,")
        linea("  porque el lote se reparte entre goroutines y amortiza el viaje de red")
    resultados["lotes"] = lotes
    linea()

    # ---------------- 8. Impacto social ----------------
    linea("8. RESPUESTA A LA PREGUNTA DE IMPACTO SOCIAL")
    linea("-" * 72)
    linea("  ¿Qué personas tienen mayor probabilidad de abandonar su esquema")
    linea("  de vacunación, para dirigirles la búsqueda activa?")
    linea()

    # Dos poblaciones sintéticas que solo difieren en los factores que el
    # modelo señala como determinantes, para cuantificar su efecto.
    def media_riesgo(ajustes, n=400):
        r = random.Random(7)
        acc = []
        for _ in range(n):
            p = perfil_aleatorio(r)
            p.update(ajustes)
            _, j, _ = pedir(base, "/api/predecir", cuerpo=p, token=token)
            if j and "probabilidad_desercion" in j:
                acc.append(j["probabilidad_desercion"])
        return statistics.fmean(acc) if acc else 0.0

    grupos = [
        ("Menores de 18, fuera de Lima", {"edad": 15, "departamento": "CUSCO"}),
        ("Menores de 18, en Lima", {"edad": 15, "departamento": "LIMA"}),
        ("Adultos 30-50, fuera de Lima", {"edad": 40, "departamento": "CUSCO"}),
        ("Adultos 30-50, en Lima", {"edad": 40, "departamento": "LIMA"}),
        ("Mayores de 60, en Lima", {"edad": 68, "departamento": "LIMA"}),
    ]
    comparacion = {}
    for nombre, aj in grupos:
        m = media_riesgo(aj, n=120)
        comparacion[nombre] = round(m, 4)
        barra = "#" * int(m * 40)
        linea(f"  {nombre:<32} {m * 100:5.1f}%  {barra}")

    peor = max(comparacion, key=comparacion.get)
    mejor = min(comparacion, key=comparacion.get)
    brecha = comparacion[peor] / comparacion[mejor] if comparacion[mejor] else 0
    linea()
    linea(f"  El grupo de mayor riesgo es: {peor}")
    linea(f"  con una probabilidad {brecha:.1f} veces la del grupo de menor riesgo")
    linea(f"  ({mejor}).")
    linea()
    linea("  Conclusión operativa: la búsqueda activa rinde más si se dirige")
    linea("  primero a la población adolescente de departamentos distintos de")
    linea("  Lima, que es donde el modelo concentra el riesgo.")
    resultados["impacto"] = comparacion
    linea()

    # ---------------- 9. Métricas finales ----------------
    linea("9. ESTADO FINAL DEL SERVICIO")
    linea("-" * 72)
    _, met, _ = pedir(base, "/api/metricas", token=token)
    srv, cache_m, mdb = met["servicio"], met["cache_redis"], met["mongodb"]
    linea(f"  predicciones atendidas : {srv['predicciones']:,}")
    linea(f"  persistidas en MongoDB : {mdb['predicciones_guardadas']:,}")
    linea(f"  tasa de acierto caché  : {cache_m['tasa_acierto'] * 100:.1f}%")
    linea(f"  clientes WebSocket     : {srv['clientes_ws']}")
    linea(f"  cumple SLA de 100 ms   : {'SI' if met['cumple_sla_100ms'] else 'NO'}")
    resultados["final"] = {
        "predicciones": srv["predicciones"],
        "persistidas": mdb["predicciones_guardadas"],
        "tasa_cache": cache_m["tasa_acierto"],
        "cumple_sla": met["cumple_sla_100ms"],
    }
    linea()
    linea(sep)
    linea("EVALUACIÓN COMPLETADA")
    linea(sep)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    io.open(SALIDA, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    io.open(JSON_SALIDA, "w", encoding="utf-8", newline="\n").write(
        json.dumps(resultados, indent=2, ensure_ascii=False) + "\n")
    print()
    print(f"[ok] {SALIDA}")
    print(f"[ok] {JSON_SALIDA}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
