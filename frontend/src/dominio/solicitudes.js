/**
 * Arma el cuerpo de POST /emergencias a partir del formulario.
 * El modo de triaje elige el constructor con un diccionario (sin if por tipo):
 * MANUAL envía la gravedad elegida por el operador; AUTOMATICO envía los signos
 * vitales y deja que la cadena de triaje del servidor decida.
 */
import { OrigenTriaje } from './constantes.js';

export function signosVitales(f) {
  return {
    respira: f.respira,
    frecuencia_cardiaca: Number(f.frecuencia_cardiaca),
    saturacion_o2: Number(f.saturacion_o2),
    nivel_consciencia: f.nivel_consciencia,
    sangrado_activo: f.sangrado_activo,
    puede_caminar: f.puede_caminar,
  };
}

const POR_MODO = Object.freeze({
  [OrigenTriaje.MANUAL]: (f) => ({ gravedad: f.gravedad }),
  [OrigenTriaje.AUTOMATICO]: (f) => ({ signos_vitales: signosVitales(f) }),
});

export function construirSolicitud(f) {
  return {
    paciente: f.paciente.trim(),
    latitud: Number(f.latitud),
    longitud: Number(f.longitud),
    especialidad: f.especialidad,
    ...POR_MODO[f.modo](f),
  };
}
