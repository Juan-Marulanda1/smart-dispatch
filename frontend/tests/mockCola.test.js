import { describe, expect, it } from 'vitest';
import { EMERGENCIAS_DE_PRUEBA } from '../src/dominio/mockCola.js';

describe('EMERGENCIAS_DE_PRUEBA', () => {
  it('supera la flota semilla (7) para que haya cola, y mezcla gravedades en ella', () => {
    expect(EMERGENCIAS_DE_PRUEBA.length).toBeGreaterThan(7);
    const enCola = EMERGENCIAS_DE_PRUEBA.slice(7).map((e) => e.gravedad);
    expect(new Set(enCola).size).toBeGreaterThan(1);
  });
});
