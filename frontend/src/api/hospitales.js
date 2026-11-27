export const crearApiHospitales = (cliente) => ({
  listar: async () => (await cliente.get('/hospitales')).datos,
  darAlta: async (id, requiereUci) =>
    (await cliente.post(`/hospitales/${id}/alta-paciente`, { requiere_uci: requiereUci })).datos,
});
