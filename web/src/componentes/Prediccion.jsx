import { useState } from 'react'
import { api } from '../api.js'

// Departamentos con mayor volumen de registros en el padrón nacional.
const DEPARTAMENTOS = [
  'LIMA', 'CUSCO', 'AREQUIPA', 'PIURA', 'LA LIBERTAD', 'LAMBAYEQUE',
  'JUNIN', 'CAJAMARCA', 'PUNO', 'ANCASH', 'LORETO', 'ICA',
  'HUANUCO', 'SAN MARTIN', 'AYACUCHO', 'UCAYALI', 'TACNA',
]

const FABRICANTES = ['PFIZER', 'SINOPHARM', 'ASTRAZENECA']

// Perfiles de referencia: extremos del espectro aprendido por el modelo.
// Sirven para mostrar en la exposición que las predicciones responden a
// los coeficientes y no a un valor fijo.
const EJEMPLOS = [
  {
    nombre: 'Adolescente rural, intervalo corto',
    perfil: {
      edad: 15, sexo: 'MASCULINO', departamento: 'CUSCO',
      fabricante: 'PFIZER', dias_desde_primera_dosis: 400,
      intervalo_entre_dosis: 25, grupo_riesgo_priorizado: false,
    },
  },
  {
    nombre: 'Adulto mayor urbano, seguimiento sostenido',
    perfil: {
      edad: 68, sexo: 'FEMENINO', departamento: 'LIMA',
      fabricante: 'PFIZER', dias_desde_primera_dosis: 300,
      intervalo_entre_dosis: 90, grupo_riesgo_priorizado: true,
    },
  },
]

const PERFIL_INICIAL = {
  edad: 32,
  sexo: 'FEMENINO',
  departamento: 'LIMA',
  fabricante: 'PFIZER',
  dias_desde_primera_dosis: 365,
  intervalo_entre_dosis: 60,
  grupo_riesgo_priorizado: false,
}

const colorRiesgo = (nivel) =>
  ({ ALTO: 'var(--riesgo-alto)', MEDIO: 'var(--riesgo-medio)' })[nivel] ??
  'var(--riesgo-bajo)'

export default function Prediccion({ token }) {
  const [perfil, setPerfil] = useState(PERFIL_INICIAL)
  const [resultado, setResultado] = useState(null)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  const cambiar = (campo) => (e) => {
    const el = e.target
    const valor =
      el.type === 'checkbox'
        ? el.checked
        : el.type === 'number'
          ? Number(el.value)
          : el.value
    setPerfil((p) => ({ ...p, [campo]: valor }))
  }

  const consultar = async (p = perfil) => {
    setError('')
    setCargando(true)
    try {
      setResultado(await api.predecir(token, p))
    } catch (err) {
      setError(err.message || 'No se pudo obtener la predicción')
      setResultado(null)
    } finally {
      setCargando(false)
    }
  }

  const usarEjemplo = (ej) => {
    setPerfil(ej.perfil)
    consultar(ej.perfil)
  }

  return (
    <div className="rejilla rejilla-2">
      <div className="tarjeta">
        <div className="tarjeta-titulo">Perfil del paciente</div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            consultar()
          }}
        >
          <div className="formulario-rejilla">
            <div className="campo">
              <label htmlFor="edad">Edad</label>
              <input
                id="edad" type="number" min="0" max="120"
                value={perfil.edad} onChange={cambiar('edad')} required
              />
            </div>

            <div className="campo">
              <label htmlFor="sexo">Sexo</label>
              <select id="sexo" value={perfil.sexo} onChange={cambiar('sexo')}>
                <option value="FEMENINO">Femenino</option>
                <option value="MASCULINO">Masculino</option>
              </select>
            </div>

            <div className="campo">
              <label htmlFor="departamento">Departamento</label>
              <select
                id="departamento"
                value={perfil.departamento}
                onChange={cambiar('departamento')}
              >
                {DEPARTAMENTOS.map((d) => (
                  <option key={d} value={d}>{d}</option>
                ))}
              </select>
            </div>

            <div className="campo">
              <label htmlFor="fabricante">Fabricante</label>
              <select
                id="fabricante"
                value={perfil.fabricante}
                onChange={cambiar('fabricante')}
              >
                {FABRICANTES.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>
            </div>

            <div className="campo">
              <label htmlFor="dias">Días desde la primera dosis</label>
              <input
                id="dias" type="number" min="0" max="2000"
                value={perfil.dias_desde_primera_dosis}
                onChange={cambiar('dias_desde_primera_dosis')} required
              />
            </div>

            <div className="campo">
              <label htmlFor="intervalo">Intervalo entre dosis (días)</label>
              <input
                id="intervalo" type="number" min="0" max="900"
                value={perfil.intervalo_entre_dosis}
                onChange={cambiar('intervalo_entre_dosis')} required
              />
            </div>
          </div>

          <label className="casilla">
            <input
              type="checkbox"
              checked={perfil.grupo_riesgo_priorizado}
              onChange={cambiar('grupo_riesgo_priorizado')}
            />
            Pertenece a grupo de riesgo priorizado
          </label>

          <div style={{ marginTop: 16 }}>
            <button className="boton" type="submit" disabled={cargando}>
              {cargando ? 'Calculando…' : 'Predecir deserción'}
            </button>
          </div>
        </form>

        <div style={{ marginTop: 18 }}>
          <div className="tarjeta-titulo" style={{ marginBottom: 10 }}>
            Perfiles de referencia
          </div>
          {EJEMPLOS.map((ej) => (
            <button
              key={ej.nombre}
              className="salir"
              style={{ display: 'block', width: '100%', textAlign: 'left', marginBottom: 7 }}
              onClick={() => usarEjemplo(ej)}
              disabled={cargando}
            >
              {ej.nombre}
            </button>
          ))}
        </div>
      </div>

      <div className="tarjeta">
        <div className="tarjeta-titulo">Resultado</div>

        {error && <div className="error">{error}</div>}

        {!resultado && !error && (
          <div className="vacio">
            Completa el perfil y pulsa <strong>Predecir deserción</strong>.
            <br />
            La respuesta llega del modelo entrenado sobre 30.8 millones de
            registros.
          </div>
        )}

        {resultado && (
          <div className="resultado">
            <div className="resultado-cabecera">
              <div>
                <div
                  className="resultado-prob"
                  style={{ color: colorRiesgo(resultado.nivel_riesgo) }}
                >
                  {(resultado.probabilidad_desercion * 100).toFixed(1)}%
                </div>
                <div className="indicador-nota">
                  probabilidad de no completar el esquema
                </div>
              </div>
              <span className={`etiqueta ${resultado.nivel_riesgo}`}>
                RIESGO {resultado.nivel_riesgo}
              </span>
            </div>

            <div className="barra">
              <div
                className="barra-relleno"
                style={{
                  width: `${resultado.probabilidad_desercion * 100}%`,
                  background: colorRiesgo(resultado.nivel_riesgo),
                }}
              />
            </div>

            <div className="recomendacion">{resultado.recomendacion}</div>

            <div className="meta-resultado">
              <span>clasificación: {resultado.clasificacion}</span>
              <span>latencia: {resultado.latencia_ms.toFixed(2)} ms</span>
              <span>
                origen: {resultado.desde_cache ? 'caché Redis' : 'modelo'}
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
