import { useCallback, useEffect, useRef, useState } from 'react'
import { api, borrarSesion, conectarWS, leerSesion } from './api.js'
import Acceso from './componentes/Acceso.jsx'
import FlujoVivo from './componentes/FlujoVivo.jsx'
import Impacto from './componentes/Impacto.jsx'
import Entrenamiento from './componentes/Entrenamiento.jsx'
import PanelAdmin from './componentes/PanelAdmin.jsx'
import Prediccion from './componentes/Prediccion.jsx'

const PESTANAS = [
  { id: 'prediccion', etiqueta: 'Predicción' },
  { id: 'entrenamiento', etiqueta: 'Entrenamiento y simulación' },
  { id: 'panel', etiqueta: 'Panel' },
  { id: 'impacto', etiqueta: 'Impacto social' },
]

// Cuántos eventos del canal en tiempo real se conservan en pantalla.
const MAX_EVENTOS = 40

export default function App() {
  const [sesion, setSesion] = useState(() => leerSesion())
  const [pestana, setPestana] = useState('prediccion')
  const [metricas, setMetricas] = useState(null)
  const [eventos, setEventos] = useState([])
  const [conectado, setConectado] = useState(false)

  // El token se guarda en una referencia además del estado para que el
  // intervalo de métricas no tenga que recrearse en cada render.
  const refToken = useRef(sesion?.token)
  refToken.current = sesion?.token

  const salir = useCallback(() => {
    borrarSesion()
    setSesion(null)
    setMetricas(null)
    setEventos([])
  }, [])

  // ---- Métricas: consulta inicial y refresco periódico ----
  useEffect(() => {
    if (!sesion) return
    let vigente = true

    const consultar = async () => {
      try {
        const m = await api.metricas(refToken.current)
        if (vigente) setMetricas(m)
      } catch (err) {
        // Un token vencido debe devolver al usuario a la pantalla de
        // acceso en lugar de dejar el panel con datos congelados.
        if (err.estado === 401 && vigente) salir()
      }
    }

    consultar()
    const id = setInterval(consultar, 5000)
    return () => {
      vigente = false
      clearInterval(id)
    }
  }, [sesion, salir])

  // ---- Canal WebSocket de predicciones en tiempo real ----
  useEffect(() => {
    if (!sesion) return

    const cerrar = conectarWS({
      token: sesion.token,
      alEstado: setConectado,
      alMensaje: (msg) => {
        if (msg.tipo === 'prediccion') {
          setEventos((prev) => [msg, ...prev].slice(0, MAX_EVENTOS))
        } else if (msg.tipo === 'latido') {
          // El latido trae un resumen del servicio cada quince segundos;
          // se aprovecha para refrescar los contadores sin otra petición.
          setMetricas((m) =>
            m
              ? {
                  ...m,
                  servicio: {
                    ...m.servicio,
                    predicciones: msg.predicciones,
                    clientes_ws: msg.clientes,
                  },
                }
              : m,
          )
        }
      },
    })

    return cerrar
  }, [sesion])

  if (!sesion) return <Acceso alEntrar={setSesion} />

  return (
    <>
      <header className="cabecera">
        <div className="cabecera-marca">
          <span className="acceso-punto" />
          <span>Vacunación Nacional</span>
        </div>

        <nav className="navegacion">
          {PESTANAS.map((p) => (
            <button
              key={p.id}
              className={pestana === p.id ? 'activa' : ''}
              onClick={() => setPestana(p.id)}
            >
              {p.etiqueta}
            </button>
          ))}
        </nav>

        <div className="cabecera-derecha">
          <span className="conexion">
            <span className={`conexion-punto ${conectado ? '' : 'caida'}`} />
            {conectado ? 'en vivo' : 'sin canal'}
          </span>
          <span>
            {sesion.usuario} · {sesion.rol}
          </span>
          <button className="salir" onClick={salir}>
            Salir
          </button>
        </div>
      </header>

      <main className="contenido">
        {pestana === 'prediccion' && (
          <div className="rejilla" style={{ gap: 16 }}>
            <Prediccion token={sesion.token} />
            <FlujoVivo eventos={eventos} conectado={conectado} />
          </div>
        )}

        {pestana === 'panel' && (
          <PanelAdmin metricas={metricas} conectado={conectado} />
        )}

        {pestana === 'entrenamiento' && <Entrenamiento token={sesion.token} />}

        {pestana === 'impacto' && <Impacto />}
      </main>
    </>
  )
}
