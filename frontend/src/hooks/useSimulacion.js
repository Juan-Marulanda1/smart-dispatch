import { useEffect, useRef, useState } from 'react';

/** Segundos simulados que avanzan por cada segundo real, según la velocidad elegida. */
export const VELOCIDADES = Object.freeze([10, 30, 60, 120]);

/**
 * Reloj de la simulación: mientras `corriendo`, cada segundo real pide al backend avanzar
 * `velocidad` segundos simulados (el backend mueve las ambulancias y cambia sus estados)
 * y luego refresca el tablero. El cliente no calcula nada del movimiento.
 */
export function useSimulacion(api, recargar, intervaloMs = 1000) {
  const [corriendo, setCorriendo] = useState(false);
  const [velocidad, setVelocidad] = useState(VELOCIDADES[1]);
  const [hora, setHora] = useState(null);
  const [error, setError] = useState(null);
  const enCursoRef = useRef(false);

  useEffect(() => {
    api.simulacion.estado().then((e) => setHora(e.hora_simulada)).catch(setError);
  }, [api]);

  useEffect(() => {
    if (!corriendo) return undefined;
    const id = setInterval(async () => {
      if (enCursoRef.current) return; // no apilar ticks si el servidor tarda
      enCursoRef.current = true;
      try {
        const e = await api.simulacion.avanzar(velocidad);
        setHora(e.hora_simulada);
        setError(null);
        await recargar();
      } catch (fallo) {
        setError(fallo);
        setCorriendo(false);
      } finally {
        enCursoRef.current = false;
      }
    }, intervaloMs);
    return () => clearInterval(id);
  }, [api, corriendo, velocidad, recargar, intervaloMs]);

  return { corriendo, velocidad, hora, error, setCorriendo, setVelocidad };
}
