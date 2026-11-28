import { Gravedad, NivelConsciencia, OrigenTriaje } from '../dominio/constantes.js';
import { ETIQUETA_CONSCIENCIA } from '../dominio/presentacion.js';

/** Campos del modo MANUAL: el operador elige la gravedad. */
function CamposManual({ valores, cambiar }) {
  return (
    <label>
      Gravedad
      <select value={valores.gravedad} onChange={(e) => cambiar('gravedad', e.target.value)}>
        {Object.values(Gravedad).map((g) => <option key={g} value={g}>{g}</option>)}
      </select>
    </label>
  );
}

const Casilla = ({ nombre, texto, valores, cambiar }) => (
  <label className="casilla">
    <input
      type="checkbox"
      checked={valores[nombre]}
      onChange={(e) => cambiar(nombre, e.target.checked)}
    />
    {texto}
  </label>
);

/** Campos del modo AUTOMATICO: signos vitales para la cadena de triaje del servidor. */
function CamposSignos({ valores, cambiar, alEvaluar, evaluacion }) {
  return (
    <fieldset className="signos">
      <legend>Signos vitales</legend>
      <Casilla nombre="respira" texto="Respira" valores={valores} cambiar={cambiar} />
      <label>
        Frecuencia cardiaca (lpm)
        <input
          type="number"
          value={valores.frecuencia_cardiaca}
          onChange={(e) => cambiar('frecuencia_cardiaca', e.target.value)}
        />
      </label>
      <label>
        Saturación O₂ (%)
        <input
          type="number"
          value={valores.saturacion_o2}
          onChange={(e) => cambiar('saturacion_o2', e.target.value)}
        />
      </label>
      <label>
        Consciencia (AVPU)
        <select
          value={valores.nivel_consciencia}
          onChange={(e) => cambiar('nivel_consciencia', e.target.value)}
        >
          {Object.values(NivelConsciencia).map((n) => (
            <option key={n} value={n}>{ETIQUETA_CONSCIENCIA[n]}</option>
          ))}
        </select>
      </label>
      <Casilla nombre="sangrado_activo" texto="Sangrado activo" valores={valores} cambiar={cambiar} />
      <Casilla nombre="puede_caminar" texto="Puede caminar" valores={valores} cambiar={cambiar} />
      <button type="button" className="secundario" onClick={alEvaluar}>
        Evaluar triaje (sin registrar)
      </button>
      {evaluacion && (
        <p className="evaluacion">
          Resultado: <strong>{evaluacion.gravedad}</strong> — {evaluacion.motivo}{' '}
          <small>({evaluacion.regla_aplicada})</small>
        </p>
      )}
    </fieldset>
  );
}

/** Qué campos se muestran según el modo de triaje (diccionario, no if por tipo). */
export const CAMPOS_POR_MODO = Object.freeze({
  [OrigenTriaje.MANUAL]: CamposManual,
  [OrigenTriaje.AUTOMATICO]: CamposSignos,
});
