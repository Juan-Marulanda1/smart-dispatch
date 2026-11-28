import { Especialidad, Gravedad } from './constantes.js';

const caso = (paciente, latitud, longitud, gravedad, especialidad = Especialidad.GENERAL) => ({
  paciente, latitud, longitud, gravedad, especialidad,
});

/**
 * Datos de prueba para la cola. La flota semilla tiene 7 ambulancias: las primeras 7 se
 * asignan (con gravedades leves a propósito) y las 5 últimas quedan EN_ESPERA, mezcladas
 * (VERDE, ROJO, AMARILLO, VERDE, ROJO) para comprobar que la cola las reordena por prioridad.
 */
export const EMERGENCIAS_DE_PRUEBA = Object.freeze([
  caso('Prueba 01', 4.8150, -75.6900, Gravedad.VERDE),
  caso('Prueba 02', 4.8300, -75.6850, Gravedad.VERDE),
  caso('Prueba 03', 4.8100, -75.7000, Gravedad.AMARILLO),
  caso('Prueba 04', 4.8250, -75.6700, Gravedad.VERDE),
  caso('Prueba 05', 4.8000, -75.6950, Gravedad.AMARILLO),
  caso('Prueba 06', 4.8200, -75.7100, Gravedad.VERDE),
  caso('Prueba 07', 4.7950, -75.7050, Gravedad.AMARILLO),
  caso('Cola 08 (verde)', 4.8120, -75.6980, Gravedad.VERDE),
  caso('Cola 09 (rojo)', 4.8180, -75.6920, Gravedad.ROJO),
  caso('Cola 10 (amarillo)', 4.8280, -75.7020, Gravedad.AMARILLO, Especialidad.TRAUMA),
  caso('Cola 11 (verde)', 4.8060, -75.6880, Gravedad.VERDE),
  caso('Cola 12 (rojo)', 4.8220, -75.6800, Gravedad.ROJO, Especialidad.CARDIOLOGIA),
]);
