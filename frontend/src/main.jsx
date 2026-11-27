import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { ApiContexto, crearApi } from './api/index.js';
import App from './App.jsx';
import './estilos.css';

// Único lugar donde se decide la URL del servidor (VITE_API_URL en frontend/.env).
const api = crearApi(import.meta.env.VITE_API_URL ?? 'http://localhost:8000');

createRoot(document.getElementById('raiz')).render(
  <StrictMode>
    <ApiContexto.Provider value={api}>
      <App />
    </ApiContexto.Provider>
  </StrictMode>,
);
