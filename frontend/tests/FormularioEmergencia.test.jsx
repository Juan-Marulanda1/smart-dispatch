import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ErrorApi } from '../src/api/cliente.js';
import FormularioEmergencia, { VALORES_INICIALES } from '../src/componentes/FormularioEmergencia.jsx';
import { construirSolicitud } from '../src/dominio/solicitudes.js';
import { apiFalsa, renderConApi } from './renderConApi.jsx';

const asignada = {
  estado: 201,
  datos: { id: 'EMG-0001', ambulancia_id: 'AMB-01', hospital_destino_id: 'HOS-02' },
};

describe('construirSolicitud', () => {
  it('modo MANUAL envía la gravedad y no los signos', () => {
    const cuerpo = construirSolicitud({ ...VALORES_INICIALES, paciente: ' Ana ', gravedad: 'ROJO' });
    expect(cuerpo).toMatchObject({ paciente: 'Ana', gravedad: 'ROJO', especialidad: 'GENERAL' });
    expect(cuerpo).not.toHaveProperty('signos_vitales');
  });

  it('modo AUTOMATICO envía signos numéricos y no la gravedad', () => {
    const cuerpo = construirSolicitud({
      ...VALORES_INICIALES, paciente: 'Ana', modo: 'AUTOMATICO', saturacion_o2: '85',
    });
    expect(cuerpo).not.toHaveProperty('gravedad');
    expect(cuerpo.signos_vitales).toMatchObject({ saturacion_o2: 85, nivel_consciencia: 'ALERTA' });
  });
});

describe('FormularioEmergencia', () => {
  it('registra en modo manual y muestra a qué ambulancia se asignó', async () => {
    const api = apiFalsa();
    api.emergencias.registrar.mockResolvedValue(asignada);
    const alRegistrar = vi.fn();
    renderConApi(<FormularioEmergencia alRegistrar={alRegistrar} />, api);

    await userEvent.type(screen.getByLabelText('Paciente'), 'Carlos');
    await userEvent.selectOptions(screen.getByLabelText('Gravedad'), 'ROJO');
    await userEvent.click(screen.getByRole('button', { name: /registrar y despachar/i }));

    expect(api.emergencias.registrar).toHaveBeenCalledWith(
      expect.objectContaining({ paciente: 'Carlos', gravedad: 'ROJO' }),
    );
    expect(await screen.findByRole('status')).toHaveTextContent('asignada a AMB-01');
    expect(alRegistrar).toHaveBeenCalled();
  });

  it('en modo automático evalúa el triaje sin registrar y luego envía los signos', async () => {
    const api = apiFalsa();
    api.triaje.evaluar.mockResolvedValue({
      gravedad: 'ROJO', regla_aplicada: 'ReglaSaturacionCritica', motivo: 'SpO2 < 90',
    });
    api.emergencias.registrar.mockResolvedValue({ estado: 202, datos: { id: 'EMG-0008' } });
    renderConApi(<FormularioEmergencia />, api);

    await userEvent.type(screen.getByLabelText('Paciente'), 'Ana');
    await userEvent.click(screen.getByLabelText('Triaje automático'));
    await userEvent.clear(screen.getByLabelText(/Saturación/));
    await userEvent.type(screen.getByLabelText(/Saturación/), '85');
    await userEvent.click(screen.getByRole('button', { name: /evaluar triaje/i }));

    expect(await screen.findByText(/SpO2 < 90/)).toBeInTheDocument();
    expect(api.emergencias.registrar).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole('button', { name: /registrar y despachar/i }));
    const cuerpo = api.emergencias.registrar.mock.calls[0][0];
    expect(cuerpo.signos_vitales.saturacion_o2).toBe(85);
    expect(cuerpo).not.toHaveProperty('gravedad');
    expect(await screen.findByRole('status')).toHaveTextContent('EN ESPERA');
  });

  it('muestra el detalle del 422 que devuelve la API', async () => {
    const api = apiFalsa();
    api.emergencias.registrar.mockRejectedValue(
      new ErrorApi(422, 'ValidacionError', 'body.paciente: String should have at least 1 character'),
    );
    renderConApi(<FormularioEmergencia />, api);

    await userEvent.click(screen.getByRole('button', { name: /registrar y despachar/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent('ValidacionError');
  });

  it('toma la ubicación del clic en el mapa', () => {
    renderConApi(<FormularioEmergencia punto={{ lat: 4.8, lng: -75.7 }} />, apiFalsa());
    expect(screen.getByLabelText('Latitud')).toHaveValue('4.80000');
    expect(screen.getByLabelText('Longitud')).toHaveValue('-75.70000');
  });
});
