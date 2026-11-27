/** Cada valor de las enumeraciones tiene su entrada: agregar un estado sin su color,
 * etiqueta o acciones rompe este test, no la interfaz. */
import { describe, expect, it } from 'vitest';
import {
  AccionAmbulancia,
  AccionEmergencia,
  EstadoAmbulancia,
  EstadoEmergencia,
  Gravedad,
  NivelConsciencia,
  TipoAmbulancia,
} from '../src/dominio/constantes.js';
import * as P from '../src/dominio/presentacion.js';

const cubre = (enumeracion, diccionario) =>
  expect(Object.keys(diccionario).sort()).toEqual(Object.values(enumeracion).sort());

describe('diccionarios de presentación', () => {
  it('cubren todas las gravedades', () => cubre(Gravedad, P.COLOR_GRAVEDAD));

  it('cubren todos los estados de ambulancia', () => {
    cubre(EstadoAmbulancia, P.COLOR_ESTADO_AMBULANCIA);
    cubre(EstadoAmbulancia, P.ETIQUETA_ESTADO_AMBULANCIA);
    cubre(EstadoAmbulancia, P.ACCIONES_AMBULANCIA);
  });

  it('cubren todos los estados de emergencia', () => {
    cubre(EstadoEmergencia, P.ETIQUETA_ESTADO_EMERGENCIA);
    cubre(EstadoEmergencia, P.EMERGENCIA_ACTIVA);
    cubre(EstadoEmergencia, P.ACCIONES_EMERGENCIA);
  });

  it('cubren tipos de ambulancia y niveles de consciencia', () => {
    cubre(TipoAmbulancia, P.ETIQUETA_TIPO_AMBULANCIA);
    cubre(NivelConsciencia, P.ETIQUETA_CONSCIENCIA);
  });

  it('toda acción tiene etiqueta y solo se usan acciones conocidas', () => {
    cubre({ ...AccionAmbulancia, ...AccionEmergencia }, P.ETIQUETA_ACCION);
    const conocidas = new Set(Object.values({ ...AccionAmbulancia, ...AccionEmergencia }));
    const usadas = [
      ...Object.values(P.ACCIONES_AMBULANCIA).flat(),
      ...Object.values(P.ACCIONES_EMERGENCIA).flat(),
    ];
    usadas.forEach((a) => expect(conocidas.has(a)).toBe(true));
  });

  it('las acciones siguen el ciclo del patrón State', () => {
    expect(P.ACCIONES_AMBULANCIA.EN_CAMINO).toEqual([AccionAmbulancia.LLEGADA_ESCENA]);
    expect(P.ACCIONES_AMBULANCIA.TRASLADANDO).toEqual([AccionAmbulancia.LLEGADA_HOSPITAL]);
    expect(P.ACCIONES_EMERGENCIA.CERRADA).toEqual([]);
  });

  it('el mensaje de registro distingue 201 (asignada) de 202 (en espera)', () => {
    const e = { id: 'EMG-0001', ambulancia_id: 'AMB-01', hospital_destino_id: 'HOS-02' };
    expect(P.RESULTADO_REGISTRO[201](e)).toContain('AMB-01');
    expect(P.RESULTADO_REGISTRO[202]({ id: 'EMG-0008' })).toContain('EN ESPERA');
  });
});
