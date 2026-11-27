import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ErrorApi } from '../src/api/cliente.js';
import PanelAmbulancias from '../src/componentes/PanelAmbulancias.jsx';
import { apiFalsa, renderConApi } from './renderConApi.jsx';

const ambulancia = (id, estado, emergencia = null) => ({
  id, tipo: 'BASICA', latitud: 4.8, longitud: -75.7, estado, emergencia_asignada_id: emergencia,
});

describe('PanelAmbulancias', () => {
  it('muestra solo los botones del estado actual', () => {
    renderConApi(
      <PanelAmbulancias ambulancias={[ambulancia('AMB-01', 'EN_ESCENA', 'EMG-0001')]} />,
      apiFalsa(),
    );
    expect(screen.getByRole('button', { name: 'Iniciar traslado' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Liberar' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Llegó a escena' })).not.toBeInTheDocument();
  });

  it('ejecuta la transición y recarga el tablero', async () => {
    const api = apiFalsa();
    api.ambulancias.ejecutar.mockResolvedValue({});
    const alCambiar = vi.fn();
    renderConApi(
      <PanelAmbulancias ambulancias={[ambulancia('AMB-03', 'EN_CAMINO', 'EMG-0002')]} alCambiar={alCambiar} />,
      api,
    );

    await userEvent.click(screen.getByRole('button', { name: 'Llegó a escena' }));
    expect(api.ambulancias.ejecutar).toHaveBeenCalledWith('AMB-03', 'llegada-escena');
    expect(alCambiar).toHaveBeenCalled();
  });

  it('muestra el detalle cuando la API responde 409', async () => {
    const api = apiFalsa();
    api.ambulancias.ejecutar.mockRejectedValue(
      new ErrorApi(409, 'TransicionInvalidaError', 'No se puede liberar: AMB-02 está DISPONIBLE'),
    );
    const alCambiar = vi.fn();
    renderConApi(
      <PanelAmbulancias ambulancias={[ambulancia('AMB-02', 'EN_HOSPITAL')]} alCambiar={alCambiar} />,
      api,
    );

    await userEvent.click(screen.getByRole('button', { name: 'Liberar' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('No se puede liberar: AMB-02 está DISPONIBLE');
    expect(alCambiar).not.toHaveBeenCalled();
  });
});
