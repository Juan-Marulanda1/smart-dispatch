/**
 * Composition root del cliente: la API concreta se arma una sola vez (en main.jsx) y
 * se inyecta por contexto. Los tests inyectan una API falsa sin tocar los componentes.
 */
import { createContext, useContext } from 'react';
import { crearApiAmbulancias } from './ambulancias.js';
import { crearCliente } from './cliente.js';
import { crearApiEmergencias } from './emergencias.js';
import { crearApiHospitales } from './hospitales.js';
import { crearApiSimulacion } from './simulacion.js';
import { crearApiTriaje } from './triaje.js';

export function crearApi(urlBase, fetchImpl) {
  const cliente = crearCliente(urlBase, fetchImpl);
  return {
    emergencias: crearApiEmergencias(cliente),
    ambulancias: crearApiAmbulancias(cliente),
    hospitales: crearApiHospitales(cliente),
    triaje: crearApiTriaje(cliente),
    simulacion: crearApiSimulacion(cliente),
  };
}

export const ApiContexto = createContext(null);
export const useApi = () => useContext(ApiContexto);
