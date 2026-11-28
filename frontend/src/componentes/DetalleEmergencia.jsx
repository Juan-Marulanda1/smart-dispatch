import { useState } from 'react';
import { useApi } from '../api/index.js';
import {
  ACCIONES_EMERGENCIA,
  COLOR_GRAVEDAD,
  EMERGENCIA_ACTIVA,
  ETIQUETA_ACCION,
  ETIQUETA_ESTADO_EMERGENCIA,
} from '../dominio/presentacion.js';
import { useAccion } from '../hooks/useAccion.js';
import AvisoError from './AvisoError.jsx';
import Insignia from './Insignia.jsx';

const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString() : '—');

function Ficha({ e }) {
  return (
    <dl className="ficha">
      <dt>Paciente</dt><dd>{e.paciente}</dd>
      <dt>Gravedad</dt><dd><Insignia color={COLOR_GRAVEDAD[e.gravedad]}>{e.gravedad}</Insignia></dd>
      <dt>Estado</dt><dd>{ETIQUETA_ESTADO_EMERGENCIA[e.estado]}</dd>
      <dt>Triaje</dt><dd>{e.origen_triaje ?? '—'}{e.motivo_triaje && ` — ${e.motivo_triaje}`}</dd>
      <dt>Especialidad</dt><dd>{e.especialidad_requerida}{e.requiere_uci && ' (UCI)'}</dd>
      <dt>Ambulancia</dt><dd>{e.ambulancia_id ?? '—'}</dd>
      <dt>Hospital destino</dt><dd>{e.hospital_destino_id ?? '—'}</dd>
      <dt>Recibida / asignada</dt><dd>{hora(e.recibida_en)} / {hora(e.asignada_en)}</dd>
    </dl>
  );
}

/** Selector de emergencias activas + ficha con cancelar y reasignar hospital. */
export default function DetalleEmergencia({ emergencias, seleccionadaId, alSeleccionar, alCambiar }) {
  const api = useApi();
  const { ejecutar, error, limpiar, ocupado } = useAccion(alCambiar);
  const [mensaje, setMensaje] = useState(null);
  const activas = emergencias.filter((e) => EMERGENCIA_ACTIVA[e.estado]);
  const seleccionada = emergencias.find((e) => e.id === seleccionadaId);

  const accionar = async (accion) => {
    setMensaje(null);
    const resultado = await ejecutar(() => api.emergencias.ejecutar(seleccionada.id, accion));
    if (resultado) setMensaje(`${ETIQUETA_ACCION[accion]}: hecho`);
  };

  return (
    <section className="panel" aria-label="Detalle de emergencia">
      <h2>Emergencias</h2>
      <select
        value={seleccionadaId ?? ''}
        onChange={(ev) => { setMensaje(null); alSeleccionar(ev.target.value || null); }}
        aria-label="Seleccionar emergencia"
      >
        <option value="">— Elige una emergencia (o haz clic en el mapa) —</option>
        {activas.map((e) => (
          <option key={e.id} value={e.id}>{e.id} · {e.paciente} · {e.gravedad}</option>
        ))}
      </select>
      {seleccionada && (
        <>
          <Ficha e={seleccionada} />
          <div className="acciones">
            {ACCIONES_EMERGENCIA[seleccionada.estado].map((accion) => (
              <button key={accion} type="button" disabled={ocupado} onClick={() => accionar(accion)}>
                {ETIQUETA_ACCION[accion]}
              </button>
            ))}
          </div>
        </>
      )}
      {mensaje && <p className="exito" role="status">{mensaje}</p>}
      <AvisoError error={error} alCerrar={limpiar} />
    </section>
  );
}
