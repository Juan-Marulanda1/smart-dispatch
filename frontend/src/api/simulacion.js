export const crearApiSimulacion = (cliente) => ({
  estado: async () => (await cliente.get('/simulacion')).datos,
  /** Avanza `segundos` de tiempo simulado: el backend mueve las ambulancias y encadena estados. */
  avanzar: async (segundos) => (await cliente.post('/simulacion/avanzar', { segundos })).datos,
});
