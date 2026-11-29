import { useEffect, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { api } from '../api.js'

const EJE = { fill: '#8b98a9', fontSize: 11 }

const CAJA_TOOLTIP = {
  background: '#1f2733',
  border: '1px solid #2a3441',
  borderRadius: 8,
  fontSize: 12,
  color: '#e6edf3',
}

const DEPARTAMENTOS = [
  'LIMA', 'CUSCO', 'AREQUIPA', 'PIURA', 'LA LIBERTAD', 'LAMBAYEQUE',
  'JUNIN', 'CAJAMARCA', 'PUNO', 'ANCASH', 'LORETO', 'ICA',
  'HUANUCO', 'SAN MARTIN', 'AYACUCHO', 'UCAYALI', 'TACNA',
]

const FABRICANTES = ['PFIZER', 'SINOPHARM', 'ASTRAZENECA']

const COLOR_RIESGO = { ALTO: '#f0616d', MEDIO: '#e8a33d', BAJO: '#3fb97f' }

// Parámetros por omisión de la simulación: una población mixta nacional.
const PARAMETROS_INICIALES = {
  tamano: 2000,
  edadMin: 12,
  edadMax: 80,
  departamento: 'NACIONAL',
  fabricante: 'MIXTO',
  intervaloMin: 20,
  intervaloMax: 200,
  pctRiesgo: 15,
}

const azarEntero = (a, b) => a + Math.floor(Math.random() * (b - a + 1))
const elegir = (lista) => lista[Math.floor(Math.random() * lista.length)]

// generarPoblacion construye los perfiles sintéticos que se envían al
// endpoint de lote. Cada atributo se sortea dentro del rango configurado
// en la interfaz.
function generarPoblacion(p) {
  return Array.from({ length: p.tamano }, () => ({
    edad: azarEntero(p.edadMin, p.edadMax),
    sexo: Math.random() < 0.5 ? 'MASCULINO' : 'FEMENINO',
    departamento: p.departamento === 'NACIONAL' ? elegir(DEPARTAMENTOS) : p.departamento,
    fabricante: p.fabricante === 'MIXTO' ? elegir(FABRICANTES) : p.fabricante,
    dias_desde_primera_dosis: azarEntero(200, 900),
    intervalo_entre_dosis: azarEntero(p.intervaloMin, p.intervaloMax),
    grupo_riesgo_priorizado: Math.random() * 100 < p.pctRiesgo,
  }))
}

function Indicador({ titulo, valor, nota }) {
  return (
    <div className="tarjeta">
      <div className="tarjeta-titulo">{titulo}</div>
      <div className="indicador-valor">{valor}</div>
      {nota && <div className="indicador-nota">{nota}</div>}
    </div>
  )
}

/**
 * Vista de resultados del entrenamiento distribuido y de simulación.
 *
 * La primera mitad muestra cómo convergió el modelo en el clúster y cuánto
 * escala el cálculo con más workers. La segunda permite configurar una
 * población desde la interfaz y evaluarla con el endpoint de lote, que
 * reparte los perfiles entre goroutines en el servidor.
 */
export default function Entrenamiento({ token }) {
  const [datos, setDatos] = useState(null)
  const [error, setError] = useState('')
  const [param, setParam] = useState(PARAMETROS_INICIALES)
  const [sim, setSim] = useState(null)
  const [simulando, setSimulando] = useState(false)
  const [errorSim, setErrorSim] = useState('')

  useEffect(() => {
    let vigente = true
    api
      .entrenamiento(token)
      .then((d) => vigente && setDatos(d))
      .catch((e) => vigente && setError(e.message))
    return () => {
      vigente = false
    }
  }, [token])

  const cambiar = (campo) => (e) => {
    const v = e.target.type === 'number' ? Number(e.target.value) : e.target.value
    setParam((p) => ({ ...p, [campo]: v }))
  }

  const simular = async (e) => {
    e.preventDefault()
    setErrorSim('')
    if (param.edadMin > param.edadMax || param.intervaloMin > param.intervaloMax) {
      setErrorSim('Los valores mínimos no pueden superar a los máximos.')
      return
    }
    if (param.tamano < 1 || param.tamano > 10000) {
      setErrorSim('La población debe tener entre 1 y 10,000 perfiles.')
      return
    }
    setSimulando(true)
    try {
      const perfiles = generarPoblacion(param)
      const r = await api.predecirLote(token, perfiles)
      const conteo = { ALTO: 0, MEDIO: 0, BAJO: 0 }
      const bins = Array.from({ length: 10 }, (_, i) => ({
        rango: `${i * 10}-${i * 10 + 10}%`,
        perfiles: 0,
      }))
      let suma = 0
      for (const x of r.resultados) {
        conteo[x.nivel_riesgo] += 1
        suma += x.probabilidad_desercion
        bins[Math.min(9, Math.floor(x.probabilidad_desercion * 10))].perfiles += 1
      }
      setSim({
        total: r.total,
        latencia: r.latencia_ms,
        porPerfil: r.latencia_por_item,
        media: suma / r.total,
        desertores: Math.round(suma),
        conteo,
        bins,
      })
    } catch (err) {
      setErrorSim(err.message)
    } finally {
      setSimulando(false)
    }
  }

  if (error) return <div className="error">{error}</div>
  if (!datos) return <div className="cargando">Cargando resultados del entrenamiento…</div>

  const { cluster, historial, benchmark, metricas } = datos
  // La curva completa tiene 300 rondas; se dibuja cada ronda porque
  // recharts lo maneja sin problema y así se ve el tramo inicial.
  const curva = historial.map((h) => ({
    ronda: h.ronda,
    perdida: Number(h.perdida.toFixed(5)),
    ms: Number(h.ms.toFixed(1)),
  }))
  const escalado = (benchmark?.resultados ?? []).map((b) => ({
    workers: b.workers,
    speedup: Number(b.speedup.toFixed(2)),
    ideal: b.workers,
  }))

  return (
    <div className="rejilla" style={{ gap: 16 }}>
      <div className="rejilla rejilla-4">
        <Indicador
          titulo="Nodos del clúster"
          valor={cluster.nodos}
          nota={`topología ${cluster.topologia}`}
        />
        <Indicador
          titulo="Rondas de entrenamiento"
          valor={cluster.rondas}
          nota={`${cluster.ms_por_ronda} ms por ronda · lr ${cluster.tasa_aprendizaje}`}
        />
        <Indicador
          titulo="Muestras procesadas"
          valor={`${(cluster.muestras / 1e6).toFixed(1)} M`}
          nota={`${cluster.duracion_seg} s de entrenamiento total`}
        />
        <Indicador
          titulo="Pérdida final"
          valor={cluster.perdida_final.toFixed(4)}
          nota={`desde 0.6931 · F1 ${metricas.f1.toFixed(4)}`}
        />
      </div>

      <div className="rejilla rejilla-2">
        <div className="tarjeta">
          <div className="tarjeta-titulo">Convergencia · pérdida logística por ronda</div>
          <ResponsiveContainer width="100%" height={230}>
            <LineChart data={curva} margin={{ top: 4, right: 8, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
              <XAxis
                dataKey="ronda" type="number" domain={[1, 'dataMax']}
                ticks={[1, 50, 100, 150, 200, 250, 300]}
                tick={EJE} axisLine={false} tickLine={false}
              />
              <YAxis tick={EJE} axisLine={false} tickLine={false} domain={['auto', 'auto']} />
              <Tooltip contentStyle={CAJA_TOOLTIP} labelFormatter={(r) => `ronda ${r}`} />
              <Line type="monotone" dataKey="perdida" stroke="#4a9eff" dot={false} strokeWidth={2} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            Cada ronda difunde los pesos a los {cluster.nodos} nodos por TCP, espera
            sus gradientes parciales y los agrega en el coordinador.
          </div>
        </div>

        <div className="tarjeta">
          <div className="tarjeta-titulo">Escalabilidad · speedup frente a workers</div>
          <ResponsiveContainer width="100%" height={230}>
            <LineChart data={escalado} margin={{ top: 4, right: 8, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
              <XAxis dataKey="workers" tick={EJE} axisLine={false} tickLine={false} />
              <YAxis tick={EJE} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={CAJA_TOOLTIP} labelFormatter={(w) => `${w} workers`} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Line type="monotone" dataKey="speedup" name="medido" stroke="#3fb97f" strokeWidth={2} isAnimationActive={false} />
              <Line type="monotone" dataKey="ideal" name="ideal" stroke="#8b98a9" strokeDasharray="4 4" dot={false} isAnimationActive={false} />
            </LineChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            Benchmark sobre {benchmark?.numcpu ?? '—'} núcleos: el cálculo del gradiente se
            reparte entre goroutines que acumulan en memoria privada.
          </div>
        </div>
      </div>

      <div className="rejilla rejilla-2">
        <div className="tarjeta">
          <div className="tarjeta-titulo">Simulación · configurar población</div>
          <form onSubmit={simular}>
            <div className="formulario-rejilla">
              <div className="campo">
                <label>Tamaño de la población</label>
                <input type="number" min="1" max="10000" value={param.tamano} onChange={cambiar('tamano')} />
              </div>
              <div className="campo">
                <label>Departamento</label>
                <select value={param.departamento} onChange={cambiar('departamento')}>
                  <option value="NACIONAL">Mezcla nacional</option>
                  {DEPARTAMENTOS.map((d) => (
                    <option key={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div className="campo">
                <label>Edad mínima</label>
                <input type="number" min="0" max="120" value={param.edadMin} onChange={cambiar('edadMin')} />
              </div>
              <div className="campo">
                <label>Edad máxima</label>
                <input type="number" min="0" max="120" value={param.edadMax} onChange={cambiar('edadMax')} />
              </div>
              <div className="campo">
                <label>Intervalo mínimo entre dosis (días)</label>
                <input type="number" min="0" value={param.intervaloMin} onChange={cambiar('intervaloMin')} />
              </div>
              <div className="campo">
                <label>Intervalo máximo entre dosis (días)</label>
                <input type="number" min="0" value={param.intervaloMax} onChange={cambiar('intervaloMax')} />
              </div>
              <div className="campo">
                <label>Fabricante</label>
                <select value={param.fabricante} onChange={cambiar('fabricante')}>
                  <option value="MIXTO">Mixto</option>
                  {FABRICANTES.map((f) => (
                    <option key={f}>{f}</option>
                  ))}
                </select>
              </div>
              <div className="campo">
                <label>% en grupo priorizado</label>
                <input type="number" min="0" max="100" value={param.pctRiesgo} onChange={cambiar('pctRiesgo')} />
              </div>
            </div>
            {errorSim && <div className="error">{errorSim}</div>}
            <button className="boton" type="submit" disabled={simulando}>
              {simulando ? 'Simulando…' : 'Ejecutar simulación'}
            </button>
          </form>
        </div>

        <div className="tarjeta">
          <div className="tarjeta-titulo">Resultado de la simulación</div>
          {!sim ? (
            <div className="vacio">
              Configure una población y ejecute la simulación: los perfiles se
              evalúan en paralelo en la API con una goroutine por perfil.
            </div>
          ) : (
            <>
              <div className="rejilla rejilla-3" style={{ marginBottom: 12 }}>
                <div>
                  <div className="indicador-nota">deserción media</div>
                  <div className="indicador-valor">{(sim.media * 100).toFixed(1)}%</div>
                </div>
                <div>
                  <div className="indicador-nota">desertores esperados</div>
                  <div className="indicador-valor">{sim.desertores.toLocaleString('es-PE')}</div>
                </div>
                <div>
                  <div className="indicador-nota">a priorizar (riesgo alto)</div>
                  <div className="indicador-valor" style={{ color: COLOR_RIESGO.ALTO }}>
                    {sim.conteo.ALTO.toLocaleString('es-PE')}
                  </div>
                </div>
              </div>
              <ResponsiveContainer width="100%" height={170}>
                <BarChart data={sim.bins} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
                  <XAxis dataKey="rango" tick={{ ...EJE, fontSize: 9 }} axisLine={false} tickLine={false} />
                  <YAxis tick={EJE} axisLine={false} tickLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={CAJA_TOOLTIP} cursor={{ fill: 'rgba(74,158,255,0.07)' }} />
                  <Bar dataKey="perfiles" radius={[4, 4, 0, 0]} isAnimationActive={false}>
                    {sim.bins.map((b, i) => (
                      <Cell key={b.rango} fill={i >= 7 ? COLOR_RIESGO.ALTO : i >= 4 ? COLOR_RIESGO.MEDIO : COLOR_RIESGO.BAJO} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="nota-pie">
                {sim.total.toLocaleString('es-PE')} perfiles evaluados en{' '}
                {sim.latencia.toFixed(2)} ms ({(sim.porPerfil * 1000).toFixed(1)} µs por perfil) ·
                ALTO {sim.conteo.ALTO} · MEDIO {sim.conteo.MEDIO} · BAJO {sim.conteo.BAJO}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
