from domain.entities import Ambulancia, Emergencia
from application.despacho_service import DespachoService
from adapters.memoria_repositorio import MemoriaRepositorioAdapter
from adapters.notificadores import HospitalNotificadorAdapter, AuditoriaLogAdapter

def main():
    print("=== SISTEMA SMART DISPATCH (ARQUITECTURA HEXAGONAL) ===\n")

    # 1. Configurar Adaptadores de Salida
    flota_inicial = [
        Ambulancia(id="AMB-01", tipo="BASICA", distancia_base_km=2.0),
        Ambulancia(id="AMB-02", tipo="MEDICALIZADA", distancia_base_km=5.0),
        Ambulancia(id="AMB-03", tipo="MEDICALIZADA", distancia_base_km=1.5),
    ]
    repo = MemoriaRepositorioAdapter(flota_inicial)

    # 2. Instanciar Núcleo de Aplicación (Inyección de Dependencias)
    servicio = DespachoService(repositorio=repo)
    servicio.suscribir(HospitalNotificadorAdapter())
    servicio.suscribir(AuditoriaLogAdapter())

    # 3. Simular Entrada de Emergencias (Adaptador Primario / Consola)
    e1 = Emergencia(id="EMG-101", paciente="Carlos Pérez", gravedad="ROJO", distancia_km=2.0)
    e2 = Emergencia(id="EMG-102", paciente="Ana Gómez", gravedad="AMARILLO", distancia_km=3.0)

    print("--- Procesando Emergencia 1 (Código Rojo) ---")
    unidad_asignada = servicio.procesar_emergencia(e1)

    print("\n--- Procesando Emergencia 2 (Código Amarillo) ---")
    servicio.procesar_emergencia(e2)

    print("\n--- Intentando despachar unidad ya ocupada (Prueba Patrón State) ---")
    try:
        unidad_asignada.despachar()
    except ValueError as err:
        print(f"⚠️ Validación State exitosa: {err}")

    print("\n--- Liberando Unidad AMB-03 ---")
    servicio.liberar_unidad("AMB-03")

if __name__ == "__main__":
    main()
