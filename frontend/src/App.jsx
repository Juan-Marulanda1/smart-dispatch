import { useCallback, useState } from 'react';
import { useApi } from './api/index.js';
import AvisoError from './componentes/AvisoError.jsx';
import ColaPendientes from './componentes/ColaPendientes.jsx';
import DetalleEmergencia from './componentes/DetalleEmergencia.jsx';
import FormularioEmergencia from './componentes/FormularioEmergencia.jsx';
import Mapa from './componentes/Mapa.jsx';
import PanelAmbulancias from './componentes/PanelAmbulancias.jsx';
import PanelHospitales from './componentes/PanelHospitales.jsx';
import RelojSimulacion from './componentes/RelojSimulacion.jsx';
import { usePolling } from './hooks/usePolling.js';
import { useSimulacion } from './hooks/useSimulacion.js';

/** Todo lo que se dibuja sale de 4 GET a la API; el cliente no guarda estado de negocio. */
async function cargarTablero(api) {
  const [ambulancias, emergencias, hospitales, pendientes] = await Promise.all([
    api.ambulancias.listar(),
    api.emergencias.listar(),
    api.hospitales.listar(),
    api.emergencias.pendientes(),
  ]);
  return { ambulancias, emergencias, hospitales, pendientes };
}

export default function App() {
  const api = useApi();
  const cargar = useCallback(() => cargarTablero(api), [api]);
  const { datos: tablero, error, recargar } = usePolling(cargar);
  const simulacion = useSimulacion(api, recargar);
  const [punto, setPunto] = useState(null);
  const [seleccionadaId, setSeleccionadaId] = useState(null);

  return (
    <div className="app">
      <header>
        <h1>🚑 Smart Dispatch</h1>
        <span className="subtitulo">Triaje y despacho de ambulancias · Pereira</span>
      </header>
      <RelojSimulacion simulacion={simulacion} />
      <AvisoError error={error} />
      {tablero ? (
        <main className="tablero">
          <div className="zona-mapa">
            <Mapa
              tablero={tablero}
              punto={punto}
              alElegirPunto={setPunto}
              alSeleccionarEmergencia={setSeleccionadaId}
            />
          </div>
          <aside className="zona-lateral">
            <FormularioEmergencia punto={punto} alRegistrar={recargar} />
            <ColaPendientes pendientes={tablero.pendientes} alCambiar={recargar} />
          </aside>
          <DetalleEmergencia
            emergencias={tablero.emergencias}
            seleccionadaId={seleccionadaId}
            alSeleccionar={setSeleccionadaId}
            alCambiar={recargar}
          />
          <PanelHospitales hospitales={tablero.hospitales} alCambiar={recargar} />
          <div className="ancho-completo">
            <PanelAmbulancias ambulancias={tablero.ambulancias} alCambiar={recargar} />
          </div>
        </main>
      ) : (
        !error && <p className="cargando">Conectando con la API…</p>
      )}
    </div>
  );
}
