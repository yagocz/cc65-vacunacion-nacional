/**
 * Flujo de predicciones en tiempo real.
 *
 * Cada predicción atendida por la API se difunde por el canal WebSocket a
 * todos los clientes conectados. Este componente solo presenta lo que
 * llega; la conexión se gestiona en App para que sobreviva a los cambios
 * de pestaña.
 */
const colorRiesgo = (nivel) =>
  ({ ALTO: 'var(--riesgo-alto)', MEDIO: 'var(--riesgo-medio)' })[nivel] ??
  'var(--riesgo-bajo)'

const hora = (marca) => {
  const d = new Date(marca)
  return Number.isNaN(d.getTime())
    ? '--:--:--'
    : d.toLocaleTimeString('es-PE', { hour12: false })
}

export default function FlujoVivo({ eventos, conectado }) {
  return (
    <div className="tarjeta">
      <div
        className="tarjeta-titulo"
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}
      >
        <span>Predicciones en tiempo real</span>
        <span className="conexion" style={{ textTransform: 'none', letterSpacing: 0 }}>
          <span className={`conexion-punto ${conectado ? '' : 'caida'}`} />
          {conectado ? 'en vivo' : 'reconectando'}
        </span>
      </div>

      {eventos.length === 0 ? (
        <div className="vacio">
          Aún no hay predicciones en esta sesión.
          <br />
          Genera una desde la pestaña <strong>Predicción</strong> y aparecerá
          aquí al instante.
        </div>
      ) : (
        <div className="flujo">
          {eventos.map((ev, i) => (
            <div className="flujo-fila" key={`${ev.marca_tiempo}-${i}`}>
              <span className="flujo-hora">{hora(ev.marca_tiempo)}</span>
              <span>
                {ev.departamento}
                <span style={{ color: 'var(--texto-tenue)' }}> · {ev.edad} años</span>
              </span>
              <span
                className="flujo-prob"
                style={{ color: colorRiesgo(ev.riesgo) }}
              >
                {(ev.probabilidad * 100).toFixed(1)}%
              </span>
              <span className={`etiqueta ${ev.riesgo} oculta-movil`}>{ev.riesgo}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
