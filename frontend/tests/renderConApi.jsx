import { render } from '@testing-library/react';
import { vi } from 'vitest';
import { ApiContexto } from '../src/api/index.js';

/** API falsa: cada método es un vi.fn() que el test puede reconfigurar. */
export function apiFalsa(sobrescribir = {}) {
  return {
    emergencias: { listar: vi.fn(), pendientes: vi.fn(), registrar: vi.fn(), ejecutar: vi.fn() },
    ambulancias: { listar: vi.fn(), ejecutar: vi.fn() },
    hospitales: { listar: vi.fn(), darAlta: vi.fn() },
    triaje: { evaluar: vi.fn() },
    simulacion: { estado: vi.fn(), avanzar: vi.fn() },
    ...sobrescribir,
  };
}

export function renderConApi(componente, api) {
  return render(<ApiContexto.Provider value={api}>{componente}</ApiContexto.Provider>);
}
