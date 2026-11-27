export const crearApiEmergencias = (cliente) => ({
  listar: async () => (await cliente.get('/emergencias')).datos,
  pendientes: async () => (await cliente.get('/emergencias/pendientes')).datos,
  /** Devuelve {estado, datos}: 201 asignada, 202 en espera. */
  registrar: (solicitud) => cliente.post('/emergencias', solicitud),
  /** accion: un valor de AccionEmergencia (cancelar, reasignar-hospital). */
  ejecutar: async (id, accion) => (await cliente.post(`/emergencias/${id}/${accion}`)).datos,
});
