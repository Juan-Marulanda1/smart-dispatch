import { describe, expect, it, vi } from 'vitest';
import { crearApi } from '../src/api/index.js';
import { crearCliente, ErrorApi } from '../src/api/cliente.js';

const respuesta = (status, cuerpo) => ({
  ok: status < 400,
  status,
  json: async () => {
    if (cuerpo === undefined) throw new SyntaxError('sin JSON');
    return cuerpo;
  },
});

describe('cliente HTTP', () => {
  it('devuelve estado y datos de una respuesta correcta', async () => {
    const fetchFalso = vi.fn().mockResolvedValue(respuesta(202, { id: 'EMG-0008' }));
    const cliente = crearCliente('http://api.test', fetchFalso);

    await expect(cliente.post('/emergencias', { paciente: 'P' }))
      .resolves.toEqual({ estado: 202, datos: { id: 'EMG-0008' } });
    expect(fetchFalso).toHaveBeenCalledWith('http://api.test/emergencias', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ paciente: 'P' }),
    });
  });

  it('convierte el cuerpo de error de la API en ErrorApi {error, detalle}', async () => {
    const cuerpo = { error: 'TransicionInvalidaError', detalle: 'No se puede liberar: AMB-02 está DISPONIBLE' };
    const cliente = crearCliente('http://api.test', vi.fn().mockResolvedValue(respuesta(409, cuerpo)));

    const error = await cliente.post('/ambulancias/AMB-02/liberar').catch((e) => e);
    expect(error).toBeInstanceOf(ErrorApi);
    expect(error).toMatchObject({ estado: 409, ...cuerpo });
  });

  it('tolera errores sin cuerpo JSON', async () => {
    const cliente = crearCliente('http://api.test', vi.fn().mockResolvedValue(respuesta(500)));
    await expect(cliente.get('/x')).rejects.toMatchObject({ estado: 500, error: 'ErrorHttp' });
  });

  it('reporta la caída de red como SinConexion', async () => {
    const cliente = crearCliente('http://api.test', vi.fn().mockRejectedValue(new TypeError('fail')));
    await expect(cliente.get('/salud')).rejects.toMatchObject({ estado: 0, error: 'SinConexion' });
  });

  it('las acciones de ambulancia van a POST /ambulancias/{id}/{accion}', async () => {
    const fetchFalso = vi.fn().mockResolvedValue(respuesta(200, {}));
    await crearApi('http://api.test', fetchFalso).ambulancias.ejecutar('AMB-01', 'traslado');
    expect(fetchFalso.mock.calls[0][0]).toBe('http://api.test/ambulancias/AMB-01/traslado');
    expect(fetchFalso.mock.calls[0][1].method).toBe('POST');
  });

  it('el alta de paciente envía requiere_uci', async () => {
    const fetchFalso = vi.fn().mockResolvedValue(respuesta(200, {}));
    await crearApi('http://api.test', fetchFalso).hospitales.darAlta('HOS-02', true);
    expect(JSON.parse(fetchFalso.mock.calls[0][1].body)).toEqual({ requiere_uci: true });
  });
});
