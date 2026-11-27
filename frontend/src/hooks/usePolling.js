import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Carga datos al montar, los refresca cada `intervaloMs` y expone `recargar` para
 * refrescar al instante tras una acción. Es la forma simple de "tiempo real"
 * (WebSocket queda como mejora futura, ver docs/decisiones_arquitectura.md).
 */
export function usePolling(cargar, intervaloMs = 3000) {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const cargarRef = useRef(cargar);
  cargarRef.current = cargar;

  const recargar = useCallback(async () => {
    try {
      setDatos(await cargarRef.current());
      setError(null);
    } catch (e) {
      setError(e);
    }
  }, []);

  useEffect(() => {
    recargar();
    const id = setInterval(recargar, intervaloMs);
    return () => clearInterval(id);
  }, [recargar, intervaloMs]);

  return { datos, error, recargar };
}
