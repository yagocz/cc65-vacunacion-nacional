package main

// Observabilidad del servicio para el panel de administración.
//
// El enunciado pide que el panel muestre las métricas del clúster: uso de
// CPU, latencia, número de nodos y logs. La latencia ya se medía en la
// PC4; este archivo añade las otras tres piezas:
//
//   - bitacora: registro circular de los últimos eventos del servicio,
//     protegido con un mutex porque lo escriben varias goroutines a la vez.
//   - muestreadorCPU: goroutine que cada dos segundos calcula el porcentaje
//     de CPU consumido por el proceso a partir de /proc/self/stat.
//   - infoCluster: resumen de la última ejecución del clúster distribuido
//     (nodos, rondas, duración) leído del historial que deja el coordinador.
//
// Go PURO: solo biblioteca estándar.

import (
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"
)

// ---------------------------------------------------------------------------
// Bitácora circular
// ---------------------------------------------------------------------------

type entradaLog struct {
	Marca   string `json:"marca_tiempo"`
	Nivel   string `json:"nivel"`
	Mensaje string `json:"mensaje"`
}

type bitacora struct {
	mu       sync.Mutex
	entradas []entradaLog
	cap      int
	sig      int  // próxima posición a escribir
	lleno    bool // si ya se dio la vuelta al búfer
}

func nuevaBitacora(capacidad int) *bitacora {
	return &bitacora{entradas: make([]entradaLog, capacidad), cap: capacidad}
}

// registrar añade un evento y lo replica en la salida estándar, que es lo
// que muestra `docker compose logs api`.
func (b *bitacora) registrar(nivel, formato string, args ...any) {
	msg := fmt.Sprintf(formato, args...)
	log.Printf("[%s] %s", nivel, msg)

	b.mu.Lock()
	b.entradas[b.sig] = entradaLog{
		Marca:   time.Now().Format(time.RFC3339),
		Nivel:   nivel,
		Mensaje: msg,
	}
	b.sig = (b.sig + 1) % b.cap
	if b.sig == 0 {
		b.lleno = true
	}
	b.mu.Unlock()
}

// ultimas devuelve hasta n eventos, del más reciente al más antiguo.
func (b *bitacora) ultimas(n int) []entradaLog {
	b.mu.Lock()
	defer b.mu.Unlock()
	total := b.sig
	if b.lleno {
		total = b.cap
	}
	if n > total {
		n = total
	}
	out := make([]entradaLog, 0, n)
	for i := 1; i <= n; i++ {
		out = append(out, b.entradas[(b.sig-i+b.cap)%b.cap])
	}
	return out
}

// ---------------------------------------------------------------------------
// Uso de CPU del proceso
// ---------------------------------------------------------------------------

// ticksPorSegundo es el valor de USER_HZ en Linux, que es 100 en todas las
// arquitecturas que usa Docker.
const ticksPorSegundo = 100.0

type muestreadorCPU struct {
	mu        sync.RWMutex
	porciento float64 // -1 si el sistema no expone /proc (por ejemplo Windows)
}

// leerTicksCPU devuelve utime + stime del proceso, en ticks de reloj.
func leerTicksCPU() (float64, bool) {
	b, err := os.ReadFile("/proc/self/stat")
	if err != nil {
		return 0, false
	}
	// El segundo campo (nombre del ejecutable) va entre paréntesis y puede
	// contener espacios; se analiza desde el último ')'.
	s := string(b)
	i := strings.LastIndexByte(s, ')')
	if i < 0 {
		return 0, false
	}
	campos := strings.Fields(s[i+1:])
	// Tras el ')', utime y stime son los campos 12 y 13 (índices base 0).
	if len(campos) < 13 {
		return 0, false
	}
	ut, err1 := strconv.ParseFloat(campos[11], 64)
	st, err2 := strconv.ParseFloat(campos[12], 64)
	if err1 != nil || err2 != nil {
		return 0, false
	}
	return ut + st, true
}

func nuevoMuestreadorCPU(intervalo time.Duration) *muestreadorCPU {
	m := &muestreadorCPU{porciento: -1}
	go func() {
		ticksPrev, ok := leerTicksCPU()
		if !ok {
			return // sin /proc: el panel mostrará "n/d"
		}
		tPrev := time.Now()
		for range time.Tick(intervalo) {
			ticks, ok := leerTicksCPU()
			if !ok {
				continue
			}
			ahora := time.Now()
			seg := ahora.Sub(tPrev).Seconds()
			// Porcentaje respecto de la capacidad total de la máquina.
			pct := (ticks - ticksPrev) / ticksPorSegundo / seg / float64(runtime.NumCPU()) * 100
			m.mu.Lock()
			m.porciento = pct
			m.mu.Unlock()
			ticksPrev, tPrev = ticks, ahora
		}
	}()
	return m
}

func (m *muestreadorCPU) valor() float64 {
	m.mu.RLock()
	defer m.mu.RUnlock()
	return m.porciento
}

// ---------------------------------------------------------------------------
// Información del clúster de entrenamiento
// ---------------------------------------------------------------------------

type rondaEntrenamiento struct {
	Ronda    int     `json:"ronda"`
	Perdida  float64 `json:"perdida"`
	NormGrad float64 `json:"norma_gradiente"`
	MS       float64 `json:"ms"`
}

type historialEntrenamiento struct {
	Nodos     int                  `json:"nodos"`
	Rondas    int                  `json:"rondas"`
	LR        float64              `json:"lr"`
	Muestras  int64                `json:"muestras"`
	Segundos  float64              `json:"segundos"`
	Metricas  map[string]float64   `json:"metricas"`
	Historial []rondaEntrenamiento `json:"historial"`
}

// infoCluster resume la última ejecución del clúster para el panel.
func (h *historialEntrenamiento) infoCluster() map[string]any {
	var ultima, msMedio float64
	if n := len(h.Historial); n > 0 {
		ultima = h.Historial[n-1].Perdida
		for _, r := range h.Historial {
			msMedio += r.MS
		}
		msMedio /= float64(n)
	}
	return map[string]any{
		"nodos":            h.Nodos,
		"rondas":           h.Rondas,
		"tasa_aprendizaje": h.LR,
		"muestras":         h.Muestras,
		"duracion_seg":     redondear(h.Segundos, 2),
		"ms_por_ronda":     redondear(msMedio, 2),
		"perdida_final":    redondear(ultima, 6),
		"topologia":        "estrella (parameter server)",
		"protocolo":        "TCP con marco binario propio",
	}
}

// leerBenchmark carga el resultado del benchmark de speedup si existe junto
// al historial. Es opcional: si falta, el endpoint lo omite.
func leerBenchmark(rutaModelo string) any {
	b, err := os.ReadFile(filepath.Join(filepath.Dir(rutaModelo), "benchmark_speedup.json"))
	if err != nil {
		return nil
	}
	var v any
	if json.Unmarshal(b, &v) != nil {
		return nil
	}
	return v
}

// manejarEntrenamiento expone el historial del entrenamiento distribuido
// para la vista de resultados del frontend.
func (s *servicio) manejarEntrenamiento(w http.ResponseWriter, r *http.Request, usuario, rol string) {
	responder(w, http.StatusOK, map[string]any{
		"cluster":   s.hist.infoCluster(),
		"metricas":  s.hist.Metricas,
		"historial": s.hist.Historial,
		"benchmark": s.benchmark,
	})
}

// estadoSistema reúne los indicadores de recursos del proceso.
func (s *servicio) estadoSistema() map[string]any {
	var mem runtime.MemStats
	runtime.ReadMemStats(&mem)
	cpu := s.cpu.valor()
	var cpuJSON any = redondear(cpu, 2)
	if cpu < 0 {
		cpuJSON = nil
	}
	return map[string]any{
		"cpu_porciento": cpuJSON,
		"nucleos":       runtime.NumCPU(),
		"goroutines":    runtime.NumGoroutine(),
		"memoria_mb":    redondear(float64(mem.Alloc)/1024/1024, 2),
	}
}
