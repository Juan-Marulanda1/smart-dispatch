import { useApi } from '../api/index.js';
import {
  ACCIONES_AMBULANCIA,
  COLOR_ESTADO_AMBULANCIA,
  ETIQUETA_ACCION,
  ETIQUETA_ESTADO_AMBULANCIA,
  ETIQUETA_TIPO_AMBULANCIA,
} from '../dominio/presentacion.js';
import { useAccion } from '../hooks/useAccion.js';
import AvisoError from './AvisoError.jsx';
import Insignia from './Insignia.jsx';

/** Flota y sus transiciones. Los botones salen de ACCIONES_AMBULANCIA; la API valida. */
export default function PanelAmbulancias({ ambulancias, alCambiar }) {
  const api = useApi();
  const { ejecutar, error, limpiar, ocupado } = useAccion(alCambiar);

  return (
    <section className="panel" aria-label="Ambulancias">
      <h2>Ambulancias</h2>
      <p className="nota">
        Con la simulación iniciada las unidades avanzan solas; los botones son un control manual opcional.
      </p>
      <AvisoError error={error} alCerrar={limpiar} />
      <table>
        <thead>
          <tr><th>Unidad</th><th>Tipo</th><th>Estado</th><th>Emergencia</th><th>Acciones</th></tr>
        </thead>
        <tbody>
          {ambulancias.map((a) => (
            <tr key={a.id}>
              <td>{a.id}</td>
              <td>{ETIQUETA_TIPO_AMBULANCIA[a.tipo]}</td>
              <td>
                <Insignia color={COLOR_ESTADO_AMBULANCIA[a.estado]}>
                  {ETIQUETA_ESTADO_AMBULANCIA[a.estado]}
                </Insignia>
              </td>
              <td>{a.emergencia_asignada_id ?? '—'}</td>
              <td className="acciones">
                {ACCIONES_AMBULANCIA[a.estado].map((accion) => (
                  <button
                    key={accion}
                    type="button"
                    disabled={ocupado}
                    onClick={() => ejecutar(() => api.ambulancias.ejecutar(a.id, accion))}
                  >
                    {ETIQUETA_ACCION[accion]}
                  </button>
                ))}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
