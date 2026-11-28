import { VELOCIDADES } from '../hooks/useSimulacion.js';
import AvisoError from './AvisoError.jsx';

const formatoHora = (iso) =>
  iso ? new Date(iso).toLocaleTimeString('es-CO', { hour12: false }) : '--:--:--';

/** Controles del reloj simulado: hora, play/pausa y velocidad (segundos simulados por segundo). */
export default function RelojSimulacion({ simulacion }) {
  const { corriendo, velocidad, hora, error, setCorriendo, setVelocidad } = simulacion;
  return (
    <section className="reloj-simulacion" aria-label="Reloj de simulación">
      <span className="hora" title="Hora simulada">🕒 {formatoHora(hora)}</span>
      <button type="button" onClick={() => setCorriendo(!corriendo)}>
        {corriendo ? '⏸ Pausar' : '▶ Iniciar simulación'}
      </button>
      <label>
        Velocidad{' '}
        <select value={velocidad} onChange={(e) => setVelocidad(Number(e.target.value))}>
          {VELOCIDADES.map((v) => (
            <option key={v} value={v}>×{v}</option>
          ))}
        </select>
      </label>
      <AvisoError error={error} />
    </section>
  );
}
