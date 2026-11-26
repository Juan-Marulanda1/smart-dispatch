from application.puertos.entrada import RegistrarEmergenciaComando
from bootstrap import construir_sistema
from domain.errores import ErrorDominio
from domain.value_objects import Gravedad, NivelConsciencia, SignosVitales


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
        sistema.ciclo_ambulancia.liberar("AMB-02")
    except ErrorDominio as err:
        print(f"⚠️ Validación State exitosa: {err}")

    print("\n--- Ciclo completo de AMB-03: escena -> traslado -> hospital -> liberar ---")
    for paso in (
        sistema.ciclo_ambulancia.registrar_llegada_a_escena,
        sistema.ciclo_ambulancia.iniciar_traslado,
        sistema.ciclo_ambulancia.registrar_llegada_a_hospital,
        sistema.ciclo_ambulancia.liberar,
    ):
        paso("AMB-03")

    print("\n--- Cancelar una emergencia ya asignada (transición inválida) ---")
    try:
        sistema.cancelar_emergencia.cancelar_emergencia("EMG-0002")
    except ErrorDominio as err:
        print(f"⚠️ Validación State exitosa: {err}")

    print("\n--- Cola de prioridad: se agotan las unidades (Código Rojo x3) ---")
    for nombre in ("Marta Ruiz", "Pedro Soto", "Luisa Mora"):
        sistema.registrar_emergencia.ejecutar(
            RegistrarEmergenciaComando(nombre, 4.8180, -75.6920, Gravedad.ROJO)
        )
    print("\n--- Pendientes ---")
    for p in sistema.listar_pendientes.ejecutar():
        print(f"  #{p.posicion} {p.emergencia_id} {p.paciente} ({p.gravedad.name}) "
              f"espera {p.minutos_espera} min")

    print("\n--- Liberando AMB-01: la pendiente se asigna sola ---")
    sistema.ciclo_ambulancia.registrar_llegada_a_escena("AMB-01")
    sistema.ciclo_ambulancia.liberar("AMB-01")
    print(f"  Pendientes restantes: {len(sistema.listar_pendientes.ejecutar())}")

    print("\n--- Triaje automático (previsualización, no registra nada) ---")
    ejemplos = {
        "Inconsciente con sangrado": SignosVitales(
            True, 90, 95, NivelConsciencia.NO_RESPONDE, sangrado_activo=True
        ),
        "No puede caminar": SignosVitales(True, 80, 97, NivelConsciencia.ALERTA, puede_caminar=False),
        "Paciente estable": SignosVitales(True, 75, 98, NivelConsciencia.ALERTA),
        "Sin pulso ni respiración": SignosVitales(False, 0, 0, NivelConsciencia.NO_RESPONDE),
    }
    for nombre, signos in ejemplos.items():
        r = sistema.evaluar_triaje.ejecutar(signos)
        print(f"  {nombre}: {r.gravedad.name} ({r.regla_aplicada}: {r.motivo})")

    print("\n--- Registrando una emergencia solo con signos vitales ---")
    sistema.registrar_emergencia.ejecutar(
        RegistrarEmergenciaComando(
            "Sofía Vélez", 4.8120, -75.7000, signos_vitales=ejemplos["No puede caminar"]
        )
    )


if __name__ == "__main__":
    main()
