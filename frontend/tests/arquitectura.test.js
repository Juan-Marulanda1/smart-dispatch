// @vitest-environment node
/** Reglas de CLAUDE.md verificadas sobre el código del frontend (equivale a
 * tests/test_arquitectura.py del backend). */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const SRC = fileURLToPath(new URL('../src', import.meta.url));

function archivos(dir) {
  return readdirSync(dir).flatMap((nombre) => {
    const ruta = join(dir, nombre);
    return statSync(ruta).isDirectory() ? archivos(ruta) : [ruta];
  });
}

const codigo = archivos(SRC)
  .filter((r) => /\.(js|jsx)$/.test(r))
  .map((r) => ({ ruta: relative(SRC, r).split(sep).join('/'), texto: readFileSync(r, 'utf8') }));

describe('arquitectura del frontend', () => {
  it('solo src/api/ hace fetch (un único adaptador hacia el servidor)', () => {
    const conFetch = codigo.filter((a) => /\bfetch\(/.test(a.texto)).map((a) => a.ruta);
    expect(conFetch).toEqual(['api/cliente.js']);
  });

  it('no hay switch para elegir comportamiento por tipo', () => {
    expect(codigo.filter((a) => /\bswitch\s*\(/.test(a.texto)).map((a) => a.ruta)).toEqual([]);
  });

  it('los componentes no escriben a mano nombres de gravedad ni de estados', () => {
    const magicos = /['"](ROJO|AMARILLO|VERDE|NEGRO|DISPONIBLE|EN_CAMINO|EN_ESCENA|TRASLADANDO|EN_HOSPITAL|EN_MANTENIMIENTO|EN_ESPERA|ASIGNADA|CERRADA|CANCELADA)['"]/;
    const fuera = codigo
      .filter((a) => !a.ruta.startsWith('dominio/'))
      .filter((a) => magicos.test(a.texto))
      .map((a) => a.ruta);
    expect(fuera).toEqual([]);
  });

  it('ningún archivo pasa de ~200 líneas', () => {
    const largos = codigo.filter((a) => a.texto.split('\n').length > 200).map((a) => a.ruta);
    expect(largos).toEqual([]);
  });
});
