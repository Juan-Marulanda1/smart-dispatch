import { useApi } from '../api/index.js';
import { EMERGENCIAS_DE_PRUEBA } from '../dominio/mockCola.js';
import { COLOR_GRAVEDAD } from '../dominio/presentacion.js';
import { useAccion } from '../hooks/useAccion.js';
import AvisoError from './AvisoError.jsx';
import Insignia from './Insignia.jsx';

/** Cola de emergencias EN_ESPERA, en el orden que decide la política del dominio. */
export default function ColaPendientes({ pendientes, alCambiar }) {
  const api = useApi();
  const { ejecutar, error, limpiar, ocupado } = useAccion(alCambiar);
  const cargarPrueba = () =>
    ejecutar(async () => {
      for (const solicitud of EMERGENCIAS_DE_PRUEBA) await api.emergencias.registrar(solicitud);
    });

  return (
    <section className="panel" aria-label="Cola de pendientes">
      <h2>Cola de pendientes ({pendientes.length})</h2>
      <AvisoError error={error} alCerrar={limpiar} />
      <button type="button" disabled={ocupado} onClick={cargarPrueba}>
        Cargar {EMERGENCIAS_DE_PRUEBA.length} emergencias de prueba
      </button>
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
