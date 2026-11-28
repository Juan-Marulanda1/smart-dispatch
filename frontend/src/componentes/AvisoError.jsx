/** Muestra el `detalle` que manda la API ({error, detalle}) o el de un fallo de red. */
export default function AvisoError({ error, alCerrar }) {
  if (!error) return null;
  return (
    <div className="aviso-error" role="alert">
      <strong>{error.error ?? 'Error'}:</strong> {error.detalle ?? error.message}
      {alCerrar && (
        <button type="button" className="cerrar" onClick={alCerrar} aria-label="Cerrar aviso">
          ×
        </button>
      )}
    </div>
  );
}
