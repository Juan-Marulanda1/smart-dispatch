/**
 * Único punto del frontend que hace fetch (equivale a un adaptador de salida).
 * Traduce cualquier fallo a ErrorApi con el mismo cuerpo {error, detalle} que usa
 * la API, para que la interfaz muestre siempre el mensaje del servidor.
 */
export class ErrorApi extends Error {
  constructor(estado, error, detalle) {
    super(detalle);
    this.estado = estado;
    this.error = error;
    this.detalle = detalle;
  }
}

async function leerError(respuesta) {
  try {
    const cuerpo = await respuesta.json();
    return new ErrorApi(
      respuesta.status,
      cuerpo.error ?? 'ErrorHttp',
      cuerpo.detalle ?? `HTTP ${respuesta.status}`,
    );
  } catch {
    return new ErrorApi(respuesta.status, 'ErrorHttp', `HTTP ${respuesta.status}`);
  }
}

export function crearCliente(urlBase, fetchImpl = (...args) => fetch(...args)) {
  async function pedir(metodo, ruta, cuerpo) {
    const conCuerpo = cuerpo !== undefined;
    let respuesta;
    try {
      respuesta = await fetchImpl(`${urlBase}${ruta}`, {
        method: metodo,
        headers: conCuerpo ? { 'Content-Type': 'application/json' } : undefined,
        body: conCuerpo ? JSON.stringify(cuerpo) : undefined,
      });
    } catch {
      throw new ErrorApi(0, 'SinConexion', `No se pudo conectar con la API en ${urlBase}`);
    }
    if (!respuesta.ok) throw await leerError(respuesta);
    return { estado: respuesta.status, datos: await respuesta.json() };
  }

  return {
    get: (ruta) => pedir('GET', ruta),
    post: (ruta, cuerpo) => pedir('POST', ruta, cuerpo),
  };
}
