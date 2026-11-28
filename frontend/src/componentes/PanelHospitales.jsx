import { useApi } from '../api/index.js';
import { useAccion } from '../hooks/useAccion.js';
import AvisoError from './AvisoError.jsx';

const ocupadas = (total, libres) => total - libres;

/** Capacidad de cada hospital y alta de pacientes (libera una cama normal o UCI). */
export default function PanelHospitales({ hospitales, alCambiar }) {
  const api = useApi();
  const { ejecutar, error, limpiar, ocupado } = useAccion(alCambiar);
  const darAlta = (id, uci) => ejecutar(() => api.hospitales.darAlta(id, uci));

  return (
    <section className="panel" aria-label="Hospitales">
      <h2>Hospitales</h2>
      <AvisoError error={error} alCerrar={limpiar} />
      <ul className="hospitales">
        {hospitales.map((h) => (
          <li key={h.id}>
            <div>
              <strong>{h.nombre}</strong> <small>({h.id})</small>
              <div className="especialidades">{h.especialidades.join(' · ')}</div>
            </div>
            <div className="camas">
              <span title="ocupadas / total">
                Camas: <strong>{ocupadas(h.capacidad_camas, h.camas_disponibles)}</strong>
                /{h.capacidad_camas} ocupadas · {h.camas_disponibles} libres
              </span>
              <span title="ocupadas / total">
                UCI: <strong>{ocupadas(h.capacidad_uci, h.camas_uci_disponibles)}</strong>
                /{h.capacidad_uci} ocupadas · {h.camas_uci_disponibles} libres
              </span>
            </div>
            <div className="acciones">
              <button type="button" disabled={ocupado} onClick={() => darAlta(h.id, false)}>
                Alta
              </button>
              <button type="button" disabled={ocupado} onClick={() => darAlta(h.id, true)}>
                Alta UCI
              </button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
