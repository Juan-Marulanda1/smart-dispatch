import { describe, expect, it } from 'vitest';
import { destinoDeAmbulancia, huecosJuntoAHospital } from '../src/dominio/posicion.js';

const hospital = { id: 'HOS-01', latitud: 4.8133, longitud: -75.6961 };
const amb = (id, lat, lng, estado = 'DISPONIBLE', emergencia = null) => ({
  id, latitud: lat, longitud: lng, estado, emergencia_asignada_id: emergencia,
});

describe('huecosJuntoAHospital', () => {
  it('aparta a las ambulancias que están sobre un hospital, una por hueco', () => {
    const huecos = huecosJuntoAHospital(
      [amb('A', 4.8133, -75.6961), amb('B', 4.81331, -75.69611), amb('C', 4.9, -75.7)],
      [hospital],
    );
    expect(huecos).toEqual({ A: 0, B: 1 });
  });
});

describe('destinoDeAmbulancia', () => {
  const emergencias = [{ id: 'EMG-1', latitud: 4.82, longitud: -75.69, hospital_destino_id: 'HOS-01' }];

  it('en camino va a la escena; trasladando, al hospital; disponible no viaja', () => {
    expect(destinoDeAmbulancia(amb('A', 0, 0, 'EN_CAMINO', 'EMG-1'), emergencias, [hospital])).toEqual([4.82, -75.69]);
    expect(destinoDeAmbulancia(amb('A', 0, 0, 'TRASLADANDO', 'EMG-1'), emergencias, [hospital])).toEqual([4.8133, -75.6961]);
    expect(destinoDeAmbulancia(amb('A', 0, 0), emergencias, [hospital])).toBeNull();
  });
});
