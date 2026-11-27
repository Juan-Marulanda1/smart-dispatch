import { useState } from 'react';

/**
 * Ejecuta una acción contra la API, guarda el error para mostrarlo con AvisoError
 * y llama a `alTerminar` (normalmente recargar el tablero) si salió bien.
 */
export function useAccion(alTerminar) {
  const [error, setError] = useState(null);
  const [ocupado, setOcupado] = useState(false);

  async function ejecutar(accion) {
    setOcupado(true);
    try {
      const resultado = await accion();
      setError(null);
      await alTerminar?.();
      return resultado;
    } catch (e) {
      setError(e);
      return undefined;
    } finally {
      setOcupado(false);
    }
  }

  return { ejecutar, error, limpiar: () => setError(null), ocupado };
}
