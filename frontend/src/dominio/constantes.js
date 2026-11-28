/**
 * Nombres que expone la API (los mismos de los Enum del dominio en Python).
 * Regla 3 de CLAUDE.md llevada al cliente: ningún componente escribe 'ROJO' o
 * 'DISPONIBLE' a mano; todos importan estas constantes.
 */
const enumeracion = (nombres) => Object.freeze(Object.fromEntries(nombres.map((n) => [n, n])));

// domain/value_objects.py
export const Gravedad = enumeracion(['ROJO', 'AMARILLO', 'VERDE', 'NEGRO']);
export const TipoAmbulancia = enumeracion(['BASICA', 'MEDICALIZADA']);
export const Especialidad = enumeracion([
  'GENERAL', 'TRAUMA', 'CARDIOLOGIA', 'PEDIATRIA', 'NEUROLOGIA', 'QUEMADOS',
]);
export const NivelConsciencia = enumeracion(['ALERTA', 'VERBAL', 'DOLOR', 'NO_RESPONDE']);
export const OrigenTriaje = enumeracion(['MANUAL', 'AUTOMATICO']);

// domain/estados/estados_ambulancia.py
export const EstadoAmbulancia = enumeracion([
  'DISPONIBLE', 'EN_CAMINO', 'EN_ESCENA', 'TRASLADANDO', 'EN_HOSPITAL', 'EN_MANTENIMIENTO',
]);

// domain/estados/estados_emergencia.py
export const EstadoEmergencia = enumeracion([
  'RECIBIDA', 'EN_ESPERA', 'ASIGNADA', 'ATENDIDA', 'CERRADA', 'CANCELADA',
]);

/** Pereira: el mismo CENTRO que usan los tests del backend (tests/dobles.py). */
export const CENTRO = Object.freeze([4.8133, -75.6961]);

/** Segmento final de las rutas POST /ambulancias/{id}/<accion>. */
export const AccionAmbulancia = Object.freeze({
  LLEGADA_ESCENA: 'llegada-escena',
  TRASLADO: 'traslado',
  LLEGADA_HOSPITAL: 'llegada-hospital',
  LIBERAR: 'liberar',
  MANTENIMIENTO: 'mantenimiento',
  FIN_MANTENIMIENTO: 'fin-mantenimiento',
});

/** Segmento final de las rutas POST /emergencias/{id}/<accion>. */
export const AccionEmergencia = Object.freeze({
  CANCELAR: 'cancelar',
  REASIGNAR_HOSPITAL: 'reasignar-hospital',
});
