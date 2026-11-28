export const crearApiAmbulancias = (cliente) => ({
  listar: async () => (await cliente.get('/ambulancias')).datos,
  /** accion: un valor de AccionAmbulancia (llegada-escena, traslado, ...). */
  ejecutar: async (id, accion) => (await cliente.post(`/ambulancias/${id}/${accion}`)).datos,
});
