from application.puertos.entrada import RegistrarEmergenciaComando
from bootstrap import construir_sistema
from domain.errores import ErrorDominio
from domain.value_objects import Gravedad


def main() -> None:
    print("=== SISTEMA SMART DISPATCH (ARQUITECTURA HEXAGONAL) ===\n")
    sistema = construir_sistema()

    print("--- Procesando Emergencia 1 (Código Rojo) ---")
    sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando("Carlos Pérez", 4.8200, -75.6900, Gravedad.ROJO)
    )

    print("\n--- Procesando Emergencia 2 (Código Amarillo) ---")
    sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando("Ana Gómez", 4.8100, -75.6980, Gravedad.AMARILLO)
    )

    print("\n--- Liberando una unidad ya disponible (Prueba Patrón State) ---")
    try:
        sistema.liberar_ambulancia.ejecutar("AMB-02")
    except ErrorDominio as err:
        print(f"⚠️ Validación State exitosa: {err}")

    print("\n--- Liberando Unidad AMB-03 ---")
    sistema.liberar_ambulancia.ejecutar("AMB-03")


if __name__ == "__main__":
    main()
