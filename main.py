from application.puertos.entrada import RegistrarEmergenciaComando
from bootstrap import construir_sistema
from domain.errores import ErrorDominio
from domain.value_objects import Especialidad, Gravedad, NivelConsciencia, SignosVitales


def mostrar_hospitales(sistema) -> None:
    for h in sistema.listar_hospitales.listar_hospitales():
        print(f"  {h.id} {h.nombre}: camas {h.camas_disponibles}, UCI {h.camas_uci_disponibles}")


def main() -> None:
    print("=== SISTEMA SMART DISPATCH (ARQUITECTURA HEXAGONAL) ===\n")
    sistema = construir_sistema()
    print("--- Hospitales iniciales ---")
    mostrar_hospitales(sistema)

    print("\n--- Emergencia 1: ROJO en Dosquebradas (va a un hospital CON UCI, aunque no sea el más cercano) ---")
    r1 = sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando("Carlos Pérez", 4.8360, -75.6790, Gravedad.ROJO)
    )

    print("\n--- Emergencia 2: AMARILLO pediátrico (prefiere un hospital con esa especialidad) ---")
    sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando(
            "Ana Gómez", 4.8070, -75.7080, Gravedad.AMARILLO, especialidad=Especialidad.PEDIATRIA
        )
    )

    print("\n--- Emergencia 3: paro (triaje NEGRO): se despacha, pero no hay traslado ni hospital ---")
    sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando(
            "Luis Ríos", 4.7960, -75.7040,
            signos_vitales=SignosVitales(False, 0, 0, NivelConsciencia.NO_RESPONDE),
        )
    )

    print("\n--- Liberando una unidad ya disponible (Prueba Patrón State) ---")
    try:
        sistema.ciclo_ambulancia.liberar("AMB-04")
    except ErrorDominio as err:
        print(f"⚠️ Validación State exitosa: {err}")

    amb = r1.ambulancia_id
    print(f"\n--- Ciclo completo de {amb}: escena -> traslado -> hospital -> liberar ---")
    for paso in (
        sistema.ciclo_ambulancia.registrar_llegada_a_escena,
        sistema.ciclo_ambulancia.iniciar_traslado,
        sistema.ciclo_ambulancia.registrar_llegada_a_hospital,
        sistema.ciclo_ambulancia.liberar,
    ):
        paso(amb)

    print("\n--- Hospitales tras las reservas ---")
    mostrar_hospitales(sistema)

    print("\n--- Alta del paciente de la emergencia 1 (devuelve la cama UCI) ---")
    sistema.liberar_cama.liberar_cama("HOS-02", requiere_uci=True)
    mostrar_hospitales(sistema)

    print("\n--- Cancelar una emergencia ya asignada (transición inválida) ---")
    try:
        sistema.cancelar_emergencia.cancelar_emergencia(r1.emergencia_id)
    except ErrorDominio as err:
        print(f"⚠️ Validación State exitosa: {err}")


if __name__ == "__main__":
    main()
