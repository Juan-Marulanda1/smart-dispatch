import { EstadoAmbulancia } from './constantes.js';

/** ~30 m en grados: por debajo de esto la ambulancia "está en" el hospital. */
const UMBRAL_GRADOS = 0.0003;

const cerca = (a, b) =>
  Math.abs(a.latitud - b.latitud) < UMBRAL_GRADOS && Math.abs(a.longitud - b.longitud) < UMBRAL_GRADOS;

/**
 * Hueco lateral (0, 1, 2…) de cada ambulancia que está sobre un hospital, para dibujarla
 * al costado y no tapar el 🏥. Las que no están en un hospital no aparecen en el resultado.
 * Solo afecta al dibujo: la coordenada real no cambia.
 */
export function huecosJuntoAHospital(ambulancias, hospitales) {
  const ocupados = new Map();
  const huecos = {};
  ambulancias.forEach((a) => {
    const h = hospitales.find((x) => cerca(a, x));
    if (!h) return;
    const n = ocupados.get(h.id) ?? 0;
    huecos[a.id] = n;
    ocupados.set(h.id, n + 1);
  });
  return huecos;
}

/** Qué punto (escena u hospital) es el destino de la ambulancia según su estado. */
const DESTINO = {
  [EstadoAmbulancia.EN_CAMINO]: (emergencia) => emergencia,
  [EstadoAmbulancia.TRASLADANDO]: (emergencia, hospitales) =>
    hospitales.find((h) => h.id === emergencia?.hospital_destino_id),
};

/** [lat, lng] hacia el que viaja la ambulancia, o null si no está viajando. */
export function destinoDeAmbulancia(ambulancia, emergencias, hospitales) {
  const emergencia = emergencias.find((e) => e.id === ambulancia.emergencia_asignada_id);
  const punto = DESTINO[ambulancia.estado]?.(emergencia, hospitales);
  return punto ? [punto.latitud, punto.longitud] : null;
}
