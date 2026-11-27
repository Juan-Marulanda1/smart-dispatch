/**
 * Diccionarios de presentación (regla 2 de CLAUDE.md llevada al cliente).
 * Problema que resuelven: colores, etiquetas y botones dependen del tipo o del estado.
 * Con un diccionario por concepto, ningún componente necesita if/switch por tipo, y
 * agregar un estado nuevo es agregar una entrada aquí.
 *
 * El servidor sigue siendo la autoridad: ACCIONES_* solo decide qué botones se
 * muestran; si la transición no es válida, la API responde 409 y se muestra su detalle.
 */
import {
  AccionAmbulancia as A,
  AccionEmergencia as AE,
  EstadoAmbulancia as EA,
  EstadoEmergencia as EE,
  Gravedad as G,
  NivelConsciencia as NC,
  TipoAmbulancia as T,
} from './constantes.js';

export const COLOR_GRAVEDAD = Object.freeze({
  [G.ROJO]: '#d32f2f',
  [G.AMARILLO]: '#f9a825',
  [G.VERDE]: '#2e7d32',
  [G.NEGRO]: '#212121',
});

export const COLOR_ESTADO_AMBULANCIA = Object.freeze({
  [EA.DISPONIBLE]: '#2e7d32',
  [EA.EN_CAMINO]: '#1565c0',
  [EA.EN_ESCENA]: '#6a1b9a',
  [EA.TRASLADANDO]: '#ef6c00',
  [EA.EN_HOSPITAL]: '#00838f',
  [EA.EN_MANTENIMIENTO]: '#757575',
});

export const ETIQUETA_ESTADO_AMBULANCIA = Object.freeze({
  [EA.DISPONIBLE]: 'Disponible',
  [EA.EN_CAMINO]: 'En camino',
  [EA.EN_ESCENA]: 'En escena',
  [EA.TRASLADANDO]: 'Trasladando',
  [EA.EN_HOSPITAL]: 'En hospital',
  [EA.EN_MANTENIMIENTO]: 'Mantenimiento',
});

export const ETIQUETA_ESTADO_EMERGENCIA = Object.freeze({
  [EE.RECIBIDA]: 'Recibida',
  [EE.EN_ESPERA]: 'En espera',
  [EE.ASIGNADA]: 'Asignada',
  [EE.ATENDIDA]: 'Atendida',
  [EE.CERRADA]: 'Cerrada',
  [EE.CANCELADA]: 'Cancelada',
});

/** Las emergencias cerradas o canceladas no se dibujan en el mapa ni en el selector. */
export const EMERGENCIA_ACTIVA = Object.freeze({
  [EE.RECIBIDA]: true,
  [EE.EN_ESPERA]: true,
  [EE.ASIGNADA]: true,
  [EE.ATENDIDA]: true,
  [EE.CERRADA]: false,
  [EE.CANCELADA]: false,
});

export const ETIQUETA_TIPO_AMBULANCIA = Object.freeze({
  [T.BASICA]: 'Básica',
  [T.MEDICALIZADA]: 'Medicalizada',
});

export const ETIQUETA_CONSCIENCIA = Object.freeze({
  [NC.ALERTA]: 'Alerta (A)',
  [NC.VERBAL]: 'Responde a la voz (V)',
  [NC.DOLOR]: 'Responde al dolor (P)',
  [NC.NO_RESPONDE]: 'No responde (U)',
});

/** Botones por estado: reflejan las transiciones del patrón State del dominio. */
export const ACCIONES_AMBULANCIA = Object.freeze({
  [EA.DISPONIBLE]: [A.MANTENIMIENTO],
  [EA.EN_CAMINO]: [A.LLEGADA_ESCENA],
  [EA.EN_ESCENA]: [A.TRASLADO, A.LIBERAR],
  [EA.TRASLADANDO]: [A.LLEGADA_HOSPITAL],
  [EA.EN_HOSPITAL]: [A.LIBERAR],
  [EA.EN_MANTENIMIENTO]: [A.FIN_MANTENIMIENTO],
});

export const ACCIONES_EMERGENCIA = Object.freeze({
  [EE.RECIBIDA]: [AE.CANCELAR],
  [EE.EN_ESPERA]: [AE.CANCELAR],
  [EE.ASIGNADA]: [AE.REASIGNAR_HOSPITAL],
  [EE.ATENDIDA]: [],
  [EE.CERRADA]: [],
  [EE.CANCELADA]: [],
});

export const ETIQUETA_ACCION = Object.freeze({
  [A.LLEGADA_ESCENA]: 'Llegó a escena',
  [A.TRASLADO]: 'Iniciar traslado',
  [A.LLEGADA_HOSPITAL]: 'Llegó al hospital',
  [A.LIBERAR]: 'Liberar',
  [A.MANTENIMIENTO]: 'A mantenimiento',
  [A.FIN_MANTENIMIENTO]: 'Fin mantenimiento',
  [AE.CANCELAR]: 'Cancelar emergencia',
  [AE.REASIGNAR_HOSPITAL]: 'Buscar hospital',
});

/** POST /emergencias responde 201 si quedó asignada y 202 si quedó en la cola. */
export const RESULTADO_REGISTRO = Object.freeze({
  201: (e) => `${e.id} asignada a ${e.ambulancia_id}` +
    (e.hospital_destino_id ? `, destino ${e.hospital_destino_id}` : ', sin hospital destino'),
  202: (e) => `${e.id} quedó EN ESPERA: no hay ambulancias disponibles`,
});
