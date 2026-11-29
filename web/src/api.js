/* ------------------------------------------------------------------
   Cliente de la API coordinadora.
   Concentra aquí las llamadas HTTP y la conexión WebSocket para que los
   componentes no manipulen directamente fetch ni el token.
   ------------------------------------------------------------------ */

// En desarrollo Vite redirige /api y /ws al contenedor de la API; en
// producción el mismo nginx que sirve la SPA hace de proxy inverso. En
// ambos casos el navegador ve un único origen.
const BASE = import.meta.env.VITE_API_BASE ?? ''

const CLAVE_SESION = 'vacunacion.sesion'

export function leerSesion() {
  try {
    const crudo = localStorage.getItem(CLAVE_SESION)
    if (!crudo) return null
    const s = JSON.parse(crudo)
    // El token expira a las ocho horas; si ya venció no tiene sentido
    // devolverlo y provocar un 401 en la primera llamada.
    if (s.expiraEn && Date.now() > s.expiraEn) {
      localStorage.removeItem(CLAVE_SESION)
      return null
    }
    return s
  } catch {
    return null
  }
}

export function guardarSesion(s) {
  try {
    localStorage.setItem(CLAVE_SESION, JSON.stringify(s))
  } catch {
    /* modo privado o almacenamiento lleno: la sesión solo vivirá en memoria */
  }
}

export function borrarSesion() {
  try {
    localStorage.removeItem(CLAVE_SESION)
  } catch {
    /* sin consecuencias */
  }
}

class ErrorApi extends Error {
  constructor(mensaje, estado) {
    super(mensaje)
    this.estado = estado
  }
}

async function pedir(ruta, { metodo = 'GET', cuerpo, token } = {}) {
  const cabeceras = {}
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json'
  if (token) cabeceras['Authorization'] = `Bearer ${token}`

  let r
  try {
    r = await fetch(BASE + ruta, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    })
  } catch {
    throw new ErrorApi('No se pudo contactar con el servicio', 0)
  }

  const texto = await r.text()
  let datos = null
  if (texto) {
    try {
      datos = JSON.parse(texto)
    } catch {
      datos = null
    }
  }

  if (!r.ok) {
    throw new ErrorApi(datos?.error ?? `Error ${r.status}`, r.status)
  }
  return datos
}

export const api = {
  salud: () => pedir('/api/salud'),

  login: (usuario, contrasena) =>
    pedir('/api/login', { metodo: 'POST', cuerpo: { usuario, contrasena } }),

  predecir: (token, perfil) =>
    pedir('/api/predecir', { metodo: 'POST', cuerpo: perfil, token }),

  predecirLote: (token, perfiles) =>
    pedir('/api/predecir/lote', { metodo: 'POST', cuerpo: perfiles, token }),

  metricas: (token) => pedir('/api/metricas', { token }),

  entrenamiento: (token) => pedir('/api/entrenamiento', { token }),
}

/**
 * Abre el canal WebSocket de predicciones en tiempo real.
 *
 * Devuelve una función para cerrarlo. Si la conexión se pierde se
 * reintenta con una espera creciente, de modo que un reinicio de la API
 * no deja el panel mudo para siempre.
 */
export function conectarWS({ token, alMensaje, alEstado }) {
  let socket = null
  let temporizador = null
  let intentos = 0
  let cerrado = false

  const abrir = () => {
    if (cerrado) return
    const esquema = location.protocol === 'https:' ? 'wss' : 'ws'
    const destino = BASE
      ? BASE.replace(/^http/, 'ws') + '/ws'
      : `${esquema}://${location.host}/ws`

    try {
      // El navegador no permite cabeceras en un WebSocket: el JWT viaja
      // como subprotocolo y el servidor responde confirmando 'jwt'. Así el
      // token no aparece en la URL ni en los logs del proxy.
      socket = new WebSocket(destino, ['jwt', token])
    } catch {
      programarReintento()
      return
    }

    socket.onopen = () => {
      intentos = 0
      alEstado?.(true)
    }

    socket.onmessage = (ev) => {
      try {
        alMensaje?.(JSON.parse(ev.data))
      } catch {
        /* una trama ilegible no debe tumbar el panel */
      }
    }

    socket.onclose = () => {
      alEstado?.(false)
      programarReintento()
    }

    socket.onerror = () => {
      // onclose se dispara a continuación y allí se programa el reintento.
      socket?.close()
    }
  }

  const programarReintento = () => {
    if (cerrado) return
    intentos += 1
    const espera = Math.min(1000 * 2 ** (intentos - 1), 15000)
    temporizador = setTimeout(abrir, espera)
  }

  abrir()

  return () => {
    cerrado = true
    clearTimeout(temporizador)
    socket?.close()
  }
}
