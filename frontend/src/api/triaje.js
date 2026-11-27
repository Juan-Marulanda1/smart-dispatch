export const crearApiTriaje = (cliente) => ({
  /** Previsualiza el triaje sin registrar nada. */
  evaluar: async (signos) => (await cliente.post('/triaje/evaluar', signos)).datos,
});
