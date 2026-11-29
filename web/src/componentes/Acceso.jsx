import { useState } from 'react'
import { api, guardarSesion } from '../api.js'

/**
 * Pantalla de inicio de sesión.
 *
 * La API firma un token JWT con HMAC-SHA256 y lo devuelve junto con el rol
 * y su tiempo de vida. Aquí solo se guarda; la verificación de la firma
 * ocurre en el servidor en cada petición protegida.
 */
export default function Acceso({ alEntrar }) {
  const [usuario, setUsuario] = useState('admin')
  const [contrasena, setContrasena] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const enviar = async (e) => {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      const r = await api.login(usuario.trim(), contrasena)
      const sesion = {
        token: r.token,
        usuario: r.usuario,
        rol: r.rol,
        expiraEn: Date.now() + r.expira_seg * 1000,
      }
      guardarSesion(sesion)
      alEntrar(sesion)
    } catch (err) {
      setError(
        err.estado === 401
          ? 'Usuario o contraseña incorrectos'
          : err.message || 'No se pudo iniciar sesión',
      )
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="acceso">
      <form className="acceso-tarjeta" onSubmit={enviar}>
        <div className="acceso-marca">
          <span className="acceso-punto" />
          <h1>Vacunación Nacional</h1>
        </div>
        <p className="acceso-sub">
          Predicción de deserción en segundas y terceras dosis
        </p>

        {error && <div className="error">{error}</div>}

        <div className="campo">
          <label htmlFor="usuario">Usuario</label>
          <input
            id="usuario"
            value={usuario}
            onChange={(e) => setUsuario(e.target.value)}
            autoComplete="username"
            required
          />
        </div>

        <div className="campo">
          <label htmlFor="contrasena">Contraseña</label>
          <input
            id="contrasena"
            type="password"
            value={contrasena}
            onChange={(e) => setContrasena(e.target.value)}
            autoComplete="current-password"
            required
          />
        </div>

        <button className="boton" type="submit" disabled={enviando}>
          {enviando ? 'Verificando…' : 'Entrar'}
        </button>

        <div className="pista">
          Credenciales de demostración:
          <br />
          <code>admin</code> / <code>minsa2026</code> ·{' '}
          <code>analista</code> / <code>vacunas2026</code>
        </div>
      </form>
    </div>
  )
}
