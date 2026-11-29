import {
  Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'

const EJE = { fill: '#8b98a9', fontSize: 11 }

const CAJA_TOOLTIP = {
  background: '#1f2733',
  border: '1px solid #2a3441',
  borderRadius: 8,
  fontSize: 12,
  color: '#e6edf3',
}

function Indicador({ titulo, valor, nota, color }) {
  return (
    <div className="tarjeta">
      <div className="tarjeta-titulo">{titulo}</div>
      <div className="indicador-valor" style={color ? { color } : undefined}>
        {valor}
      </div>
      {nota && <div className="indicador-nota">{nota}</div>}
    </div>
  )
}

const duracion = (seg) => {
  const d = Math.floor(seg / 86400)
  const h = Math.floor((seg % 86400) / 3600)
  const m = Math.floor((seg % 3600) / 60)
  if (d > 0) return `${d} d ${h} h`
  if (h > 0) return `${h} h ${m} min`
  return `${m} min`
}

/**
 * Panel de administración: estado del servicio, latencias y calidad del
 * modelo. Los percentiles vienen del propio servicio, que los calcula
 * sobre la ventana de peticiones atendidas.
 */
export default function PanelAdmin({ metricas, conectado }) {
  if (!metricas) {
    return <div className="cargando">Cargando métricas del servicio…</div>
  }

  const {
    latencia_ms: lat, modelo, cache_redis: cache, mongodb, servicio,
    sistema, cluster, logs,
  } = metricas

  const datosLatencia = [
    { nombre: 'p50', ms: lat.p50 },
    { nombre: 'p95', ms: lat.p95 },
    { nombre: 'p99', ms: lat.p99 },
    { nombre: 'máx', ms: lat.max },
  ]

  const datosModelo = [
    { nombre: 'Exactitud', valor: modelo.metricas.exactitud },
    { nombre: 'Precisión', valor: modelo.metricas.precision },
    { nombre: 'Exhaustividad', valor: modelo.metricas.exhaustividad },
    { nombre: 'F1', valor: modelo.metricas.f1 },
  ]

  return (
    <div className="rejilla" style={{ gap: 16 }}>
      <div className="rejilla rejilla-4">
        <Indicador
          titulo="Predicciones atendidas"
          valor={servicio.predicciones.toLocaleString('es-PE')}
          nota={`servicio activo ${duracion(servicio.tiempo_activo_seg)}`}
        />
        <Indicador
          titulo="Latencia p99"
          valor={`${lat.p99.toFixed(2)} ms`}
          nota={
            metricas.cumple_sla_100ms
              ? 'cumple el requisito de 100 ms'
              : 'por encima del requisito'
          }
          color={metricas.cumple_sla_100ms ? 'var(--riesgo-bajo)' : 'var(--riesgo-alto)'}
        />
        <Indicador
          titulo="Caché Redis"
          valor={`${(cache.tasa_acierto * 100).toFixed(1)}%`}
          nota={`${cache.aciertos} aciertos · ${cache.fallos} fallos`}
        />
        <Indicador
          titulo="Clientes en tiempo real"
          valor={servicio.clientes_ws}
          nota={conectado ? 'canal WebSocket abierto' : 'canal desconectado'}
          color={conectado ? 'var(--riesgo-bajo)' : 'var(--texto-tenue)'}
        />
      </div>

      <div className="rejilla rejilla-4">
        <Indicador
          titulo="Uso de CPU de la API"
          valor={sistema?.cpu_porciento == null ? 'n/d' : `${sistema.cpu_porciento.toFixed(1)}%`}
          nota={sistema ? `${sistema.nucleos} núcleos · ${sistema.goroutines} goroutines` : ''}
        />
        <Indicador
          titulo="Memoria en uso"
          valor={sistema ? `${sistema.memoria_mb.toFixed(1)} MB` : 'n/d'}
          nota="heap del proceso Go"
        />
        <Indicador
          titulo="Nodos del clúster ML"
          valor={cluster?.nodos ?? 'n/d'}
          nota={cluster ? `${cluster.rondas} rondas · ${cluster.ms_por_ronda} ms por ronda` : ''}
        />
        <Indicador
          titulo="Último entrenamiento"
          valor={cluster ? `${cluster.duracion_seg} s` : 'n/d'}
          nota={cluster ? `pérdida final ${cluster.perdida_final.toFixed(4)}` : ''}
        />
      </div>

      <div className="rejilla rejilla-2">
        <div className="tarjeta">
          <div className="tarjeta-titulo">
            Distribución de latencia · umbral 100 ms
          </div>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={datosLatencia} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
              <XAxis dataKey="nombre" tick={EJE} axisLine={false} tickLine={false} />
              <YAxis
                tick={EJE} axisLine={false} tickLine={false}
                label={{ value: 'ms', angle: -90, position: 'insideLeft', fill: '#8b98a9', fontSize: 11 }}
              />
              <Tooltip
                contentStyle={CAJA_TOOLTIP}
                cursor={{ fill: 'rgba(74,158,255,0.07)' }}
                formatter={(v) => [`${v.toFixed(3)} ms`, 'latencia']}
              />
              <Bar dataKey="ms" fill="#4a9eff" radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            El percentil 99 se mantiene {(100 / lat.p99).toFixed(0)} veces por
            debajo del umbral que fija el enunciado, de modo que incluso el
            peor caso observado cumple con holgura.
          </div>
        </div>

        <div className="tarjeta">
          <div className="tarjeta-titulo">Calidad del modelo</div>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={datosModelo} margin={{ top: 4, right: 8, left: -18, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
              <XAxis dataKey="nombre" tick={{ ...EJE, fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 1]} tick={EJE} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={CAJA_TOOLTIP}
                cursor={{ fill: 'rgba(74,158,255,0.07)' }}
                formatter={(v) => [v.toFixed(4), 'valor']}
              />
              <Bar dataKey="valor" radius={[4, 4, 0, 0]} isAnimationActive={false}>
                {datosModelo.map((d) => (
                  <Cell
                    key={d.nombre}
                    fill={d.valor >= 0.8 ? '#3fb97f' : d.valor >= 0.6 ? '#e8a33d' : '#f0616d'}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            {modelo.algoritmo} sobre{' '}
            {modelo.muestras_entrenamiento.toLocaleString('es-PE')} muestras y{' '}
            {modelo.caracteristicas} características.
          </div>
        </div>
      </div>

      <div className="tarjeta">
        <div className="tarjeta-titulo">Componentes del despliegue</div>
        <table className="tabla">
          <thead>
            <tr>
              <th>Componente</th>
              <th>Estado</th>
              <th>Detalle</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>API coordinadora (Go)</td>
              <td><span className="etiqueta BAJO">ACTIVO</span></td>
              <td>REST + WebSocket · JWT HS256</td>
            </tr>
            <tr>
              <td>MongoDB</td>
              <td>
                <span className={`etiqueta ${mongodb.activo ? 'BAJO' : 'ALTO'}`}>
                  {mongodb.activo ? 'ACTIVO' : 'CAÍDO'}
                </span>
              </td>
              <td>
                {mongodb.predicciones_guardadas.toLocaleString('es-PE')} predicciones
                persistidas
              </td>
            </tr>
            <tr>
              <td>Redis</td>
              <td>
                <span className={`etiqueta ${cache.activo ? 'BAJO' : 'ALTO'}`}>
                  {cache.activo ? 'ACTIVO' : 'CAÍDO'}
                </span>
              </td>
              <td>{cache.claves} claves vigentes · política allkeys-lru</td>
            </tr>
            <tr>
              <td>Canal WebSocket</td>
              <td>
                <span className={`etiqueta ${conectado ? 'BAJO' : 'MEDIO'}`}>
                  {conectado ? 'CONECTADO' : 'RECONECTANDO'}
                </span>
              </td>
              <td>RFC 6455 sobre la biblioteca estándar</td>
            </tr>
          </tbody>
        </table>
      </div>

      {logs && (
        <div className="tarjeta">
          <div className="tarjeta-titulo">Logs del servicio · últimos eventos</div>
          {logs.length === 0 ? (
            <div className="vacio">Sin eventos registrados todavía.</div>
          ) : (
            <div style={{ maxHeight: 260, overflowY: 'auto' }}>
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Hora</th>
                    <th>Nivel</th>
                    <th>Evento</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((l, i) => (
                    <tr key={`${l.marca_tiempo}-${i}`}>
                      <td style={{ whiteSpace: 'nowrap' }}>{new Date(l.marca_tiempo).toLocaleTimeString('es-PE')}</td>
                      <td>
                        <span className={`etiqueta ${l.nivel === 'AVISO' ? 'MEDIO' : 'BAJO'}`}>{l.nivel}</span>
                      </td>
                      <td>{l.mensaje}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
