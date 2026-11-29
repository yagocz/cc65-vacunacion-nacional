// Captura las pantallas de la SPA con Microsoft Edge (o Chrome) en modo
// headless, a través del protocolo DevTools. Alternativa a capturar_spa.py
// que no necesita instalar Playwright.
//
// Recorre la aplicación como un usuario: acceso, predicción con flujo en
// vivo, entrenamiento y simulación, panel de administración e impacto
// social. Las imágenes se guardan en docs/capturas/.
//
// Uso (con el stack levantado):
//   node scripts/capturar_spa_edge.mjs [http://localhost:3100]
import { spawn } from 'node:child_process'
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = process.argv[2] ?? 'http://localhost:3100'
// SOLO=18_spa_panel.png limita la ejecución a las capturas indicadas.
const SOLO = process.env.SOLO ? process.env.SOLO.split(',') : null
const CAPS = join(dirname(fileURLToPath(import.meta.url)), '..', 'docs', 'capturas')
const NAVEGADORES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
]
const EXE = NAVEGADORES.find(existsSync)
if (!EXE) throw new Error('No se encontró Edge ni Chrome')

const PUERTO = 9334
const ANCHO = 1440
const navegador = spawn(EXE, [
  '--headless=new', `--remote-debugging-port=${PUERTO}`,
  `--user-data-dir=${mkdtempSync(join(tmpdir(), 'spa-'))}`,
  `--window-size=${ANCHO},900`, '--hide-scrollbars', 'about:blank',
], { stdio: 'ignore' })

const esperar = (ms) => new Promise((r) => setTimeout(r, ms))

let pagina
for (let i = 0; i < 50 && !pagina; i++) {
  try {
    const l = await (await fetch(`http://127.0.0.1:${PUERTO}/json`)).json()
    pagina = l.find((t) => t.type === 'page')
  } catch { await esperar(200) }
}
const ws = new WebSocket(pagina.webSocketDebuggerUrl)
await new Promise((r) => (ws.onopen = r))
let id = 0
const pendientes = new Map()
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data)
  if (m.id && pendientes.has(m.id)) { pendientes.get(m.id)(m); pendientes.delete(m.id) }
}
const cdp = (method, params = {}) => new Promise((r) => {
  const n = ++id
  pendientes.set(n, r)
  ws.send(JSON.stringify({ id: n, method, params }))
})
const js = async (expr) =>
  (await cdp('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true })).result?.result?.value

const clic = (texto) => js(`(() => {
  const b = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === ${JSON.stringify(texto)})
  if (b) b.click()
  return !!b
})()`)

// Escribe en un input controlado por React disparando el evento 'input'.
const escribir = (selector, valor) => js(`(() => {
  const el = document.querySelector(${JSON.stringify(selector)})
  const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
  set.call(el, ${JSON.stringify(valor)})
  el.dispatchEvent(new Event('input', { bubbles: true }))
  return true
})()`)

async function capturar(nombre, paginaCompleta = true) {
  if (SOLO && !SOLO.includes(nombre)) return
  const alto = paginaCompleta ? Math.max(900, await js('document.documentElement.scrollHeight')) : 900
  await cdp('Emulation.setDeviceMetricsOverride', { width: ANCHO, height: alto, deviceScaleFactor: 2, mobile: false })
  await esperar(1200)
  const r = await cdp('Page.captureScreenshot', { format: 'png' })
  writeFileSync(join(CAPS, nombre), Buffer.from(r.result.data, 'base64'))
  await cdp('Emulation.setDeviceMetricsOverride', { width: ANCHO, height: 900, deviceScaleFactor: 2, mobile: false })
  console.log('[ok]', nombre)
}

await cdp('Emulation.setDeviceMetricsOverride', { width: ANCHO, height: 900, deviceScaleFactor: 2, mobile: false })
await cdp('Page.navigate', { url: BASE })
await esperar(2500)

// 1. Acceso
await capturar('16_spa_acceso.png', false)
await escribir('#usuario', 'admin')
await escribir('#contrasena', 'minsa2026')
await clic('Entrar')
await esperar(2500)

// 2. Predicción con flujo en vivo
for (let i = 0; i < 3; i++) {
  await clic('Adulto mayor urbano, seguimiento sostenido'); await esperar(500)
  await clic('Adolescente rural, intervalo corto'); await esperar(500)
}
await esperar(1000)
await capturar('17_spa_prediccion.png')

// 3. Entrenamiento y simulación
await clic('Entrenamiento y simulación')
await esperar(1500)
await clic('Ejecutar simulación')
await esperar(2000)
await capturar('21_spa_entrenamiento.png')

// 4. Panel de administración (esperar un refresco de métricas y de CPU)
await clic('Panel')
await esperar(6000)
await capturar('18_spa_panel.png')

// 5. Impacto social
await clic('Impacto social')
await esperar(2000)
await capturar('19_spa_impacto.png')

ws.close()
navegador.kill()
process.exit(0)
