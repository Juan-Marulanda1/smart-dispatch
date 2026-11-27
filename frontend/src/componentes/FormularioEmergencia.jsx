import { useEffect, useState } from 'react';
import { useApi } from '../api/index.js';
import {
  CENTRO, Especialidad, Gravedad, NivelConsciencia, OrigenTriaje,
} from '../dominio/constantes.js';
import { RESULTADO_REGISTRO } from '../dominio/presentacion.js';
import { construirSolicitud, signosVitales } from '../dominio/solicitudes.js';
import { useAccion } from '../hooks/useAccion.js';
import AvisoError from './AvisoError.jsx';
import { CAMPOS_POR_MODO } from './CamposTriaje.jsx';

export const VALORES_INICIALES = Object.freeze({
  paciente: '',
  latitud: CENTRO[0],
  longitud: CENTRO[1],
  especialidad: Especialidad.GENERAL,
  modo: OrigenTriaje.MANUAL,
  gravedad: Gravedad.AMARILLO,
  respira: true,
  frecuencia_cardiaca: 80,
  saturacion_o2: 97,
  nivel_consciencia: NivelConsciencia.ALERTA,
  sangrado_activo: false,
  puede_caminar: true,
});

const ETIQUETA_MODO = Object.freeze({
  [OrigenTriaje.MANUAL]: 'Gravedad manual',
  [OrigenTriaje.AUTOMATICO]: 'Triaje automático',
});

export default function FormularioEmergencia({ punto, alRegistrar }) {
  const api = useApi();
  const [valores, setValores] = useState(VALORES_INICIALES);
  const [evaluacion, setEvaluacion] = useState(null);
  const [mensaje, setMensaje] = useState(null);
  const { ejecutar, error, limpiar, ocupado } = useAccion(alRegistrar);

  useEffect(() => {
    if (punto) {
      setValores((v) => ({ ...v, latitud: punto.lat.toFixed(5), longitud: punto.lng.toFixed(5) }));
    }
  }, [punto]);

  const cambiar = (campo, valor) => {
    setValores((v) => ({ ...v, [campo]: valor }));
    setEvaluacion(null);
  };

  const evaluar = async () => {
    setEvaluacion(await ejecutar(() => api.triaje.evaluar(signosVitales(valores))) ?? null);
  };

  const enviar = async (evento) => {
    evento.preventDefault();
    setMensaje(null);
    const respuesta = await ejecutar(() => api.emergencias.registrar(construirSolicitud(valores)));
    if (respuesta) {
      setMensaje(RESULTADO_REGISTRO[respuesta.estado](respuesta.datos));
      setValores((v) => ({ ...v, paciente: '' }));
    }
  };

  const Campos = CAMPOS_POR_MODO[valores.modo];

  return (
    <form className="formulario" onSubmit={enviar} aria-label="Registrar emergencia">
      <h2>Registrar emergencia</h2>
      <label>
        Paciente
        <input
          value={valores.paciente}
          onChange={(e) => cambiar('paciente', e.target.value)}
          placeholder="Nombre del paciente"
        />
      </label>
      <div className="fila">
        <label>
          Latitud
          <input value={valores.latitud} onChange={(e) => cambiar('latitud', e.target.value)} />
        </label>
        <label>
          Longitud
          <input value={valores.longitud} onChange={(e) => cambiar('longitud', e.target.value)} />
        </label>
      </div>
      <p className="ayuda">Haz clic en el mapa para tomar la ubicación.</p>
      <label>
        Especialidad
        <select value={valores.especialidad} onChange={(e) => cambiar('especialidad', e.target.value)}>
          {Object.values(Especialidad).map((e) => <option key={e} value={e}>{e}</option>)}
        </select>
      </label>
      <div className="modos" role="radiogroup" aria-label="Modo de triaje">
        {Object.values(OrigenTriaje).map((m) => (
          <label key={m} className="casilla">
            <input
              type="radio"
              name="modo"
              checked={valores.modo === m}
              onChange={() => cambiar('modo', m)}
            />
            {ETIQUETA_MODO[m]}
          </label>
        ))}
      </div>
      <Campos valores={valores} cambiar={cambiar} alEvaluar={evaluar} evaluacion={evaluacion} />
      <button type="submit" disabled={ocupado}>Registrar y despachar</button>
      {mensaje && <p className="exito" role="status">{mensaje}</p>}
      <AvisoError error={error} alCerrar={limpiar} />
    </form>
  );
}
