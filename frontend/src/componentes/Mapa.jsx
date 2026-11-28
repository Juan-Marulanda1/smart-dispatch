import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  CircleMarker, MapContainer, Marker, Polyline, Popup, TileLayer, useMapEvents,
} from 'react-leaflet';
import { CENTRO } from '../dominio/constantes.js';
import { destinoDeAmbulancia, huecosJuntoAHospital } from '../dominio/posicion.js';
import {
  COLOR_ESTADO_AMBULANCIA,
  COLOR_GRAVEDAD,
  EMERGENCIA_ACTIVA,
  ETIQUETA_ESTADO_AMBULANCIA,
  ETIQUETA_ESTADO_EMERGENCIA,
  ETIQUETA_TIPO_AMBULANCIA,
} from '../dominio/presentacion.js';

/** Separación (px) entre el centro del hospital y la ambulancia estacionada a su lado. */
const SEPARACION_PX = 36;

// Los iconos se cachean: si cada render creara uno nuevo, Leaflet reemplazaría el elemento
// del marcador y se perdería la animación de desplazamiento entre ticks.
const cacheIconos = new Map();
const icono = (emoji, color, hueco = null) => {
  const clave = `${emoji}|${color}|${hueco}`;
  if (!cacheIconos.has(clave)) {
    const dx = hueco === null ? 0 : SEPARACION_PX * (hueco + 1);
    cacheIconos.set(
      clave,
      L.divIcon({
        className: 'icono-mapa',
        html: `<span style="border-color:${color}">${emoji}</span>`,
        iconSize: [30, 30],
        iconAnchor: [15 - dx, 15],
      }),
    );
  }
  return cacheIconos.get(clave);
};

function ClicEnMapa({ alElegirPunto }) {
  useMapEvents({ click: (e) => alElegirPunto({ lat: e.latlng.lat, lng: e.latlng.lng }) });
  return null;
}

export default function Mapa({ tablero, punto, alElegirPunto, alSeleccionarEmergencia }) {
  const { ambulancias, emergencias, hospitales } = tablero;
  const huecos = huecosJuntoAHospital(ambulancias, hospitales);
  return (
    <MapContainer center={CENTRO} zoom={13} className="mapa">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <ClicEnMapa alElegirPunto={alElegirPunto} />

      {hospitales.map((h) => (
        <Marker key={h.id} position={[h.latitud, h.longitud]} icon={icono('🏥', '#00838f')}>
          <Popup>
            <strong>{h.nombre}</strong> ({h.id})<br />
            Camas: {h.camas_disponibles} · UCI: {h.camas_uci_disponibles}
          </Popup>
        </Marker>
      ))}

      {emergencias.filter((e) => EMERGENCIA_ACTIVA[e.estado]).map((e) => (
        <CircleMarker
          key={e.id}
          center={[e.latitud, e.longitud]}
          radius={10}
          pathOptions={{ color: COLOR_GRAVEDAD[e.gravedad], fillOpacity: 0.7 }}
          eventHandlers={{ click: () => alSeleccionarEmergencia(e.id) }}
        >
          <Popup>
            <strong>{e.id}</strong> — {e.paciente}<br />
            {e.gravedad} · {ETIQUETA_ESTADO_EMERGENCIA[e.estado]}
          </Popup>
        </CircleMarker>
      ))}

      {ambulancias.map((a) => {
        const destino = destinoDeAmbulancia(a, emergencias, hospitales);
        return destino && (
          <Polyline
            key={`ruta-${a.id}`}
            positions={[[a.latitud, a.longitud], destino]}
            pathOptions={{ color: COLOR_ESTADO_AMBULANCIA[a.estado], dashArray: '6', weight: 2 }}
          />
        );
      })}

      {ambulancias.map((a) => (
        <Marker
          key={a.id}
          position={[a.latitud, a.longitud]}
          icon={icono('🚑', COLOR_ESTADO_AMBULANCIA[a.estado], huecos[a.id] ?? null)}
        >
          <Popup>
            <strong>{a.id}</strong> ({ETIQUETA_TIPO_AMBULANCIA[a.tipo]})<br />
            {ETIQUETA_ESTADO_AMBULANCIA[a.estado]}
            {a.emergencia_asignada_id && <> · atiende {a.emergencia_asignada_id}</>}
          </Popup>
        </Marker>
      ))}

      {punto && (
        <CircleMarker
          center={[punto.lat, punto.lng]}
          radius={6}
          pathOptions={{ color: '#1565c0', dashArray: '4' }}
        />
      )}
    </MapContainer>
  );
}
