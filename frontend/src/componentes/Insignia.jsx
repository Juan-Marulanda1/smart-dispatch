/** Etiqueta de color (gravedad o estado). El color viene de los diccionarios de presentacion.js. */
export default function Insignia({ color, children }) {
  return (
    <span className="insignia" style={{ background: color }}>
      {children}
    </span>
  );
}
