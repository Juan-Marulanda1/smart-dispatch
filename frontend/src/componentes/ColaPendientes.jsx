import { COLOR_GRAVEDAD } from '../dominio/presentacion.js';
import Insignia from './Insignia.jsx';

/** Cola de emergencias EN_ESPERA, en el orden que decide la política del dominio. */
export default function ColaPendientes({ pendientes }) {
  return (
    <section className="panel" aria-label="Cola de pendientes">
      <h2>Cola de pendientes ({pendientes.length})</h2>
      {pendientes.length === 0 ? (
        <p className="vacio">No hay emergencias esperando ambulancia.</p>
      ) : (
        <ol className="cola">
          {pendientes.map((p) => (
            <li key={p.emergencia_id}>
              <span className="posicion">#{p.posicion}</span>
              <Insignia color={COLOR_GRAVEDAD[p.gravedad]}>{p.gravedad}</Insignia>
              <span>{p.emergencia_id} — {p.paciente}</span>
              <span className="espera">{p.minutos_espera} min</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
