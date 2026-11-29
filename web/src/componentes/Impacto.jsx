import {
  Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'

/* ------------------------------------------------------------------
   Todas las cifras de este panel provienen de la ejecución real del
   sistema sobre el Registro Nacional de Vacunación y están documentadas
   en docs/ del repositorio. No hay valores estimados ni de ejemplo.
   ------------------------------------------------------------------ */

const POBLACION = {
  personas: 30_968_883,   // trayectorias reconstruidas
  etiquetadas: 30_816_349, // las que entraron al modelo
  desertores: 8_339_819,
  completaron: 22_476_530,
  excluidos: 152_534,     // censura a la derecha
  dosis: 93_675_827,
}

// Distribución por dosis máxima alcanzada (docs/salida_etiquetado.txt).
// La etiqueta lleva la palabra "dosis" para que Recharts la trate como
// categoría y no como una escala numérica, que descuadraba las barras
// respecto de sus marcas en el eje.
const POR_DOSIS = [
  { dosis: '1 dosis', personas: 1_870_917, desercion: true },
  { dosis: '2 dosis', personas: 6_493_483, desercion: true },
  { dosis: '3 dosis', personas: 14_046_903, desercion: false },
  { dosis: '4 dosis', personas: 4_710_814, desercion: false },
  { dosis: '5 dosis', personas: 3_535_252, desercion: false },
  { dosis: '6 o más', personas: 311_514, desercion: false },
]

// Coeficientes aprendidos por la regresión logística. Un peso positivo
// empuja la predicción hacia la deserción.
const FACTORES = [
  { factor: 'Menor de 18 años', peso: 1.1761 },
  { factor: 'Fabricante no identificado', peso: 0.4848 },
  { factor: 'Fuera de Lima', peso: 0.4021 },
  { factor: 'Sexo masculino', peso: 0.3422 },
  { factor: 'Mayor de 60 años', peso: 0.2109 },
  { factor: 'Grupo de riesgo priorizado', peso: 0.1775 },
]

const EJE = { fill: '#8b98a9', fontSize: 11 }

const CAJA_TOOLTIP = {
  background: '#1f2733',
  border: '1px solid #2a3441',
  borderRadius: 8,
  fontSize: 12,
  color: '#e6edf3',
}

const miles = (n) => n.toLocaleString('es-PE')

export default function Impacto() {
  const tasa = (POBLACION.desertores / (POBLACION.desertores + POBLACION.completaron)) * 100

  return (
    <div className="rejilla" style={{ gap: 16 }}>
      <div className="tarjeta">
        <div className="impacto-pregunta">
          ¿Qué personas tienen mayor probabilidad de abandonar su esquema de
          vacunación, para dirigirles la búsqueda activa antes de que lo
          abandonen?
        </div>
        <p className="impacto-respuesta">
          El sistema analizó <span className="destacado">{miles(POBLACION.dosis)}</span>{' '}
          registros de dosis aplicadas y reconstruyó la trayectoria de{' '}
          <span className="destacado">{miles(POBLACION.personas)}</span> personas.
          De las <span className="destacado">{miles(POBLACION.etiquetadas)}</span>{' '}
          que quedaron en condiciones de ser evaluadas,{' '}
          <span className="destacado">{miles(POBLACION.desertores)}</span> no
          completaron las tres dosis: una tasa de deserción del{' '}
          <span className="destacado">{tasa.toFixed(2)}%</span>. Cada una es una
          persona a la que el sistema de salud puede volver a contactar.
        </p>
        <div className="nota-pie">
          Se excluyeron {miles(POBLACION.excluidos)} personas cuya última dosis
          cae dentro de los 180 días previos al corte: todavía están dentro del
          plazo para recibir la siguiente, de modo que contarlas como
          desertoras sobrestimaría el problema. Esta decisión es censura a la
          derecha, el tratamiento estándar en análisis de supervivencia.
        </div>
      </div>

      <div className="rejilla rejilla-4">
        <div className="tarjeta">
          <div className="tarjeta-titulo">Personas analizadas</div>
          <div className="indicador-valor">{(POBLACION.personas / 1e6).toFixed(1)} M</div>
          <div className="indicador-nota">trayectorias reconstruidas</div>
        </div>
        <div className="tarjeta">
          <div className="tarjeta-titulo">No completaron</div>
          <div className="indicador-valor" style={{ color: 'var(--riesgo-alto)' }}>
            {(POBLACION.desertores / 1e6).toFixed(2)} M
          </div>
          <div className="indicador-nota">{tasa.toFixed(2)}% del total</div>
        </div>
        <div className="tarjeta">
          <div className="tarjeta-titulo">Esquema completo</div>
          <div className="indicador-valor" style={{ color: 'var(--riesgo-bajo)' }}>
            {(POBLACION.completaron / 1e6).toFixed(1)} M
          </div>
          <div className="indicador-nota">tres dosis o más</div>
        </div>
        <div className="tarjeta">
          <div className="tarjeta-titulo">Dosis procesadas</div>
          <div className="indicador-valor">{(POBLACION.dosis / 1e6).toFixed(1)} M</div>
          <div className="indicador-nota">en 7.80 s de carga concurrente</div>
        </div>
      </div>

      <div className="rejilla rejilla-2">
        <div className="tarjeta">
          <div className="tarjeta-titulo">Población por dosis alcanzada</div>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart data={POR_DOSIS} margin={{ top: 4, right: 8, left: -6, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" vertical={false} />
              <XAxis
                dataKey="dosis" tick={{ ...EJE, fontSize: 10 }}
                axisLine={false} tickLine={false} interval={0}
              />
              <YAxis
                tick={EJE} axisLine={false} tickLine={false}
                tickFormatter={(v) => `${(v / 1e6).toFixed(0)}M`}
              />
              <Tooltip
                contentStyle={CAJA_TOOLTIP}
                cursor={{ fill: 'rgba(74,158,255,0.07)' }}
                formatter={(v) => [miles(v), 'personas']}
                labelFormatter={(l) => l}
              />
              {/* Una sola serie: el color de cada barra lo decide su Cell.
                  Con dos series Recharts reserva una ranura por serie
                  dentro de cada banda del eje y las barras quedan
                  desplazadas respecto de su etiqueta. */}
              <Bar dataKey="personas" radius={[4, 4, 0, 0]} maxBarSize={56}
                   isAnimationActive={false}>
                {POR_DOSIS.map((d, i) => (
                  <Cell key={i} fill={d.desercion ? '#f0616d' : '#3fb97f'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            En rojo quienes se detuvieron antes de la tercera dosis. El grupo
            más numeroso es el de quienes llegaron a dos y no continuaron:{' '}
            {miles(POR_DOSIS[1].personas)} personas. Esta distribución abarca a
            las {miles(POBLACION.personas)} personas reconstruidas, incluidas
            las censuradas que el modelo no llegó a etiquetar.
          </div>
        </div>

        <div className="tarjeta">
          <div className="tarjeta-titulo">
            Factores que elevan el riesgo · coeficientes del modelo
          </div>
          <ResponsiveContainer width="100%" height={230}>
            <BarChart
              data={FACTORES}
              layout="vertical"
              margin={{ top: 4, right: 12, left: 4, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#2a3441" horizontal={false} />
              <XAxis type="number" tick={EJE} axisLine={false} tickLine={false} />
              <YAxis
                type="category" dataKey="factor" width={150}
                tick={{ ...EJE, fontSize: 10 }} axisLine={false} tickLine={false}
              />
              <Tooltip
                contentStyle={CAJA_TOOLTIP}
                cursor={{ fill: 'rgba(74,158,255,0.07)' }}
                formatter={(v) => [`+${v.toFixed(4)}`, 'peso']}
              />
              <Bar dataKey="peso" fill="#4a9eff" radius={[0, 4, 4, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
          <div className="nota-pie">
            Ser menor de 18 años es el factor individual de mayor peso. El
            segundo hallazgo accionable es geográfico: estar fuera de Lima
            aumenta el riesgo, lo que coincide con la brecha rural que plantea
            el caso.
          </div>
        </div>
      </div>

      <div className="tarjeta">
        <div className="tarjeta-titulo">A quién sirve este sistema</div>
        <table className="tabla">
          <thead>
            <tr>
              <th>Destinatario</th>
              <th>Uso concreto</th>
              <th className="num">Alcance</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Equipos de inmunización del MINSA</td>
              <td>Priorizar la búsqueda activa en menores de 18 años fuera de Lima</td>
              <td className="num">{miles(POBLACION.desertores)}</td>
            </tr>
            <tr>
              <td>DIRESA regionales</td>
              <td>Estimar la carga de seguimiento por departamento antes de la campaña</td>
              <td className="num">25 regiones</td>
            </tr>
            <tr>
              <td>Establecimientos de salud</td>
              <td>Consultar el riesgo de un paciente durante la propia atención</td>
              <td className="num">&lt; 100 ms</td>
            </tr>
          </tbody>
        </table>
        <div className="nota-pie">
          El modelo recupera el 57.1% de los casos de deserción (exhaustividad)
          con una precisión del 81.2%. No sustituye el criterio sanitario: es
          una herramienta de priorización, útil cuando los recursos de
          seguimiento son menores que la población objetivo.
        </div>
      </div>
    </div>
  )
}
